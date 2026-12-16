"""Part 13 regressions for read dispatch, typed errors and verified recovery."""

import importlib.util
from pathlib import Path
import sqlite3
from contextlib import closing

import pytest

from app import assisted
from app.intent_routing import route_instruction
from app.knowledge.store import Store
from test_agent import API, HEADERS, RUNS, client
from test_part_12 import PREVIEW, repository


@pytest.mark.parametrize('instruction', [
    'Permit PDF ka summary do, exact citations ke saath.',
    'चुनी हुई पुस्तिका के रखरखाव नियम दिखाइए।',
])
def test_frozen_document_requests_preserve_hybrid_without_classifier(client, monkeypatch, instruction):
    assert route_instruction(instruction).workflow == 'documents.evidence_brief'
    with client.app.state.knowledge.connect(write=True) as db:
        db.execute("""INSERT INTO sources(id,collection_id,family,kind,name,digest,bytes,status)
                    VALUES ('sample','personal','sample','txt','Manual','test',0,'ready')""")

    def no_classifier(*_):
        pytest.fail('An already supported and bound hybrid read should skip AIR.')

    monkeypatch.setattr(assisted, 'predict', no_classifier)
    result = client.post(PREVIEW, headers=HEADERS, json={
        'instruction': instruction,
        'context': {'workflow': 'documents.evidence_brief', 'collection': 'personal', 'sources': ['sample']},
    })
    assert result.status_code == 200, result.text
    assert result.json()['decision_source'] == 'hybrid'


def test_typed_assisted_outcomes(client):
    context = repository(client)

    def preview(instruction, selected):
        return client.post(PREVIEW, headers=HEADERS, json={'instruction': instruction, 'context': selected})

    missing = preview('Trace the selected file dependencies.', context | {'snapshot': None})
    assert missing.status_code == 422
    assert missing.json()['detail']['outcome'] == 'missing_context'
    assert missing.json()['detail']['fields'] == ['snapshot']
    bad_scope = preview('Trace the selected file dependencies.', context | {'snapshot': 'unknown'})
    assert bad_scope.status_code == 404
    assert bad_scope.json()['detail']['outcome'] == 'invalid_context'
    assert preview('Push these files to GitHub.',context).json()['detail']['outcome'] == 'unsupported'
    assert preview('Trace static imports. Do not push the changes to GitHub.',context).json()['decision_source'] == 'hybrid'
    assert not client.get(RUNS).json()


def test_recovery_preserves_original_document_from_wal_and_refuses_overwrite(tmp_path, client):
    file = Path(__file__).resolve().parents[2] / 'scripts' / 'recover_knowledge.py'
    spec = importlib.util.spec_from_file_location('recover_knowledge', file)
    recovery = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recovery)
    store = client.app.state.knowledge
    sample = b'The sample intake closes at 16:00.'
    response = client.post(API+'/documents/upload?collection=personal&filename=example.txt',
                           headers={'Content-Type':'application/octet-stream'}, content=sample)
    assert response.is_success, response.text
    original = response.json()['source']['id']
    backup, restore = tmp_path/'backup', tmp_path/'restored'
    with closing(sqlite3.connect(store.root/'knowledge.sqlite3')) as connection:
        assert connection.execute('PRAGMA journal_mode').fetchone()[0] == 'wal'
        assert recovery.copy_snapshot(store.root, backup)['originals'] == 1
    recovery.copy_snapshot(backup, restore, restore=True)
    restored = Store(restore)
    restored.initialize()
    assert restored.original(original).read_bytes() == sample
    with restored.connect() as db:
        assert db.execute('SELECT collection_id FROM sources WHERE id=?', (original,)).fetchone()[0] == 'personal'
    with pytest.raises(FileExistsError):
        recovery.copy_snapshot(backup, restore, restore=True)
