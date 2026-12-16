"""Generate offline WAV clips. Each sentence has its own caption timing."""
import argparse
import json
from pathlib import Path
import subprocess
import wave

HERE = Path(__file__).resolve().parent


def chapters():
    return json.loads((HERE/'chapters.json').read_text(encoding='utf-8'))


def wav_length(path):
    with wave.open(str(path),'rb') as stream:
        return stream.getnframes()/stream.getframerate()


def generate(out, voice, rate, wanted, short_only=False):
    out.mkdir(parents=True,exist_ok=True)
    jobs = []
    if not short_only and not (out/'dispatch-audio.wav').is_file():
        jobs.append({'path':str(out/'dispatch-audio.wav'),
                     'text':'We agreed to check the dispatch cutoff. Please update the dispatch checklist before Thursday.'})
    for chapter in chapters():
        if short_only or wanted and chapter['id'] not in wanted:
            continue
        for index,line in enumerate(chapter['lines']):
            jobs.append({'path':str(out/f"{chapter['id']}-{index}.wav"),'text':line})
    for key,line in json.loads((HERE/'showcase.json').read_text(encoding='utf-8')).items():
        if not wanted or key in wanted:
            jobs.append({'path':str(out/f'short-{key}.wav'),'text':line})
    job_file=out/'speech-jobs.json'
    job_file.write_text(json.dumps({'voice':voice,'rate':rate,'lines':jobs}),encoding='utf-8')
    result=subprocess.run(['powershell.exe','-NoProfile','-File',str(HERE/'speak.ps1'),str(job_file)],
                          check=True,capture_output=True,text=True)
    (out/'voice.txt').write_text(result.stdout.strip()+'\n',encoding='utf-8')
    for job in jobs:
        assert wav_length(job['path'])>0,job['path']
    print(result.stdout.strip())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--voice',default='Microsoft David Desktop')
    parser.add_argument('--rate',type=int,default=-1)
    parser.add_argument('--chapter',action='append')
    parser.add_argument('--short-only',action='store_true')
    args=parser.parse_args()
    generate(args.out.resolve(),args.voice,args.rate,args.chapter,args.short_only)
