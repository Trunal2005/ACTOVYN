"""Compare checked Whisper weights using local English and FLEURS fixture files."""
import json
import argparse
from io import BytesIO
from difflib import SequenceMatcher
import math
from pathlib import Path
import random
import struct
import sys
import tarfile
from threading import Event,Thread
from time import perf_counter
import unicodedata
import wave

import psutil

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(PROJECT/'backend'))
from app.speech import MODEL,SPEECH_ROOT,speech_configuration,transcribe

ROOT = PROJECT/'test-output/part-05'
ENGLISH = 'Please send the updated invoice. We decided to keep the current budget. Maya Patel will check the ledger by Friday.'


def words(text):
    normalized = ''.join(char if unicodedata.category(char)[0] in 'LMN' else ' ' for char in text.casefold())
    return normalized.split()


def edits(reference,actual):
    previous = list(range(len(actual)+1))
    for row,a in enumerate(reference,1):
        current = [row]
        for col,b in enumerate(actual,1):
            current.append(min(previous[col]+1,current[-1]+1,previous[col-1]+(a!=b)))
        previous = current
    return previous[-1]


def wav(pcm):
    output = BytesIO()
    with wave.open(output,'wb') as file:
        file.setparams((1,2,16000,0,'NONE','not compressed'))
        file.writeframes(pcm)
    return output.getvalue()


def float_wav(raw):
    index, pcm = 12, None
    while index+8<=len(raw):
        label,size=struct.unpack_from('<4sI',raw,index)
        segment=raw[index+8:index+8+size]
        if label==b'fmt ':
            assert struct.unpack_from('<HHI',segment)==(3,1,16000)
        if label==b'data':
            pcm=b''.join(struct.pack('<h',round(max(-1,min(sample,1))*32767)) for sample, in struct.iter_unpack('<f',segment) if math.isfinite(sample))
        index+=8+size+(size%2)
    assert pcm
    return pcm


def fixtures():
    folder=ROOT/'fixtures'
    english=(folder/'english.wav').read_bytes()
    with wave.open(BytesIO(english),'rb') as file:
        english_pcm=file.readframes(file.getnframes())
    cases=[('english-development','en',english,ENGLISH,None)]
    archive=folder/'hindi-test-prefix.gz'
    if archive.exists():
        entries={line.split('\t')[1]:line.split('\t')[2] for line in (folder/'hindi-test.tsv').read_text(encoding='utf-8').splitlines() if line.count('\t')>=2}
        with tarfile.open(archive,mode='r|gz') as members:
            first=next(member for member in members if member.isfile() and member.name.endswith('.wav'))
            label=Path(first.name).name
            hindi_ref=entries[label]
            hindi_pcm=float_wav(members.extractfile(first).read())
        (folder/'hindi.wav').write_bytes(wav(hindi_pcm))
        cases.extend([('hindi-fleurs','hi',wav(hindi_pcm),hindi_ref,label),
                      ('english-hindi-splice','auto',wav(english_pcm+b'\x00'*8000+hindi_pcm),ENGLISH+' '+hindi_ref,label)])
    rng=random.Random(17)
    cases.extend([('silence','en',wav(b'\0'*96000),'',None),
                  ('noise','en',wav(b''.join(struct.pack('<h',rng.randrange(-1200,1201)) for _ in range(48000))),'',None)])
    return cases


def part_05b():
    output_file = ROOT.parent / 'part-05b' / 'speech-diagnostics.json'
    output_file.parent.mkdir(parents=True, exist_ok=True)
    if output_file.exists():
        raise SystemExit('A Part 05B diagnostic already exists. Review it before running more inference.')
    existing = {name: (raw, reference, source) for name, _, raw, reference, source in fixtures()}
    checks = [('hindi-fleurs', 'auto', 180), ('hindi-fleurs', 'hi', 180), ('hindi-fleurs', 'hi', 350),
              ('silence', 'hi', 350), ('noise', 'hi', 350), ('english-hindi-splice', 'auto', 180)]
    rows = []
    for name, language, pad in checks:
        raw, reference, source = existing[name]
        config = speech_configuration(language, vad_padding_ms=pad)
        if config.vad is None:
            raise SystemExit('The existing Silero file is missing. The comparison requires VAD.')
        timer = perf_counter()
        segments, reported, duration, warning = transcribe(raw, language, Event(), configuration=config)
        text = ' '.join(item['text'] for item in segments)
        expected, recognized = words(reference), words(text)
        rows.append({'case': name, 'source': source, 'configuration': config.metadata(reported),
                     'duration_ms': duration, 'elapsed_s': round(perf_counter()-timer, 3),
                     'wer': round(edits(expected,recognized)/len(expected), 3) if expected else None,
                     'unmatched_reference': [' '.join(expected[i:j]) for op,i,j,_,_ in SequenceMatcher(None,expected,recognized).get_opcodes()
                                             if op in ('delete','replace')],
                     'reference': reference, 'output': text, 'segments': segments, 'warning': warning})
        output_file.write_text(json.dumps(rows,ensure_ascii=False,indent=2), encoding='utf-8')
        print(name, language, pad, rows[-1]['wer'], rows[-1]['elapsed_s'], flush=True)


def main():
    options=argparse.ArgumentParser()
    options.add_argument('--with-vad',action='store_true')
    options.add_argument('--part-05b',action='store_true')
    run=options.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    if run.part_05b:
        part_05b()
        return
    report=[]
    for model in ((MODEL,) if run.with_vad else ('ggml-base-q8_0.bin','ggml-small-q5_1.bin')):
        path=SPEECH_ROOT/model
        if not path.exists():
            continue
        for name,language,raw,reference,source in fixtures():
            done=Event()
            peaks=[]
            def measure():
                while not done.wait(.1):
                    for proc in psutil.Process().children():
                        try:
                            if proc.name().lower().startswith('whisper-cli'):
                                peaks.append(proc.memory_info().rss)
                        except (psutil.NoSuchProcess,psutil.AccessDenied):
                            pass
            monitor=Thread(target=measure,daemon=True)
            monitor.start()
            timer=perf_counter()
            try:
                segments,detected,duration,warning=transcribe(raw,language,Event(),benchmark_model=path,use_vad=run.with_vad)
            finally:
                done.set()
                monitor.join()
            elapsed=perf_counter()-timer
            output=' '.join(item['text'] for item in segments)
            expected,actual=words(reference),words(output)
            row={'case':name,'model':model,'language':language,'detected_language':detected,'source':source,
                 'duration_ms':duration,'elapsed_s':round(elapsed,3),'rtf':round(elapsed/(duration/1000),3),'peak_sampled_rss_bytes':max(peaks,default=None),
                 'wer':round(edits(expected,actual)/len(expected),3) if expected else None,
                 'reference':reference,'output':output,'segments':segments,'warning':warning}
            report.append(row)
            (ROOT/('speech-with-vad.json' if run.with_vad else 'speech-comparison.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            print(name,model,row['wer'],row['elapsed_s'],output,flush=True)


if __name__=='__main__':
    main()
