"""Score provisional routing labels using the actual pinned loopback model."""
import argparse
import asyncio
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'backend'))
from app.agent_policy import interpret
from app.agent_workflows import CLASSIFICATION_PROMPT, WorkflowIntent
from app.inference import DEFAULT_MODEL, eligible_models


async def evaluate(split, destination):
    dataset = ROOT/'benchmarks'/'agent'/'datasets'/f'{split}.jsonl'
    cases = [json.loads(line) for line in dataset.read_text(encoding='utf-8').splitlines()]
    inventory = await eligible_models()
    model = next((item for item in inventory.models if item.name == DEFAULT_MODEL),None)
    if model is None:
        raise SystemExit('The pinned local generation model is unavailable.')
    results = []
    for case in cases:
        started = perf_counter()
        attempts, actual = 0, None
        try:
            async with asyncio.timeout(70):
                async for outcome in interpret(case['instruction'],WorkflowIntent,CLASSIFICATION_PROMPT):
                    if outcome is None:
                        attempts += 1
                    else:
                        actual = outcome.intent
        except Exception as exc:
            actual = f'error:{type(exc).__name__}'
        results.append({'id':case['id'],'expected':case['intent'],'actual':actual,'calls':attempts,
                        'planning_ms':round((perf_counter()-started)*1000),'matched':actual==case['intent']})
        print(case['id'],actual,flush=True)
    summary = {'split':split,'model':model.model_dump(),'matched':sum(item['matched'] for item in results),
               'total':len(results),'cases':results}
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(f'{summary["matched"]}/{summary["total"]}',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--split',choices=('development','frozen'),required=True)
    parser.add_argument('--output',type=Path,required=True)
    options = parser.parse_args()
    asyncio.run(evaluate(options.split,options.output))
