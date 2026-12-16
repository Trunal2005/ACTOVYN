"""Compare frozen author-labeled Part 08 prompts without executing workflows."""
import argparse
import asyncio
from hashlib import sha256
from pathlib import Path

import httpx

from evaluate_07b import CLASSIFICATION_PROMPT, WorkflowIntent, interpret, json, metrics, time

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'benchmarks/agent/datasets/part-08-v1-held-out.jsonl'
OUT=ROOT/'test-output/part-08'


async def run(mode):
    raw=DATA.read_bytes()
    results=[]
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1',timeout=40,trust_env=False) as client:
        for line in raw.decode('utf-8').splitlines():
            item=json.loads(line)
            started=time.perf_counter()
            calls=0
            if mode=='raw':
                actual='clarification'
                try:
                    async with asyncio.timeout(65):
                        async for value in interpret(item['request'],WorkflowIntent,CLASSIFICATION_PROMPT):
                            if value is None:
                                calls+=1
                            else:
                                actual='clarification' if value.intent=='clarification_required' else value.intent
                except Exception as error:
                    actual=f'error:{type(error).__name__}'
            else:
                response=await client.post('/agent/route',headers={'X-Actovyn-Agent':'1'},json={'instruction':item['request']})
                response.raise_for_status()
                decision=response.json()
                actual=decision['workflow'] if decision['outcome']=='supported' else decision['outcome']
                calls=decision['model_calls']
            results.append(dict(id=item['id'],expected=item['expected'],actual=actual,calls=calls,
                                ms=round((time.perf_counter()-started)*1000)))
            print(item['id'],actual,flush=True)
    result={'dataset_sha256':sha256(raw).hexdigest(),'review':'provisional','summary':metrics(results),'rows':results}
    (OUT/f'intent-{mode}.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('baseline','raw','hybrid'))
    asyncio.run(run(parser.parse_args().mode))
