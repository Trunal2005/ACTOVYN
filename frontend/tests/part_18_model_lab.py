"""Capture real Model Lab diagnostics against the built local application."""
import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright


def capture(page, path):
    with Image.open(BytesIO(page.screenshot())) as screenshot:
        screenshot.convert('RGB').save(path,quality=92,method=6)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',required=True)
    parser.add_argument('--base',default='http://127.0.0.1:8000')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path=args.browser)
        page=browser.new_page(viewport={'width':1440,'height':1080},reduced_motion='reduce')
        outside=[]
        errors=[]
        def route(request):
            if request.request.url.startswith(args.base+'/'):
                request.continue_()
            else:
                outside.append(request.request.url)
                request.abort()
        page.route('**/*',route)
        page.on('pageerror', lambda error:errors.append(str(error)))
        response=page.goto(args.base+'/workspace/smart-engine?view=model-lab')
        assert response and response.ok
        for release in ('v1','v2'):
            page.get_by_label('Intent model version').select_option(release)
            page.get_by_role('textbox',name='Test an instruction').fill('Summarize the selected PDF documents with citations.')
            with page.expect_response(lambda reply: f'/intent-model/predict?release={release}' in reply.url) as response:
                page.get_by_role('button',name='Predict locally').click()
            assert response.value.ok and response.value.json()['version'].startswith(release[1])
        page.get_by_text('Neural evidence-policy training',exact=True).click()
        expect(page.get_by_text('evidence-next-step-v1',exact=False)).to_be_visible()
        page.get_by_role('button',name='Score synthetic next action').click()
        expect(page.get_by_text('server eligible',exact=False)).to_be_visible()
        registry=page.request.get(args.base+'/api/v1/neural-policy/status').json()
        denied=page.request.get(args.base+'/api/v1/neural-policy/scenario/private-store')
        assert denied.status==404
        page.get_by_text('Neural evidence-policy training',exact=True).evaluate(
            "node => node.scrollIntoView({block: 'center'})")
        page.evaluate('document.fonts.ready')
        capture(page,args.output)
        if registry['adapter']:
            summary=page.get_by_text('SmolLM2 planning adapter evidence',exact=True)
            summary.click()
            expect(page.get_by_label('Recorded output pair')).to_be_visible()
            page.get_by_label('Recorded output pair').select_option('1')
            expect(page.get_by_text('Saved adapter',exact=True)).to_be_visible()
            capture(summary.locator('..'),args.output.with_name('part18-adapter-lab.webp'))
        assert not errors and not outside,(errors,outside)
        browser.close()
    print('Verified Model Lab diagnostic scores and captured the built app.')


if __name__=='__main__':
    main()
