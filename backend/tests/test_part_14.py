"""Verify bundled research fallback and the local publication scanner."""
from pathlib import Path
import runpy

from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_public_research_without_operational_records(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'store'))
    with TestClient(app,base_url='http://127.0.0.1') as client:
        response=client.get('/api/v1/agent/research')
    assert response.status_code==200
    part=response.json()['part_12']
    assert part['reads']['verified_reads']=={'hybrid':17,'assisted':19}
    assert 'rows' not in part['reads'] and 'rows' not in part['planner']


def test_publication_audit_reports_categories_without_values():
    audit=runpy.run_path(str(ROOT/'scripts/audit_publication.py'))['inspect']
    marker=('gh'+'p_'+'0'*36).encode()
    assert audit('docs/example.md',marker)==['GitHub token']
    assert audit('test-output/local.json',b'{}')==['private path']
    assert audit('.env.example',b'# no secrets')==[]


def test_production_port_accepts_only_configured_origin(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'store'))
    monkeypatch.setattr(app.state,'production_origins',{'http://127.0.0.1:8013'},raising=False)
    with TestClient(app,base_url='http://127.0.0.1:8013') as client:
        endpoint='/api/v1/agent/route'
        payload={'instruction':'Push these changes to GitHub.'}
        headers={'X-Actovyn-Agent':'1'}
        assert client.post(endpoint,json=payload,headers=headers|{'Origin':'http://127.0.0.1:8013'}).status_code==200
        for origin in ('http://127.0.0.1:8000','https://example.invalid'):
            assert client.post(endpoint,json=payload,headers=headers|{'Origin':origin}).status_code==403
