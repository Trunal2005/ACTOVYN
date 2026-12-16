"""Immutable repository snapshots backed by the existing evidence store."""
import asyncio
from difflib import unified_diff
from itertools import islice
import json
import re
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query as Param, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .inference import local_write
from .git_history import Commit, CommitSummary, GitHistoryError, ImportedHistory, MAX_BUNDLE, import_bundle
from .knowledge.indexing import BINARY_VECTOR, DIMENSIONS, EMBED_DIGEST, EMBED_MODEL, digest, embed, embedding_ready, terms
from .knowledge.retrieve import Query, answer_question, fetch_evidence, retrieve
from .repository_analysis import FILE_LIMIT, TOTAL_BYTES, analyze, public_detail, public_metadata, public_repository, safe_source

router = APIRouter(prefix='/api/v1/repositories', tags=['Repositories'])
local = [Depends(local_write)]


class Import(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=100)
    files: dict[str,str] = Field(default_factory=dict, max_length=FILE_LIMIT)
    url: str | None = Field(default=None, max_length=230)
    ref: str | None = Field(default=None, pattern=r'^[A-Za-z0-9][A-Za-z0-9._/-]{0,120}$')

    @field_validator('name')
    @classmethod
    def checked_name(cls, value):
        if not value.strip():
            raise ValueError('A repository name is required.')
        return value.strip()


class RepoQuery(BaseModel):
    query: str = Field(min_length=2, max_length=650)
    strategy: Literal['auto','keyword','semantic','hybrid'] = 'auto'

    @field_validator('query')
    @classmethod
    def checked_query(cls, value):
        return Query.strip_query(value)


class Repository(BaseModel):
    id: str
    name: str
    remote: str | None
    created_at: str


class Snapshot(BaseModel):
    id: str
    commit_sha: str | None
    fingerprint: str
    truncated: bool
    created_at: str


class SourceFile(BaseModel):
    path: str
    digest: str
    content: str


class SnapshotChange(BaseModel):
    path: str
    status: Literal['added','removed','modified']


class SnapshotComparison(BaseModel):
    changes: list[SnapshotChange]
    patch: list[str] | None = None
    patch_truncated: bool = False
    snapshot_partial: bool


class GitHistory(BaseModel):
    head: str
    branch: str
    commits: list[CommitSummary]
    limited: bool
    imported_at: str


class PublicComment(BaseModel):
    author: str
    body: str


class PublicReview(PublicComment):
    state: str


class PublicInlineComment(PublicComment):
    path: str


class PublicFile(BaseModel):
    path: str
    status: str
    additions: int
    deletions: int
    patch: str | None


class PublicDetail(BaseModel):
    kind: Literal['pull','issue']
    number: int
    title: str
    body: str
    state: str
    base_sha: str | None
    head_sha: str | None
    comments: list[PublicComment]
    reviews: list[PublicReview]
    inline_comments: list[PublicInlineComment]
    files: list[PublicFile]
    limited: bool
    fetched_at: str


git_slot=asyncio.Lock()


def repo_row(db,identifier):
    row=db.execute('SELECT id,remote FROM repositories WHERE id=?',(identifier,)).fetchone()
    if not row:
        raise HTTPException(404,'Repository is unavailable.')
    return row


def git_history(db,repo):
    repo_row(db,repo)
    row=db.execute('SELECT * FROM repository_git_history WHERE repo=?',(repo,)).fetchone()
    return (ImportedHistory.model_validate_json(row['data']),row['imported_at']) if row else (None,None)


@router.get('/{repo}/history',response_model=GitHistory | None)
def list_history(request: Request,repo: str):
    with request.app.state.knowledge.connect() as db:
        history,imported_at=git_history(db,repo)
    return GitHistory(**history.model_dump(),imported_at=imported_at) if history else None


@router.get('/{repo}/history/{sha}',response_model=Commit)
def history_commit(request: Request,repo: str,sha: str):
    with request.app.state.knowledge.connect() as db:
        history,_=git_history(db,repo)
    for commit in history.commits if history else []:
        if commit.sha==sha:
            return commit
    raise HTTPException(404,'Commit is unavailable in the imported bundle.')


@router.post('/{repo}/history',response_model=GitHistory,dependencies=local)
async def load_history(request: Request,repo: str):
    store=request.app.state.knowledge
    with store.connect() as db:
        repo_row(db,repo)
    if request.headers.get('content-type')!='application/octet-stream':
        raise HTTPException(415,'Upload a Git bundle as application/octet-stream.')
    if git_slot.locked():
        raise HTTPException(409,'Another bundle import is in progress.')
    async with git_slot:
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>MAX_BUNDLE:
                raise HTTPException(413,'Git bundle imports are limited to 10 MiB.')
            data.extend(chunk)
        try:
            history=await asyncio.to_thread(import_bundle,bytes(data),store.staging)
        except GitHistoryError as error:
            raise HTTPException(422,str(error)) from error
        except OSError as error:
            raise HTTPException(422,'The local Git bundle could not be imported. Use a self-contained bundle under 10 MiB.') from error
        with store.connect(write=True) as db:
            repo_row(db,repo)
            db.execute('''INSERT INTO repository_git_history(repo,data) VALUES(?,?)
                          ON CONFLICT(repo) DO UPDATE SET data=excluded.data,imported_at=CURRENT_TIMESTAMP''',
                       (repo,history.model_dump_json()))
            _,imported_at=git_history(db,repo)
            return GitHistory(**history.model_dump(),imported_at=imported_at)


@router.get('/{repo}/public/{kind}/{number}',response_model=PublicDetail | None)
def cached_detail(request: Request,repo: str,kind: Literal['pull','issue'],number: int):
    with request.app.state.knowledge.connect() as db:
        repo_row(db,repo)
        row=db.execute('SELECT data,fetched_at FROM repository_public_details WHERE repo=? AND kind=? AND number=?',
                       (repo,kind,number)).fetchone()
    return PublicDetail(**json.loads(row['data']),fetched_at=row['fetched_at']) if row else None


@router.post('/{repo}/public/{kind}/{number}',response_model=PublicDetail,dependencies=local)
async def sync_detail(request: Request,repo: str,kind: Literal['pull','issue'],number: int):
    if not 1<=number<=1_000_000_000:
        raise HTTPException(422,'Choose a valid issue or pull request number.')
    store=request.app.state.knowledge
    with store.connect() as db:
        origin=repo_row(db,repo)['remote']
    if not origin:
        raise HTTPException(404,'No public GitHub origin is configured.')
    try:
        data=await asyncio.to_thread(public_detail,origin,kind,number)
        detail=PublicDetail.model_validate(data | {'fetched_at':''})
    except (httpx.HTTPError,ValueError,KeyError,TypeError) as error:
        raise HTTPException(422,'Public detail could not be refreshed. Previously cached data remains available.') from error
    with store.connect(write=True) as db:
        if repo_row(db,repo)['remote']!=origin:
            raise HTTPException(409,'The public origin changed during the request.')
        db.execute('''INSERT INTO repository_public_details(repo,kind,number,data) VALUES(?,?,?,?)
                      ON CONFLICT(repo,kind,number) DO UPDATE SET data=excluded.data,fetched_at=CURRENT_TIMESTAMP''',
                   (repo,kind,number,detail.model_dump_json(exclude={'fetched_at'})))
        db.execute('''DELETE FROM repository_public_details WHERE repo=? AND rowid NOT IN (
            SELECT rowid FROM repository_public_details WHERE repo=? ORDER BY fetched_at DESC,rowid DESC LIMIT 30)''',(repo,repo))
    return cached_detail(request,repo,kind,number)


@router.get('/{repo}/{snapshot}/compare',response_model=SnapshotComparison)
def compare_snapshots(request: Request,repo: str,snapshot: str,base: str=Param(max_length=48),
                      path: str | None=Param(default=None,max_length=420)):
    if base==snapshot:
        raise HTTPException(422,'Choose a different repository version to compare.')
    with request.app.state.knowledge.connect() as db:
        current = snapshot_row(db,repo,snapshot)
        previous = snapshot_row(db,repo,base)
        def files(identifier):
            return {row['path']:row['digest'] for row in db.execute(
                'SELECT path,digest FROM repository_files WHERE snapshot=?',(identifier,))}
        before,after = files(base),files(snapshot)
        changed = [SnapshotChange(path=item,status='added' if item not in before else 'removed' if item not in after else 'modified')
                   for item in sorted(before.keys() | after.keys()) if before.get(item)!=after.get(item)]
        result = SnapshotComparison(changes=changed,snapshot_partial=bool(current['truncated'] or previous['truncated']))
        if path is None:
            return result
        if path not in {item.path for item in changed}:
            raise HTTPException(404,'The selected path is not among the changed files.')

        def content(identifier):
            row=db.execute('SELECT content FROM repository_files WHERE snapshot=? AND path=?',(identifier,path)).fetchone()
            return row['content'].splitlines(keepends=True) if row else []

        old,new = content(base),content(snapshot)
    if len(old)>2000 or len(new)>2000:
        result.patch_truncated=True
        return result
    patch=list(islice(unified_diff(old,new,fromfile=f'{path} (comparison)',tofile=f'{path} (current)',lineterm='\n'),321))
    result.patch_truncated=len(patch)>320 or any(len(line)>1400 for line in patch)
    result.patch=[line.rstrip('\r\n')[:1400] for line in patch[:320]]
    return result


def snapshot_row(db, repo, snapshot):
    row = db.execute('SELECT * FROM repository_snapshots WHERE repo=? AND id=?',(repo,snapshot)).fetchone()
    if not row:
        raise HTTPException(404,'Repository snapshot not found.')
    return row


def save_snapshot(store, repo, name, files, url, commit, truncated):
    snapshot = 'repo-' + uuid4().hex
    manifest = {path:digest(value) for path,value in sorted(files.items())}
    fingerprint = digest(json.dumps([manifest,commit], ensure_ascii=False))
    cache, old_sources = {}, {}
    if repo:
        with store.connect() as db:
            parent = db.execute('SELECT id,graph FROM repository_snapshots WHERE repo=? ORDER BY rowid DESC LIMIT 1',(repo,)).fetchone()
            if parent:
                old_sources = {row['name']:row['id'] for row in db.execute('SELECT id,name,digest FROM sources WHERE collection_id=?',(parent['id'],))
                               if manifest.get(row['name']) == row['digest']}
                original_graph = json.loads(parent['graph'])
                if original_graph.get('_parser_revision') == 'ast-v2-ts-5.9.3':
                    cache = {path:fact for path,fact in original_graph.get('_parser_cache',{}).items() if path in old_sources}
    graph = analyze(files,cache)
    graph['reused_parser_files'] = len(cache)
    graph['reused_vectors'] = 0
    symbols_by_file = {}
    for symbol in graph['symbols']:
        symbols_by_file.setdefault(symbol['path'],set()).add(symbol['line']-1)
    with store.connect(write=True) as db:
        if repo is None:
            repo = uuid4().hex
            db.execute('INSERT INTO repositories(id,name,remote) VALUES (?,?,?)',(repo,name,url))
        else:
            existing = db.execute('SELECT remote FROM repositories WHERE id=?',(repo,)).fetchone()
            if not existing or existing['remote'] != url:
                raise HTTPException(409,'Refresh requires the existing repository and the same origin.')
            prior = db.execute('SELECT id FROM repository_snapshots WHERE repo=? AND fingerprint=?',(repo,fingerprint)).fetchone()
            if prior:
                return {'id':repo,'snapshot':prior['id'],'unchanged':True,'files':len(files)}
        db.execute('INSERT INTO collections(id,name) VALUES (?,?)',(snapshot,name))
        db.execute('INSERT INTO repository_snapshots(id,repo,fingerprint,commit_sha,graph,truncated) VALUES (?,?,?,?,?,?)',
                   (snapshot,repo,fingerprint,commit,json.dumps(graph,ensure_ascii=False),truncated))
        for path, value in files.items():
            db.execute('INSERT INTO repository_files VALUES (?,?,?,?)',(snapshot,path,manifest[path],value))
            source = uuid4().hex
            db.execute('INSERT INTO sources(id,collection_id,family,kind,name,digest,bytes,status) VALUES (?,?,?,?,?,?,?,?)',
                       (source,snapshot,source,'code',path,manifest[path],len(value.encode()),'ready'))
            lines = value.splitlines()
            starts = sorted({*range(0,len(lines),12),*symbols_by_file.get(path,set())})
            for ordinal, first in enumerate(starts[:150]):
                excerpt_lines = []
                for line in lines[first:first+12]:
                    if sum(len(item)+1 for item in excerpt_lines)+len(line) > 850:
                        break
                    excerpt_lines.append(line)
                excerpt = '\n'.join(excerpt_lines).strip()
                if not excerpt:
                    continue
                loc = {'path':path,'line':first+1,'end_line':first+len(excerpt_lines),'snapshot':snapshot}
                chunk_id = uuid4().hex
                excerpt_hash = digest(excerpt)
                db.execute('INSERT INTO chunks VALUES (?,?,?,?,?,?)',
                           (chunk_id,source,ordinal,json.dumps(loc),excerpt,excerpt_hash))
                if path in old_sources:
                    copied = db.execute('''INSERT INTO vectors SELECT ?,v.model,v.model_digest,v.dimensions,v.vector
                                           FROM chunks c JOIN vectors v ON v.chunk_id=c.id
                                           WHERE c.source_id=? AND c.ordinal=? AND c.digest=? AND v.model_digest=? AND v.dimensions=?''',
                                        (chunk_id,old_sources[path],ordinal,excerpt_hash,EMBED_DIGEST,DIMENSIONS))
                    graph['reused_vectors'] += copied.rowcount
        db.execute('UPDATE repository_snapshots SET graph=? WHERE id=?',(json.dumps(graph,ensure_ascii=False),snapshot))
    return {'id':repo,'snapshot':snapshot,'unchanged':False,'files':len(files),'truncated':truncated,
            'reused_parser_files':graph['reused_parser_files'],'reused_vectors':graph['reused_vectors']}


@router.get('/status')
def status(request: Request):
    with request.app.state.knowledge.connect() as db:
        count = db.execute('SELECT count(*) FROM repositories').fetchone()[0]
    return {'ready':True,'repositories':count,'local_directory_picker':True,'public_github':True,
            'parser':'Python AST and local TypeScript AST (when installed)','max_files':FILE_LIMIT}


@router.get('', response_model=list[Repository])
def list_repos(request: Request):
    with request.app.state.knowledge.connect() as db:
        return [dict(row) for row in db.execute('SELECT id,name,remote,created_at FROM repositories ORDER BY rowid DESC')]


@router.post('/{repo}/sync', dependencies=local)
async def sync_public_metadata(request: Request, repo: str):
    store = request.app.state.knowledge
    with store.connect() as db:
        row = db.execute('SELECT remote FROM repositories WHERE id=?',(repo,)).fetchone()
    if not row or not row['remote']:
        raise HTTPException(404,'No public GitHub origin is configured.')
    try:
        data = await asyncio.to_thread(public_metadata,row['remote'])
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(422,'Public metadata is unavailable. Existing cached items remain unchanged.') from exc
    with store.connect(write=True) as db:
        saved = db.execute('UPDATE repositories SET metadata=? WHERE id=?',(json.dumps(data,ensure_ascii=False),repo))
        if not saved.rowcount:
            raise HTTPException(404,'Repository was deleted during synchronization.')
    return data


@router.get('/{repo}/metadata')
def cached_metadata(request: Request, repo: str, similar: str = ''):
    with request.app.state.knowledge.connect() as db:
        row = db.execute('SELECT metadata FROM repositories WHERE id=?',(repo,)).fetchone()
    if not row:
        raise HTTPException(404,'Repository not found.')
    data = json.loads(row['metadata']) if row['metadata'] else {'issues':[],'pulls':[],'commits':[]}
    words = set(terms(similar[:300]))
    if words:
        data['issues'] = sorted([item for item in data['issues'] if words.intersection(terms(item['title']))],
                               key=lambda item:len(words.intersection(terms(item['title']))), reverse=True)
    return data


@router.post('', dependencies=local, status_code=201)
async def import_repository(request: Request, repo: str | None = None):
    state = request.app.state
    if getattr(state,'repository_busy',False):
        raise HTTPException(409,'Another repository operation is running.')
    state.repository_busy = True
    try:
        data = bytearray()
        async for part in request.stream():
            data.extend(part)
            if len(data) > TOTAL_BYTES*2:
                raise HTTPException(413,'Repository upload exceeds the request limit.')
        try:
            payload = Import.model_validate_json(data)
        except ValidationError as exc:
            raise HTTPException(422,'Invalid repository request.') from exc
        if bool(payload.files) == bool(payload.url) or (payload.ref and not payload.url):
            raise HTTPException(400,'Provide selected local files or a public GitHub URL.')
        commit, truncated = None, False
        if payload.url:
            try:
                files, commit, truncated = await asyncio.to_thread(public_repository,payload.url,payload.ref)
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                raise HTTPException(422,'Public GitHub import unavailable, rate limited, or invalid.') from exc
        else:
            if sum(len(value.encode()) for value in payload.files.values()) > TOTAL_BYTES:
                raise HTTPException(413,'Repository source exceeds 4 MiB.')
            files = {path:safe for path,value in payload.files.items() if (safe := safe_source(path,value.encode())) is not None}
            truncated = len(files) != len(payload.files)
        if not files:
            raise HTTPException(422,'No supported non-sensitive UTF-8 sources were found.')
        result = await asyncio.to_thread(save_snapshot,state.knowledge,repo,payload.name,files,payload.url,commit,truncated)
        return result
    finally:
        state.repository_busy = False


@router.get('/{repo}/snapshots', response_model=list[Snapshot])
def snapshots(request: Request, repo: str):
    with request.app.state.knowledge.connect() as db:
        return [dict(row) for row in db.execute('SELECT id,commit_sha,fingerprint,truncated,created_at FROM repository_snapshots WHERE repo=? ORDER BY rowid DESC',(repo,))]


@router.get('/{repo}/{snapshot}/graph')
def graph(request: Request, repo: str, snapshot: str):
    with request.app.state.knowledge.connect() as db:
        row = snapshot_row(db,repo,snapshot)
        paths = [dict(item) for item in db.execute('SELECT path,digest FROM repository_files WHERE snapshot=? ORDER BY path',(snapshot,))]
        saved = {key:value for key,value in json.loads(row['graph']).items() if not key.startswith('_')}
        return {**saved,'files':paths,'snapshot':snapshot,'commit_sha':row['commit_sha']}


@router.get('/{repo}/{snapshot}/source', response_model=SourceFile)
def source(request: Request, repo: str, snapshot: str, path: str):
    with request.app.state.knowledge.connect() as db:
        snapshot_row(db,repo,snapshot)
        item = db.execute('SELECT path,digest,content FROM repository_files WHERE snapshot=? AND path=?',(snapshot,path)).fetchone()
        if not item:
            raise HTTPException(404,'Source file not found in this snapshot.')
        return dict(item)


@router.post('/{repo}/{snapshot}/search', dependencies=local)
async def search(request: Request, repo: str, snapshot: str, payload: RepoQuery):
    store = request.app.state.knowledge
    with store.connect() as db:
        row = snapshot_row(db,repo,snapshot)
        symbols = json.loads(row['graph'])['symbols']
        normalized = payload.query.strip(' `').casefold()
        matches = [symbol for symbol in symbols if symbol['name'].casefold() == normalized]
        if not matches and payload.strategy == 'auto':
            paths = db.execute('SELECT path FROM repository_files WHERE snapshot=?',(snapshot,))
            matches = [{'path':item['path'],'name':item['path'],'line':1,'kind':'file'} for item in paths
                       if item['path'].casefold() == normalized]
    if matches and payload.strategy == 'auto':
        return {'strategy':'direct','symbols':matches,'evidence':[]}
    result = await retrieve(store, Query(collection_id=snapshot,**payload.model_dump()))
    return {**result.model_dump(),'symbols':matches}


@router.post('/{repo}/{snapshot}/ask', dependencies=local)
async def ask(request: Request, repo: str, snapshot: str, payload: RepoQuery):
    state = request.app.state
    with state.knowledge.connect() as db:
        code = json.loads(snapshot_row(db,repo,snapshot)['graph'])
        identifiers = re.findall(r'`([^`]+)`', payload.query)
        if identifiers and any(not any(value == symbol['name'] for symbol in code['symbols']) and
                               not db.execute('SELECT 1 FROM repository_files WHERE snapshot=? AND path=?',(snapshot,value)).fetchone()
                               for value in identifiers):
            return {'status':'insufficient_evidence','answer':'The selected snapshot does not contain that symbol or path.', 'citations':[]}
    if state.questions:
        raise HTTPException(409,'A knowledge question is already in progress.')
    state.questions += 1
    try:
        return await answer_question(state.knowledge, Query(collection_id=snapshot,**payload.model_dump()))
    finally:
        state.questions -= 1


@router.get('/{repo}/{snapshot}/evidence/{evidence_id}')
def evidence(request: Request, repo: str, snapshot: str, evidence_id: str):
    with request.app.state.knowledge.connect() as db:
        snapshot_row(db,repo,snapshot)
        return fetch_evidence(db,snapshot,evidence_id)


@router.post('/{repo}/{snapshot}/embed', dependencies=local)
async def index_vectors(request: Request, repo: str, snapshot: str):
    state = request.app.state
    if state.repository_busy:
        raise HTTPException(409,'Another repository operation is running.')
    state.repository_busy = True
    try:
        with state.knowledge.connect() as db:
            snapshot_row(db,repo,snapshot)
            rows = db.execute('''SELECT c.id,c.text,s.name FROM chunks c JOIN sources s ON s.id=c.source_id
                LEFT JOIN vectors v ON v.chunk_id=c.id WHERE s.collection_id=? AND v.chunk_id IS NULL ORDER BY c.rowid LIMIT 24''',(snapshot,)).fetchall()
        if not await embedding_ready():
            raise HTTPException(503,'Local embeddings are unavailable. Keyword search is ready.')
        for first in range(0,len(rows),6):
            batch = rows[first:first+6]
            vectors = await embed([f"{row['name']}\n{row['text']}" for row in batch])
            with state.knowledge.connect(write=True) as db:
                snapshot_row(db,repo,snapshot)
                db.executemany('INSERT OR IGNORE INTO vectors VALUES (?,?,?,?,?)',[
                    (row['id'],EMBED_MODEL,EMBED_DIGEST,DIMENSIONS,BINARY_VECTOR.pack(*vector))
                    for row,vector in zip(batch,vectors,strict=True)])
        return {'indexed':len(rows),'batch_limit':24}
    except (httpx.HTTPError,ValueError,KeyError) as exc:
        raise HTTPException(503,'Local embedding batch failed. Previously indexed evidence remains available.') from exc
    finally:
        state.repository_busy = False


@router.delete('/{repo}', dependencies=local, status_code=204)
def remove(request: Request, repo: str, confirm: str):
    if confirm != repo:
        raise HTTPException(400,'Repository deletion requires matching confirmation.')
    with request.app.state.knowledge.connect(write=True) as db:
        db.execute('DELETE FROM collections WHERE id IN (SELECT id FROM repository_snapshots WHERE repo=?)',(repo,))
        db.execute('DELETE FROM repositories WHERE id=?',(repo,))
    return Response(status_code=204)
