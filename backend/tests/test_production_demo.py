"""Launcher-side demo isolation contracts."""
from pathlib import Path
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[2]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import serve_actovyn


def test_synthetic_mode_uses_separate_root_and_reserved_port(tmp_path, monkeypatch):
    monkeypatch.setattr(serve_actovyn, 'ROOT', tmp_path)
    assert serve_actovyn.synthetic_store(8013, False) == tmp_path/'.actovyn-run/demo-knowledge'
    with pytest.raises(ValueError, match='port 8013'):
        serve_actovyn.synthetic_store(8000, False)
    with pytest.raises(ValueError, match='beneath test-output'):
        serve_actovyn.synthetic_store(8013, True, str(tmp_path/'data/knowledge'))
    path = tmp_path/'test-output/project/isolated-knowledge'
    assert serve_actovyn.synthetic_store(8013, True, str(path)) == path


def test_demo_refuses_to_overlap_configured_personal_storage(monkeypatch, capsys):
    root = serve_actovyn.ROOT/'.actovyn-run/demo-knowledge'
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR', str(root))
    monkeypatch.setattr(sys, 'argv', ['serve_actovyn.py', '--port', '8013', '--synthetic-demo'])
    with pytest.raises(SystemExit) as result:
        serve_actovyn.main()
    assert result.value.code == 2
    assert 'overlaps the configured personal directory' in capsys.readouterr().err
