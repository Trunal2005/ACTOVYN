"""Live offline browser workflow using an original disposable source folder."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = 'http://localhost:5173'
API = 'http://127.0.0.1:8000/api/v1/repositories'
OUT = Path(__file__).resolve().parents[2] / 'test-output' / 'part-04' / 'screenshots'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='actovyn-source-') as folder, sync_playwright() as playwright:
        source = Path(folder) / 'fixture'
        source.mkdir()
        main_file = source / 'checkout.py'
        main_file.write_text('from rates import lookup_rate\n\ndef invoice_price():\n    """invoice_price returns the flat invoice price of 42 credits."""\n    return 42\n',encoding='utf-8')
        (source/'rates.py').write_text('def lookup_rate():\n    return 7\n',encoding='utf-8')
        chromium = playwright.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'), args=['--enable-unsafe-swiftshader'])
        context = chromium.new_context(viewport={'width':1440,'height':900}, reduced_motion='reduce')
        external = []

        def local_only(route):
            if urlsplit(route.request.url).hostname in {'127.0.0.1','localhost','::1'}:
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        context.route('**/*',local_only)
        page = context.new_page()
        page.goto(BASE+'/workspace/github')
        expect(page.get_by_role('heading',name='GitHub Intelligence')).to_be_visible()
        picker = page.get_by_label('Choose local source directory')
        if not picker.is_visible():
            page.get_by_text('Import or refresh a repository').click()
        picker.set_input_files(str(source))
        with page.expect_response(lambda response: response.url.endswith('/repositories') and response.request.method == 'POST') as reply:
            page.get_by_role('button',name='Import local').click()
        assert reply.value.ok, reply.value.text()
        created = reply.value.json()
        repo, snapshot = created['id'], created['snapshot']
        try:
            original = f'{API}/{repo}/{snapshot}'
            page.get_by_role('button',name='checkout.py',exact=True).click()
            expect(page.get_by_label('Snapshot source')).to_contain_text('return 42')
            field = page.get_by_label('Symbol or repository question')
            field.fill('invoice_price')
            page.get_by_role('button',name='Search snapshot').click()
            expect(page.locator('.knowledge-answer button').filter(has_text='invoice_price')).to_be_visible()
            field.fill('What does `invoice_price` return?')
            with page.expect_response(lambda response: response.url.endswith('/ask'),timeout=100_000) as answer:
                page.get_by_role('button',name='Ask locally').click()
                expect(page.locator('.vyn-position')).to_have_attribute('data-ai-phase','knowledge-retrieving',timeout=8_000)
            body = answer.value.json()
            assert answer.value.ok and body.get('model') == 'qwen3:1.7b' and body['citations'], body
            expect(page.locator('.knowledge-answer-text')).to_contain_text('42')
            page.locator('.knowledge-answer button').first.click()
            expect(page.locator('.repo-line-active')).to_be_visible()
            page.screenshot(path=OUT/'repository-citation.png',full_page=True)

            field.fill('What does `nonexistent_capability` do?')
            page.get_by_role('button',name='Ask locally').click()
            expect(page.locator('.knowledge-answer-text')).to_contain_text('does not contain')
            page.goto(BASE+'/workspace/architecture')
            expect(page.get_by_role('heading',name='Architecture Analyzer')).to_be_visible()
            page.get_by_role('combobox',name='Repository',exact=True).select_option(repo)
            page.locator('.repo-edge').filter(has_text='rates.py').click()
            expect(page.locator('.repo-line-active')).to_contain_text('from rates import lookup_rate')
            page.screenshot(path=OUT/'architecture.png',full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=OUT/'architecture-mobile.png',full_page=True)
            page.set_viewport_size({'width':1440,'height':900})

            page.goto(BASE+'/workspace/github')
            page.get_by_role('combobox',name='Repository',exact=True).select_option(repo)
            main_file.write_text('from rates import lookup_rate\n\ndef invoice_price():\n    return 51\n',encoding='utf-8')
            if not picker.is_visible():
                page.get_by_text('Import or refresh a repository').click()
            picker.set_input_files(str(source))
            with page.expect_response(lambda response: f'/repositories?repo={repo}' in response.url) as refreshed:
                page.get_by_role('button',name='Refresh from selected directory').click()
            assert refreshed.value.ok and refreshed.value.json()['snapshot'] != snapshot
            assert 'return 42' in context.request.get(original+'/source',params={'path':'checkout.py'}).json()['content']
            assert not external, external
        finally:
            removed = context.request.delete(f'{API}/{repo}?confirm={repo}')
            assert removed.ok and main_file.exists()
            chromium.close()
    print('Part 04 Chromium workflow passed with outside HTTP blocked.')


if __name__ == '__main__':
    main()
