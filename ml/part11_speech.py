"""Rerun the existing licensed English and Hindi fixtures through native Whisper."""
from hashlib import sha256
import json
from threading import Event
from time import perf_counter
import unicodedata

from air_v2 import ROOT,dump
from app.speech import transcribe


def words(text):
    source=unicodedata.normalize('NFC',text).casefold()
    return ''.join(' ' if unicodedata.category(char).startswith('P') else char for char in source).split()


def edits(reference,output):
    prior=list(range(len(output)+1))
    for index,term in enumerate(reference,1):
        row=[index]
        for i,actual in enumerate(output,1):
            row.append(min(row[-1]+1,prior[i]+1,prior[i-1]+(term!=actual)))
        prior=row
    return prior[-1]


def main():
    known=ROOT/'test-output/part-05'
    refs=json.loads((known/'speech-comparison.json').read_text(encoding='utf-8'))
    rows=[]
    for path,language,case in [('english.wav','en','english-development'),('hindi.wav','hi','hindi-fleurs')]:
        reference=next(row['reference'] for row in refs if row['case']==case)
        raw=(known/'fixtures'/path).read_bytes()
        start=perf_counter()
        segments,detected,duration,warning=transcribe(raw,language,Event())
        actual=' '.join(row['text'] for row in segments)
        rows.append({'fixture':case,'sha256':sha256(raw).hexdigest(),'language':language,'detected':detected,
                     'duration_ms':duration,'elapsed_ms':(perf_counter()-start)*1000,'reference':reference,
                     'actual':actual,'wer':edits(words(reference),words(actual))/len(words(reference)),
                     'warning':warning})
    dump('speech-rerun.json',{'engine':'existing native CPU Whisper','fixture_origin':'Part 05 retained reference fixtures','records':rows})


if __name__=='__main__':
    main()
