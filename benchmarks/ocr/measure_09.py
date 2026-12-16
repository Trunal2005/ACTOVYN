"""Freeze reference strings first, render local fixtures, then compare two OCR profiles."""
import argparse
import html
import json
import os
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
CASES=Path(__file__).with_name('part_09_cases.json')
OUT=ROOT/'test-output/part-09'
IMAGES=OUT/'ocr-fixtures'


def fixtures(cases):
    from playwright.sync_api import sync_playwright

    IMAGES.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.environ.get('ACTOVYN_CHROMIUM'))
        page=browser.new_page(viewport={'width':915,'height':200},device_scale_factor=1)
        page.route('**/*',lambda request:request.abort())
        for item in cases:
            page.set_content(
                '<meta charset=utf-8><style>body{margin:32px 40px;font-family:Arial,"Nirmala UI",sans-serif;'
                f'color:{item["foreground"]};background:{item["background"]};font-size:{item["size"]}px}}</style>'
                f'<p>{html.escape(item["reference"])}</p>'
            )
            page.screenshot(path=IMAGES/f'{item["id"]}.png')
        browser.close()


def score(cases):
    from measure import distance,normalize,recognize

    rows=[]
    for item in cases:
        data=(IMAGES/f'{item["id"]}.png').read_bytes()
        expected=normalize(item['reference'])
        for profile in ('original','low-contrast'):
            frame=recognize(data,item['language'],profile=profile)
            actual=normalize(' '.join(region.text for region in frame.regions))
            rows.append(dict(id=item['id'],language=item['language'],profile=profile,
                             sha256=sha256(data).hexdigest(),expected=expected,actual=actual,
                             char_edits=distance(expected,actual),word_edits=distance(expected.split(),actual.split()),
                             identifier_correct=item['identifier'] in actual,ms=frame.elapsed_ms))
    report={}
    for profile in ('original','low-contrast'):
        subset=[row for row in rows if row['profile']==profile]
        report[profile]={'cases':len(subset),'exact':sum(row['char_edits']==0 for row in subset),
                         'cer':sum(row['char_edits'] for row in subset)/sum(len(row['expected']) for row in subset),
                         'wer':sum(row['word_edits'] for row in subset)/sum(len(row['expected'].split()) for row in subset),
                         'identifiers':sum(row['identifier_correct'] for row in subset)}
    (OUT/'ocr-fresh.json').write_text(json.dumps({'dataset_sha256':sha256(CASES.read_bytes()).hexdigest(),
                                              'summary':report,'rows':rows},indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('render','score'))
    mode=parser.parse_args().mode
    cases=json.loads(CASES.read_text(encoding='utf-8'))
    (fixtures if mode=='render' else score)(cases)
