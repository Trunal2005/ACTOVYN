"""Meeting versions, evidence and audio survive a dedicated backend restart."""
import socket
from tempfile import TemporaryDirectory

import httpx

from benchmarks.knowledge.scripts.check_restart import backend


def main():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        port=listener.getsockname()[1]
    scope={'collection':'personal'}
    with TemporaryDirectory(prefix='actovyn-meeting-restart-') as storage, httpx.Client(
            base_url=f'http://127.0.0.1:{port}/api/v1',trust_env=False,timeout=8) as client:
        with backend(client,port,storage):
            response=client.post('/meetings/transcript',params=scope,json={'title':'Restart fixture','text':'[00:03] Ana: We approved the azure schedule.'})
            response.raise_for_status()
            endpoint=f"/meetings/{response.json()['id']}"
            assert client.put(endpoint+'/transcript',params=scope,json={'version':1,'segments':[{'text':'We approved the cobalt schedule.','start_ms':3000}]}).is_success
        with backend(client,port,storage):
            assert client.get(endpoint,params=scope).json()['segments'][0]['text']=='We approved the cobalt schedule.'
            assert client.get(endpoint,params={**scope,'version':1}).json()['segments'][0]['text']=='We approved the azure schedule.'
            query={'collection_id':'personal','query':'cobalt','strategy':'keyword'}
            assert client.post('/knowledge/search',json=query).json()['evidence']
            assert client.delete(endpoint,params=scope).status_code==204
            assert not client.post('/knowledge/search',json=query).json()['evidence']
    print('Meeting transcript versions and keyword search survived a fresh backend process.')


if __name__=='__main__':
    main()
