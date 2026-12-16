"""Compare the raw pinned planner with the capability-routing API on a frozen set."""

import asyncio
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend'))
from app.agent_policy import interpret
from app.agent_workflows import CLASSIFICATION_PROMPT, WorkflowIntent
from app.inference import DEFAULT_MODEL, eligible_models

DATA = ROOT/'benchmarks/agent/datasets/part-07a-held-out.tsv'
POLICY = ROOT/'backend/app/intent_routing.py'
OUT = ROOT/'test-output/part-07a/intent-held-out.json'
BASIS = ROOT/'test-output/part-07a/intent-frozen-manifest.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_config():
    return {'dataset_sha256':digest(DATA),'policy_sha256':digest(POLICY),
            'planner_sha256':digest(ROOT/'backend/app/agent_policy.py'),
            'prompt_sha256':hashlib.sha256(CLASSIFICATION_PROMPT.encode()).hexdigest()}


async def main():
    configuration = frozen_config()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    if BASIS.exists() and json.loads(BASIS.read_text())!=configuration:
        raise SystemExit('Held-out dataset or execution configuration changed since freeze.')
    if OUT.exists():
        raise SystemExit('The run already exists. Preserve the frozen result.')
    BASIS.write_text(json.dumps(configuration,indent=2)+'\n')
    model = next(item for item in (await eligible_models()).models if item.name==DEFAULT_MODEL)
    cases = [line.split('\t',2) for line in DATA.read_text(encoding='utf-8').splitlines()]
    measurements = []
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1',trust_env=False,timeout=12) as client:
        for identifier,expected,instruction in cases:
            begin = perf_counter()
            response = await client.post('/agent/route',headers={'X-Actovyn-Agent':'1'},json={'instruction':instruction})
            response.raise_for_status()
            decision = response.json()
            routed = decision['workflow'] or ('clarification_required' if decision['outcome']=='clarification' else 'unsupported')
            route_ms = round((perf_counter()-begin)*1000)
            begin = perf_counter()
            raw,calls = None,0
            try:
                async with asyncio.timeout(60):
                    async for item in interpret(instruction,WorkflowIntent,CLASSIFICATION_PROMPT):
                        if item is None:
                            calls += 1
                        else:
                            raw = item.intent
            except Exception as exc:
                raw = type(exc).__name__
            measurements.append({'id':identifier,'expected':expected,'raw':raw,'routed':routed,
                                 'raw_ms':round((perf_counter()-begin)*1000),'route_ms':route_ms,
                                 'calls':calls,'candidates':decision['candidates']})
            print(identifier,expected,raw,routed,flush=True)
    results = {'configuration':configuration,'provisional_labels':True,'model':model.model_dump(),
               'cases':len(measurements),'raw_correct':sum(item['raw']==item['expected'] for item in measurements),
               'routed_correct':sum(item['routed']==item['expected'] for item in measurements),
               'unsupported_cases':sum(item['expected']=='unsupported' for item in measurements),
               'unsupported_correct':sum(item['expected']==item['routed']=='unsupported' for item in measurements),
               'observations':measurements}
    OUT.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    print('Raw',results['raw_correct'],'Routed',results['routed_correct'],'Total',results['cases'],flush=True)


if __name__=='__main__':
    asyncio.run(main())
