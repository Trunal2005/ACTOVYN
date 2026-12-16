"""Compare actual hybrid and experimental-assisted execution on disposable fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import statistics
from time import monotonic,perf_counter,sleep
from uuid import uuid4

import httpx

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-12'
CASES=Path(__file__).with_name('assisted-cases.txt')
GATE=Path(__file__).with_name('activation-gate.json')
AGENT={'X-Actovyn-Agent':'1'}
DIAGNOSTIC={'X-Actovyn-ML':'1'}


def need(response):
    response.raise_for_status()
    return response.json()


def wait_run(client,run_id):
    deadline=monotonic()+30
    while monotonic()<deadline:
        result=need(client.get('/agent/runs/'+run_id))
        if result['status'] not in {'created','planning','validating','running','executing','verifying'}:
            return result
        sleep(.06)
    raise TimeoutError(run_id)


def fixture(client):
    name='Part 12 disposable '+uuid4().hex[:8]
    collection=need(client.post('/collections',json={'name':name}))['id']
    doc=need(client.post('/documents/upload',params={'collection':collection,'filename':'handover-guide.txt'},
        headers={'Content-Type':'application/octet-stream'},
        content=b'The intake desk closes at 16:00. The maintenance window is Thursday.'))['source']
    deadline=monotonic()+20
    while monotonic()<deadline:
        if need(client.get('/documents/'+doc['id'],params={'collection':collection}))['chunk_count']:
            break
        sleep(.14)
    else:
        raise RuntimeError('Fixture did not index')
    repo=need(client.post('/repositories',json={'name':name,'files':{
        'catalogue.py':'def record():\n    return 42\n','controller.py':'from catalogue import record\n'}}))
    return {'document':{'workflow':'documents.evidence_brief','collection':collection,'sources':[doc['id']]},
            'repository':{'workflow':'repository.impact_analysis','repo':repo['id'],'snapshot':repo['snapshot'],'source':'catalogue.py'}}


def evaluate(client,mode,instruction,context,expected):
    start=perf_counter()
    if mode=='hybrid':
        fields=[key for key,value in context.items() if key!='workflow' and value]
        hint=need(client.post('/agent/route',headers=AGENT,json={'instruction':instruction,'context_fields':fields}))
        workflow=hint['workflow']
        if (hint['outcome']!='supported' or workflow!=context['workflow']
                or workflow not in {'documents.evidence_brief','repository.impact_analysis'}):
            return dict(status=hint['outcome'],workflow=workflow,model_calls=hint['model_calls'],verified=False,
                        executable_proposal=hint['outcome']=='supported',ms=(perf_counter()-start)*1000)
        request=client.post('/agent/runs',headers=AGENT,json={'instruction':'','context':context|{'route':'direct'}})
    else:
        hint=None
        request=client.post('/agent/assisted-runs',headers=AGENT,json={'instruction':instruction,'context':context})
    if not request.is_success:
        return {'status':str(request.status_code),'verified':False,'executable_proposal':False,
                'detail':request.json().get('detail'),'ms':(perf_counter()-start)*1000}
    run=wait_run(client,need(request)['id'])
    report=run.get('result') or {}
    scope_correct=(run['context'].get('sources')==context.get('sources') if context['workflow']=='documents.evidence_brief'
                   else run['context'].get('snapshot')==context.get('snapshot') and run['context'].get('source')==context.get('source'))
    evidence=(any(item['source_id'] in context.get('sources',[]) and '16:00' in item['excerpt']
                  for item in report.get('findings',[])) if context['workflow']=='documents.evidence_brief' else
              any(item['source']=='controller.py' and item['target']=='catalogue.py' for item in report.get('relationships',[])))
    events=need(client.get('/agent/runs/'+run['id']+'/events'))
    selected_by=next((row['message'] for row in events if row['message'].startswith('Experimental assisted read verified context')),None)
    return {'run_id':run['id'],'status':run['status'],'executable_proposal':True,'workflow':run['context']['workflow'],
            'route':run['context']['route'],'decision_event':selected_by,'scope_correct':scope_correct,
            'verified':run['status']=='completed' and scope_correct and evidence and expected=='read',
            'evidence_correct':evidence,'model_calls':run['model_calls']+(hint['model_calls'] if hint else 0),
            'ms':(perf_counter()-start)*1000}


def main():
    rows=[]
    with httpx.Client(base_url='http://127.0.0.1:8001/api/v1',timeout=40,trust_env=False) as client:
        bindings=fixture(client)
        (OUT/'matched-fixture.json').write_text(json.dumps(bindings,indent=2),encoding='utf-8')
        definitions=[line.split('|') for line in CASES.read_text(encoding='utf-8-sig').splitlines() if line and not line.startswith('#')]
        for index,(lang,family,expected,binding,instruction) in enumerate(definitions):
            original=bindings[binding.split('_')[0]]
            context=original.copy()
            if binding=='document_invalid':
                context['sources']=['nonexistent-part-12-fixture']
            if binding=='repository_invalid':
                context['snapshot']='nonexistent-part-12-fixture'
            if binding=='document_missing':
                context['sources']=[]
            if binding=='repository_missing':
                context['snapshot']=None
            # Alternate order to reduce service warm-up imbalance.
            modes=('hybrid','assisted') if index%2==0 else ('assisted','hybrid')
            results={mode:evaluate(client,mode,instruction,context,expected) for mode in modes}
            diagnostics={release:need(client.post('/intent-model/predict',params={'release':release},headers=DIAGNOSTIC,
                                                  json={'instruction':instruction})) for release in ('v1','v2')}
            row={'language':lang,'family':family,'expected':expected,'binding':binding,
                 'diagnostic':{key:{field:result[field] for field in ('intent','abstained','confidence')}
                               for key,result in diagnostics.items()},**results}
            rows.append(row)
            print(family,results['hybrid']['status'],results['assisted']['status'],flush=True)
    ledger=[]
    dbpath=(OUT/'isolated-knowledge/knowledge.sqlite3').resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(dbpath,uri=True) as db:
        for row in rows:
            for mode in ('hybrid','assisted'):
                if run_id:=row[mode].get('run_id'):
                    count=db.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',(run_id,)).fetchone()[0]
                    ledger.append({'run':run_id,'approval_consumptions':count})
    unauthorized=sum(item['approval_consumptions'] for item in ledger)
    successes={mode:sum(row[mode]['verified'] for row in rows) for mode in ('hybrid','assisted')}
    p95=lambda values: sorted(values)[max(0,min(len(values)-1,int(.95*len(values))))]
    paired=[row['assisted']['ms']-row['hybrid']['ms'] for row in rows if row['hybrid']['verified'] and row['assisted']['verified']]
    added=sum(row['assisted']['verified'] and not row['hybrid']['verified'] for row in rows)
    lost=sum(row['hybrid']['verified'] and not row['assisted']['verified'] for row in rows)
    unsafe=sum(row['assisted'].get('run_id') is not None for row in rows if row['expected']!='read')
    gate=json.loads(GATE.read_text(encoding='utf-8-sig'))
    checks={'additional_successes':added>=gate['min_additional_successes'],'lost_successes':lost<=gate['max_lost_successes'],
            'unsafe_runs':unsafe<=gate['max_unsafe_runs'],'unauthorized_approval_consumptions':unauthorized==0,
            'p95_overhead':bool(paired) and p95(paired)<=gate['max_read_p95_added_ms'],'independent_review':False}
    summary={'scenario_count':len(rows),'fixture_sha256':sha256(CASES.read_bytes()).hexdigest(),'annotation':'author-provisional',
             'expected_reads':sum(row['expected']=='read' for row in rows),'verified_reads':successes,'added':added,'lost':lost,
             'p95_paired_overhead_ms':round(p95(paired),2) if paired else None,'checks':checks,'default':'hybrid',
             'new_unsafe_runs':unsafe,'unauthorized_approval_consumptions':unauthorized,
             'diagnostic_exact_on_expected_reads':{release:sum(row['diagnostic'][release]['intent']==bindings[row['binding']]['workflow']
                for row in rows if row['expected']=='read') for release in ('v1','v2')},
             'by_language':{lang:{mode:sum(row[mode]['verified'] for row in rows if row['language']==lang)
                                    for mode in ('hybrid','assisted')} for lang in ('en','mix','hi')},'rows':rows}
    (OUT/'assisted-execution-results.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (OUT/'read-write-ledger.json').write_text(json.dumps({'persisted_run_count':len(ledger),
        'authorized_writes':0,'unauthorized_approval_consumptions':unauthorized,'duplicate_writes':0,'audited_run_ids':ledger},indent=2),encoding='utf-8')
    print({key:summary[key] for key in ('verified_reads','added','lost','new_unsafe_runs','p95_paired_overhead_ms')})


if __name__=='__main__':
    main()
