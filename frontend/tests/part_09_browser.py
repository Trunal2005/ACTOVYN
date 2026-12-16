"""Real product checks with the Vite UI and an isolated ACTOVYN backend."""
import json
import os
from pathlib import Path
import re
from time import monotonic,sleep
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-09'
BASE='http://localhost:5173'
BACKEND=os.environ.get('ACTOVYN_TEST_BACKEND','http://127.0.0.1:8001').rstrip('/')
API=BACKEND+'/api/v1'
AGENT={'X-Actovyn-Agent':'1'}


def require(response):
    assert response.ok,(response.status,response.text())
    return response.json() if response.status!=204 else None


def wait_run(api,run_id):
    deadline=monotonic()+50
    while monotonic()<deadline:
        run=require(api.get(f'{API}/agent/runs/{run_id}'))
        if run['status'] not in ('created','planning','validating','running','executing','verifying'):
            return run
        sleep(.2)
    raise AssertionError('Action Agent run did not settle.')


def run():
    shots=OUT/'screenshots'
    files=OUT/'artifacts'
    shots.mkdir(parents=True,exist_ok=True)
    files.mkdir(parents=True,exist_ok=True)
    result={'flows':{},'outside':[],'runtime_errors':[]}
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'),args=['--enable-unsafe-swiftshader'])
        context=browser.new_context(viewport={'width':1440,'height':920},reduced_motion='reduce',accept_downloads=True)
        def route(request):
            source=urlsplit(request.request.url)
            if source.scheme in ('http','https') and source.hostname not in ('127.0.0.1','localhost'):
                result['outside'].append(source.hostname)
                request.abort()
            elif source.path.startswith('/api/'):
                suffix=source.path+('?' + source.query if source.query else '')
                request.fulfill(response=request.fetch(url=BACKEND+suffix,max_redirects=0,timeout=90_000))
            else:
                request.continue_()
        context.route('**/*',route)
        page=context.new_page()
        page.on('pageerror',lambda error: result['runtime_errors'].append(str(error)))
        api=context.request
        try:
            name='Part 09 isolated '+uuid4().hex[:8]
            collection=require(api.post(API+'/collections',data={'name':name}))['id']
            scope={'collection':collection}
            document=require(api.post(API+'/documents/upload',params=scope | {'filename':'release-notes.txt'},
                                      headers={'Content-Type':'application/octet-stream'},
                                      data=b'The test release takes place at 09:15 on Wednesday.'))['source']
            for _ in range(150):
                status=require(api.get(f'{API}/documents/{document["id"]}',params=scope))
                if status['chunk_count']:
                    break
                sleep(.2)
            assert status['chunk_count'],status
            direct=require(api.post(API+'/agent/runs',headers=AGENT,data={'instruction':'','context':{
                'workflow':'documents.evidence_brief','route':'direct','collection':collection,'sources':[document['id']],
            }}))
            brief=wait_run(api,direct['id'])
            assert brief['status']=='completed',brief

            page.goto(BASE+f'/workspace/action-agent?run={brief["id"]}')
            page.get_by_role('link',name='Open result in Artifact Studio').click()
            page.get_by_role('button',name='Prepare verified agent result').click()
            expect(page.get_by_label('Paragraph',exact=True)).to_have_value(re.compile('Wednesday'))
            page.get_by_label('Add a block to section 1').select_option('table')
            page.get_by_label('Column 1 heading').fill('Task')
            page.get_by_label('Column 2 heading').fill('Status')
            page.get_by_label('Row 1 column 1').fill('Verify Wednesday handoff')
            page.get_by_label('Row 1 column 2').fill('Pending')
            page.get_by_role('button',name='Add row',exact=True).click()
            page.get_by_label('Row 2 column 1').fill('Verify spreadsheet escaping')
            page.get_by_label('Row 2 column 2').fill('=1+2')
            page.get_by_role('button',name='Save artifact revision').click()
            expect(page.get_by_text('Saved artifact revision 1.')).to_be_visible()
            artifact=require(api.get(API+'/artifacts',params=scope))[0]
            page.get_by_label('Title',exact=True).fill('Unsaved test title')
            expect(page.get_by_role('button',name='Export saved revision')).to_be_disabled()
            page.get_by_label('Title',exact=True).fill('Release brief')
            page.get_by_role('button',name='Save artifact revision').click()
            expect(page.get_by_text('Saved artifact revision 2.')).to_be_visible()
            page.get_by_text('Revision history',exact=True).click()
            page.get_by_role('button',name='Open revision 1',exact=True).click()
            expect(page.get_by_text('Viewing saved revision 1.',exact=False)).to_be_visible()
            page.get_by_role('button',name='Restore as new revision').click()
            expect(page.get_by_text('Viewing saved revision',exact=False)).to_have_count(0)
            assert require(api.get(API+f'/artifacts/{artifact["id"]}',params=scope))['revision']==3
            for fmt in ('pdf','docx','pptx','xlsx','md','txt'):
                page.get_by_label('Export format').select_option(fmt)
                with page.expect_response(lambda reply: '/exports?' in reply.url and reply.request.method=='POST') as outgoing:
                    page.get_by_role('button',name='Export saved revision').click()
                exported=require(outgoing.value)
                link=page.get_by_role('link',name=f'Download {exported["filename"]}',exact=True)
                with page.expect_download() as saved:
                    link.click()
                saved.value.save_as(files/exported['filename'])
                result['flows'][f'export {fmt}']=exported | {'artifact_id':artifact['id']}
                if fmt=='pdf':
                    page.get_by_text('Rendered PDF preview',exact=True).click()
                    image=page.get_by_role('img',name='Rendered PDF page 1')
                    expect(image).to_be_visible()
                    page.wait_for_function("""document.querySelector('img[alt="Rendered PDF page 1"]').naturalWidth > 0""")
                    page.screenshot(path=shots/'artifact-pdf.png',full_page=True)
            page.reload()
            page.get_by_role('button',name=artifact['title'],exact=False).click()
            expect(page.get_by_label('Title',exact=True)).to_have_value(artifact['title'])
            result['flows']['artifact revisions and reload']='passed'

            page.get_by_text('Source evidence',exact=True).click()
            page.get_by_label('Outline instructions').fill('Outline a short technical release report.')
            page.get_by_role('button',name='Suggest outline with local AI').click()
            expect(page.get_by_text('Headings are local-model suggestions.',exact=False)).to_be_visible(timeout=55_000)
            result['flows']['local Qwen outline']='passed'

            page.goto(BASE+f'/workspace/teach-once?run={brief["id"]}')
            page.get_by_label('Template name').fill('Read release evidence')
            page.get_by_role('button',name='Save workflow template').click()
            expect(page.get_by_text('Saved template revision 1.')).to_be_visible()
            page.get_by_label('Template name').fill('Release brief workflow')
            page.get_by_role('button',name='Save workflow template').click()
            expect(page.get_by_text('Saved template revision 2.')).to_be_visible()
            page.get_by_label('Saved revision').select_option('1')
            page.screenshot(path=shots/'template-history.png',full_page=True)
            page.get_by_role('link',name='Bind inputs and replay').click()
            page.get_by_label('Knowledge collection').select_option(collection)
            page.get_by_label('Documents',exact=True).select_option(document['id'])
            with page.expect_response(lambda reply: reply.url.endswith('/replay')) as submitted:
                page.get_by_role('button',name='Start template replay').click()
            replay=wait_run(api,require(submitted.value)['id'])
            assert replay['status']=='completed' and replay['id']!=brief['id'] and replay['model_calls']==0,replay
            result['flows']['template direct replay']={'run':replay['id'],'model_calls':replay['model_calls']}
            page.screenshot(path=shots/'template-result.png',full_page=True)

            repository=require(api.post(API+'/repositories',data={'name':name,'files':{'dispatch.py':'count = 2\n'}}))
            bundle=Path(os.environ['ACTOVYN_TEST_GIT_BUNDLE'])
            page.goto(BASE+'/workspace/github')
            page.get_by_label('Repository',exact=True).select_option(repository['id'])
            page.get_by_text('Local Git bundle',exact=True).click()
            page.get_by_label('Git bundle',exact=True).set_input_files(bundle)
            page.get_by_role('button',name='Import Git history').click()
            page.get_by_role('button',name='Update dispatch',exact=False).click(timeout=45_000)
            expect(page.get_by_label('Git commit patch')).to_contain_text('+count = 2')
            result['flows']['local commit and patch']='passed'
            page.screenshot(path=shots/'git-commit.png',full_page=True)

            meeting=require(api.post(API+'/meetings/transcript',params=scope,data={
                'title':'Disposable approval meeting','text':'Please inspect the conveyor pressure before Friday.',
            }))
            endpoint=f'{API}/meetings/{meeting["id"]}'
            require(api.post(endpoint+'/analyze',params=scope,timeout=90_000))
            action=next(item for item in require(api.get(endpoint,params=scope))['findings'] if item['kind']=='action')
            require(api.patch(endpoint+f'/actions/{action["id"]}',params=scope,data={'review':'approved','title':'Inspect conveyor pressure'}))
            bind={'workflow':'meeting.issue_draft','route':'direct','collection':collection,'meeting':meeting['id'],
                  'transcript_version':1,'tasks':[action['id']],'repo':repository['id'],
                  'snapshot':repository['snapshot'],'source':'dispatch.py'}
            prior=require(api.post(API+'/agent/runs',headers=AGENT,data={'instruction':'','context':bind}))
            original=wait_run(api,prior['id'])
            assert original['status']=='awaiting_approval'
            saved_write=require(api.post(f'{API}/agent/runs/{prior["id"]}/approve',headers=AGENT,
                                         data={'payload_hash':original['payload_hash']}))
            assert saved_write['status']=='completed'
            page.goto(BASE+f'/workspace/teach-once?run={prior["id"]}')
            page.get_by_label('Template name').fill('Conveyor review template')
            page.get_by_role('button',name='Save workflow template').click()
            page.get_by_role('link',name='Bind inputs and replay').click()
            for label,value in [('Knowledge collection',collection),('Meeting',meeting['id']),
                                ('Approved action',action['id']),('Repository',repository['id']),
                                ('Snapshot',repository['snapshot'])]:
                page.get_by_label(label,exact=True).select_option(value)
            page.get_by_label('Exact file or symbol').fill('dispatch.py')
            with page.expect_response(lambda response: response.url.endswith('/replay')) as replayed:
                page.get_by_role('button',name='Start template replay').click()
            pending=wait_run(api,require(replayed.value)['id'])
            assert pending['status']=='awaiting_approval' and pending['id']!=prior['id']
            stale=api.post(f'{API}/agent/runs/{pending["id"]}/approve',headers=AGENT,
                           data={'payload_hash':original['payload_hash']})
            assert stale.status==409
            confirmation=page.get_by_role('button',name='Confirm selected local changes')
            expect(confirmation).to_be_visible()
            page.screenshot(path=shots/'replay-approval.png',full_page=True)
            with page.expect_response(lambda response: response.url.endswith('/approve')) as approved:
                confirmation.click()
            end=require(approved.value)
            assert end['status']=='completed'
            result['flows']['template write approval']={'run':end['id'],'stale_hash_rejected':True,'model_calls':end['model_calls']}

            public_fixture=next((repo for repo in require(api.get(API+'/repositories'))
                                 if repo['name']=='Part 09 public issue fixture'),None)
            if public_fixture:
                page.goto(BASE+'/workspace/github')
                page.get_by_label('Repository',exact=True).select_option(public_fixture['id'])
                page.get_by_text('Public GitHub detail',exact=True).click()
                page.get_by_label('GitHub item type').select_option('issue')
                page.get_by_label('GitHub item number').fill('444')
                page.get_by_role('button',name='Open cached detail').click()
                expect(page.get_by_role('heading',name=re.compile(r'^#444 '))).to_be_visible()
                expect(page.get_by_role('heading',name='Discussion')).to_be_visible()
                result['flows']['cached public GitHub issue']='passed'

            zoom_results={}
            for path in ('workspace','workspace/artifact-studio','workspace/teach-once','workspace/screen-coach'):
                page.set_viewport_size({'width':1366,'height':900})
                page.goto(BASE+'/'+path)
                page.locator('h1').first.wait_for()
                page.evaluate("document.documentElement.style.zoom='2'")
                page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
                zoom_results[path]=page.evaluate('() => ({scroll:document.documentElement.scrollWidth, width:innerWidth})')
            result['flows']['200 percent CSS zoom reflow']=zoom_results
            assert all(item['scroll']<=item['width']+1 for item in zoom_results.values()),zoom_results

            page.wait_for_load_state('networkidle')
            assert not result['outside'] and not result['runtime_errors'],result
        except Exception as error:
            result['failure']=str(error)
            page.screenshot(path=shots/'browser-failure.png',full_page=True)
            raise
        finally:
            (OUT/'browser-results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            context.unroute_all(behavior='wait')
            browser.close()


if __name__=='__main__':
    run()
