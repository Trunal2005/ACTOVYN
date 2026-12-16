from io import BytesIO
import json
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock
import wave

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app import speech
from app.meeting_analysis import Finding, validate
from app.speech import SpeechError, inspect_audio, transcribe


def wave_bytes(rate=16000, sample=b'\0\0'):
    buffer = BytesIO()
    with wave.open(buffer,'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(sample*rate)
    return buffer.getvalue()


def test_pcm_validation_and_silent_bypass():
    audio = wave_bytes()
    assert inspect_audio(audio) == (1000,True)
    assert transcribe(audio,'en',Event())[0] == []
    with pytest.raises(SpeechError):
        inspect_audio(b'invalid')
    with pytest.raises(SpeechError):
        inspect_audio(wave_bytes(8000))


@pytest.mark.parametrize('language', ['auto', 'en', 'hi'])
def test_whisper_language_mapping(tmp_path, monkeypatch, language):
    monkeypatch.setattr(speech, 'runtime', lambda: (tmp_path/'whisper.exe', tmp_path/'model.bin'))
    def spawn(args, **kwargs):
        assert args[args.index('-l')+1] == language
        assert '-tr' not in args and '--translate' not in args and '-ng' in args
        Path(args[args.index('-of')+1]).with_suffix('.json').write_text(json.dumps({
            'result': {'language': 'hi'}, 'transcription': [{'text': 'नमस्ते', 'offsets': {'from': 20, 'to': 900}}]
        }), encoding='utf-8')
        process = MagicMock(returncode=0)
        process.__enter__.return_value = process
        process.poll.return_value = 0
        return process
    monkeypatch.setattr(speech.subprocess, 'Popen', spawn)
    segments, reported, *_ = transcribe(wave_bytes(sample=b'\xff\x01'), language, Event(), use_vad=False)
    assert segments[0]['text'] == 'नमस्ते' and reported == 'hi'
    with pytest.raises(SpeechError, match='Select'):
        transcribe(wave_bytes(), '--translate', Event())


def test_evidence_and_fields_require_actual_quote():
    available = {'L1':{'id':'stored','text':'Please send the invoice. Maya Patel will check the ledger by Friday. We could change the tools.'}}
    item = validate(Finding(kind='action',reference='L1',quote='Please send the invoice.',owner='Maya Patel',deadline='Friday'),available)
    assert item['owner'] is None and item['deadline'] is None
    assert validate(Finding(kind='action',reference='L2',quote='Please send the invoice.'),available) is None
    assert validate(Finding(kind='action',reference='L1',quote='We assigned the invoice.'),available) is None
    matching = validate(Finding(kind='action',reference='L1',quote='Maya Patel will check the ledger by Friday.',owner='Maya Patel',deadline='Friday'),available)
    assert matching['owner']=='Maya Patel' and matching['deadline']=='Friday'
    assert validate(Finding(kind='decision',reference='L1',quote='We could change the tools.'),available)['kind']=='proposal'


def test_meeting_version_scope_memory_association_and_deletion(tmp_path,monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    async def fake_findings(chunks):
        return [{'kind':'action','quote':chunks[0]['text'],'evidence_id':chunks[0]['id'],'owner':None,'deadline':None}],False,0
    monkeypatch.setattr('app.meetings.extract_findings',fake_findings)
    root='/api/v1'
    with TestClient(app,base_url='http://127.0.0.1') as client:
        created=client.post(root+'/meetings/transcript?collection=personal',json={'title':'Review','text':'[00:03] Maya: Please send the invoice.'})
        assert created.status_code==201,created.text
        meeting_id=created.json()['id']
        path=f'{root}/meetings/{meeting_id}'
        scope='?collection=personal'
        initial=client.get(path+scope).json()
        assert initial['segments'][0]['start_ms']==3000 and initial['segments'][0]['speaker']=='Maya'
        assert client.get(path+'?collection=another').status_code==404
        assert client.get(root+'/memory'+scope).json()[0]['kind']=='meeting'
        assert client.post(path+'/analyze'+scope).status_code==200
        findings=client.get(path+scope).json()['findings']
        action=path+f"/actions/{findings[0]['id']}"
        evidence=root+f"/knowledge/evidence/{findings[0]['evidence_id']}"+scope
        assert client.get(evidence).json()['excerpt']=='Please send the invoice.'
        repo=client.post(root+'/repositories',json={'name':'Review fixture','files':{'ledger.py':'def invoice():\n    return 2\n'}}).json()
        link={'repo':repo['id'],'snapshot':repo['snapshot'],'path':'ledger.py','symbol':'invoice'}
        assert client.put(action+'/association'+scope,json=link).status_code==409
        assert client.patch(action+scope,json={'title':'Send invoice','review':'approved'}).status_code==200
        assert client.put(action+'/association'+scope,json={**link,'symbol':'unknown'}).status_code==404
        draft=client.put(action+'/association'+scope,json=link).json()['draft']
        assert 'ledger.py:1' in draft
        assert client.put(action+'/draft'+scope,json={'text':'Revised local draft'}).status_code==200
        correction={'version':1,'segments':[{'text':'Please send the updated invoice.','speaker':'Maya','start_ms':3000}]}
        assert client.put(path+'/transcript'+scope,json=correction).json()['version']==2
        assert client.put(path+'/transcript'+scope,json=correction).status_code==409
        assert client.get(evidence).status_code==200
    with TestClient(app,base_url='http://127.0.0.1') as client:
        assert client.get(path+scope+'&version=1').json()['findings'][0]['draft']=='Revised local draft'
        audio=client.post(root+'/meetings/audio?collection=personal&title=Audio',content=wave_bytes(),headers={'Content-Type':'audio/wav'}).json()
        track=client.get(f"{root}/meetings/{audio['id']}/audio"+scope,headers={'Range':'bytes=0-3'})
        assert track.status_code==206 and track.content==b'RIFF'
        assert client.delete(path+scope).status_code==204
        assert client.get(evidence).status_code==404
        assert client.get(f"{root}/repositories/{repo['id']}/{repo['snapshot']}/graph").status_code==200


def test_audio_revision_review_and_retry_guard(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR', str(tmp_path/'knowledge'))
    monkeypatch.setattr('app.meetings.runtime', lambda: True)
    monkeypatch.setattr(speech, 'vad_path', lambda: tmp_path/'test-vad.bin')
    calls = []
    def transcription(raw, language, stopped, *, configuration):
        calls.append(language)
        assert configuration.language == language
        return [{'text': f'Please send the invoice ({language}).', 'start_ms': 210, 'end_ms': 900}], 'hi' if language == 'hi' else 'en', 1000, None
    async def findings(chunks):
        return [{'kind': 'action', 'quote': chunks[0]['text'], 'evidence_id': chunks[0]['id'], 'owner': None, 'deadline': None}], False, 0
    monkeypatch.setattr('app.meetings.transcribe', transcription)
    monkeypatch.setattr('app.meetings.extract_findings', findings)
    api = '/api/v1'
    scope = '?collection=personal'
    with TestClient(app, base_url='http://127.0.0.1') as client:
        created = client.post(f'{api}/meetings/audio{scope}&title=Audio&language=en', content=wave_bytes(), headers={'Content-Type': 'audio/wav'})
        assert created.status_code == 201
        path = f'{api}/meetings/{created.json()["id"]}'
        review = path+'/transcript/review'+scope
        assert client.post(path+'/transcribe'+scope+'&language=hinglish').status_code == 422
        assert client.post(path+'/transcribe'+scope).json()['version'] == 1
        assert client.post(path+'/analyze'+scope).status_code == 200
        initial = client.get(path+scope).json()
        assert initial['reviewed_at'] is None and initial['speech_config']['language'] == 'en'
        assert initial['speech_config']['translate'] is False and initial['speech_config']['vad']['padding_ms'] == 180
        finding = initial['findings'][0]
        evidence = api+'/knowledge/evidence/'+finding['evidence_id']+scope
        action = path+'/actions/'+finding['id']
        approval = {'title': 'Send invoice', 'review': 'approved'}
        repo = client.post(api+'/repositories', json={'name': 'Fixture', 'files': {'ledger.py': 'invoice = 1'}}).json()
        link = {'repo': repo['id'], 'snapshot': repo['snapshot'], 'path': 'ledger.py'}
        assert client.patch(action+scope, json=approval).status_code == 409
        assert client.put(action+'/association'+scope, json=link).status_code == 409
        assert client.put(action+'/draft'+scope, json={'text': 'Bypass'}).status_code == 409
        assert client.post(review, json={'version': 1}).json()['reviewed_at']
        assert client.put(action+'/draft'+scope, json={'text': 'Still proposed'}).status_code == 409
        assert client.patch(action+scope, json=approval).status_code == 200
        assert client.put(action+'/association'+scope, json=link).status_code == 200
        assert client.put(action+'/draft'+scope, json={'text': 'Approved draft'}).status_code == 200
        assert client.patch(action+scope, json={**approval, 'review': 'needs_review'}).status_code == 200
        assert client.put(action+'/draft'+scope, json={'text': 'Revoked'}).status_code == 409
        assert client.patch(action+scope, json=approval).status_code == 200
        corrected = client.put(path+'/transcript'+scope, json={'version': 1, 'segments': [
            {'text': 'Please mail the invoice.', 'start_ms': 210, 'end_ms': 900}]})
        assert corrected.json()['version'] == 2
        current = client.get(path+scope).json()
        assert current['reviewed_at'] is None and current['speech_config'] == initial['speech_config']
        assert client.post(review, json={'version': 1}).status_code == 409
        for operation, suffix, payload in [(client.patch, '', approval), (client.put, '/association', link),
                                           (client.put, '/draft', {'text': 'Stale'})]:
            assert operation(action+suffix+scope, json=payload).status_code == 404
        assert client.post(path+'/transcribe'+scope+'&language=hi').json()['version'] == 3
        latest = client.get(path+scope).json()
        assert calls == ['en', 'hi'] and latest['reviewed_at'] is None
        assert latest['speech_config']['language'] == latest['speech_config']['reported_language'] == 'hi'
        assert latest['speech_config']['vad']['padding_ms'] == 350
        historical = client.get(path+scope+'&version=1').json()
        assert historical['reviewed_at'] and historical['speech_config'] == initial['speech_config']
        assert historical['findings'][0]['draft'] == 'Approved draft'
        location = client.get(evidence).json()['location']
        assert location['start_ms'] == 210 and location['end_ms'] == 900 and location['transcript_version'] == 1


def test_legacy_audio_approval_requires_new_review(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR', str(tmp_path/'knowledge'))
    api = '/api/v1'
    scope = '?collection=personal'
    with TestClient(app, base_url='http://127.0.0.1') as client:
        created = client.post(api+'/meetings/transcript'+scope, json={'title': 'Legacy', 'text': 'Please send the invoice.'}).json()
        identifier = created['id']
        path = f'{api}/meetings/{identifier}'
        with app.state.knowledge.connect(write=True) as db:
            db.execute("UPDATE meetings SET mode='audio' WHERE id=?", (identifier,))
            evidence = db.execute('SELECT id FROM chunks').fetchone()[0]
            db.execute("""INSERT INTO meeting_findings (id,meeting,version,kind,title,quote,evidence_id,review,draft)
                          VALUES ('legacy',?,1,'action','Invoice','Please send the invoice.',?,'approved','Legacy draft')""",
                       (identifier,evidence))
            db.execute('ALTER TABLE meeting_versions DROP COLUMN speech_config')
            db.execute('ALTER TABLE meeting_versions DROP COLUMN reviewed_at')
            db.execute('DROP TABLE agent_events')
            db.execute('DROP TABLE agent_steps')
            db.execute('DROP TABLE agent_approvals')
            db.execute('DROP TABLE agent_runs')
            db.execute('ALTER TABLE meeting_findings DROP COLUMN approval_revision')
            db.execute('PRAGMA user_version=6')
    with TestClient(app, base_url='http://127.0.0.1') as client:
        detail = client.get(path+scope).json()
        assert detail['speech_config'] is None and detail['reviewed_at'] is None
        assert detail['findings'][0]['review'] == 'needs_review'
        assert detail['findings'][0]['draft'] == 'Legacy draft'
        assert client.put(path+'/actions/legacy/draft'+scope, json={'text': 'Bypass'}).status_code == 409
        assert client.get(api+'/knowledge/evidence/'+evidence+scope).status_code == 200
