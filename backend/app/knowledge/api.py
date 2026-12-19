"""Versioned, collection-scoped knowledge endpoints."""
import asyncio
import hashlib
import json
import os
from contextlib import asynccontextmanager
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query as Param, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from ..inference import local_write
from ..ocr import readiness as ocr_readiness
from .extract import MAX_FILE, DocumentError, display_name, sniff
from .indexing import DIMENSIONS, EMBED_DIGEST, EMBED_MODEL, digest, embedding_ready
from .retrieve import Answer, Evidence, Query, Retrieval, answer_question, fetch_evidence, retrieve
from .store import Store, phase_durations, record_phase
from .worker import ACTIVE_STATES, Worker

router = APIRouter(prefix="/api/v1", tags=["Knowledge"])
writes = [Depends(local_write)]
ACTIVE_SQL = "('queued','extracting','chunking','keyword_indexing','embedding')"


@asynccontextmanager
async def lifespan(app):
    store = Store()
    store.initialize()
    worker = Worker(store)
    app.state.knowledge = store
    app.state.indexer = worker
    app.state.questions = 0
    app.state.repository_busy = False
    app.state.meeting_operation = None
    app.state.agent_jobs = {}
    app.state.latest_answer = None
    worker.start()
    try:
        yield
    finally:
        jobs = list(app.state.agent_jobs.values())
        for job in jobs:
            job.cancel()
        if jobs:
            await asyncio.gather(*jobs, return_exceptions=True)
        await worker.close()


class CollectionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=90)
    description: str = Field(default="", max_length=800)


class Collection(CollectionInput):
    id: str
    created_at: str
    updated_at: str
    source_count: int


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=12_000)
    kind: Literal["note", "fact"] = "note"
    source_id: str | None = Field(default=None, min_length=32, max_length=32)


class Source(BaseModel):
    id: str
    collection_id: str
    family: str
    name: str
    kind: str
    digest: str
    bytes: int
    version: int
    current: bool
    status: str
    warning: str | None
    created_at: str
    note: str | None = None
    origin: str | None = None
    chunk_count: int
    vector_count: int
    page_count: int | None
    processed_ms: int | None
    job_id: str | None


class Job(BaseModel):
    id: str
    source_id: str
    status: str
    progress: int
    warning: str | None
    cancel: bool
    created_at: str
    phase_ms: dict[str, int]


class Submitted(BaseModel):
    source: Source
    duplicate: bool = False


class DocumentPage(BaseModel):
    page: int
    status: Literal['embedded','ocr','blank','failed','unavailable','budget','duplicate','no_text','busy','timeout','cancelled']
    render_ms: int | None = None
    ocr_ms: int | None = None
    rotation: int | None = None
    duplicate_of: int | None = None


class Readiness(BaseModel):
    keyword_engine: str
    semantic_model: str
    embedding_digest: str
    dimensions: int
    embedding_ready: bool
    sources: int
    chunks: int
    vectors: int
    ocr_available: bool = False
    database_bytes: int


class Activity(BaseModel):
    state: str | None
    active: int
    last_id: str | None


COLLECTIONS = """SELECT collections.*,
    (SELECT count(*) FROM sources WHERE collection_id=collections.id AND current=1) AS source_count
    FROM collections"""
SOURCES = """SELECT s.*,
    (SELECT count(*) FROM chunks c WHERE c.source_id=s.id) AS chunk_count,
    (SELECT count(*) FROM vectors v JOIN chunks c ON c.id=v.chunk_id WHERE c.source_id=s.id) AS vector_count,
    (SELECT e.started_ms FROM jobs j JOIN job_events e ON e.job_id=j.id WHERE j.source_id=s.id
     AND e.phase IN ('ready','partial','failed','cancelled') ORDER BY e.seq DESC LIMIT 1) AS processed_ms,
    (SELECT id FROM jobs j WHERE j.source_id=s.id ORDER BY j.rowid DESC LIMIT 1) AS job_id
    FROM sources s"""


def need_collection(db, collection):
    if collection.startswith('repo-'):
        raise HTTPException(404, "Use the repository workspace for this snapshot.")
    if not db.execute("SELECT 1 FROM collections WHERE id=?", (collection,)).fetchone():
        raise HTTPException(404, "Collection not found.")


def get_source(db, collection, identifier, note=None):
    row = db.execute(SOURCES + " WHERE s.collection_id=? AND s.id=?", (collection, identifier)).fetchone()
    if not row or row['kind'] == 'meeting' or (note is not None and (row["kind"] in ("note", "fact")) != note):
        raise HTTPException(404, "Source not found in this collection.")
    return Source(**dict(row))


def queue(db, source):
    if db.execute("SELECT 1 FROM jobs WHERE source_id=? AND status IN " + ACTIVE_SQL, (source,)).fetchone():
        raise HTTPException(409, "This source is already queued or indexing.")
    if db.execute("SELECT count(*) FROM jobs WHERE status IN " + ACTIVE_SQL).fetchone()[0] >= 24:
        raise HTTPException(429, "The local index queue is full. Wait for existing jobs.")
    job = uuid4().hex
    db.execute("INSERT INTO jobs(id,source_id,status) VALUES (?,?,'queued')", (job, source))
    record_phase(db, job, "queued")
    db.execute("UPDATE sources SET status='queued',warning=NULL WHERE id=?", (source,))
    return job


def remove(db, collection, identifier=None):
    where, args = ("collection_id=? AND id=?", (collection, identifier)) if identifier else ("collection_id=?", (collection,))
    db.execute("INSERT OR IGNORE INTO file_gc SELECT id FROM sources WHERE " + where + " AND kind NOT IN ('note','fact')", args)
    db.execute("UPDATE sources SET origin=NULL WHERE collection_id=? AND origin IN (SELECT id FROM sources WHERE " + where + ")",
               (collection, *args))
    db.execute("DELETE FROM sources WHERE " + where, args)


@router.get("/collections", response_model=list[Collection])
def list_collections(request: Request):
    with request.app.state.knowledge.connect() as db:
        return [dict(row) for row in db.execute(COLLECTIONS + " WHERE id NOT LIKE 'repo-%' ORDER BY id <> 'personal', name, id")]


@router.post("/collections", response_model=Collection, status_code=201, dependencies=writes)
def create_collection(request: Request, payload: CollectionInput):
    identifier = uuid4().hex
    with request.app.state.knowledge.connect(write=True) as db:
        db.execute("INSERT INTO collections(id,name,description) VALUES (?,?,?)", (identifier, payload.name, payload.description))
        return dict(db.execute(COLLECTIONS + " WHERE id=?", (identifier,)).fetchone())


@router.patch("/collections/{collection}", response_model=Collection, dependencies=writes)
def update_collection(request: Request, collection: str, payload: CollectionInput):
    with request.app.state.knowledge.connect(write=True) as db:
        need_collection(db, collection)
        db.execute("UPDATE collections SET name=?,description=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                   (payload.name, payload.description, collection))
        return dict(db.execute(COLLECTIONS + " WHERE id=?", (collection,)).fetchone())


@router.delete("/collections/{collection}", status_code=204, dependencies=writes)
def delete_collection(request: Request, collection: str, confirm: str = ""):
    if collection == "personal":
        raise HTTPException(409, "The Personal collection cannot be deleted.")
    if confirm != collection:
        raise HTTPException(400, "Explicit collection deletion confirmation is required.")
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        need_collection(db, collection)
        remove(db, collection)
        db.execute("DELETE FROM collections WHERE id=?", (collection,))
    store.clean_files()
    return Response(status_code=204)


def listing(request, collection, notes, offset, limit):
    kind = "IN" if notes else "NOT IN"
    with request.app.state.knowledge.connect() as db:
        need_collection(db, collection)
        return [dict(row) for row in db.execute(SOURCES + f" WHERE s.collection_id=? AND s.kind {kind} ('note','fact','meeting')"
                                               " AND (s.kind <> 'meeting' OR s.current=1)"
                                               " ORDER BY s.created_at DESC,s.rowid DESC LIMIT ? OFFSET ?", (collection, limit, offset))]


@router.get("/documents", response_model=list[Source])
def documents(request: Request, collection: str, offset: int = Param(0, ge=0), limit: int = Param(50, ge=1, le=100)):
    return listing(request, collection, False, offset, limit)


@router.get("/documents/{identifier}", response_model=Source)
def document(request: Request, identifier: str, collection: str):
    with request.app.state.knowledge.connect() as db:
        return get_source(db, collection, identifier, False)


@router.get("/documents/{identifier}/pages",response_model=list[DocumentPage])
def document_pages(request: Request,identifier: str,collection: str):
    with request.app.state.knowledge.connect() as db:
        get_source(db,collection,identifier,False)
        row=db.execute("SELECT outcomes FROM document_page_reports WHERE source_id=?",(identifier,)).fetchone()
    return json.loads(row[0]) if row else []


@router.post("/documents/upload", response_model=Submitted, status_code=202, dependencies=writes,
             openapi_extra={"requestBody": {"required": True, "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}})
async def upload(request: Request, collection: str, filename: str = Param(max_length=300), replaces: str | None = None):
    if request.headers.get("content-type", "").partition(";")[0].lower() != "application/octet-stream":
        raise HTTPException(415, "Send the file as an application/octet-stream body.")
    try:
        length = int(request.headers.get("content-length", "0"))
    except ValueError:
        raise HTTPException(400, "Invalid Content-Length.")
    if length > MAX_FILE or length < 0:
        raise HTTPException(413, "The maximum upload size is 25 MiB.")
    try:
        name, kind = display_name(filename)
    except DocumentError as error:
        raise HTTPException(415, str(error)) from error
    store = request.app.state.knowledge
    with store.connect() as db:
        need_collection(db, collection)
    identifier = uuid4().hex
    staged = store.staging / (identifier + ".part")
    total = 0
    hasher = hashlib.sha256()
    published = False
    try:
        with staged.open("xb") as stream:
            async for part in request.stream():
                total += len(part)
                if total > MAX_FILE:
                    raise HTTPException(413, "The maximum upload size is 25 MiB.")
                stream.write(part)
                hasher.update(part)
        if not total:
            raise HTTPException(400, "The uploaded file is empty.")
        try:
            sniff(staged, kind)
        except DocumentError as error:
            raise HTTPException(415, str(error)) from error
        file_digest = hasher.hexdigest()
        with store.connect(write=True) as db:
            need_collection(db, collection)
            existing = db.execute("SELECT id FROM sources WHERE collection_id=? AND digest=? AND kind NOT IN ('note','fact') ORDER BY current DESC LIMIT 1",
                                  (collection, file_digest)).fetchone()
            if existing:
                return Submitted(source=get_source(db, collection, existing[0]), duplicate=True)
            family = identifier
            version = 1
            if replaces:
                old = get_source(db, collection, replaces, False)
                family = old.family
                version = db.execute("SELECT max(version)+1 FROM sources WHERE collection_id=? AND family=?",
                                     (collection, family)).fetchone()[0]
            db.execute("""INSERT INTO sources(id,collection_id,family,version,current,kind,name,digest,bytes)
                        VALUES (?,?,?,?,0,?,?,?,?)""", (identifier, collection, family, version, kind, name, file_digest, total))
            queue(db, identifier)
            os.replace(staged, store.original(identifier))
            published = True
            source = get_source(db, collection, identifier, False)
    except BaseException:
        if published:
            store.original(identifier).unlink(missing_ok=True)
        raise
    finally:
        staged.unlink(missing_ok=True)
    request.app.state.indexer.wake.set()
    return Submitted(source=source)


@router.post("/documents/{identifier}/reindex", response_model=Submitted, status_code=202, dependencies=writes)
async def reindex(request: Request, collection: str, identifier: str):
    with request.app.state.knowledge.connect(write=True) as db:
        get_source(db, collection, identifier, False)
        queue(db, identifier)
        source = get_source(db, collection, identifier)
    request.app.state.indexer.wake.set()
    return Submitted(source=source)


@router.delete("/documents/{identifier}", status_code=204, dependencies=writes)
def delete_document(request: Request, collection: str, identifier: str):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        get_source(db, collection, identifier, False)
        remove(db, collection, identifier)
    store.clean_files()
    return Response(status_code=204)


@router.get("/memory", response_model=list[Source])
def memory(request: Request, collection: str, offset: int = Param(0, ge=0), limit: int = Param(50, ge=1, le=100)):
    return listing(request, collection, True, offset, limit)


@router.post("/memory", response_model=Submitted, status_code=202, dependencies=writes)
@router.patch("/memory/{identifier}", response_model=Submitted, status_code=202, dependencies=writes)
async def save_note(request: Request, collection: str, payload: Note, identifier: str | None = None):
    with request.app.state.knowledge.connect(write=True) as db:
        source = persist_note(db, collection, payload, identifier)
    request.app.state.indexer.wake.set()
    return Submitted(source=source)


def persist_note(db, collection, payload: Note, identifier=None):
    need_collection(db, collection)
    if payload.source_id:
        get_source(db, collection, payload.source_id, False)
    values = (payload.kind, payload.title, digest(payload.text), len(payload.text.encode()), payload.text, payload.source_id)
    if identifier:
        get_source(db, collection, identifier, True)
        queue(db, identifier)
        db.execute("DELETE FROM chunks WHERE source_id=?", (identifier,))
        db.execute("UPDATE sources SET kind=?,name=?,digest=?,bytes=?,note=?,origin=?,version=version+1 WHERE id=?",
                   (*values, identifier))
    else:
        identifier = uuid4().hex
        db.execute("""INSERT INTO sources(id,collection_id,family,kind,name,digest,bytes,note,origin)
                   VALUES (?,?,?,?,?,?,?,?,?)""", (identifier, collection, identifier, *values))
        queue(db, identifier)
    return get_source(db, collection, identifier)


@router.delete("/memory/{identifier}", status_code=204, dependencies=writes)
def delete_note(request: Request, collection: str, identifier: str):
    with request.app.state.knowledge.connect(write=True) as db:
        get_source(db, collection, identifier, True)
        db.execute("DELETE FROM sources WHERE id=?", (identifier,))
    return Response(status_code=204)


def get_job(db, identifier, collection):
    row = db.execute("""SELECT j.* FROM jobs j JOIN sources s ON j.source_id=s.id
                       WHERE j.id=? AND s.collection_id=?""", (identifier, collection)).fetchone()
    if not row:
        raise HTTPException(404, "Job not found in this collection.")
    return Job(**dict(row), phase_ms=phase_durations(db, identifier))


@router.get("/knowledge/jobs/{identifier}", response_model=Job)
def job(request: Request, collection: str, identifier: str):
    with request.app.state.knowledge.connect() as db:
        return get_job(db, identifier, collection)


@router.post("/knowledge/jobs/{identifier}/cancel", response_model=Job, dependencies=writes)
def cancel(request: Request, collection: str, identifier: str):
    with request.app.state.knowledge.connect(write=True) as db:
        current = get_job(db, identifier, collection)
        if current.status in ACTIVE_STATES:
            db.execute("UPDATE jobs SET cancel=1 WHERE id=?", (identifier,))
            if current.status == "queued":
                db.execute("UPDATE jobs SET status='cancelled',progress=100 WHERE id=?", (identifier,))
                record_phase(db, identifier, "cancelled")
                db.execute("UPDATE sources SET status='cancelled',warning='Indexing cancelled before extraction.' WHERE id=?", (current.source_id,))
        return get_job(db, identifier, collection)


@router.post("/knowledge/search", response_model=Retrieval, dependencies=writes)
async def search(request: Request, payload: Query):
    return await retrieve(request.app.state.knowledge, payload)


@router.post("/knowledge/ask", response_model=Answer, dependencies=writes)
async def ask(request: Request, payload: Query):
    state = request.app.state
    if state.questions:
        raise HTTPException(409, "A knowledge question is already in progress.")
    state.questions += 1
    identifier = uuid4().hex
    try:
        answer = await answer_question(state.knowledge, payload)
        with state.knowledge.connect(write=True) as db:
            if db.execute("SELECT 1 FROM collections WHERE id=?", (payload.collection_id,)).fetchone():
                db.execute("INSERT INTO query_runs(collection_id,strategy,duration_ms,citations,outcome) VALUES (?,?,?,?,?)",
                           (payload.collection_id, answer.strategy, answer.retrieval_ms+answer.generation_ms, len(answer.citations), answer.status))
                db.execute("DELETE FROM query_runs WHERE id NOT IN (SELECT id FROM query_runs ORDER BY id DESC LIMIT 500)")
        state.latest_answer = (identifier, answer.status, monotonic())
        return answer
    except HTTPException:
        state.latest_answer = (identifier, "failed", monotonic())
        raise
    finally:
        state.questions -= 1


@router.get("/knowledge/evidence/{identifier}", response_model=Evidence)
def inspect(request: Request, collection: str, identifier: str):
    with request.app.state.knowledge.connect() as db:
        return fetch_evidence(db, collection, identifier)


@router.get("/knowledge/activity", response_model=Activity)
def activity(request: Request):
    state = request.app.state
    with state.knowledge.connect() as db:
        active = db.execute("SELECT count(*) FROM jobs WHERE status IN " + ACTIVE_SQL).fetchone()[0]
        current = db.execute("SELECT id,status FROM jobs WHERE status IN " + ACTIVE_SQL + " ORDER BY status='queued',rowid LIMIT 1").fetchone()
        last = db.execute("SELECT id,status FROM jobs ORDER BY rowid DESC LIMIT 1").fetchone()
    if state.questions:
        return Activity(active=active + 1, state="retrieving", last_id=None)
    if getattr(state,'screen_activity',None):
        return Activity(active=active + 1, state=state.screen_activity[1],last_id=state.screen_activity[0])
    if state.meeting_operation:
        return Activity(active=active + 1, state=state.meeting_operation[1], last_id=state.meeting_operation[0])
    if state.repository_busy:
        return Activity(active=active + 1, state="repository-indexing", last_id=None)
    if current:
        return Activity(active=active, state=current["status"], last_id=current["id"])
    freshest = max(filter(None, (state.latest_answer, state.indexer.latest)), key=lambda item: item[2], default=None)
    if freshest:
        identifier, outcome, _ = freshest
        return Activity(active=0, state=outcome, last_id=identifier)
    return Activity(active=0, state=last["status"] if last else None, last_id=last["id"] if last else None)


@router.get("/knowledge/status", response_model=Readiness)
async def readiness(request: Request):
    store = request.app.state.knowledge
    with store.connect() as db:
        sources, chunks, vectors = (db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                                    for table in ("sources", "chunks", "vectors"))
    path = store.root / "knowledge.sqlite3"
    size = path.stat().st_size + ((store.root / "knowledge.sqlite3-wal").stat().st_size if (store.root / "knowledge.sqlite3-wal").exists() else 0)
    return Readiness(keyword_engine="fts5" if store.fts else "term-overlap", semantic_model=EMBED_MODEL,
                     embedding_digest=EMBED_DIGEST, dimensions=DIMENSIONS, embedding_ready=await embedding_ready(),
                     sources=sources, chunks=chunks, vectors=vectors, database_bytes=size,ocr_available=ocr_readiness().pdf)
