"""Run the six local workflows against controlled synthetic records in Chromium."""
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from part_06a_browser import API, BASE, HEADERS, inspect, require, wait

OUT = Path(__file__).resolve().parents[2] / 'test-output' / 'part-06b'
SHOTS = OUT / 'screenshots'
TITLE = 'Project dispatch reference'
TEXT = b'# Project dispatch\n\nDispatch cutoff: Tuesday at 15:00.\n\nThe approved export format is CSV.'


def main(remaining=False):
    SHOTS.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'),args=['--enable-unsafe-swiftshader'])
        context = browser.new_context(viewport={'width':1440,'height':960},reduced_motion='reduce',accept_downloads=True)
        external = []

        def local_only(route):
            if urlsplit(route.request.url).hostname in {'127.0.0.1','localhost','::1'}:
                return route.continue_()
            external.append(route.request.url)
            route.abort()

        context.route('**/*',local_only)
        api = context.request
        name = '06B synthetic '+uuid4().hex[:8]
        collection = require(api.post(API+'/collections',data={'name':name}))['id']
        scope = {'collection':collection}
        repository = require(api.post(API+'/repositories',data={'name':name,'files':{
            'dispatch.py':'def issue_invoice():\n    return 1\n\ndef export_manifest():\n    return 2\n\ndef confirm_pickup():\n    return 3\n',
            'controller.py':'from dispatch import issue_invoice\n',
            'entry.py':'import controller\n',
        }}))
        page = context.new_page()
        reports = []
        runs = []
        try:
            document = require(api.post(API+'/documents/upload',params=scope | {'filename':TITLE+'.md'},
                                       headers={'Content-Type':'application/octet-stream'},data=TEXT))['source']
            deadline = monotonic()+80
            while monotonic() < deadline:
                item = require(api.get(API+f'/documents/{document["id"]}',params=scope))
                if item['chunk_count'] > 0:
                    break
                sleep(.4)
            assert item['chunk_count'] > 0,item
            meeting = require(api.post(API+'/meetings/transcript',params=scope,data={'title':name,'text':
                'Please issue invoice before Friday.\nPlease export manifest by Thursday.\nPlease confirm pickup today.'}))
            endpoint = API+f'/meetings/{meeting["id"]}'
            require(api.post(endpoint+'/analyze',params=scope,timeout=100_000))
            found = require(api.get(endpoint,params=scope))['findings']
            tasks = []
            for label in ('Issue invoice','Export manifest','Confirm pickup'):
                task = next(item for item in found if item['kind']=='action' and label.lower() in item['quote'].lower())
                require(api.patch(endpoint+f'/actions/{task["id"]}',params=scope,data={'review':'approved','title':label}))
                tasks.append(task['id'])

            def drafts():
                return {item['id']:item['draft'] for item in require(api.get(endpoint,params=scope))['findings']}

            def approved_memories():
                return [item for item in require(api.get(API+'/memory',params=scope)) if item['kind']=='fact']

            def select(label,value):
                page.get_by_label(label,exact=True).select_option(value)

            def open_workflow(key=None):
                path = '' if key is None else f'?workflow={key}'
                assert page.goto(BASE+'/workspace/action-agent'+path).ok
                expect(page.get_by_role('heading',name='Action Agent')).to_be_visible()
                if key:
                    expect(page.get_by_label('Workflow')).to_have_value(key)

            def choose_meeting():
                select('Knowledge collection',collection)
                select('Meeting',meeting['id'])

            def choose_repository():
                select('Repository',repository['id'])
                select('Snapshot',repository['snapshot'])

            def click_run(label):
                with page.expect_response(lambda response: response.url.endswith('/agent/runs') and response.request.method=='POST') as response:
                    page.get_by_role('button',name=label,exact=True).click()
                identifier = require(response.value)['id']
                runs.append(identifier)
                return wait(api,identifier)

            def execution():
                return page.get_by_role('region',name='Agent execution')

            def approve(run,label):
                with page.expect_response(lambda response: response.url.endswith('/approve')) as response:
                    page.get_by_role('button',name=label,exact=True).click()
                row = require(response.value)
                assert row['status'] == 'completed',row
                same = require(api.post(API+f'/agent/runs/{run["id"]}/approve',headers=HEADERS,
                                        data={'payload_hash':run['payload_hash']}))
                assert same['result'] == row['result']
                return row

            def record(label,row):
                events=require(api.get(API+f'/agent/runs/{row["id"]}/events',max_retries=2))
                first=datetime.fromisoformat(events[0]['at'])
                last=datetime.fromisoformat(events[-1]['at'])
                active_ms=round((last-first).total_seconds()*1000-(row['approval_wait_ms'] or 0))
                reports.append({'case':label,'id':row['id'],'status':row['status'],'model_calls':row['model_calls'],
                                'planning_ms':row['planning_ms'],'approval_wait_ms':row['approval_wait_ms'],
                                'active_ms':active_ms,
                                'steps':{step['tool']:step['elapsed_ms'] for step in row['steps']},
                                'draft_id':(row['result'] or {}).get('draft_id'),
                                'memory_id':(row['result'] or {}).get('memory_id'),
                                'drafts':[item['draft_id'] for item in (row['result'] or {}).get('drafts',[])]})

            if not remaining:
                open_workflow()
                choose_meeting(); choose_repository()
                select('Approved action',tasks[0])
                page.get_by_label('Instruction',exact=True).fill('Prepare an issue draft for this approved meeting task and find the related source code.')
                row=click_run('Plan and preview')
                assert row['status']=='awaiting_approval' and row['model_calls']==1,row
                assert all(not drafts()[task] for task in tasks)
                page.get_by_role('button',name='Inspect source evidence').click()
                expect(page.get_by_label('Cited source')).to_contain_text('issue_invoice')
                page.screenshot(path=SHOTS/'01-meeting-preview.png',full_page=True)
                row=approve(row,'Confirm and save local draft')
                record('meeting draft · model',row)
                page.get_by_role('link',name='Open in MeetingFlow').click()
                expect(page.get_by_label('Meeting history')).to_have_value(meeting['id'])
                page.goto(BASE+'/workspace/action-agent?run='+row['id'])
                expect(execution().get_by_role('status')).to_have_text('completed',timeout=20_000)
                page.reload()
                expect(execution().get_by_role('status')).to_have_text('completed',timeout=20_000)

                open_workflow('repository.impact_analysis'); choose_repository()
                page.get_by_label('Exact file or symbol').fill('dispatch.py')
                row=click_run('Run workflow')
                assert row['status']=='completed' and row['model_calls']==0,row
                assert {edge['source'] for edge in row['result']['relationships']} >= {'controller.py','entry.py'}
                region=page.get_by_role('region',name='Verified evidence report')
                region.get_by_text('incoming · controller.py:1',exact=False).click()
                expect(region.get_by_text('from dispatch import issue_invoice',exact=True)).to_be_visible()
                page.screenshot(path=SHOTS/'02-impact.png',full_page=True)
                region.get_by_role('link',name='Open Architecture Analyzer').click()
                expect(page.get_by_role('heading',name='Architecture Analyzer')).to_be_visible()
                record('repository impact · direct',row)
                compared = require(api.post(API+'/agent/runs',headers=HEADERS,data={
                    'instruction':'Which source files could be affected by changes to this module? Trace static imports.',
                    'context':{'workflow':'repository.impact_analysis','route':'model','repo':repository['id'],
                               'snapshot':repository['snapshot'],'source':'dispatch.py'},
                }))
                compared = wait(api,compared['id'])
                runs.append(compared['id'])
                record('repository impact · model',compared)
                assert compared['status']=='completed' and compared['result']==row['result'],compared

                open_workflow('memory.save_supported_finding'); select('Knowledge collection',collection)
                select('Evidence document',document['id'])
                page.get_by_label('Evidence search').fill('dispatch cutoff')
                page.get_by_role('button',name='Find evidence').click()
                passage=page.get_by_label('Supporting passage')
                expect(passage.locator('option').nth(1)).to_be_attached(timeout=10_000)
                passage.select_option(index=1)
                page.get_by_label('Memory title').fill('Dispatch cutoff')
                row=click_run('Run workflow')
                assert row['status']=='awaiting_approval',row
                assert approved_memories()==[]
                expect(page.get_by_role('region',name='Memory approval preview')).to_contain_text('Tuesday')
                page.screenshot(path=SHOTS/'03-memory-preview.png',full_page=True)
                row=approve(row,'Confirm selected local changes')
                record('approved memory · direct',row)
                item,=approved_memories()
                assert item['id']==row['result']['memory_id'] and item['origin']==document['id']
                page.get_by_role('link',name='Open Intelligent Memory').click()
                select('Knowledge collection',collection)
                expect(page.get_by_text('Dispatch cutoff',exact=True)).to_be_visible()
                page.reload()
                select('Knowledge collection',collection)
                expect(page.get_by_text('Dispatch cutoff',exact=True)).to_be_visible()

            open_workflow('meeting.batch_issue_drafts'); choose_meeting(); choose_repository()
            page.get_by_label('Approved actions').select_option(tasks[1:])
            row=click_run('Run workflow')
            assert row['status']=='awaiting_approval' and len(row['preview']['drafts'])==2,row
            with page.expect_response(lambda response: response.url.endswith('/batch-preview')) as update:
                page.get_by_role('checkbox',name='Include Confirm pickup').click()
            require(update.value)
            expect(page.get_by_role('checkbox',name='Include Confirm pickup')).not_to_be_checked()
            row=require(api.get(API+f'/agent/runs/{row["id"]}',max_retries=2))
            assert row['preview']['selected']==[tasks[1]]
            page.screenshot(path=SHOTS/'04-batch-preview.png',full_page=True)
            row=approve(row,'Confirm selected local changes')
            assert drafts()[tasks[1]] and drafts()[tasks[2]] is None
            record('batch subset · direct',row)

            expected_drafts = drafts()
            memory_count = len(approved_memories())
            open_workflow('documents.evidence_brief'); select('Knowledge collection',collection)
            select('Documents',document['id'])
            row=click_run('Run workflow')
            assert row['status']=='completed' and row['result']['findings'][0]['source_id']==document['id'],row
            expect(page.get_by_role('region',name='Verified evidence report')).to_contain_text(TITLE)
            record('document evidence · direct',row)
            open_workflow('workspace.project_brief'); choose_meeting(); choose_repository()
            select('Documents',document['id'])
            page.get_by_label('Exact file or symbol').fill('dispatch.py')
            row=click_run('Run workflow')
            assert row['status']=='completed' and all(row['result'][key] for key in ('findings','meeting_findings','relationships')),row
            assert len(approved_memories())==memory_count
            report=page.get_by_role('region',name='Verified evidence report')
            with page.expect_download() as download:
                report.get_by_role('button',name='Export Markdown').click()
            download.value.save_as(OUT/'project-brief.md')
            assert 'Tuesday' in (OUT/'project-brief.md').read_text(encoding='utf-8')
            assert drafts()==expected_drafts
            page.screenshot(path=SHOTS/'05-project-brief.png',full_page=True)
            record('project brief · direct',row)

            assert page.goto(BASE+'/workspace/smart-engine').ok
            expect(page.get_by_text('Pinned model ready',exact=True)).to_be_visible()
            with page.expect_response(lambda response: response.url.endswith('/agent/diagnostics')) as probe:
                page.get_by_role('button',name='Probe local runtime').click()
            diagnostics=require(probe.value)
            assert len(diagnostics['workflows'])==6 and all(item['samples']>0 for item in diagnostics['metrics'])
            page.screenshot(path=SHOTS/'06-smart-engine.png',full_page=True)
            for width,height,label in ((820,1024,'tablet'),(390,844,'mobile')):
                page.set_viewport_size({'width':width,'height':height})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=SHOTS/f'07-smart-engine-{label}.png',full_page=True)
            assert not external,external
            result_path = OUT/('browser-remaining.json' if remaining else 'browser-results.json')
            result_path.write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
            print('Passed Part 06B workflows, actual local model route comparison, and offline Chromium checks.')
        except Exception:
            page.screenshot(path=SHOTS/'diagnostic.png',full_page=True)
            (OUT/'browser-partial.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
            raise
        finally:
            for identifier in runs:
                if inspect(api,identifier)['status'] in {'created','planning','validating','running','awaiting_approval'}:
                    api.post(API+f'/agent/runs/{identifier}/cancel',headers=HEADERS,data={})
            api.delete(API+f'/collections/{collection}',params={'confirm':collection})
            api.delete(API+f'/repositories/{repository["id"]}',params={'confirm':repository['id']})
            browser.close()


if __name__ == '__main__':
    main('--remaining' in sys.argv)
