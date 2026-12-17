"""Run the matched compact contract on a fixed 16-case loopback Qwen subset."""
import asyncio
import json
from pathlib import Path
import sys
from time import perf_counter

import planning

sys.path.insert(0, str(planning.ROOT / 'backend'))
from app.inference import DEFAULT_MODEL, api_client, eligible_models


async def main(path):
    model = next((entry for entry in (await eligible_models()).models if entry.name == DEFAULT_MODEL), None)
    if model is None:
        raise RuntimeError('Pinned loopback Qwen is unavailable')
    test = [row for row in map(json.loads, planning.DATA.read_text(encoding='utf-8').splitlines()) if row['split'] == 'test']
    cases = [row for outcome in planning.OUTCOMES for row in [item for item in test if item['target'][2] == outcome][::10]]
    rows = []
    async with api_client() as client:
        for case in cases:
            start = perf_counter()
            response = await client.post('/api/chat', json={'model': model.name, 'stream': False, 'think': False,
                'messages': [{'role': 'system', 'content': planning.SYSTEM}, {'role': 'user', 'content': planning.prompt(case)}],
                'options': {'temperature': 0, 'seed': 1933, 'num_ctx': 2048, 'num_predict': 16, 'num_thread': 4, 'num_gpu': 0},
                'keep_alive': '10s'})
            response.raise_for_status()
            raw = response.json()['message']['content']
            rows.append({'id': case['id'], 'expected': case['target'], 'raw': raw, 'seconds': perf_counter() - start,
                         **planning.assess(case, raw)})
            totals = {key: sum(row[key] for row in rows)
                      for key in ('schema', 'exact', 'workflow', 'reference', 'outcome', 'constraint')}
            path.write_text(json.dumps({'model': model.name, 'digest': model.digest, 'expectedCases': len(cases),
                                       'completedCases': len(rows), 'metrics': totals, 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    print(totals)


if __name__ == '__main__':
    asyncio.run(main(Path(sys.argv[1])))
