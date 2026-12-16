from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.knowledge.reliability import requirement, route
from app.knowledge.indexing import DIMENSIONS, EMBED_DIGEST, EMBED_MODEL
from app.main import app
from app.repository_analysis import analyze, github_identity


@pytest.mark.parametrize('question,excerpt', [
    ('Who approved the Zephyr intake schedule?', 'The media intake window opens at 9:15 AM each weekday.'),
    ('Who chaired the Banyan design critique?', 'No chair has been assigned.'),
    ('What is the reimbursement ceiling for Garnet travel?', 'All archival snapshots are copied every Tuesday morning.'),
])
def test_known_irrelevant_quotes(question, excerpt):
    assert not requirement(question).accepts(excerpt)
    assert route(question) == 'keyword'


@pytest.mark.parametrize('url', ['http://github.com/a/b','https://github.com.evil.test/a/b',
                                  'https://u@github.com/a/b','https://github.com/a/b?redirect=1','file:///a'])
def test_remote_allowlist(url):
    with pytest.raises(ValueError):
        github_identity(url)


def test_reliability_preserves_explicit_support():
    assert requirement('Who approved the schedule?').accepts('Aarav Rao approved the schedule.')
    assert requirement('What is the reimbursement cap?').accepts('Travel reimbursement is capped at ₹900.')
    assert route('compare the available design options') == 'hybrid'
    assert route('Where is `src/game.py`?') == 'keyword'
    assert not requirement('What is the Spruce travel reimbursement cap?').contextual('Maple reimbursement is ₹900.')


def test_resolved_cycle_and_external_import():
    graph = analyze({'a.py':'import b\nimport unknown_library\n','b.py':'import a\n'})
    assert graph['cycles'] == [['a.py','b.py']]
    assert graph['unresolved'][0]['target'] == 'unknown_library'


def test_mixed_ast_and_refresh_reuses_parser_facts(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    files={'api/main.py':'def create_order():\n    return 1\n','ui/Panel.tsx':'import { store } from "./state.js";\nexport const Panel = () => <div>{store}</div>;\n',
           'ui/state.ts':'export const store = 42;\n','ui/legacy.jsx':'export function Old(){ return <span /> }\n'}
    with TestClient(app,base_url='http://127.0.0.1') as client:
        root='/api/v1/repositories'
        first=client.post(root,json={'name':'Mixed','files':files}).json()
        initial=f"{root}/{first['id']}/{first['snapshot']}"
        graph=client.get(initial+'/graph').json()
        assert {'Panel','store','Old','create_order'} <= {item['name'] for item in graph['symbols']}
        assert graph['edges'][0]['line']==1 and graph['edges'][0]['target']=='ui/state.ts'
        with app.state.knowledge.connect(write=True) as db:
            original_chunk=db.execute('SELECT c.id FROM chunks c JOIN sources s ON s.id=c.source_id WHERE s.collection_id=? AND s.name=? ORDER BY c.ordinal LIMIT 1',
                                      (first['snapshot'],'ui/state.ts')).fetchone()[0]
            db.execute('INSERT INTO vectors VALUES (?,?,?,?,?)',(original_chunk,EMBED_MODEL,EMBED_DIGEST,DIMENSIONS,bytes(4*DIMENSIONS)))
        files['ui/Panel.tsx']='import { Old } from "./legacy";\nexport const Panel = () => <Old />;\n'
        second=client.post(root,params={'repo':first['id']},json={'name':'Mixed','files':files}).json()
        assert second['reused_parser_files']==3
        assert second['reused_vectors']==1
        assert client.get(f"{root}/{first['id']}/{second['snapshot']}/graph").json()['edges'][0]['target']=='ui/legacy.jsx'
        assert client.get(initial+'/graph').json()['edges']==graph['edges']


def test_public_metadata_requires_explicit_sync_and_caches_results(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    monkeypatch.setattr('app.repositories.public_repository',lambda url,ref: ({'main.py':'import math'},'f'*40,False))
    monkeypatch.setattr('app.repositories.public_metadata',lambda url: {'commits':[],'pulls':[],
                        'issues':[{'number':2,'title':'Cache timeout','state':'closed'}]})
    with TestClient(app,base_url='http://127.0.0.1') as client:
        repo = client.post('/api/v1/repositories',json={'name':'Public fixture','url':'https://github.com/fixture/repo'}).json()['id']
        url = f'/api/v1/repositories/{repo}'
        assert client.get(url+'/metadata').json()['issues'] == []
        assert client.post(url+'/sync').json()['issues'][0]['number'] == 2
        assert client.get(url+'/metadata',params={'similar':'cache errors'}).json()['issues'][0]['number'] == 2
        assert client.get(url+'/metadata',params={'similar':'invoice'}).json()['issues'] == []


def test_snapshots_scope_graph_refresh_restart_and_delete(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    original = Path(tmp_path/'original.py')
    original.write_text('original content', encoding='utf-8')
    payload = {'name':'Fixture','files':{
        'pkg/main.py':'from .helper import subtotal\n\ndef invoice():\n    return subtotal(2)\n',
        'pkg/helper.py':'def subtotal(amount):\n    return amount * 12\n',
        '../outside.py':'print(9)', '.env':'ignore', 'secret.py':'ignore', 'bad.py':'def broken(',
        'innocent.py':'password = "synthetic-private-value"'}}
    base = '/api/v1/repositories'
    with TestClient(app,base_url='http://127.0.0.1') as client:
        result = client.post(base,json=payload)
        assert result.status_code == 201, result.text
        repo, first = (result.json()[key] for key in ('id','snapshot'))
        scope = f'{base}/{repo}/{first}'
        graph = client.get(scope+'/graph').json()
        assert graph['parse_errors'] == ['bad.py']
        assert len(graph['files']) == 3
        assert graph['edges'][0]['target'] == 'pkg/helper.py'
        assert graph['edges'][0]['line'] == 1
        assert client.get(scope+'/source',params={'path':'pkg/helper.py'}).json()['content'] == payload['files']['pkg/helper.py']
        exact = client.post(scope+'/search',json={'query':'subtotal'}).json()
        assert exact['strategy'] == 'direct' and exact['symbols'][0]['path'] == 'pkg/helper.py'
        assert client.post(scope+'/search',json={'query':'pkg/helper.py'}).json()['symbols'][0]['kind'] == 'file'
        result = client.post(scope+'/search',json={'query':'amount','strategy':'keyword'}).json()
        evidence_id = result['evidence'][0]['evidence_id']
        assert client.get(scope+f'/evidence/{evidence_id}').json()['location']['line'] == 1
        assert client.get(f'{base}/wrong/{first}/source',params={'path':'pkg/helper.py'}).status_code == 404
        assert client.post(scope+'/ask',json={'query':'What does `missing_function` do?'}).json()['status'] == 'insufficient_evidence'
        assert client.post(base, params={'repo':repo},json=payload).json()['unchanged']
        payload['files']['pkg/helper.py'] = 'def subtotal(amount):\n    return amount * 15\n'
        second = client.post(base,params={'repo':repo},json=payload).json()['snapshot']
        assert second != first
        assert '12' in client.get(scope+'/source',params={'path':'pkg/helper.py'}).json()['content']
        assert client.delete(f'/api/v1/collections/{first}',params={'confirm':first}).status_code == 404
    with TestClient(app,base_url='http://127.0.0.1') as client:
        assert client.get(scope+'/graph').json()['edges'] == graph['edges']
        assert client.delete(f'{base}/{repo}',params={'confirm':repo}).status_code == 204
        assert client.get(scope+f'/evidence/{evidence_id}').status_code == 404
    assert original.read_text(encoding='utf-8') == 'original content'
