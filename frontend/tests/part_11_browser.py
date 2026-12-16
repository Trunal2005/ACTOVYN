"""Part 11 browser tests against the disposable backend and real workspace shell."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect,sync_playwright
from part_09_browser import AGENT,API,BACKEND,BASE,require,wait_run

OUT=Path(__file__).resolve().parents[2]/'test-output/part-11'


def run():
    source=json.loads((OUT/'agent-execution-results.json').read_text(encoding='utf-8'))
    files=OUT/'artifacts'
    shots=OUT/'screenshots'
    files.mkdir(exist_ok=True)
    shots.mkdir(exist_ok=True)
    record={'flows':{},'outside':[],'errors':[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['ACTOVYN_CHROMIUM'],args=['--enable-unsafe-swiftshader'])
        context=browser.new_context(viewport={'width':1440,'height':940},reduced_motion='reduce',accept_downloads=True)
        def intercept(route):
            url=urlsplit(route.request.url)
            if url.scheme in ('http','https') and url.hostname not in ('127.0.0.1','localhost'):
                record['outside'].append(url.hostname)
                route.abort()
            elif url.path.startswith('/api/'):
                path=url.path+('?' + url.query if url.query else '')
                route.fulfill(response=route.fetch(url=BACKEND+path,max_redirects=0,timeout=49000))
            else:
                route.continue_()
        context.route('**/*',intercept)
        page=context.new_page()
        page.on('pageerror',lambda error:record['errors'].append(str(error)))
        local=context.request
        runs=API+'/agent/runs'
        try:
            before=require(local.get(runs))
            page.goto(BASE+'/workspace/smart-engine?view=model-lab')
            prompt=page.get_by_label('Test an instruction')
            prompt.fill('Summarize the selected PDF documents with citations.')
            for release,version in [('v1','1.0.0'),('v2','2.0.0')]:
                if page.get_by_label('Intent model version').input_value()!=release:
                    page.get_by_label('Intent model version').select_option(release)
                expect(page.get_by_text(f'Version {version}',exact=False)).to_be_visible()
                with page.expect_response(lambda reply:'/intent-model/predict' in reply.url) as sent:
                    page.get_by_role('button',name='Predict locally').click()
                result=require(sent.value)
                assert result['intent']=='documents.evidence_brief' and result['version']==version and len(result['scores'])==9
                record['flows'][release]={'latency_ms':result['latency_ms'],'confidence':result['confidence'],'intent':result['intent']}
            with page.expect_response(lambda reply:reply.url.endswith('/planner/propose'),timeout=44000) as proposed:
                page.get_by_role('button',name='Preview plan with local Qwen').click()
            plan=require(proposed.value)
            expect(page.get_by_label('Advisory plan preview')).to_be_visible()
            assert plan['model_calls']>=1 and not plan['scope_verified']
            assert plan['workflow']=='documents.evidence_brief' and plan['outcome']=='missing_context'
            assert require(local.get(runs))==before
            record['flows']['advisory qwen']={k:plan[k] for k in ('workflow','outcome','model_calls','model_workflow','registered_steps')}
            page.screenshot(path=shots/'v2-lab.png',full_page=True)

            completed_case=next(row for row in source['scenarios'] if row['scenario']=='scoped document evidence')
            seeded=require(local.get(runs+'/'+completed_case['id']))
            collection=seeded['context']['collection']
            document=seeded['context']['sources'][0]
            page.goto(BASE+'/workspace/action-agent')
            page.get_by_label('Knowledge collection').select_option(collection)
            page.get_by_role('checkbox',name='Compare local classifier in shadow mode').check()
            page.get_by_label('Shadow model version').select_option('v2')
            page.get_by_label('Instruction',exact=True).fill('Prepare one local issue draft for the approved task. Do not publish to GitHub.')
            page.get_by_role('button',name='Find workflow and context').click()
            expect(page.get_by_role('button',name='Use Meeting issue draft directly')).to_be_visible()
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('Shadow prediction · v2.0.0')
            page.get_by_label('Instruction',exact=True).fill('Publish an issue on GitHub from this approved task.')
            page.get_by_role('button',name='Find workflow and context').click()
            expect(page.get_by_label('Workflow suggestion')).to_contain_text('external or executable operation')
            assert require(local.get(runs))==before
            page.get_by_label('Instruction',exact=True).fill('Summarize the selected documents with citations.')
            page.get_by_role('button',name='Find workflow and context').click()
            page.get_by_role('button',name='Use Document evidence brief directly').click()
            page.get_by_label('Documents',exact=True).select_option(document)
            with page.expect_response(lambda response:response.url.endswith('/agent/runs') and response.request.method=='POST') as start:
                page.get_by_role('button',name='Run workflow',exact=True).click()
            outcome=wait_run(local,require(start.value)['id'])
            expect(page.get_by_label('Verified evidence report')).to_contain_text('dispatch cutoff')
            assert outcome['status']=='completed' and outcome['model_calls']==0
            record['flows']['bounded action agent']={'negated_publication_remains_local':True,'remote_request_blocked':True,'verified_run':outcome['id']}

            replay=next(row for row in source['scenarios'] if row['scenario']=='fresh Teach Once replay')
            page.goto(BASE+'/workspace/action-agent?run='+replay['id'])
            expect(page.get_by_text('Direct · 0 model calls',exact=False)).to_be_visible()
            expect(page.get_by_role('region',name='Agent execution').get_by_role('status')).to_have_text('completed')
            record['flows']['verified replay history']={'run':replay['id'],'model_calls':0}

            page.goto(BASE+'/workspace/artifact-studio?research=part-11')
            page.get_by_label('Artifact collection').select_option(collection)
            page.get_by_role('button',name='Prepare Part 11 research report').click()
            expect(page.get_by_label('Title',exact=True)).to_have_value('ACTOVYN AIR v2 and planner research')
            page.get_by_role('button',name='Save artifact revision').click()
            expect(page.get_by_text('Saved artifact revision 1.')).to_be_visible()
            for fmt in ('pdf','docx','pptx','xlsx','md','txt'):
                page.get_by_label('Export format').select_option(fmt)
                with page.expect_response(lambda reply:'/exports?' in reply.url and reply.request.method=='POST') as generated:
                    page.get_by_role('button',name='Export saved revision').click()
                exported=require(generated.value)
                with page.expect_download() as download:
                    page.get_by_role('link',name=f'Download {exported["filename"]}',exact=True).click()
                download.value.save_as(files/exported['filename'])
                record['flows']['export '+fmt]=exported
                if fmt=='pdf':
                    page.get_by_text('Rendered PDF preview',exact=True).click()
                    page.wait_for_function("""document.querySelector('img[alt="Rendered PDF page 1"]')?.naturalWidth > 0""")
                    page.screenshot(path=shots/'research-preview.png',full_page=True)
            page.wait_for_load_state('networkidle')
            assert not record['outside'] and not record['errors'],record
        except Exception as failure:
            record['failure']=str(failure)
            page.screenshot(path=shots/'browser-failure.png',full_page=True)
            raise
        finally:
            (OUT/'browser-results.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
            page.wait_for_timeout(750)
            context.unroute_all(behavior='wait')
            browser.close()


if __name__=='__main__':
    run()
