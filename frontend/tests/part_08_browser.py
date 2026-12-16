"""Visual and keyboard QA against the existing loopback services."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

OUT = Path(__file__).resolve().parents[2] / 'test-output' / 'part-08'
BASE = 'http://localhost:5173'
ROUTES = {
    'landing':'/', 'workspace':'/workspace',
    **{slug:f'/workspace/{slug}' for slug in (
        'action-agent','teach-once','screen-coach','smart-engine','documents','memory',
        'meeting-flow','github','architecture','artifact-studio','settings')},
}
VIEWPORTS = [(1920,1080),(1600,900),(1440,900),(1366,768),(1280,720),
             (1024,768),(768,1024),(390,844),(320,844)]


def run():
    for directory in ('after','responsive'):
        (OUT/directory).mkdir(parents=True,exist_ok=True)
    result={'routes':{},'flows':{},'outside':[],'errors':[]}
    flows_only='--flows-only' in sys.argv
    if flows_only and (OUT/'browser-results.json').is_file():
        result['routes']=json.loads((OUT/'browser-results.json').read_text(encoding='utf-8'))['routes']
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.environ.get('ACTOVYN_CHROMIUM'),
                                           args=['--enable-unsafe-swiftshader'])
        context=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce',accept_downloads=True)
        def allow_local(route):
            address=urlsplit(route.request.url)
            if address.scheme in ('http','https') and address.hostname not in ('localhost','127.0.0.1','::1'):
                result['outside'].append(address.hostname)
                route.abort()
            else:
                route.continue_()
        context.route('**/*',allow_local)
        page=context.new_page()
        page.on('pageerror',lambda error: result['errors'].append(str(error)))
        try:
            for name,path in (() if flows_only else ROUTES.items()):
                page.set_viewport_size({'width':1440,'height':900})
                response=page.goto(BASE+path)
                assert response.ok
                page.locator('h1').first.wait_for()
                page.evaluate('document.fonts.ready')
                observed=page.evaluate("""() => {
                  const h1=getComputedStyle(document.querySelector('h1'));
                  return {heading:document.querySelector('h1').innerText,font:h1.fontFamily,size:h1.fontSize,
                    weight:h1.fontWeight,lineHeight:h1.lineHeight,tracking:h1.letterSpacing,
                    interLoaded:[...document.fonts].some(f=>f.family==='Inter'&&f.status==='loaded')}
                }""")
                observed['viewports']={}
                page.screenshot(path=OUT/'after'/f'{name}.png',full_page=True,animations='disabled')
                for width,height in VIEWPORTS:
                    page.set_viewport_size({'width':width,'height':height})
                    info=page.evaluate("""() => ({width:document.documentElement.scrollWidth,
                      content:document.querySelector('main')?.scrollWidth})""")
                    observed['viewports'][str(width)]=info
                    if width in (768,390):
                        page.screenshot(path=OUT/'responsive'/f'{name}-{width}.png',full_page=True,animations='disabled')
                result['routes'][name]=observed
                print(name,flush=True)

            page.set_viewport_size({'width':1440,'height':900})
            page.goto(BASE+'/workspace')
            trigger=page.get_by_role('button',name='Search workspace')
            trigger.focus()
            page.keyboard.press('Control+k')
            search=page.get_by_role('searchbox',name='Find a workspace tool')
            expect(search).to_be_focused()
            search.fill('does not exist')
            expect(page.get_by_text('No workspace tools match your search.')).to_be_visible()
            page.keyboard.press('Escape')
            expect(trigger).to_be_focused()
            page.keyboard.press('Control+k')
            search.fill('teach once')
            page.screenshot(path=OUT/'after'/'workspace-command-palette.png',animations='disabled')
            search.press('Enter')
            expect(page.get_by_role('heading',name='Teach Once')).to_be_visible()
            result['flows']['keyboard palette']='passed'

            page.get_by_label('Title',exact=True).fill('Weekly intake')
            page.get_by_label('Instruction',exact=True).fill('Draft a local issue for the selected meeting task.')
            page.get_by_role('button',name='Save template').click()
            expect(page.get_by_text('Saved in this browser.')).to_be_visible()
            page.reload()
            page.get_by_role('button',name='Weekly intake').click()
            expect(page.get_by_label('Instruction',exact=True)).to_have_value('Draft a local issue for the selected meeting task.')
            page.screenshot(path=OUT/'after'/'teach-once-populated.png',full_page=True,animations='disabled')
            page.get_by_role('link',name='Open in Action Agent').click()
            expect(page.get_by_label('Instruction',exact=True)).to_have_value('Draft a local issue for the selected meeting task.')
            expect(page.get_by_role('button',name='Plan and preview')).to_be_disabled()
            page.get_by_role('button',name='Find workflow and context').click()
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('Choose the required workspace records')
            page.screenshot(path=OUT/'after'/'action-agent-context.png',full_page=True,animations='disabled')
            result['flows']['template save, reload, scoped handoff']='passed'

            page.goto(BASE+'/workspace/artifact-studio')
            page.get_by_label('Title',exact=True).fill('Dispatch report')
            payload='# Dispatch\n\n<script>throw new Error("unsafe")</script>\n\nरिपोर्ट तैयार है।'
            page.get_by_label('Content',exact=True).fill(payload)
            page.get_by_role('button',name='Save artifact').click()
            page.reload()
            page.get_by_role('button',name='Dispatch report').click()
            page.get_by_role('button',name='Text preview').click()
            expect(page.get_by_label('Plain text preview')).to_have_text(payload)
            assert not page.locator('.tool-preview script').count()
            page.screenshot(path=OUT/'after'/'artifact-studio-populated.png',full_page=True,animations='disabled')
            with page.expect_download() as download:
                page.get_by_role('button',name='Download').click()
            file = download.value
            assert file.suggested_filename=='Dispatch report.md'
            assert file.path().read_text(encoding='utf-8')==payload
            page.once('dialog',lambda dialog: dialog.accept())
            page.get_by_role('button',name='Delete',exact=True).click()
            expect(page.get_by_text('No saved artifacts yet.')).to_be_visible()
            result['flows']['artifact save, reload, inert preview, export and delete']='passed'

            repositories=BASE+'/api/v1/repositories'
            original=context.request.post(repositories,data={'name':'Part 08 comparison fixture','files':{
                'dispatch.py':'status = "pending"\n','old.py':'flag = False\n'}})
            assert original.ok,original.text()
            fixture=original.json()
            try:
                next_version=context.request.post(repositories,params={'repo':fixture['id']},data={
                    'name':'Part 08 comparison fixture','files':{'dispatch.py':'status = "ready"\n','new.py':'flag = True\n'}})
                assert next_version.ok,next_version.text()
                assert page.goto(BASE+'/workspace/github').ok
                page.get_by_label('Repository',exact=True).select_option(fixture['id'])
                expect(page.get_by_label('Snapshot',exact=True)).to_have_value(next_version.json()['snapshot'])
                page.get_by_text('Compare saved versions',exact=True).click()
                page.get_by_label('Comparison version').select_option(fixture['snapshot'])
                page.get_by_role('button',name='Compare versions',exact=True).click()
                expect(page.get_by_text('3 changed paths in the stored versions')).to_be_visible()
                page.get_by_text('3 changed paths in the stored versions').locator('..').get_by_role('button',name='dispatch.py',exact=True).click()
                expect(page.get_by_label('Snapshot diff')).to_contain_text('+status = "ready"')
                page.screenshot(path=OUT/'after'/'github-snapshot-diff.png',full_page=True,animations='disabled')
                result['flows']['scoped repository diff']='passed'
            finally:
                assert context.request.delete(f'{repositories}/{fixture["id"]}',params={'confirm':fixture['id']}).ok
        except Exception as error:
            result['failure']=str(error)
            page.screenshot(path=OUT/'after'/'browser-failure.png',full_page=True,animations='disabled')
            raise
        finally:
            (OUT/'browser-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
            browser.close()
    assert not result['outside'] and not result['errors'],result


if __name__=='__main__':
    run()
