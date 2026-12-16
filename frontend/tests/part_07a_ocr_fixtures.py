"""Shape the benchmark's original Hindi text using the installed Chromium."""
import html
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'benchmarks/ocr/datasets/held_out.json'
OUT=ROOT/'test-output/part-07a/fixtures'

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'))
    page=browser.new_page(viewport={'width':900,'height':260})
    page.route('**/*',lambda route:route.abort())
    for case in json.loads(DATA.read_text(encoding='utf-8')):
        if case.get('browser'):
            page.set_content('<html lang="hi"><body style="background:#fff;color:#181818;'
                'padding:50px;font:46px Nirmala UI">'+html.escape(case['reference'])+'</body></html>')
            page.screenshot(path=OUT/f'{case["id"]}.png')
    browser.close()
