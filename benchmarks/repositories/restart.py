"""Prove source and graph retrieval after an isolated HTTP backend process restart."""
import socket
from tempfile import TemporaryDirectory

import httpx

from benchmarks.knowledge.scripts.check_restart import backend
from benchmarks.repositories.run import FILES


def main():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        port = listener.getsockname()[1]
    with TemporaryDirectory(prefix='actovyn-repo-restart-') as storage, httpx.Client(
        base_url=f'http://127.0.0.1:{port}/api/v1',trust_env=False,timeout=6
    ) as client:
        with backend(client,port,storage):
            result = client.post('/repositories',json={'name':'Restart fixture','files':FILES})
            result.raise_for_status()
            repo, snapshot = (result.json()[key] for key in ('id','snapshot'))
            scope = f'/repositories/{repo}/{snapshot}'
            expected = client.get(scope+'/graph').json()
        with backend(client,port,storage):
            assert client.get(scope+'/graph').json() == expected
            assert client.get(scope+'/source',params={'path':'ledger.py'}).json()['content'] == FILES['ledger.py']
            assert client.delete(f'/repositories/{repo}',params={'confirm':repo}).status_code == 204
            assert client.get(scope+'/graph').status_code == 404
    print('Repository snapshot source and graph survived a full backend restart.')


if __name__ == '__main__':
    main()
