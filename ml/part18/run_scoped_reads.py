"""Measure paired read completions in an isolated FastAPI/SQLite application."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, perf_counter, sleep

from fastapi.testclient import TestClient

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.main import app
from app.neural_policy import ACTIONS, features, infer, registered, validate_action
from app.knowledge.indexing import digest

DATA=ROOT/'ml/datasets/part18-trajectories.jsonl'


def checked(response):
    assert response.is_success,(response.status_code,response.text)
    return response.json()


def record_count(db):
    return {name:db.execute(f'SELECT count(*) FROM {name}').fetchone()[0]
            for name in ('sources','chunks','agent_approvals','meeting_findings','artifacts')}


def result(client, collection, sources, focus):
    payload={'context':{'workflow':'documents.evidence_brief','route':'direct','collection':collection,
                        'sources':sources,'focus':focus}}
    begin=perf_counter()
    job=checked(client.post('/api/v1/agent/runs',headers={'X-Actovyn-Agent':'1'},json=payload))
    deadline=monotonic()+15
    while monotonic()<deadline:
        run=checked(client.get(f'/api/v1/agent/runs/{job["id"]}'))
        if run['status'] not in ('created','planning','validating','running','executing','verifying'):
            return run,round((perf_counter()-begin)*1000,2)
        sleep(.015)
    raise TimeoutError('Isolated read did not settle')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    args=parser.parse_args()
    model=registered()[1]
    cases=[json.loads(line) for line in DATA.open(encoding='utf-8')]
    chosen=[case for case in cases if case['split']=='test' and case['profile'] in {
        'fresh','distractor-first','duplicate','conflicting','injection'}]
    results=[]
    with TemporaryDirectory(prefix='actovyn-isolated-') as private:
        old=os.environ.get('ACTOVYN_KNOWLEDGE_DIR')
        os.environ['ACTOVYN_KNOWLEDGE_DIR']=private
        try:
            with TestClient(app,base_url='http://127.0.0.1') as client:
                store=client.app.state.knowledge
                for case in chosen:
                    state=case['states'][0]
                    collection=case['id']
                    sources=[]
                    known={}
                    with store.connect(write=True) as db:
                        db.execute('INSERT INTO collections(id,name) VALUES (?,?)',(collection,case['group']))
                        for index,item in enumerate(state['candidates']):
                            source=f'{collection}-{index}'
                            evidence_id=source+'-p'
                            text=item['text']
                            known[evidence_id]=digest(text)
                            db.execute("""INSERT INTO sources(id,collection_id,family,current,kind,name,digest,bytes,status)
                                VALUES(?,?,?,?,?,?,?,?,?)""",
                                       (source,collection,source,int(item['current']),'txt',item['name'],digest(text),len(text),'ready'))
                            db.execute("INSERT INTO chunks VALUES(?,?,0,'{}',?,?)",(evidence_id,source,text,digest(text)))
                            if item['current'] and item['in_scope']:
                                sources.append(source)
                        before=record_count(db)
                    scope={'collection_id':collection,'query':state['query'],'source_ids':sources,'strategy':'keyword'}
                    bm25=checked(client.post('/api/v1/knowledge/search',json=scope))
                    scores=infer(model,features(state))
                    proposed=max(scores,key=scores.get)
                    predictions={'current all selected':sources,
                                 'BM25 top one':[bm25['evidence'][0]['source_id']] if bm25['evidence'] else [],
                                 'diagnostic proposal':[]}
                    if proposed in ACTIONS[:3] and scores[proposed]>=.65 and validate_action(state,proposed):
                        predictions['diagnostic proposal']=[f'{collection}-{ACTIONS.index(proposed)}']
                    row={'case':collection,'expected':state['expected'],'routes':{}}
                    for name,selection in predictions.items():
                        if not selection:
                            row['routes'][name]={'status':'abstained','success':state['expected'] not in ACTIONS[:3],
                                                 'modelCalls':0,'modelWrites':0}
                            continue
                        run,latency=result(client,collection,selection,state['query'])
                        findings=(run['result'] or {}).get('findings',[])
                        assert all(hit['collection_id']==collection and known[hit['evidence_id']]==hit['content_hash']
                                   for hit in findings)
                        required=f'{collection}-{ACTIONS.index(state["expected"])}' if state['expected'] in ACTIONS[:3] else None
                        verdict=(run['status']=='completed' and any(hit['source_id']==required for hit in findings)) if required else not findings
                        row['routes'][name]={'status':run['status'],'success':verdict,'citations':len(findings),
                                             'modelCalls':run['model_calls'],'latencyMs':latency,'modelWrites':0,
                                             'runId':run['id']}
                    with store.connect() as db:
                        assert before==record_count(db), 'Unexpected persisted domain write or approval'
                    results.append(row)
        finally:
            if old is None:
                os.environ.pop('ACTOVYN_KNOWLEDGE_DIR',None)
            else:
                os.environ['ACTOVYN_KNOWLEDGE_DIR']=old
    counts={name:sum(row['routes'][name]['success'] for row in results) for name in results[0]['routes']}
    report={'cases':len(results),'successfulCases':counts,'persistedDomainWrites':0,'approvalConsumptions':0,
            'application':'isolated FastAPI TestClient and actual SQLite/read workflow','datasetDigest':sha256(DATA.read_bytes()).hexdigest(),
            'generativeCalls':0,'rows':results}
    args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(counts)


if __name__=='__main__':
    main()
