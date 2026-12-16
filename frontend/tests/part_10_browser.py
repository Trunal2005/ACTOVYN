"""Actual Part 10 Chromium acceptance against disposable local ACTOVYN data."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect,sync_playwright

from part_09_browser import AGENT, API, BACKEND, BASE, require, wait_run

OUT=Path(__file__).resolve().parents[2]/'test-output/part-10'


def run():
    shots=OUT/'screenshots'
    artifacts=OUT/'artifacts'
    shots.mkdir(parents=True,exist_ok=True)
    artifacts.mkdir(exist_ok=True)
    result={'flows':{},'outside':[],'runtime_errors':[]}
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.environ['ACTOVYN_CHROMIUM'],args=['--enable-unsafe-swiftshader'])
        context=browser.new_context(viewport={'width':1440,'height':920},reduced_motion='reduce',accept_downloads=True)

        def intercept(route):
            url=urlsplit(route.request.url)
            if url.scheme in ('http','https') and url.hostname not in ('127.0.0.1','localhost'):
                result['outside'].append(url.hostname)
                route.abort()
            elif url.path.startswith('/api/'):
                path=url.path+('?' + url.query if url.query else '')
                route.fulfill(response=route.fetch(url=BACKEND+path,max_redirects=0,timeout=95_000))
            else:
                route.continue_()

        context.route('**/*',intercept)
        page=context.new_page()
        page.on('pageerror',lambda error:result['runtime_errors'].append(str(error)))
        api=context.request
        try:
            manifest=require(api.get(API+'/intent-model/status'))['manifest']
            before=require(api.get(API+'/agent/runs'))
            page.goto(BASE+'/workspace/smart-engine?view=model-lab')
            expect(page.get_by_text(f"Version {manifest['version']} · {manifest['candidate']}",exact=False)).to_be_visible()
            expect(page.get_by_text('Frozen evaluation · 54 examples',exact=True)).to_be_visible()
            page.get_by_label('Test an instruction').fill('Summarize the selected PDF documents with source citations.')
            with page.expect_response(lambda reply:reply.url.endswith('/intent-model/predict')) as predicted:
                page.get_by_role('button',name='Predict locally').click()
            prediction=require(predicted.value)
            expect(page.get_by_label('Local intent prediction')).to_be_visible()
            expect(page.locator('.vyn-position')).to_have_attribute('data-ai-phase','model-completed')
            assert prediction['intent']=='documents.evidence_brief' and len(prediction['scores'])==9
            assert require(api.get(API+'/agent/runs'))==before
            page.screenshot(path=shots/'model-lab.png',full_page=True)
            page.get_by_text('Record a correction for review',exact=True).click()
            page.get_by_label('Corrected intent').select_option('clarification_required')
            with page.expect_download() as correction:
                page.get_by_role('button',name='Download unreviewed correction').click()
            correction_data=json.loads(correction.value.path().read_text(encoding='utf-8'))
            assert correction_data['review_status']=='unreviewed' and 'instruction' not in correction_data
            page.get_by_label('Test an instruction').fill('🟢🟢🟢')
            page.get_by_role('button',name='Predict locally').click()
            expect(page.get_by_text('Abstained',exact=False)).to_be_visible()
            assert require(api.get(API+'/agent/runs'))==before
            result['flows']['lab_prediction']={'intent':prediction['intent'],'confidence':prediction['confidence'],
                                              'latency_ms':prediction['latency_ms'],'abstention_without_run':True,
                                              'correction_omits_instruction':True,'vyn_activity':'model-completed'}

            name='Part 10 isolated '+uuid4().hex[:8]
            collection=require(api.post(API+'/collections',data={'name':name}))['id']
            scope={'collection':collection}
            document=require(api.post(API+'/documents/upload',params=scope | {'filename':'release-notes.txt'},
                headers={'Content-Type':'application/octet-stream'},data=b'The practice review is scheduled for Wednesday.'))['source']
            from time import monotonic,sleep
            deadline=monotonic()+25
            while monotonic()<deadline:
                if require(api.get(API+f'/documents/{document["id"]}',params=scope))['chunk_count']:
                    break
                sleep(.2)
            else:
                raise AssertionError('Fixture indexing did not finish.')

            page.goto(BASE+'/workspace/action-agent')
            page.get_by_label('Knowledge collection').select_option(collection)
            page.get_by_role('checkbox',name='Compare local classifier in shadow mode').check()
            page.get_by_label('Instruction',exact=True).fill('Publish this draft on GitHub.')
            page.get_by_role('button',name='Find workflow and context').click()
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('external or executable operation')
            assert require(api.get(API+'/agent/runs'))==before
            page.get_by_label('Instruction',exact=True).fill('Summarize the selected documents with cited evidence.')
            page.get_by_role('button',name='Find workflow and context').click()
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('Shadow prediction')
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('required workspace records')
            page.get_by_role('button',name='Use Document evidence brief directly').click()
            page.get_by_label('Documents',exact=True).select_option(document['id'])
            with page.expect_response(lambda reply:reply.url.endswith('/agent/runs') and reply.request.method=='POST') as sent:
                page.get_by_role('button',name='Run workflow',exact=True).click()
            completed=wait_run(api,require(sent.value)['id'])
            assert completed['status']=='completed' and completed['model_calls']==0 and completed['context']['route']=='direct'
            expect(page.get_by_label('Verified evidence report')).to_contain_text('Wednesday')
            result['flows']['shadow_scoped_read']={'run':completed['id'],'route':completed['context']['route'],
                                                 'model_calls':completed['model_calls'],'denied_request_enqueued':False}

            page.goto(BASE+'/workspace/smart-engine?view=model-lab')
            page.get_by_role('link',name='Open research report in Artifact Studio').click()
            page.get_by_label('Artifact collection').select_option(collection)
            page.get_by_role('button',name='Prepare Part 10 research report').click()
            expect(page.get_by_label('Title',exact=True)).to_have_value('ACTOVYN intent routing research')
            page.get_by_role('button',name='Save artifact revision').click()
            expect(page.get_by_text('Saved artifact revision 1.')).to_be_visible()
            item=require(api.get(API+'/artifacts',params=scope))[0]
            assert require(api.get(API+f'/artifacts/{item["id"]}',params=scope))['provenance']['research']['dataset_sha256']==manifest['dataset_sha256']
            for fmt in ('pdf','docx','pptx','xlsx','md','txt'):
                page.get_by_label('Export format').select_option(fmt)
                with page.expect_response(lambda reply:'/exports?' in reply.url and reply.request.method=='POST') as exported:
                    page.get_by_role('button',name='Export saved revision').click()
                row=require(exported.value)
                with page.expect_download() as received:
                    page.get_by_role('link',name=f'Download {row["filename"]}',exact=True).click()
                path=artifacts/row['filename']
                received.value.save_as(path)
                assert sha256(path.read_bytes()).hexdigest()==row['sha256']
                result['flows'][f'export {fmt}']=row | {'artifact_id':item['id']}
                if fmt=='pdf':
                    page.get_by_text('Rendered PDF preview',exact=True).click()
                    pic=page.get_by_role('img',name='Rendered PDF page 1')
                    expect(pic).to_be_visible()
                    page.wait_for_function("""document.querySelector('img[alt="Rendered PDF page 1"]').naturalWidth > 0""")
                    page.screenshot(path=shots/'research-pdf.png',full_page=True)
            page.reload()
            page.get_by_label('Artifact collection').select_option(collection)
            page.get_by_role('button',name='ACTOVYN intent routing research Revision 1').click()
            expect(page.get_by_text('Registered experiment v1.0.0',exact=True)).to_be_visible()
            result['flows']['research_revision_reopened']=True

            repository=require(api.post(API+'/repositories',data={'name':name,'files':{'dispatch.py':'count = 2\n'}}))
            meeting=require(api.post(API+'/meetings/transcript',params=scope,data={
                'title':'Disposable Part 10 ledger','text':'Please inspect the conveyor pressure before Friday.'}))
            endpoint=API+f'/meetings/{meeting["id"]}'
            require(api.post(endpoint+'/analyze',params=scope,timeout=95_000))
            action=next(item for item in require(api.get(endpoint,params=scope))['findings'] if item['kind']=='action')
            require(api.patch(endpoint+f'/actions/{action["id"]}',params=scope,data={'review':'approved','title':'Inspect conveyor pressure'}))
            bind={'workflow':'meeting.issue_draft','route':'direct','collection':collection,'meeting':meeting['id'],
                  'transcript_version':1,'tasks':[action['id']],'repo':repository['id'],'snapshot':repository['snapshot'],'source':'dispatch.py'}
            seed=require(api.post(API+'/agent/runs',headers=AGENT,data={'instruction':'','context':bind}))
            seed=wait_run(api,seed['id'])
            seed_hash=seed['payload_hash']
            require(api.post(API+f'/agent/runs/{seed["id"]}/approve',headers=AGENT,data={'payload_hash':seed_hash}))
            page.goto(BASE+f'/workspace/teach-once?run={seed["id"]}')
            page.get_by_label('Template name').fill('Part 10 conveyor approval')
            page.get_by_role('button',name='Save workflow template').click()
            page.get_by_role('link',name='Bind inputs and replay').click()
            for label,value in [('Knowledge collection',collection),('Meeting',meeting['id']),
                                ('Approved action',action['id']),('Repository',repository['id']),('Snapshot',repository['snapshot'])]:
                page.get_by_label(label,exact=True).select_option(value)
            page.get_by_label('Exact file or symbol').fill('dispatch.py')
            with page.expect_response(lambda reply:reply.url.endswith('/replay')) as replay:
                page.get_by_role('button',name='Start template replay').click()
            pending=wait_run(api,require(replay.value)['id'])
            assert pending['status']=='awaiting_approval' and pending['model_calls']==0
            approval=API+f'/agent/runs/{pending["id"]}/approve'
            assert api.post(approval,headers=AGENT,data={'payload_hash':seed_hash}).status==409
            with page.expect_response(lambda reply:reply.url.endswith('/approve')) as confirmed:
                page.get_by_role('button',name='Confirm selected local changes').click()
            written=require(confirmed.value)
            assert written['status']=='completed'
            retry=require(api.post(approval,headers=AGENT,data={'payload_hash':pending['payload_hash']}))
            assert retry['status']=='completed' and retry.get('result')==written.get('result')
            page.reload()
            expect(page.get_by_text('Direct · 0 model calls',exact=False)).to_be_visible(timeout=15_000)
            result['flows']['template_fresh_approval']={'run':written['id'],'seed':seed['id'],'old_approval_rejected':True,
                                                       'model_calls':0,'retry_returns_same_result':True}
            page.wait_for_load_state('networkidle')
            assert not result['outside'] and not result['runtime_errors'],result
        except Exception as error:
            result['failure']=str(error)
            page.screenshot(path=shots/'failure.png',full_page=True)
            raise
        finally:
            (OUT/'browser-results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            page.wait_for_timeout(800)
            context.unroute_all(behavior='wait')
            browser.close()


if __name__=='__main__':
    run()
