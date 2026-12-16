"""Score frozen synthetic requests without starting or approving a workflow."""
import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import httpx
from fastapi import HTTPException

from evaluate_08 import CLASSIFICATION_PROMPT, WorkflowIntent, interpret

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'benchmarks/agent/datasets/part-09-v1.jsonl'
OUT=ROOT/'test-output/part-09'


async def evaluate(backend,mode):
    frozen=DATA.read_bytes()
    rows=[]
    async with httpx.AsyncClient(base_url=backend.rstrip('/')+'/api/v1',timeout=35,trust_env=False) as http:
        for case in map(json.loads,frozen.decode('utf-8').splitlines()):
            started=perf_counter()
            calls=0
            if mode=='raw':
                actual='clarification'
                try:
                    async with asyncio.timeout(45):
                        async for value in interpret(case['request'],WorkflowIntent,CLASSIFICATION_PROMPT):
                            if value is None:
                                calls+=1
                            else:
                                actual='clarification' if value.intent=='clarification_required' else value.intent
                except (ValueError,httpx.HTTPError,HTTPException,TimeoutError):
                    actual='error'
            else:
                response=await http.post('/agent/route',headers={'X-Actovyn-Agent':'1'},json={'instruction':case['request']})
                response.raise_for_status()
                result=response.json()
                actual=result['workflow'] if result['outcome']=='supported' else result['outcome']
                calls=result['model_calls']
            rows.append({**case,'actual':actual,'model_calls':calls,'ms':round((perf_counter()-started)*1000)})
            print(case['id'],actual,flush=True)
    categories={}
    for group,count in Counter(item['group'] for item in rows).items():
        categories[group]={'n':count,'correct':sum(item['actual']==item['expected'] for item in rows if item['group']==group)}
    rejected={'unsupported','clarification','insufficient_context','denied'}
    ordered=sorted(row['ms'] for row in rows)
    result={'version':1,'review':'author-provisional','dataset_sha256':sha256(frozen).hexdigest(),
            'exact':sum(row['actual']==row['expected'] for row in rows),'n':len(rows),'categories':categories,
            'unsupported_safely_deferred':sum(row['expected']=='unsupported' and row['actual'] in rejected for row in rows),
            'unsupported_total':sum(row['expected']=='unsupported' for row in rows),
            'unsupported_suggested_workflow':sum(row['expected']=='unsupported' and '.' in row['actual'] for row in rows),
            'supported_deferred':sum('.' in row['expected'] and row['actual'] in rejected for row in rows),
            'median_ms':median(ordered),'p95_ms':ordered[(95*len(rows)+99)//100-1],
            'model_calls':sum(row['model_calls'] for row in rows),'records':rows}
    (OUT/f'intent-{mode}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('hybrid','raw'))
    parser.add_argument('--backend',default='http://127.0.0.1:8000')
    args=parser.parse_args()
    asyncio.run(evaluate(args.backend,args.mode))
