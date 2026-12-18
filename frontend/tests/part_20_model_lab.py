"""Capture and check the live diagnostic and public landing page."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from part_18_model_lab import capture


def main():
    base='http://127.0.0.1:8000'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
        page=browser.new_page(viewport={'width':1440,'height':1080},reduced_motion='reduce')
        page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        for path in ('/','/workspace','/workspace/action-agent','/workspace/smart-engine','/demo','/workspace/smart-engine?view=model-lab'):
            assert page.goto(base+path).ok
        panel=page.get_by_test_id('ave-lab')
        panel.locator('summary').click()
        with page.expect_response(lambda r:r.url.endswith('/api/v1/ave/verify')) as reply:
            panel.get_by_role('button',name='Verify evidence').click()
        assert reply.value.ok and len(reply.value.json()['scores'])==3
        expect(panel.get_by_text('Model prediction',exact=False)).to_be_visible()
        capture(panel,Path('docs/screenshots/part20-model-lab.webp'))
        assert page.goto(base+'/').ok
        page.evaluate('document.fonts.ready');page.wait_for_timeout(800)
        capture(page,Path('docs/screenshots/part20-landing.webp'))
        browser.close()
    print('Verified local routes and actual AVE prediction; captured landing and diagnostic.')


if __name__=='__main__': main()
