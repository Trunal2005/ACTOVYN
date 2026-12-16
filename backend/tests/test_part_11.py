"""Part 11 deterministic boundaries around shadow comparison and advisory plans."""
import shutil

import pytest

from app import intent_model
from test_agent import API,HEADERS,RUNS,client

ROUTER=API+'/intent-model'
PLANNER=API+'/planner/propose'


def test_versioned_registry_rejects_cross_release_metadata(tmp_path):
    manifests=[intent_model.load(intent_model.REGISTRY,version)[0] for version in ('v1','v2')]
    assert [item.version for item in manifests]==['1.0.0','2.0.0']
    shutil.copyfile(intent_model.REGISTRY/'evaluation-v1.json',tmp_path/'evaluation-v2.json')
    with pytest.raises(ValueError,match='identity mismatch'):
        intent_model.load(tmp_path,'v2')


def test_shadow_v2_cannot_change_the_hybrid_rejection(client):
    prompt={'instruction':'Publish an issue on GitHub from this approved task.'}
    initial=client.get(RUNS).json()
    base=client.post(API+'/agent/route',headers=HEADERS,json=prompt).json()
    alternate=client.post(API+'/agent/route',headers=HEADERS,json=prompt|{'routing_mode':'shadow','shadow_release':'v2'}).json()
    assert alternate.pop('shadow')['version']=='2.0.0'
    assert base.pop('shadow') is None
    assert base==alternate and alternate['outcome']=='unsupported'
    assert client.get(RUNS).json()==initial


def test_plan_is_advisory_and_requires_validated_bindings(client):
    baseline=client.get(RUNS).json()
    local={'instruction':'Prepare one local issue draft for the approved meeting task. Do not publish to GitHub.'}
    assert client.post(PLANNER,json=local).status_code==403
    result=client.post(PLANNER,headers=HEADERS,json=local).json()
    assert result['outcome']=='missing_context' and result['workflow']=='meeting.issue_draft'
    assert 'tasks' in result['missing'] and result['approval_required'] and not result['scope_verified']
    assert 'draft.commit_batch' in result['registered_steps']
    remote=client.post(PLANNER,headers=HEADERS,json={'instruction':'Publish this issue to GitHub.','analyze_locally':True}).json()
    assert remote['outcome']=='unsupported' and remote['model_calls']==0 and not remote['registered_steps']
    malformed=client.post(PLANNER,headers=HEADERS,json=local|{'context':{'workflow':'meeting.issue_draft','tasks':['x']}})
    assert malformed.status_code==422
    assert client.get(RUNS).json()==baseline


def test_planner_keeps_registered_scope_when_local_model_abstains(client,monkeypatch):
    from app import planner

    async def suggest_clarification(*_):
        yield None
        yield planner.Candidate(workflow='clarify')

    monkeypatch.setattr(planner,'interpret',suggest_clarification)
    result=client.post(PLANNER,headers=HEADERS,json={'instruction':'Summarize the selected documents with citations.',
                       'analyze_locally':True}).json()
    assert result['model_workflow']=='clarify' and result['model_calls']==1
    assert result['workflow']=='documents.evidence_brief' and result['outcome']=='missing_context'
    assert result['scope_verified'] is False


def test_v2_report_revision_keeps_matching_research_provenance(client):
    url=API+'/artifacts'
    headers={'X-Actovyn-Studio':'1'}
    scope={'collection':'personal'}
    draft=client.post(url+'/research-draft',headers=headers,params=scope|{'release':'v2'})
    assert draft.status_code==200,draft.text
    draft=draft.json()
    content={'content':draft['content'],'research_receipt':draft['research_receipt']}
    assert client.post(url,headers=headers,params=scope,json=content).status_code==409
    saved=client.post(url,headers=headers,params=scope,json=content|{'research_release':'v2'})
    assert saved.status_code==201,saved.text
    assert saved.json()['provenance']['research']['version']=='2.0.0'

