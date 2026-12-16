"""Seed an explicitly chosen disposable ACTOVYN demo server on loopback port 8013."""

import json

import httpx

BASE = 'http://127.0.0.1:8013'
TITLE = 'Synthetic demonstration - dispatch desk'
DOCUMENTS = {
    'dispatch-notice.txt': 'The dispatch desk closes at 16:00 on Thursday. Bring the manifest to the intake desk.',
    'dispatch-amendment.txt': 'The dispatch desk closes at 17:00 on Thursday. Keep the signed intake slip.',
}
FILES = {
    'clock.py': 'def close_time():\n    return "16:00"\n',
    'dispatch.py': 'from clock import close_time\n\ndef release_notice():\n    return close_time()\n',
}
TRANSCRIPT = ('Mina: We agreed to verify the dispatch cutoff against the revised notice. '
              'Please update the dispatch checklist before Thursday.')


def main():
    with httpx.Client(base_url=BASE, timeout=30, trust_env=False) as api:
        site = api.get('/release/status').raise_for_status().json()
        if site != {'product':'ACTOVYN','frontend':'production'}:
            raise RuntimeError('Start the isolated ACTOVYN production demo on port 8013.')

        def post(path, **kwargs):
            return api.post('/api/v1/' + path, **kwargs).raise_for_status().json()

        collections = api.get('/api/v1/collections').raise_for_status().json()
        repositories = api.get('/api/v1/repositories').raise_for_status().json()
        if repositories or any(row['id'] != 'personal' or row['source_count'] for row in collections):
            raise RuntimeError('Use a fresh demo store. Existing records were left alone.')
        collection = post('collections', json={'name':TITLE, 'description':'Synthetic sample data for the final demonstration.'})['id']
        sources = [post('documents/upload', params={'collection':collection,'filename':name},
                        headers={'Content-Type':'application/octet-stream'}, content=text.encode())['source']['id']
                   for name,text in DOCUMENTS.items()]
        repository = post('repositories', json={'name':TITLE, 'files':FILES})
        meeting = post('meetings/transcript', params={'collection':collection},
                       json={'title':TITLE, 'text':TRANSCRIPT})
        print(json.dumps({'collection':collection, 'sources':sources, 'repository':repository['id'],
                          'snapshot':repository['snapshot'], 'meeting':meeting['id'],
                          'workspace':BASE+'/workspace'}, indent=2))


if __name__ == '__main__':
    main()
