"""Reuse the Part 09 OCR harness with a new fixture set and a separate output directory."""
import argparse
import json
from pathlib import Path

import measure_09 as harness

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('render','score'))
    options=parser.parse_args()
    harness.CASES=Path(__file__).with_name('part_11_cases.json')
    harness.OUT=harness.ROOT/'test-output/part-11'
    harness.IMAGES=harness.OUT/'ocr-fixtures'
    cases=json.loads(harness.CASES.read_text(encoding='utf-8-sig'))
    (harness.fixtures if options.mode=='render' else harness.score)(cases)
