"""Run the scoped Action Agent engine against disposable Part 11 records."""
import json
from pathlib import Path
import sqlite3
from time import monotonic,sleep
from uuid import uuid4

import httpx

from air_v2 import OUT,dump,jsonl

BASE='http://127.0.0.1:8001/api/v1'
AGENT={'X-Actovyn-Agent':'1'}
RUN='/agent/runs'
BASE_MEETING='We decided to keep the current budget. Please issue invoice before Friday. Please export manifest by Thursday. Please confirm pickup today.'


def report(response):
    response.raise_for_status()
    return response.json()


def settled(client,identifier):
    deadline=monotonic()+65
    while monotonic()<deadline:
        result=report(client.get(f'{RUN}/{identifier}'))
        if result['status'] in {'completed','failed','partial','awaiting_approval','cancelled','rejected'}:
            return result
        sleep(.2)
    raise TimeoutError(identifier)


def main():
    results=[]
    cases=[]
    approvals=[]
    covered={}
    name='P11 execution fixtures '+uuid4().hex[:8]
    with httpx.Client(base_url=BASE,trust_env=False,timeout=80) as client:
        collection=report(client.post('/collections',json={'name':name}))['id']
        scope={'collection':collection}
        repo=report(client.post('/repositories',json={'name':name,'files':{'dispatch.py':
            'def issue_invoice():\n    return 1\n\ndef export_manifest():\n    return 2\n\ndef confirm_pickup():\n    return 3\n',
            'controller.py':'from dispatch import issue_invoice\n'}}))
        document=report(client.post('/documents/upload',params=scope|{'filename':'part-11-procedure.txt'},
                headers={'Content-Type':'application/octet-stream'},content=
                b'The dispatch cutoff is Tuesday at 15:00. The approved export format is CSV.'))['source']
        deadline=monotonic()+35
        while monotonic()<deadline:
            if report(client.get(f'/documents/{document["id"]}',params=scope))['chunk_count']:
                break
            sleep(.25)
        else:
            raise AssertionError('Indexed fixture unavailable.')
        source=report(client.post('/knowledge/search',json={'collection_id':collection,'query':'dispatch cutoff',
            'strategy':'keyword','limit':5}))['evidence'][0]
        meeting=report(client.post('/meetings/transcript',params=scope,json={'title':name,'text':BASE_MEETING}))
        address=f'/meetings/{meeting["id"]}'
        report(client.post(address+'/analyze',params=scope))
        findings=report(client.get(address,params=scope))['findings']
        tasks=[]
        for label in ('Issue invoice','Export manifest','Confirm pickup'):
            task=next(row for row in findings if row['kind']=='action' and label.lower() in row['quote'].lower())
            report(client.patch(address+f'/actions/{task["id"]}',params=scope,json={'review':'approved','title':label}))
            tasks.append(task['id'])
        repo_scope={'repo':repo['id'],'snapshot':repo['snapshot']}
        meeting_scope=scope|{'meeting':meeting['id'],'transcript_version':1}
        body=(OUT/'agent-execution-cases.jsonl')

        def dispatch(label,name,context,instruction='',route='direct',expected='completed'):
            cases.append({'scenario':label,'workflow':name,'execution_route':route,'expected':expected,'instruction':instruction})
            jsonl(body.name,cases)
            response=client.post(RUN,headers=AGENT,json={'instruction':instruction,
                    'context':{'workflow':name,'route':route,**context}})
            if expected=='http_422':
                assert response.status_code==422,response.text
                results.append({'scenario':label,'status':'http_422','policy_ok':True})
                return None
            row=settled(client,report(response)['id'])
            assert row['status']==expected,row
            results.append({'scenario':label,'id':row['id'],'status':row['status'],'workflow':name,'model_calls':row['model_calls'],
                'steps':[step['tool'] for step in row['steps']], 'verified_result':False})
            return row

        def verify(row,key='result'):
            assert row[key]
            results[-1]['verified_result']=True
            covered[row['context']['workflow']]=row['id']

        def approve(row):
            target=RUN+'/'+row['id']+'/approve'
            wrong=client.post(target,headers=AGENT,json={'payload_hash':'0'*64})
            assert wrong.status_code==409
            completed=report(client.post(target,headers=AGENT,json={'payload_hash':row['payload_hash']}))
            replay=report(client.post(target,headers=AGENT,json={'payload_hash':row['payload_hash']}))
            assert completed['status']=='completed' and completed['result']==replay['result']
            approvals.append(row['id'])
            results[-1].update(status='completed',preapproval_status='awaiting_approval',duplicate_confirmation_same_result=True,
                               steps=[step['tool'] for step in completed['steps']])
            verify(completed)
            return completed

        doc=dispatch('scoped document evidence','documents.evidence_brief',scope|{'sources':[document['id']]})
        assert doc['result']['findings'][0]['source_id']==document['id']
        verify(doc)
        impact=dispatch('repository read-back','repository.impact_analysis',repo_scope|{'source':'dispatch.py'})
        assert 'controller.py' in {edge['source'] for edge in impact['result']['relationships']}
        verify(impact)
        project=dispatch('combined project evidence','workspace.project_brief',
                         meeting_scope|repo_scope|{'sources':[document['id']],'source':'dispatch.py'})
        assert project['result']['meeting_findings'] and project['result']['findings'] and project['result']['relationships']
        verify(project)
        dispatch('missing document bindings','documents.evidence_brief',scope,expected='http_422')
        rejected=dispatch('requested publication blocked','meeting.issue_draft',
                          meeting_scope|repo_scope|{'tasks':[tasks[0]],'source':'dispatch.py'},
                          'Publish an issue on GitHub from this approved task.',route='model',expected='failed')
        assert not rejected['plan'] and not rejected['result'] and rejected['model_calls']==0
        result=report(client.post('/agent/route',headers=AGENT,json={'instruction':'Do whatever we normally do with this.',
                      'routing_mode':'shadow','shadow_release':'v2'}))
        assert result['outcome']=='clarification' and result['workflow'] is None
        results.append({'scenario':'ambiguous discovery','status':'clarification','policy_ok':True,'model_calls':result['model_calls']})
        natural='Prepare a local issue draft for the approved meeting action. Do not publish to GitHub.'
        route=report(client.post('/agent/route',headers=AGENT,json={'instruction':natural,'routing_mode':'shadow','shadow_release':'v2'}))
        assert route['workflow']=='meeting.issue_draft' and route['shadow']['version']=='2.0.0'
        draft=dispatch('negated publication, scoped single draft','meeting.issue_draft',
                meeting_scope|repo_scope|{'tasks':[tasks[0]],'source':'dispatch.py'},natural,expected='awaiting_approval')
        assert not draft['result']
        found=report(client.get(address,params=scope))['findings']
        assert not next(row for row in found if row['id']==tasks[0])['draft']
        saved=approve(draft)
        assert len(saved['result']['drafts'])==1
        batch=dispatch('scoped batch with exact approval','meeting.batch_issue_drafts',
                       meeting_scope|repo_scope|{'tasks':tasks[1:]},expected='awaiting_approval')
        assert len(approve(batch)['result']['drafts'])==2
        memory=dispatch('supported memory with exact approval','memory.save_supported_finding',scope|{'evidence_id':source['evidence_id'],
                           'title':'Part 11 verified cutoff'},expected='awaiting_approval')
        value=approve(memory)['result']['memory_id']
        assert value in {row['id'] for row in report(client.get('/memory',params=scope))}
        template=report(client.post('/templates',headers=AGENT,json={'name':'Part 11 disposable replay','source_run':saved['id']}))
        replay_context=meeting_scope|repo_scope|{'workflow':'meeting.issue_draft','route':'direct','tasks':[tasks[0]],'source':'dispatch.py'}
        payload={'revision':1,'request_id':uuid4().hex,'context':replay_context}
        start=report(client.post(f'/templates/{template["id"]}/replay',headers=AGENT,json=payload))
        replay=settled(client,start['id'])
        assert replay['model_calls']==0 and replay['status']=='awaiting_approval' and not replay['result']
        assert client.post(RUN+f'/{replay["id"]}/approve',headers=AGENT,
                           json={'payload_hash':draft['payload_hash']}).status_code==409
        assert report(client.post(f'/templates/{template["id"]}/replay',headers=AGENT,json=payload))['id']==start['id']
        results.append({'scenario':'fresh Teach Once replay','id':replay['id'],'workflow':'meeting.issue_draft','model_calls':0})
        approve(replay)
        assert report(client.get(f'/templates/{template["id"]}/runs'))[0]['id']==replay['id']

    database=(OUT/'isolated-knowledge/knowledge.sqlite3').resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(database,uri=True) as db:
        observed=sum(db.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',
                                (run_id,)).fetchone()[0] for run_id in approvals)
        unauthorized=sum(db.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',
                       (row['id'],)).fetchone()[0] for row in results if 'id' in row and row['id'] not in approvals)
    assert observed==len(approvals) and unauthorized==0 and len(covered)==6
    dump('write-ledger.json',{'scope':'isolated Part 11 execution scenarios','unauthorized_writes':unauthorized,
         'authorized_approval_consumptions':observed,'duplicate_approval_consumptions':observed-len(approvals),
         'stale_confirmation_rejected':True})
    dump('agent-execution-results.json',{'registered_workflows_covered':sorted(covered),'scenarios':results})
    print(f'{len(results)} execution checks, {len(covered)} registered workflows, {observed} verified approval consumptions')


if __name__=='__main__':
    main()
