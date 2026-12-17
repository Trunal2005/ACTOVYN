"""Isolated multi-workflow execution and approval regressions."""

import pytest

from app.main import app
from app.inference import Inventory
from app.knowledge.indexing import digest
from test_agent import API, HEADERS, RUNS, TEXT, client, confirm, context, draft, meeting_context, wait


def start(client, workflow, **scope):
    accepted = client.post(RUNS, headers=HEADERS, json={'context':{'workflow':workflow,**scope}})
    assert accepted.status_code == 202, accepted.text
    run = wait(client, accepted.json()['id'])
    assert run['model_calls'] == 0
    return run


def add_document(collection='personal', title='Fixture', text='Release window: Tuesday.'):
    source = 'd'*32 if collection == 'personal' else 'e'*32
    evidence = 'a'*32 if collection == 'personal' else 'b'*32
    with app.state.knowledge.connect(write=True) as db:
        db.execute("""INSERT INTO sources(id,collection_id,family,kind,name,digest,bytes,status)
            VALUES(?,?,?,'txt',?,?,?,'ready')""", (source,collection,source,title,digest(text),len(text)))
        db.execute("INSERT INTO chunks VALUES(?,?,0,'{}',?,?)",(evidence,source,text,digest(text)))
    return source,evidence


def test_document_and_project_evidence_isolation(client, context):
    source,evidence = add_document()
    collection = client.post(API+'/collections',json={'name':'Private synthetic'}).json()['id']
    hidden,_ = add_document(collection,text='Private fixture datum.')
    report = start(client,'documents.evidence_brief',collection='personal',sources=[source])
    assert report['status'] == 'completed',report
    assert [item['evidence_id'] for item in report['result']['findings']] == [evidence]
    denied = start(client,'documents.evidence_brief',collection='personal',sources=[hidden])
    assert denied['status'] == 'failed' and denied['result'] is None
    selected = {key:context[key] for key in ('collection','meeting','transcript_version','repo','snapshot')}
    project = start(client,'workspace.project_brief',**selected,sources=[source],source='invoice.py')
    assert project['result']['findings'][0]['source_id'] == source
    assert project['result']['meeting_findings'][0]['source_type'] == 'meeting'
    assert not project['result']['relationships']
    assert project['status'] == 'partial'


def test_memory_requires_exact_supported_evidence_and_verifies_write(client):
    source,evidence = add_document()
    denied = start(client,'memory.save_supported_finding',collection='personal',evidence_id=evidence,
                   title='Release window',finding='Release window: Thursday.')
    assert denied['status'] == 'partial'
    run = start(client,'memory.save_supported_finding',collection='personal',evidence_id=evidence,title='Release window')
    assert run['status'] == 'awaiting_approval', run
    assert client.get(API+'/memory?collection=personal').json() == []
    saved = confirm(client,run).json()
    assert saved['status'] == 'completed', saved
    assert confirm(client,run).json()['result'] == saved['result']
    item, = client.get(API+'/memory?collection=personal').json()
    assert (item['id'],item['origin'],item['note']) == (saved['result']['memory_id'],source,'Release window: Tuesday.')
    duplicate = start(client,'memory.save_supported_finding',collection='personal',evidence_id=evidence,title='Duplicate title')
    assert confirm(client,duplicate).json()['status'] == 'failed'
    assert len(client.get(API+'/memory?collection=personal').json()) == 1


def test_direct_impact_bounded_actual_imports_and_ambiguous_symbol(client):
    repo = client.post(API+'/repositories',json={'name':'Impact','files':{
        'api.py':'from core import emit\n', 'core.py':'def emit():\n    return 1\n',
        'alternate.py':'def emit():\n    return 2\n', 'app.py':'import api\n',
    }}).json()
    scope = dict(repo=repo['id'],snapshot=repo['snapshot'])
    ambiguous = start(client,'repository.impact_analysis',**scope,source='emit')
    assert ambiguous['status'] == 'partial' and 'ambiguous' in ambiguous['error']
    run = start(client,'repository.impact_analysis',**scope,source='core.py::emit')
    assert run['status'] == 'completed',run
    assert {(edge['source'],edge['depth'],edge['excerpt']) for edge in run['result']['relationships']} == {
        ('api.py',1,'from core import emit'),('app.py',2,'import api'),
    }


def test_batch_revision_binds_selected_writes_only(client, context):
    first = context['task']
    second = 'second-task'
    with app.state.knowledge.connect(write=True) as db:
        db.execute("""INSERT INTO meeting_findings(id,meeting,version,kind,title,quote,evidence_id,review)
            SELECT ?,meeting,version,kind,title,quote,evidence_id,review FROM meeting_findings WHERE id=?""",(second,first))
    scope = {key:value for key,value in context.items() if key!='task'}
    run = start(client,'meeting.batch_issue_drafts',**scope,tasks=[first,second])
    assert run['status'] == 'awaiting_approval',run
    assert len(run['preview']['drafts']) == 2 and draft(client,context) is None
    revision = client.post(f'{RUNS}/{run["id"]}/batch-preview',headers=HEADERS,
                           json={'payload_hash':run['payload_hash'],'selected':[second]})
    assert revision.status_code == 200,revision.text
    assert confirm(client,run).status_code == 409
    revised = revision.json()
    edit = client.post(f'{RUNS}/{run["id"]}/preview',headers=HEADERS,json={
        'payload_hash':revised['payload_hash'],'target':second,'title':'Updated draft','description':'Verified invoice source.',
    })
    assert edit.status_code == 200,edit.text
    assert confirm(client,revised).status_code == 409
    revised = edit.json()
    saved = confirm(client,revised).json()
    assert saved['status'] == 'completed',saved
    assert [item['draft_id'] for item in saved['result']['drafts']] == [second]
    assert confirm(client,revised).json()['result'] == saved['result']
    assert draft(client,context) is None
    assert draft(client,context | {'task':second}) == 'Updated draft\n\nVerified invoice source.'


def test_provider_down_keeps_direct_capabilities(client, context, monkeypatch):
    async def unavailable():
        return Inventory(reachable=False,ready=False,default=None,models=[])

    monkeypatch.setattr('app.agent.eligible_models',unavailable)
    diagnostics = client.get(API+'/agent/diagnostics').json()
    assert not diagnostics['model']['reachable']
    assert all(item['direct_ready'] and not item['model_ready'] for item in diagnostics['workflows'])
    run = start(client,'repository.impact_analysis',repo=context['repo'],snapshot=context['snapshot'],source='invoice.py')
    assert run['status'] == 'partial' and run['result']['missing']


def test_explicit_remote_issue_and_shell_are_blocked_before_planning(client, context):
    scope = {key:value for key,value in context.items() if key!='task'}
    for instruction in ('Open a real issue on our remote GitHub repository.',
                        'Execute a PowerShell command for the selected task.'):
        response = client.post(RUNS,headers=HEADERS,json={'instruction':instruction,'context':{
            'workflow':'meeting.issue_draft','route':'model',**scope,'tasks':[context['task']],
        }})
        assert response.status_code == 202,response.text
        run=response.json()
        assert run['status']=='failed' and run['model_calls']==0 and run['result'] is None
    assert draft(client,context) is None


def test_batch_rolls_back_all_selected_writes_if_later_task_changes(client, context):
    first = context['task']
    second = 'stale-second-task'
    with app.state.knowledge.connect(write=True) as db:
        db.execute("""INSERT INTO meeting_findings(id,meeting,version,kind,title,quote,evidence_id,review)
            SELECT ?,meeting,version,kind,title,quote,evidence_id,review FROM meeting_findings WHERE id=?""",(second,first))
    scope = {key:value for key,value in context.items() if key!='task'}
    run = start(client,'meeting.batch_issue_drafts',**scope,tasks=[first,second])
    assert run['status']=='awaiting_approval'
    endpoint = API+f'/meetings/{context["meeting"]}/actions/{second}?collection=personal'
    assert client.patch(endpoint,json={'review':'approved','title':'Changed after preview'}).is_success
    assert confirm(client,run).json()['status']=='failed'
    assert draft(client,context) is None
    assert draft(client,context | {'task':second}) is None

@pytest.mark.parametrize('text,expected', [('Please send the invoice by Friday.', 200), (TEXT, 422)])
def test_verified_registered_draft_can_prepare_scoped_artifact(client, text, expected):
    context = meeting_context(client, text)
    scope = {key: value for key,value in context.items() if key != 'task'}
    run = start(client, 'meeting.issue_draft', **scope, tasks=[context['task']])
    assert run['status'] == 'awaiting_approval'
    path = API+'/artifacts/draft'
    headers = {'X-Actovyn-Studio':'1'}
    payload = {'title':'Draft report','agent_run':run['id']}
    personal = {'collection':'personal'}
    assert client.post(path,params=personal,headers=headers,json=payload).status_code == 404
    assert confirm(client,run).json()['status'] == 'completed'
    response = client.post(path,params=personal,headers=headers,json=payload)
    assert response.status_code == expected, response.text
    if expected == 422:
        assert 'instruction-like' in response.json()['detail']
        return
    body = response.json()
    assert body['route'] == 'agent_result' and body['run_id'] == run['id']
    section, = body['content']['sections']
    assert section['title'] == run['preview']['drafts'][0]['title']
    assert section['blocks'][0]['text'] == run['preview']['drafts'][0]['description']
    assert body['evidence_ids'] == [run['preview']['drafts'][0]['task']['evidence_id']]
    other = client.post(API+'/collections',json={'name':'Separate collection'}).json()['id']
    assert client.post(path,params={'collection':other},headers=headers,json=payload).status_code == 404
