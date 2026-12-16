"""Publish only small presentation files and exact delivery fingerprints."""
import argparse
import json
from pathlib import Path
import shutil

from assemble import NAMES
from narration import HERE,chapters

ROOT=HERE.parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('final',type=Path)
    args=parser.parse_args()
    directory=args.final
    target=ROOT/'frontend/public/assets/demo'
    target.mkdir(parents=True,exist_ok=True)
    validation=json.loads((directory/'video-validation.json').read_text(encoding='utf-8'))
    (target/'manifest.json').write_text(json.dumps({
        key:{field:item[field] for field in ('file','bytes','sha256')} for key,item in validation.items()
    },indent=2)+'\n',encoding='utf-8')
    short=json.loads((HERE/'showcase.json').read_text(encoding='utf-8'))
    spec=chapters()
    catalog={}
    for mode,details in validation.items():
        catalog[mode]={'seconds':details['seconds'],'chapters':details['chapters'],
                       'transcript':[{'title':c['title'],'lines':c['lines'] if mode=='full' else [short[c['id']]]}
                                     for c in spec if mode=='full' or c['short']]}
        for ext in ('vtt','srt'):
            name=f'{NAMES[mode]}.{ext}'
            shutil.copyfile(directory/name,target/name)
    (target/'chapters.json').write_text(json.dumps(catalog,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(directory/'ACTOVYN-demo-poster.webp',target/'poster.webp')


if __name__=='__main__':
    main()
