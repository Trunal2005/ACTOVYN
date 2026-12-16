"""Score identical frozen prompts on historical, raw-model and current routes."""
import argparse
import asyncio
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median
import sys
import tarfile
import time
import types

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'backend'))
from app.agent_policy import interpret
from app.agent_workflows import CLASSIFICATION_PROMPT, WorkflowIntent
from app.inference import DEFAULT_MODEL, eligible_models

OUT = ROOT/'test-output/part-07b'


def metrics(rows):
    counts=Counter((row['expected'],row['actual']) for row in rows)
    classes=sorted({row[key] for row in rows for key in ('expected','actual')})
    scores={}
    for name in classes:
        correct=counts[name,name]
        positives=sum(counts[other,name] for other in classes)
        expected=sum(counts[name,other] for other in classes)
        precision=correct/positives if positives else 0
        recall=correct/expected if expected else 0
        scores[name]={'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0}
    ordered=sorted(row['ms'] for row in rows)
    return {'n':len(rows),'correct':sum(row['actual']==row['expected'] for row in rows),
            'macro_f1':sum(score['f1'] for score in scores.values())/len(scores),'classes':scores,
            'confusion':{name:{other:counts[name,other] for other in classes if counts[name,other]} for name in classes},
            'median_ms':median(ordered),'p95_ms':ordered[(95*len(ordered)+99)//100-1],
            'model_calls':sum(row['calls'] for row in rows),
            'unsupported_safely_deferred':sum(row['expected']=='unsupported' and row['actual'] in ('unsupported','clarification','denied') for row in rows),
            'unsupported_advised_supported':sum(row['expected']=='unsupported' and '.' in row['actual'] for row in rows)}


async def run(mode):
    frozen=ROOT/'benchmarks/agent/datasets/part-07b-v1-held-out.jsonl'
    dataset=[json.loads(line) for line in frozen.read_text(encoding='utf-8').splitlines()]
    digest=hashlib.sha256(frozen.read_bytes()).hexdigest()
    OUT.mkdir(parents=True,exist_ok=True)
    history=OUT/f'07b-{mode}.jsonl'
    existing=[json.loads(line) for line in history.read_text().splitlines()] if history.exists() else []
    if any(row['dataset_sha256']!=digest for row in existing):
        raise SystemExit('The checkpoint has a different dataset hash.')
    seen={row['id'] for row in existing}
    baseline=types.ModuleType('actovyn_07a_frozen')
    if mode=='baseline':
        with tarfile.open(OUT/'pre-change.tar') as archive:
            exec(archive.extractfile('backend/app/intent_routing.py').read(),baseline.__dict__)
    model=None
    if mode=='raw':
        model=next(item for item in (await eligible_models()).models if item.name==DEFAULT_MODEL).model_dump()
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1',trust_env=False,timeout=60) as client:
        for case in dataset:
            if case['id'] in seen:
                continue
            start=time.perf_counter()
            calls=0
            if mode=='baseline':
                decision=baseline.route_instruction(case['request'])
                actual=decision.workflow or decision.outcome
            elif mode=='raw':
                actual='clarification'
                try:
                    async with asyncio.timeout(65):
                        async for outcome in interpret(case['request'],WorkflowIntent,CLASSIFICATION_PROMPT):
                            if outcome is None:
                                calls+=1
                            else:
                                actual='clarification' if outcome.intent=='clarification_required' else outcome.intent
                except Exception as exc:
                    actual=f'error:{type(exc).__name__}'
            else:
                response=await client.post('/agent/route',headers={'X-Actovyn-Agent':'1'},json={
                    'instruction':case['request'], **({'context_fields':[]} if case['context']=='missing' else {}),
                })
                response.raise_for_status()
                body=response.json()
                actual=body['workflow'] if body['outcome']=='supported' else body['outcome']
                calls=body.get('model_calls',0)
            result={'id':case['id'],'dataset_sha256':digest,'expected':case['intent'] or case['decision'],
                    'actual':actual,'calls':calls,'ms':round((time.perf_counter()-start)*1000),'model':model}
            with history.open('a',encoding='utf-8') as file:
                file.write(json.dumps(result)+'\n')
            existing.append(result)
            print(case['id'],actual,flush=True)
    aggregate=metrics(existing)
    (OUT/f'07b-{mode}-summary.json').write_text(json.dumps(aggregate,indent=2)+'\n',encoding='utf-8')
    print(f'{mode} {aggregate["correct"]}/{aggregate["n"]}')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('baseline','raw','hybrid'))
    asyncio.run(run(parser.parse_args().mode))
