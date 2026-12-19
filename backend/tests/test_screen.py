"""OCR geometry, provenance, scoped sessions, and guarded routing."""

from io import BytesIO
from threading import Event

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import screencoach
from app.intent_routing import external_effect, route_instruction
from app.knowledge.extract import extract
from app.knowledge.indexing import chunk_blocks
from app.main import app
from app.ocr import Frame, OcrError, Region, readiness, recognize
from test_agent import HEADERS as AGENT_HEADERS, RUNS, client, context, draft, wait

API = '/api/v1/screencoach'
HEADERS = {'X-Actovyn-Screen':'1'}


@pytest.mark.parametrize(('instruction','outcome','workflow'),[
    ('Draft a local issue for this meeting action, but do not publish to GitHub.','supported','meeting.issue_draft'),
    ('Selected meeting action ke liye ek local issue draft bana do.','supported','meeting.issue_draft'),
    ('Create a draft and then publish to GitHub.','unsupported',None),
    ('Run a PowerShell command for this issue.','unsupported',None),
    ('Can you handle the next step?','clarification',None),
    ('Save the finding to memory then trace direct importers.','clarification',None),
])
def test_routing_effects_and_negation(instruction,outcome,workflow):
    decision = route_instruction(instruction)
    assert (decision.outcome,decision.workflow)==(outcome,workflow)
    assert external_effect(instruction)==(outcome=='unsupported')


def test_screen_session_is_scoped_and_tied_to_current_frame(tmp_path,monkeypatch):
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR',str(tmp_path/'knowledge'))
    monkeypatch.setattr(screencoach,'readiness',lambda: type('Ready',(),{'ready':True})())
    ids = iter(['a'*32,'b'*32])
    monkeypatch.setattr(screencoach,'recognize',lambda data,lang,stop: Frame(id=next(ids),width=320,height=210,
                        language=lang,regions=[Region(id='R1',text='Error: Connection timeout',x=15,y=20,width=200,height=24,confidence=93)],elapsed_ms=1))
    with TestClient(app,base_url='http://127.0.0.1') as client:
        assert client.post(API+'/sessions').status_code==403
        assert client.post(API+'/sessions',headers=HEADERS | {'Origin':'https://outside.example'}).status_code==403
        identifier = client.post(API+'/sessions',headers=HEADERS).json()['id']
        path = API+'/sessions/'+identifier
        for expected in ('a'*32,'b'*32):
            assert client.post(path+'/frames',headers=HEADERS,content=b'fixture').json()['id']==expected
        assert client.post(path+'/ask',headers=HEADERS,json={'frame_id':'a'*32,'question':'Explain timeout.'}).status_code==409
        answer = client.post(path+'/ask',headers=HEADERS,json={'frame_id':'b'*32,'question':'Where is the salary record?'}).json()
        assert answer['references']==[] and answer['model'] is None
        assert client.get(path+'/evidence',headers=HEADERS).json()['id']=='b'*32
        assert client.delete(path,headers=HEADERS).status_code==204
        assert client.get(path+'/evidence',headers=HEADERS).status_code==404


@pytest.mark.skipif(not readiness().pdf,reason='Provision the local OCR provider for the native PDF test.')
def test_native_scanned_pdf_preserves_page_box_and_provenance(tmp_path):
    image = Image.new('RGB',(650,200),'white')
    ImageDraw.Draw(image).text((30,55),'Daily Dispatch Tuesday',fill='black',font_size=45)
    pdf = tmp_path/'scan.pdf'
    image.save(pdf,format='PDF')
    extracted = extract(pdf,'pdf')
    assert extracted['page_count']==1
    items = list(chunk_blocks(extracted['blocks']))
    assert any(loc['page']==1 and loc['method']=='tesseract' and loc['box'] and 'Dispatch' in text
               for loc,text in items)


@pytest.mark.skipif(not readiness().ready,reason='Provision the native OCR provider.')
def test_native_ocr_cancellation_releases_worker_lock():
    png=BytesIO()
    Image.new('RGB',(240,160),'white').save(png,format='PNG')
    stopped=Event()
    stopped.set()
    with pytest.raises(OcrError,match='cancelled'):
        recognize(png.getvalue(),'eng',stopped)
    assert not readiness().busy
    assert recognize(png.getvalue(),'eng').regions==[]


def test_actual_agent_endpoint_blocks_mixed_effect_and_keeps_legitimate_local_preview(client,context):
    mixed=client.post(RUNS,headers=AGENT_HEADERS,json={
        'instruction':'Draft a local issue from this task and then publish it to GitHub.','context':context,
    }).json()
    assert mixed['status']=='failed' and mixed['preview'] is None
    local=client.post(RUNS,headers=AGENT_HEADERS,json={
        'instruction':'Draft a local issue from this task, but do not publish it to GitHub.','context':context,
    }).json()
    run=wait(client,local['id'])
    assert run['status']=='awaiting_approval' and draft(client,context) is None
    assert client.post(f'{RUNS}/{run["id"]}/cancel',headers=AGENT_HEADERS).json()['status']=='cancelled'


@pytest.mark.skipif(not readiness().pdf, reason='Provision local PDF OCR.')
def test_pdf_ocr_waits_for_contending_worker(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep
    from app.ocr import resource

    image = Image.new('RGB', (650, 200), 'white')
    ImageDraw.Draw(image).text((30, 55), 'Daily Dispatch Tuesday', fill='black', font_size=45)
    pdf = tmp_path / 'scan.pdf'
    image.save(pdf, format='PDF')
    with ThreadPoolExecutor(max_workers=1) as executor:
        with resource():
            future = executor.submit(extract, pdf, 'pdf')
            sleep(.35)
        extracted = future.result(timeout=10)
    assert extracted['page_report'][0]['status'] == 'ocr'
    assert any('Dispatch' in text for _, text in extracted['blocks'])


def test_ocr_timeout_category_is_preserved(tmp_path, monkeypatch):
    from app import ocr

    image = Image.new('RGB', (650, 200), 'white')
    ImageDraw.Draw(image).text((30, 55), 'Daily Dispatch Tuesday', fill='black', font_size=45)
    pdf = tmp_path / 'scan.pdf'
    image.save(pdf, format='PDF')
    monkeypatch.setattr(ocr, 'readiness', lambda: ocr.OcrStatus(
        ready=True, engine='Tesseract', languages=['eng'], pdf=True, busy=False))
    def timeout(*args, **kwargs):
        raise OcrError('OCR expired.', category='timeout')
    monkeypatch.setattr(ocr, 'recognize', timeout)
    result = extract(pdf, 'pdf')
    assert result['page_report'][0]['status'] == 'timeout'
    assert result['blocks'] == []
    assert 'timeout' in result['warnings'][0]
