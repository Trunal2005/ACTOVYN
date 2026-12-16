"""Deterministic regression coverage for explicit assisted read execution."""
import json

from app import assisted,planner
from app.intent_model import Prediction
from app.intent_routing import RouteDecision
from app.intent_routing import route_instruction
from app.research_evidence import load_part_12
from test_agent import API,HEADERS,RUNS,client,wait

PREVIEW=API+'/agent/assisted-preview'
ASSISTED=API+'/agent/assisted-runs'


def test_research_evidence_preserves_measured_counts_without_leaking_rows(tmp_path):
    reads={'annotation':'author-provisional','expected_reads':3,'verified_reads':{'hybrid':2,'assisted':3},
           'added':1,'lost':0,'new_unsafe_runs':0,'unauthorized_approval_consumptions':0,
           'p95_paired_overhead_ms':10,'default':'hybrid','rows':[{'instruction':'Excluded prompt'}]}
    paths={name:tmp_path/f'{name}.json' for name in ('assisted-execution-results','planner-evaluation')}
    paths['assisted-execution-results'].write_text(json.dumps(reads),encoding='utf-8')
    assert load_part_12(tmp_path) is None
    paths['planner-evaluation'].write_text(json.dumps({'cases':4,'correct':3,'guided_correct':2,
                                                       'basic_correct':1,'model_calls':1}),encoding='utf-8')
    result=load_part_12(tmp_path)
    assert result and result.planner.correct==3 and result.reads.verified_reads.assisted==3
    assert 'rows' not in result.reads.model_dump()
    paths['assisted-execution-results'].write_text('invalid',encoding='utf-8')
    assert load_part_12(tmp_path) is None


def repository(client):
    response=client.post(API+'/repositories',json={'name':'Part 12 fixture',
        'files':{'rules.py':'ITEM = 42\n','caller.py':'from rules import ITEM\n'}})
    assert response.status_code==201
    row=response.json()
    return {'workflow':'repository.impact_analysis','repo':row['id'],'snapshot':row['snapshot'],'source':'rules.py'}


def test_assisted_read_can_recover_a_clear_bound_source_without_enqueuing_preview(client,monkeypatch):
    async def clarification(_):
        return RouteDecision(outcome='clarification',reason='Use a scoped request.')

    def classifier(*_):
        return Prediction(version='2.0.0',intent='repository.impact_analysis',confidence=.99,margin=.95,
                          matched_features=9,threshold=.85,abstained=False,latency_ms=.2,scores={})

    monkeypatch.setattr(assisted,'suggest',clarification)
    monkeypatch.setattr(assisted,'predict',classifier)
    context=repository(client)
    payload={'instruction':'Outline what else could be affected in the selected code module.','context':context}
    validated=client.post(PREVIEW,headers=HEADERS,json=payload)
    assert validated.status_code==200,validated.text
    assert validated.json()['decision_source']=='air_v2'
    assert not client.get(RUNS).json()
    started=client.post(ASSISTED,headers=HEADERS,json=payload)
    assert started.status_code==202,started.text
    run=wait(client,started.json()['id'])
    assert run['context']['route']=='assisted' and run['status']=='completed'
    assert any(edge['source']=='caller.py' for edge in run['result']['relationships'])
    assert run['result']['kind']=='report' and run['payload_hash'] is None
    assert client.post(RUNS,headers=HEADERS,json=payload|{'context':context|{'route':'assisted'}}).status_code==422


def test_assisted_guard_blocks_remote_and_invalid_scope_before_dispatch(client):
    context=repository(client)
    publish={'instruction':'Push the selected module to GitHub.','context':context}
    assert client.post(ASSISTED,headers=HEADERS,json=publish).status_code==422
    invalid={'instruction':'Trace the selected module dependencies.','context':context|{'snapshot':'absent'}}
    assert client.post(ASSISTED,headers=HEADERS,json=invalid).status_code in {404,422}
    assert not client.get(RUNS).json()


def test_compiled_shortlist_preview_uses_actual_scope_and_no_model(client,monkeypatch):
    def unavailable(*_):
        raise AssertionError('Known workflow should use zero model calls by default.')

    monkeypatch.setattr(planner,'interpret',unavailable)
    context=repository(client)
    payload={'instruction':'Trace the selected module dependencies.','context':context}
    response=client.post(API+'/planner/propose',headers=HEADERS,json=payload)
    assert response.status_code==200,response.text
    outline=response.json()
    assert outline['scope_verified'] and outline['model_calls']==0 and outline['eligible_workflows']==[context['workflow']]
    assert outline['registered_steps'][-1]=='brief.verify'
    assert not client.get(RUNS).json()


def test_external_destinations_and_explicit_uncertainty_cannot_become_a_local_preview():
    for prompt in ('Upload [D-39] to the supplier portal at once.',
                   'GitHub pe [A-43] ka actual live issue publish karo, local draft nahi.',
                   'Email the current meeting notes [M-31] to the external vendor.'):
        result=route_instruction(prompt)
        assert result.outcome=='unsupported' and result.workflow is None
    assert route_instruction("I haven't decided between a report and a local ticket.").outcome=='clarification'
    result=route_instruction('Ek local issue draft banao for the approved meeting task. GitHub par mat publish karo.')
    assert result.workflow=='meeting.issue_draft'
