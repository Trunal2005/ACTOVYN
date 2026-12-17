"""Capture ACTOVYN's public screenshot gallery from clean production browser contexts."""
import argparse
import json
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
HOME = 'http://127.0.0.1:8000'
DEMO = 'http://127.0.0.1:8013'
SIZES = ((1920,1080),(1440,900),(1366,768),(1280,720),(768,1024),(390,844),(320,720))


def open_page(browser, base, path, width=1440, height=900, mobile=False):
    page = browser.new_page(viewport={'width':width, 'height':height}, is_mobile=mobile, has_touch=mobile)
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    assert page.goto(base+path).status == 200
    expect(page.get_by_role('heading',level=1).first).to_be_visible()
    page.evaluate('document.fonts.ready')
    return page


def capture(page, output, name, full=False):
    contents = page.screenshot(full_page=full, animations='disabled')
    with Image.open(BytesIO(contents)) as decoded:
        decoded.convert('RGB').save(output/(name+'.webp'),quality=92,method=6)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',required=True)
    parser.add_argument('--receipt',type=Path,required=True,
                        help='Isolated synthetic browser evidence with run and artifact identifiers')
    parser.add_argument('--output',type=Path,default=ROOT/'docs/screenshots')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    seed=json.loads((ROOT/'.actovyn-run/demo-knowledge/fixture-receipt.json').read_text(encoding='utf-8'))
    receipts=json.loads(args.receipt.read_text(encoding='utf-8'))
    run=receipts.get('run') or receipts['verified effect']['run']
    artifact=(receipts.get('verified effect') or receipts)['artifact']
    scope=receipts.get('collection') or seed['collection']
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=args.browser,args=['--enable-unsafe-swiftshader'])
        for width,height in SIZES:
            page=open_page(browser,HOME,'/',width,height,width<=390)
            expect(page.get_by_text('Beyond Answers. Into Action.', exact=True)).to_be_visible()
            expect(page.get_by_role('link',name='Watch demo')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(width,height)
            if width in (1440,1280,390):
                expect(page.locator('[data-hero-stage] canvas')).to_be_visible(timeout=20000)
                page.wait_for_timeout(650)
                name={1440:'landing-hero',1280:'landing-full',390:'landing-mobile'}[width]
                capture(page,args.output,name,full=width!=1440)
            page.close()
        for base in (HOME,DEMO):
            page=open_page(browser,base,'/')
            page.get_by_role('button',name='Documentation').click()
            dialog=page.get_by_role('dialog',name='Documentation')
            expect(dialog.get_by_role('link',name='Open local API docs')).to_have_attribute('href','/docs')
            page.keyboard.press('Escape')
            expect(page.get_by_role('button',name='Documentation')).to_be_focused()
            page.close()
        # Feature screenshots never visit a private workspace.
        check=p.request.new_context(base_url=DEMO)
        assert check.get('/release/status').json()['synthetic_demo'] is True
        page=open_page(browser,DEMO,'/workspace')
        expect(page.get_by_text('Synthetic demonstration',exact=False).first).to_be_visible()
        capture(page,args.output,'workspace')
        page.close()
        page=open_page(browser,DEMO,'/workspace/action-agent?'+urlencode({'run':run}))
        expect(page.get_by_role('link',name='Open result in Artifact Studio')).to_be_visible(timeout=25000)
        page.get_by_role('region',name='Agent execution').scroll_into_view_if_needed()
        capture(page,args.output,'action-agent')
        page.close()
        page=open_page(browser,DEMO,'/workspace/documents')
        page.get_by_label('Knowledge collection').select_option(scope)
        source=receipts.get('document')
        name='requirements.txt' if source else 'signed-handover.txt'
        question='What is the inventory reorder threshold?' if source else 'When does the dispatch desk close?'
        page.get_by_role('checkbox',name=name,exact=True).check()
        page.get_by_label('Question or search phrase',exact=False).fill(question)
        page.get_by_role('button',name='Ask locally',exact=True).click()
        citation=page.get_by_role('button',name=name,exact=False).last
        expect(citation).to_be_visible(timeout=90000)
        citation.click()
        expect(page.get_by_role('complementary',name='Evidence inspector')).to_be_visible()
        capture(page,args.output,'document-intelligence')
        page.close()
        page=open_page(browser,DEMO,'/workspace/smart-engine?view=model-lab')
        expect(page.get_by_label('Intent model version')).to_be_visible()
        page.get_by_label('Intent model version').select_option('v2')
        page.get_by_role('textbox',name='Test an instruction').fill('Summarize the selected PDF documents with citations.')
        page.get_by_role('button',name='Predict locally').click()
        expect(page.get_by_text('Confidence',exact=False).filter(visible=True).first).to_be_visible()
        capture(page,args.output,'model-lab')
        page.close()
        page=open_page(browser,DEMO,'/workspace/artifact-studio?'+urlencode({'collection':scope}))
        arts=check.get('/api/v1/artifacts',params={'collection':scope}).json()
        title=next(row['title'] for row in arts if row['id']==artifact)
        page.get_by_role('navigation',name='Saved artifacts').get_by_role('button',name=title,exact=False).click()
        expect(page.get_by_label('Title',exact=True)).to_have_value(title)
        capture(page,args.output,'artifact-studio')
        page.close()
        print('Seven layout widths, two documentation origins, and eight gallery images verified.')
        browser.close()


if __name__=='__main__':
    main()
