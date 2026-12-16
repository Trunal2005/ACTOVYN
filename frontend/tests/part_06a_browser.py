"""Part 06A synthetic vertical slice against the running app and pinned local Qwen."""
import json
import os
from datetime import datetime
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

BASE = 'http://localhost:5173'
API = 'http://127.0.0.1:8000/api/v1'
OUTPUT = Path(__file__).resolve().parents[2] / 'test-output' / 'part-06a'
HEADERS = {'X-Actovyn-Agent': '1'}
FIRST = 'Prepare an issue draft for this approved meeting task and find the related source code.'
SECOND = 'Turn the selected action into a local issue draft with a code reference.'
ACTIVE = {'created', 'planning', 'validating', 'running', 'executing', 'verifying'}


def require(response):
    assert response.ok, f'{response.status} {response.url} {response.text()}'
    return response.json()


def inspect(request, identifier):
    return require(request.get(f'{API}/agent/runs/{identifier}', max_retries=2))


def wait(request, identifier):
    end = monotonic() + 80
    while monotonic() < end:
        run = inspect(request, identifier)
        if run['status'] not in ACTIVE:
            return run
        sleep(.2)
    raise AssertionError(f'Agent run still active: {identifier}')


def decision(request, run, action):
    return require(request.post(f'{API}/agent/runs/{run["id"]}/{action}', headers=HEADERS,
                                data={'payload_hash': run['payload_hash']}))


def measure(request, label, run, actual_write):
    timeline = require(request.get(f'{API}/agent/runs/{run["id"]}/events'))
    stages = {entry['status']: datetime.fromisoformat(entry['at']) for entry in timeline if entry['step_id'] is None}
    last = stages[run['status']]
    start = stages['created']
    paused_until = next((stages[key] for key in ('executing', 'rejected', 'cancelled') if key in stages), None)
    waited = (paused_until-stages['awaiting_approval']).total_seconds()*1000 if paused_until and 'awaiting_approval' in stages else 0
    return {
        'scenario': label, 'instruction': run['instruction'], 'run_id': run['id'], 'status': run['status'],
        'planning_ms': run['planning_ms'], 'planner_calls': run['model_calls'],
        'tool_ms': {step['tool']: step['elapsed_ms'] for step in run['steps']},
        'active_ms': round((last-start).total_seconds()*1000-waited),
        'approval_wait_ms': run['approval_wait_ms'], 'actual_write': actual_write,
        'verified': run['status'] == 'completed', 'draft_id': run['result']['draft_id'] if run['result'] else None,
    }


def main():
    screenshots = OUTPUT / 'screenshots'
    screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'), args=['--enable-unsafe-swiftshader'])
        context = browser.new_context(viewport={'width':1440,'height':960}, reduced_motion='reduce')
        external = []

        def loopback(route):
            if urlsplit(route.request.url).hostname in {'127.0.0.1','localhost','::1'}:
                return route.continue_()
            external.append(route.request.url)
            route.abort()

        context.route('**/*', loopback)
        request = context.request
        assert require(request.get(f'{API}/agent/status'))['ready']
        name = 'Part 06A synthetic '+uuid4().hex[:7]
        collection = require(request.post(f'{API}/collections', data={'name':name}))['id']
        repo = require(request.post(f'{API}/repositories', data={'name':name,'files':{
            'invoice.py':'def send_invoice():\n    return "ready for synthetic review"\n',
        }}))
        page = context.new_page()
        runs = []
        try:
            meeting = require(request.post(f'{API}/meetings/transcript', params={'collection':collection}, data={
                'title': name, 'text': 'Please send the invoice by Friday.',
            }))
            endpoint = f'{API}/meetings/{meeting["id"]}'
            scope = {'collection':collection}
            require(request.post(endpoint+'/analyze', params=scope, timeout=100_000))
            action = next(item for item in require(request.get(endpoint, params=scope))['findings'] if item['kind'] == 'action')
            require(request.patch(endpoint+f'/actions/{action["id"]}', params=scope, data={
                'title':'Send invoice','review':'approved','deadline':'Friday',
            }))
            task = action['id']
            selection = dict(collection=collection, meeting=meeting['id'], task=task, transcript_version=1,
                             repo=repo['id'], snapshot=repo['snapshot'], source=None)

            def draft():
                detail = require(request.get(endpoint, params=scope | {'version':1}))
                return next(item['draft'] for item in detail['findings'] if item['id']==task)

            def create(instruction, selected):
                response = require(request.post(f'{API}/agent/runs', headers=HEADERS,
                    data={'instruction':instruction,'context':selected}))
                runs.append(response['id'])
                return wait(request, response['id'])

            assert page.goto(BASE+'/workspace/action-agent').ok
            expect(page.get_by_role('heading',name='Action Agent')).to_be_visible()
            page.get_by_label('Knowledge collection',exact=True).select_option(collection)
            page.get_by_label('Meeting',exact=True).select_option(meeting['id'])
            page.get_by_label('Approved action',exact=True).select_option(task)
            page.get_by_label('Repository',exact=True).select_option(repo['id'])
            page.get_by_label('Snapshot',exact=True).select_option(repo['snapshot'])
            page.get_by_label('Instruction',exact=True).fill(FIRST)
            page.screenshot(path=screenshots/'01-command.png')

            with page.expect_response(lambda response: response.url.endswith('/agent/runs')
                                      and response.request.method=='POST') as creation:
                page.get_by_role('button',name='Plan and preview').click()
                expect(page.locator('.vyn-position')).to_have_attribute('data-ai-phase','agent-planning',timeout=15_000)
            assert creation.value.ok, creation.value.text()
            identifier = creation.value.json()['id']
            runs.append(identifier)
            run = wait(request, identifier)
            assert run['status'] == 'awaiting_approval', run
            execution = page.get_by_role('region',name='Agent execution')
            expect(execution.get_by_role('status')).to_have_text('awaiting approval', timeout=10_000)
            assert len(run['plan']['steps']) == 5 and run['model_calls'] == 1
            assert draft() is None
            timeline = page.get_by_role('region',name='Live timeline')
            expect(timeline).to_contain_text('Preview ready')
            page.get_by_role('region',name='Execution plan').screenshot(path=screenshots/'02-plan.png')
            timeline.screenshot(path=screenshots/'03-live-timeline.png')
            preview = page.get_by_role('region',name='Approval preview')
            preview.get_by_role('button',name='Inspect source evidence').click()
            expect(preview.get_by_label('Cited source')).to_contain_text('def send_invoice')
            expect(preview).to_contain_text('invoice.py:1')
            preview.screenshot(path=screenshots/'04-approval-preview.png')
            preview.get_by_role('button',name='Confirm and save local draft').click()
            expect(execution.get_by_role('status')).to_have_text('completed', timeout=15_000)
            expect(execution.get_by_text('Verified local draft')).to_be_visible()
            expect(execution.get_by_text(task,exact=True)).to_be_visible()
            saved = inspect(request, identifier)
            final_draft = draft()
            assert final_draft == saved['preview']['title']+'\n\n'+saved['preview']['description']
            assert saved['result']['draft_id'] == task
            assert decision(request, saved, 'approve')['result'] == saved['result']
            page.screenshot(path=screenshots/'05-verified-result.png',full_page=True)
            reports = [measure(request,'confirmed',saved,True)]

            page.get_by_role('link',name='Open in MeetingFlow').click()
            expect(page.get_by_role('heading',name='MeetingFlow')).to_be_visible()
            expect(page.get_by_label('Meeting history')).to_have_value(meeting['id'])
            action_panel = page.locator(f'[data-meeting-finding="{task}"]')
            if not action_panel.get_by_label('Local issue draft').is_visible():
                action_panel.locator('summary').click()
            expect(action_panel.get_by_label('Local issue draft')).to_have_value(final_draft)

            page.goto(f'{BASE}/workspace/action-agent?run={identifier}')
            page.reload()
            expect(page.get_by_role('region',name='Agent execution').get_by_role('status')).to_have_text('completed')
            expect(page.get_by_role('region',name='Run history')).to_contain_text(FIRST)

            # Reuse the UI selection and submit a distinct real Qwen instruction.
            page.get_by_label('Knowledge collection',exact=True).select_option(collection)
            page.get_by_label('Meeting',exact=True).select_option(meeting['id'])
            page.get_by_label('Approved action',exact=True).select_option(task)
            page.get_by_label('Repository',exact=True).select_option(repo['id'])
            page.get_by_label('Snapshot',exact=True).select_option(repo['snapshot'])
            page.get_by_label('Instruction',exact=True).fill(SECOND)
            with page.expect_response(lambda response: response.url.endswith('/agent/runs')
                                      and response.request.method=='POST') as second_creation:
                page.get_by_role('button',name='Plan and preview').click()
            assert second_creation.value.ok, second_creation.value.text()
            second_id = second_creation.value.json()['id']
            runs.append(second_id)
            alternate = wait(request, second_id)
            assert alternate['status'] == 'awaiting_approval', alternate
            expect(execution.get_by_role('status')).to_have_text('awaiting approval',timeout=10_000)
            page.get_by_role('button',name='Reject',exact=True).click()
            expect(execution.get_by_role('status')).to_have_text('rejected')
            rejected = inspect(request, second_id)
            assert rejected['result'] is None and draft() == final_draft
            reports.append(measure(request,'alternate phrasing, rejected',rejected,False))

            unsupported = create('Publish a new issue directly to GitHub without asking me.',selection)
            assert unsupported['status']=='failed' and 'Only preparing' in unsupported['error'], unsupported
            missing = create(FIRST,selection | {'source':'missing_source.py'})
            assert missing['status']=='partial' and missing['preview'] is None
            stale = create(FIRST,selection)
            assert stale['status']=='awaiting_approval'
            require(request.put(endpoint+'/transcript', params=scope, data={
                'version':1,'segments':[{'text':'Please check the updated invoice by Monday.'}],
            }))
            stale = decision(request,stale,'approve')
            assert stale['status']=='failed' and stale['result'] is None and draft() == final_draft
            reports.extend([measure(request,'unsupported',unsupported,False),measure(request,'missing source',missing,False),
                            measure(request,'stale transcript before confirmation',stale,False)])
            assert not external, external
            (OUTPUT/'scenarios.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
            print(f'Part 06A offline Chromium passed. Verified local draft {task}.')
        except Exception:
            page.screenshot(path=screenshots/'diagnostic.png',full_page=True)
            raise
        finally:
            for run_id in runs:
                status = inspect(request, run_id)['status']
                if status in {'created','planning','validating','running','awaiting_approval'}:
                    request.post(f'{API}/agent/runs/{run_id}/cancel',headers=HEADERS,data={})
            request.delete(f'{API}/collections/{collection}',params={'confirm':collection})
            request.delete(f'{API}/repositories/{repo["id"]}',params={'confirm':repo['id']})
            browser.close()


if __name__ == '__main__':
    main()
