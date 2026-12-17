from contextlib import closing
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
import pytest

from app import neural_policy
from app.main import app


def test_neural_diagnostics_are_scoped_read_only(monkeypatch, tmp_path):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    with TestClient(app,base_url='http://127.0.0.1') as client:
        db=client.app.state.knowledge
        with db.connect() as handle:
            before=handle.execute('SELECT count(*) FROM agent_runs').fetchone()[0]
        status=client.get('/api/v1/neural-policy/status').json()
        assert status['ready'] and len(status['cases'])==8
        for case in status['cases']:
            result=client.get('/api/v1/neural-policy/scenario/'+case['id']).json()
            assert len(result['scores'])==6 and len(result['candidates'])==3
            assert abs(sum(item['score'] for item in result['scores'])-1)<1e-8
            if result['validation']!='eligible':
                assert result['recommendation']=='abstain'
        assert client.get('/api/v1/neural-policy/scenario/private-collection').status_code==404
        assert client.post('/api/v1/neural-policy/scenario/'+status['cases'][0]['id'],json={'write':True}).status_code==405
        with db.connect() as handle:
            assert handle.execute('SELECT count(*) FROM agent_runs').fetchone()[0]==before
            assert handle.execute('SELECT count(*) FROM agent_approvals').fetchone()[0]==0


def test_modified_neural_weights_are_rejected(tmp_path):
    for name in ('policy-manifest.json','policy-weights.json'):
        shutil.copyfile(neural_policy.REGISTRY/name,tmp_path/name)
    assert neural_policy.load(tmp_path)
    with (tmp_path/'policy-weights.json').open('ab') as file:
        file.write(b' ')
    with pytest.raises(ValueError,match='do not match'):
        neural_policy.load(tmp_path)


def test_server_gate_denies_stale_out_of_scope_or_untrusted_candidate():
    base={'current':True,'in_scope':True,'trusted':True}
    state={'observation':{'selected':True,'conflicting':False,'attempts':1,'lookup_available':True},
           'candidates':[base.copy(),base.copy(),base.copy()]}
    assert neural_policy.validate_action(state,'use-a')
    assert not neural_policy.validate_action(state,'retrieve')
    for key in base:
        state['candidates'][0]=base|{key:False}
        assert not neural_policy.validate_action(state,'use-a')
    assert not neural_policy.validate_action(state,'publish')
