"""Measure and verify an original static fixture through the loopback API."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx

OUTPUT = Path(__file__).resolve().parents[2] / 'test-output' / 'part-04' / 'benchmarks'
FILES = {'ledger.py':'from billing import fee\n\ndef total(cost):\n    return cost + fee()\n',
         'billing.py':'def fee():\n    return 12\n',
         'util.py':'import json\n'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--public', help='Optional explicitly authorized public GitHub repository URL.')
    arguments = parser.parse_args()
    stats = {}
    with httpx.Client(base_url='http://127.0.0.1:8000',trust_env=False,timeout=65) as client:
        def operation(label, method, path, **kwargs):
            begin = perf_counter()
            response = client.request(method,'/api/v1/repositories'+path,**kwargs)
            stats[label] = {'ms':round((perf_counter()-begin)*1000,1),'status':response.status_code}
            response.raise_for_status()
            return response.json() if response.content else None

        repo = None
        try:
            payload = {'name': 'Part 04 benchmark', **({'url':arguments.public} if arguments.public else {'files':FILES})}
            result = operation('import','POST','',json=payload)
            repo = result['id']
            scope = f"/{repo}/{result['snapshot']}"
            graph = operation('graph','GET',scope+'/graph')
            stats['files'] = len(graph['files'])
            if arguments.public:
                assert graph['commit_sha'] and graph['files']
                activity = operation('explicit_metadata_sync','POST',f'/{repo}/sync')
                assert operation('cached_metadata','GET',f'/{repo}/metadata') == activity
                stats['metadata_counts'] = {key:len(value) for key,value in activity.items()}
            else:
                assert [(edge['source'],edge['target'],edge['line']) for edge in graph['edges']] == [('ledger.py','billing.py',1)]
                assert {symbol['name'] for symbol in graph['symbols']} == {'fee','total'}
                exact = operation('symbol','POST',scope+'/search',json={'query':'fee'})
                assert exact['strategy'] == 'direct' and exact['symbols'][0]['path'] == 'billing.py'
                embedded = operation('embed','POST',scope+'/embed')
                stats['embedded_passages'] = embedded['indexed']
                lexical = operation('keyword','POST',scope+'/search',json={'query':'return cost','strategy':'keyword'})
                assert lexical['evidence'][0]['display_name'] == 'ledger.py'
                semantic = operation('semantic','POST',scope+'/search',json={'query':'calculate cost fee','strategy':'semantic'})
                stats['semantic_used'] = semantic['strategy']
                stats['semantic_ranked'] = [item['display_name'] for item in semantic['evidence']]
            stats['outcome'] = 'passed'
        finally:
            if repo:
                operation('delete','DELETE',f'/{repo}',params={'confirm':repo})
            OUTPUT.mkdir(parents=True,exist_ok=True)
            file = OUTPUT / f"repository-{'public' if arguments.public else 'local'}-{uuid4().hex[:8]}.json"
            file.write_text(json.dumps(stats,indent=2),encoding='utf-8')
            print(file,stats)


if __name__ == '__main__':
    main()
