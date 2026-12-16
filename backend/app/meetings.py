"""MeetingFlow collection-scoped lifecycle and transcript evidence API."""
import asyncio
from datetime import date
import json
import re
from threading import Event
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .inference import local_write, model_slot
from .knowledge.api import need_collection
from .knowledge.indexing import BINARY_VECTOR,DIMENSIONS,EMBED_DIGEST,EMBED_MODEL,chunk_blocks,digest,embed,embedding_ready,terms
from .knowledge.retrieve import Query, answer_question
from .meeting_analysis import extract_findings
from .speech import (Language, MAX_BYTES, MAX_SECONDS, MODEL, RUNTIME_LABEL, SpeechError,
                     inspect_audio, runtime, speech_configuration, transcribe, vad_path)

router = APIRouter(prefix='/api/v1',tags=['MeetingFlow'])
local = [Depends(local_write)]
ACTIVE = ('analyzing','transcribing')
FIELDS = 'id, collection_id, title, mode, language_hint, language, status, warning, duration_ms, version, created_at'


class Segment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(min_length=1,max_length=8000)
    start_ms: int | None = Field(default=None,ge=0,le=MAX_SECONDS*1000)
    end_ms: int | None = Field(default=None,ge=0,le=MAX_SECONDS*1000)
    speaker: str | None = Field(default=None,max_length=100)
    uncertain: bool = False

    @model_validator(mode='after')
    def chronology(self):
        if not self.text.strip() or (self.end_ms is not None and (self.start_ms is None or self.end_ms <= self.start_ms)):
            raise ValueError('Segment text and timestamps are invalid.')
        return self


class Transcript(BaseModel):
    title: str = Field(min_length=1,max_length=150)
    text: str = Field(min_length=1,max_length=64000)


class Correction(BaseModel):
    version: int = Field(ge=1)
    segments: list[Segment] = Field(min_length=1,max_length=1400)


class TranscriptReview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    version: int = Field(ge=1)


class Question(BaseModel):
    query: str = Field(min_length=2,max_length=300)


class Review(BaseModel):
    review: Literal['proposed','needs_review','approved','rejected']
    title: str = Field(min_length=1,max_length=250)
    owner: str | None = Field(default=None,max_length=100)
    deadline: str | None = Field(default=None,max_length=100)


class LinkSource(BaseModel):
    repo: str = Field(max_length=40)
    snapshot: str = Field(max_length=40)
    path: str = Field(max_length=420)
    symbol: str | None = Field(default=None,max_length=150)


class Draft(BaseModel):
    text: str = Field(max_length=6000)


class MeetingRecord(BaseModel):
    id: str
    collection_id: str
    title: str
    mode: Literal['transcript','audio']
    language_hint: Language
    language: str | None
    status: str
    warning: str | None
    duration_ms: int | None
    version: int
    created_at: str


def meeting(db, collection, identifier):
    row = db.execute(f'SELECT {FIELDS} FROM meetings WHERE collection_id=? AND id=?',(collection,identifier)).fetchone()
    if not row:
        raise HTTPException(404,'Meeting not found in this collection.')
    return row


def editable(row):
    if row['status'] in ACTIVE:
        raise HTTPException(409,'Wait for the current meeting operation or cancel it.')


def parse_transcript(text):
    segments = []
    for line in text.splitlines():
        if not line.strip():
            continue
        timestamp = re.match(r'^\[(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?\]\s*',line)
        start = None
        if timestamp:
            hours, minutes, seconds, millisecond = timestamp.groups()
            if int(seconds) < 60 and (not hours or int(minutes) < 60):
                candidate = (int(hours or 0)*3600 + int(minutes)*60 + int(seconds))*1000 + int((millisecond or '').ljust(3,'0'))
                if candidate <= MAX_SECONDS*1000:
                    start = candidate
                    line = line[timestamp.end():]
        person = re.match(r'^([\w][\w .-]{0,40}):\s+',line)
        speaker = person.group(1) if person else None
        body = line[person.end():] if person else line
        if body.strip():
            segments.append(Segment(text=body,speaker=speaker,start_ms=start))
    if not segments or len(segments) > 1400:
        raise HTTPException(422,'Provide between one and 1,400 transcript segments.')
    return segments


def save_version(db, row, segments, original=None, speech=None, warning=None):
    version = row['version'] + 1
    source = uuid4().hex
    content = [item.model_dump() for item in segments]
    raw = json.dumps(content,ensure_ascii=False)
    db.execute('UPDATE sources SET current=0 WHERE family=? AND collection_id=?',(row['id'],row['collection_id']))
    db.execute('INSERT INTO sources(id,collection_id,family,version,kind,name,digest,bytes,status) VALUES (?,?,?,?,?,?,?,?,?)',
               (source,row['collection_id'],row['id'],version,'meeting',row['title'],digest(raw),len(raw.encode()),'ready'))
    db.execute('INSERT INTO meeting_versions (meeting,version,source_id,segments,original_text,speech_config) VALUES (?,?,?,?,?,?)',
               (row['id'],version,source,raw,original,json.dumps(speech) if speech else None))
    ordinal = 0
    for index,item in enumerate(segments,1):
        loc = {'line':index,'meeting_id':row['id'],'transcript_version':version}
        for field in ('start_ms','end_ms','speaker'):
            if getattr(item,field) is not None:
                loc[field] = getattr(item,field)
        if item.uncertain:
            loc['uncertain'] = 1
        for _,excerpt in chunk_blocks([(loc,item.text)]):
            db.execute('INSERT INTO chunks VALUES (?,?,?,?,?,?)',(uuid4().hex,source,ordinal,json.dumps(loc),excerpt,digest(excerpt)))
            ordinal += 1
    db.execute("UPDATE meetings SET version=?,status='ready',warning=? WHERE id=?", (version,warning,row['id']))


@router.get('/speech/status')
def speech_status():
    return {'ready':runtime() is not None,'runtime':RUNTIME_LABEL,'model':MODEL,'voice_activity_model':vad_path().name if vad_path() else None,
            'accepted_audio':'WAV PCM 16 kHz mono 16-bit','max_duration_seconds':MAX_SECONDS}


@router.get('/meetings/status')
def status(request: Request):
    return {'ready':True,'speech_ready':runtime() is not None,'busy':request.app.state.meeting_operation is not None}


@router.get('/meetings',response_model=list[MeetingRecord])
def listing(request: Request,collection: str):
    with request.app.state.knowledge.connect() as db:
        need_collection(db,collection)
        return [dict(row) for row in db.execute(f'SELECT {FIELDS} FROM meetings WHERE collection_id=? ORDER BY rowid DESC LIMIT 100',(collection,))]


@router.post('/meetings/transcript',response_model=MeetingRecord,dependencies=local,status_code=201)
def import_transcript(request: Request,collection: str,payload: Transcript):
    if len(payload.text.encode()) > 180000:
        raise HTTPException(413,'Transcript exceeds the text limit.')
    try:
        segments = parse_transcript(payload.text)
    except ValueError as exc:
        raise HTTPException(422,'Transcript contains an invalid segment.') from exc
    key = uuid4().hex
    with request.app.state.knowledge.connect(write=True) as db:
        need_collection(db,collection)
        db.execute("INSERT INTO meetings(id,collection_id,title,mode,language_hint,status) VALUES (?,?,?,'transcript','auto','ready')",
                   (key,collection,payload.title.strip() or 'Meeting transcript'))
        save_version(db,meeting(db,collection,key),segments,original=payload.text)
        return dict(meeting(db,collection,key))


@router.post('/meetings/audio',response_model=MeetingRecord,dependencies=local,status_code=201)
async def upload(request: Request,collection: str,title: str,language: Language = 'auto'):
    if not title.strip() or len(title) > 150 or request.headers.get('content-type','').split(';')[0] != 'audio/wav':
        raise HTTPException(422,'A title and a PCM WAV upload are required.')
    media = bytearray()
    async for piece in request.stream():
        if len(media) + len(piece) > MAX_BYTES:
            raise HTTPException(413,'Audio exceeds the 30-minute PCM WAV limit.')
        media.extend(piece)
    try:
        duration,_ = await asyncio.to_thread(inspect_audio,media)
    except SpeechError as exc:
        raise HTTPException(422,str(exc)) from exc
    identifier = uuid4().hex
    with request.app.state.knowledge.connect(write=True) as db:
        need_collection(db,collection)
        db.execute("INSERT INTO meetings(id,collection_id,title,mode,language_hint,status,audio,duration_ms) VALUES (?,?,?,'audio',?,'uploaded',?,?)",
                   (identifier,collection,title.strip(),language,media,duration))
        return dict(meeting(db,collection,identifier))


@router.get('/meetings/{identifier}')
def detail(request: Request,identifier: str,collection: str,version: int | None = None):
    with request.app.state.knowledge.connect() as db:
        row = meeting(db,collection,identifier)
        selected = row['version'] if version is None else version
        old = db.execute('SELECT source_id,segments,speech_config,reviewed_at FROM meeting_versions WHERE meeting=? AND version=?',
                         (identifier,selected)).fetchone()
        if version is not None and not old:
            raise HTTPException(404,'Transcript version not found.')
        findings = [dict(item) for item in db.execute('SELECT * FROM meeting_findings WHERE meeting=? AND version=? ORDER BY rowid',(identifier,selected))]
        for item in findings:
            item['normalized_deadline'] = None
            if item['deadline'] and re.fullmatch(r'\d{4}-\d\d-\d\d',item['deadline']):
                try:
                    item['normalized_deadline'] = date.fromisoformat(item['deadline']).isoformat()
                except ValueError:
                    pass
        versions = [item[0] for item in db.execute('SELECT version FROM meeting_versions WHERE meeting=? ORDER BY version DESC',(identifier,))]
        return {**dict(row),'selected_version':selected,'versions':versions,'source_id':old['source_id'] if old else None,
                'segments':json.loads(old['segments']) if old else [],'findings':findings,
                'reviewed_at':old['reviewed_at'] if old else None,
                'speech_config':json.loads(old['speech_config']) if old and old['speech_config'] else None}


@router.get('/meetings/{identifier}/audio')
def audio(request: Request,identifier: str,collection: str):
    with request.app.state.knowledge.connect() as db:
        meeting(db,collection,identifier)
        raw = db.execute('SELECT audio FROM meetings WHERE id=?',(identifier,)).fetchone()[0]
    if not raw:
        raise HTTPException(404,'Meeting has no audio.')
    headers = {'Accept-Ranges':'bytes','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
    value = request.headers.get('range')
    if value:
        match = re.fullmatch(r'bytes=(\d{1,12})-(\d{0,12})',value)
        first = int(match[1]) if match else len(raw)
        last = min(len(raw)-1,int(match[2])) if match and match[2] else len(raw)-1
        if first > last:
            return Response(status_code=416,headers={'Content-Range':f'bytes */{len(raw)}',**headers})
        return Response(raw[first:last+1],status_code=206,media_type='audio/wav',headers={'Content-Range':f'bytes {first}-{last}/{len(raw)}',**headers})
    return Response(raw,media_type='audio/wav',headers=headers)


@router.put('/meetings/{identifier}/transcript',dependencies=local)
def correct(request: Request,identifier: str,collection: str,payload: Correction):
    if sum(len(segment.text.encode()) for segment in payload.segments) > 180000:
        raise HTTPException(413,'Transcript exceeds the text limit.')
    with request.app.state.knowledge.connect(write=True) as db:
        row = meeting(db,collection,identifier)
        editable(row)
        if payload.version != row['version']:
            raise HTTPException(409,'The transcript changed. Reload before applying corrections.')
        timestamps = [segment.start_ms for segment in payload.segments if segment.start_ms is not None]
        duration = row['duration_ms'] or MAX_SECONDS * 1000
        if timestamps != sorted(timestamps) or any((segment.end_ms or segment.start_ms or 0) > duration for segment in payload.segments):
            raise HTTPException(422,'Transcript timestamps must be ordered and within the recording.')
        previous = db.execute('SELECT speech_config FROM meeting_versions WHERE meeting=? AND version=?',
                              (identifier,payload.version)).fetchone()
        speech = json.loads(previous['speech_config']) if previous and previous['speech_config'] else None
        save_version(db,row,payload.segments,speech=speech)
        return {'version':row['version']+1}


@router.post('/meetings/{identifier}/transcript/review',dependencies=local)
def mark_transcript_reviewed(request: Request,identifier: str,collection: str,payload: TranscriptReview):
    with request.app.state.knowledge.connect(write=True) as db:
        row = meeting(db,collection,identifier)
        editable(row)
        if payload.version != row['version']:
            raise HTTPException(409,'The transcript changed. Open the current version before reviewing it.')
        result = db.execute('''UPDATE meeting_versions SET reviewed_at=coalesce(reviewed_at,CURRENT_TIMESTAMP)
                               WHERE meeting=? AND version=? RETURNING reviewed_at''',(identifier,payload.version)).fetchone()
        if not result:
            raise HTTPException(404,'Transcript version not found.')
        return {'reviewed_at':result['reviewed_at']}


@router.post('/meetings/{identifier}/transcribe',dependencies=local)
async def run_transcription(request: Request,identifier: str,collection: str,language: Language | None = None):
    state = request.app.state
    if state.meeting_operation:
        raise HTTPException(409,'A meeting operation is already active.')
    if not runtime():
        raise HTTPException(503,'The verified local Whisper runtime is unavailable.')
    stopped = Event()
    with state.knowledge.connect(write=True) as db:
        row = meeting(db,collection,identifier)
        editable(row)
        raw = db.execute('SELECT audio FROM meetings WHERE id=?',(identifier,)).fetchone()[0]
        if not raw:
            raise HTTPException(422,'This meeting has no recording.')
        config = speech_configuration(language or row['language_hint'])
        db.execute("UPDATE meetings SET status='transcribing',warning=NULL WHERE id=?",(identifier,))
    state.meeting_operation = (identifier,'speech-transcribing',stopped)
    try:
        async with model_slot:
            segments,reported_language,_,warning = await asyncio.to_thread(
                transcribe,raw,config.language,stopped,configuration=config)
        with state.knowledge.connect(write=True) as db:
            latest = meeting(db,collection,identifier)
            if segments:
                save_version(db,latest,[Segment(**part) for part in segments],speech=config.metadata(reported_language),warning=warning)
                db.execute('UPDATE meetings SET language_hint=?,language=? WHERE id=?',(config.language,reported_language,identifier))
            else:
                db.execute("UPDATE meetings SET status='no_speech',warning=? WHERE id=?",(warning,identifier))
            return dict(meeting(db,collection,identifier))
    except (SpeechError,OSError,ValueError,KeyError) as exc:
        with state.knowledge.connect(write=True) as db:
            reason = str(exc) if isinstance(exc,SpeechError) else 'Local speech execution failed.'
            db.execute('UPDATE meetings SET status=?,warning=? WHERE id=?',('cancelled' if stopped.is_set() else 'failed',reason,identifier))
        raise HTTPException(422,reason) from exc
    finally:
        stopped.set()
        state.meeting_operation = None


@router.post('/meetings/{identifier}/cancel',dependencies=local)
def cancel(request: Request,identifier: str,collection: str):
    with request.app.state.knowledge.connect() as db:
        meeting(db,collection,identifier)
    active = request.app.state.meeting_operation
    if not active or active[:2] != (identifier,'speech-transcribing'):
        raise HTTPException(409,'There is no active local transcription to cancel.')
    active[2].set()
    return {'cancelling':True}


@router.post('/meetings/{identifier}/analyze',dependencies=local)
async def analyze(request: Request,identifier: str,collection: str):
    state = request.app.state
    if state.meeting_operation:
        raise HTTPException(409,'A meeting operation is already active.')
    with state.knowledge.connect(write=True) as db:
        row = meeting(db,collection,identifier)
        editable(row)
        chunks = db.execute('''SELECT c.id,c.text FROM chunks c JOIN meeting_versions v ON c.source_id=v.source_id
                              WHERE v.meeting=? AND v.version=? ORDER BY c.ordinal LIMIT 2000''',(identifier,row['version'])).fetchall()
        if not chunks:
            raise HTTPException(422,'A transcript is required before analysis.')
        db.execute("UPDATE meetings SET status='analyzing' WHERE id=?",(identifier,))
    state.meeting_operation = (identifier,'meeting-analysis',None)
    try:
        async with asyncio.timeout(180):
            findings,limited,excluded = await extract_findings(chunks)
        warning = 'Analysis covered a bounded transcript prefix.' if limited else None
        if excluded:
            warning = ((warning + ' ') if warning else '') + f'{excluded} instruction-like passages were excluded.'
        with state.knowledge.connect(write=True) as db:
            for item in findings:
                duplicate = db.execute('SELECT 1 FROM meeting_findings WHERE meeting=? AND version=? AND kind=? AND quote=?',
                                       (identifier,row['version'],item['kind'],item['quote'])).fetchone()
                if not duplicate:
                    db.execute('INSERT INTO meeting_findings(id,meeting,version,kind,title,quote,evidence_id,owner,deadline) VALUES (?,?,?,?,?,?,?,?,?)',
                               (uuid4().hex,identifier,row['version'],item['kind'],item['quote'][:250],item['quote'],item['evidence_id'],item['owner'],item['deadline']))
            db.execute("UPDATE meetings SET status='ready',warning=? WHERE id=?",(warning,identifier))
            return {'findings':len(findings),'warning':warning}
    except (httpx.HTTPError,ValueError,KeyError,TimeoutError) as exc:
        with state.knowledge.connect(write=True) as db:
            db.execute("UPDATE meetings SET status='failed',warning='Local meeting analysis failed. You can retry.' WHERE id=?",(identifier,))
        raise HTTPException(503,'Local analysis failed. The transcript remains available.') from exc
    finally:
        state.meeting_operation = None


@router.post('/meetings/{identifier}/ask',dependencies=local)
async def ask(request: Request,identifier: str,collection: str,payload: Question):
    state = request.app.state
    with state.knowledge.connect() as db:
        row = meeting(db,collection,identifier)
        item = db.execute('SELECT source_id FROM meeting_versions WHERE meeting=? AND version=?',(identifier,row['version'])).fetchone()
        if not item:
            raise HTTPException(422,'This meeting has no transcript.')
    if state.questions:
        raise HTTPException(409,'A knowledge question is already active.')
    try:
        query = Query(collection_id=collection,source_ids=[item[0]],query=payload.query)
    except ValueError as exc:
        raise HTTPException(422,'Enter a supported meeting question.') from exc
    state.questions += 1
    try:
        return await answer_question(state.knowledge,query)
    finally:
        state.questions -= 1


@router.post('/meetings/{identifier}/embed',dependencies=local)
async def embed_transcript(request: Request,identifier: str,collection: str):
    state = request.app.state
    if state.meeting_operation:
        raise HTTPException(409,'A meeting operation is already active.')
    with state.knowledge.connect() as db:
        row = meeting(db,collection,identifier)
        pending = db.execute('''SELECT c.id,c.text FROM chunks c JOIN meeting_versions mv ON mv.source_id=c.source_id
                                LEFT JOIN vectors v ON v.chunk_id=c.id WHERE mv.meeting=? AND mv.version=?
                                AND v.chunk_id IS NULL ORDER BY c.ordinal LIMIT 24''',(identifier,row['version'])).fetchall()
    state.meeting_operation = (identifier,'meeting-embedding',None)
    try:
        if not await embedding_ready():
            raise HTTPException(503,'The local embedding model is unavailable.')
        for start in range(0,len(pending),6):
            batch = pending[start:start+6]
            values = await embed([item['text'] for item in batch])
            with state.knowledge.connect(write=True) as db:
                latest = meeting(db,collection,identifier)
                if latest['version'] != row['version']:
                    raise HTTPException(409,'Transcript changed during indexing. Retry the new version.')
                db.executemany('INSERT OR IGNORE INTO vectors VALUES (?,?,?,?,?)',[(item['id'],EMBED_MODEL,EMBED_DIGEST,DIMENSIONS,BINARY_VECTOR.pack(*vector))
                               for item,vector in zip(batch,values,strict=True)])
        return {'indexed':len(pending)}
    except (httpx.HTTPError,ValueError,KeyError) as exc:
        raise HTTPException(503,'Local embedding failed. Keyword search remains available.') from exc
    finally:
        state.meeting_operation = None


def action(db,collection,identifier,finding):
    row = meeting(db,collection,identifier)
    editable(row)
    item = db.execute("""SELECT f.*, m.mode, v.reviewed_at FROM meeting_findings f
                         JOIN meeting_versions v ON v.meeting=f.meeting AND v.version=f.version
                         JOIN meetings m ON m.id=f.meeting
                         WHERE f.id=? AND f.meeting=? AND f.kind='action' AND f.version=?""",
                      (finding,identifier,row['version'])).fetchone()
    if not item:
        raise HTTPException(404,'Current action item not found.')
    return item


def require_transcript_review(item):
    if item['mode'] == 'audio' and not item['reviewed_at']:
        raise HTTPException(409,'Mark the current transcript version reviewed before approving its tasks or editing drafts.')


def require_draft_approval(item):
    require_transcript_review(item)
    if item['review'] != 'approved':
        raise HTTPException(409,'Approve the action item before creating or editing a local draft.')


def persist_draft(db, collection, identifier, finding, payload: Draft, association=None):
    require_draft_approval(action(db, collection, identifier, finding))
    if association is None:
        db.execute('UPDATE meeting_findings SET draft=? WHERE id=?', (payload.text, finding))
    else:
        db.execute('UPDATE meeting_findings SET draft=?,association=? WHERE id=?',
                   (payload.text, json.dumps(association), finding))


@router.patch('/meetings/{identifier}/actions/{finding}',dependencies=local)
def review(request: Request,identifier: str,finding: str,collection: str,payload: Review):
    with request.app.state.knowledge.connect(write=True) as db:
        item = action(db,collection,identifier,finding)
        if payload.review == 'approved':
            require_transcript_review(item)
        db.execute('UPDATE meeting_findings SET review=?,title=?,owner=?,deadline=?,approval_revision=approval_revision+1 WHERE id=?',
                   (payload.review,payload.title,payload.owner,payload.deadline,finding))
    return {'saved':True}


@router.put('/meetings/{identifier}/actions/{finding}/association',dependencies=local)
def associate(request: Request,identifier: str,finding: str,collection: str,payload: LinkSource):
    with request.app.state.knowledge.connect(write=True) as db:
        item = action(db,collection,identifier,finding)
        require_draft_approval(item)
        match = db.execute('''SELECT s.graph FROM repository_snapshots s JOIN repository_files f ON f.snapshot=s.id
                              WHERE s.repo=? AND s.id=? AND f.path=?''',(payload.repo,payload.snapshot,payload.path)).fetchone()
        if not match:
            raise HTTPException(404,'The verified snapshot file was not found.')
        symbol = next((entry for entry in json.loads(match[0])['symbols'] if entry['path']==payload.path and entry['name']==payload.symbol),None)
        if payload.symbol and not symbol:
            raise HTTPException(404,'Symbol not found in that snapshot file.')
        association = {**payload.model_dump(),'line':symbol['line'] if symbol else 1}
        metadata = db.execute('SELECT metadata FROM repositories WHERE id=?',(payload.repo,)).fetchone()[0]
        words = set(terms(item['title']))
        related = [issue for issue in json.loads(metadata).get('issues',[]) if len(words.intersection(terms(issue['title']))) >= 2][:3] if metadata else []
        association['related_issues'] = related
        draft = item['draft'] if item['draft'] is not None else f"{item['title']}\n\nRepository source: {payload.path}:{association['line']}\n\nTranscript evidence: {item['quote']}"
        if item['draft'] is None and related:
            draft += '\n\nPossible related cached issues:\n'+'\n'.join(f"- #{issue['number']} {issue['title']}" for issue in related)
        db.execute('UPDATE meeting_findings SET association=?,draft=? WHERE id=?',(json.dumps(association),draft,finding))
        return {'association':association,'draft':draft}


@router.put('/meetings/{identifier}/actions/{finding}/draft',dependencies=local)
def edit_draft(request: Request,identifier: str,finding: str,collection: str,payload: Draft):
    with request.app.state.knowledge.connect(write=True) as db:
        persist_draft(db,collection,identifier,finding,payload)
    return {'saved':True}


@router.delete('/meetings/{identifier}',dependencies=local,status_code=204)
def delete(request: Request,identifier: str,collection: str):
    with request.app.state.knowledge.connect(write=True) as db:
        editable(meeting(db,collection,identifier))
        db.execute('DELETE FROM meetings WHERE id=?',(identifier,))
        db.execute("DELETE FROM sources WHERE family=? AND collection_id=? AND kind='meeting'",(identifier,collection))
    return Response(status_code=204)
