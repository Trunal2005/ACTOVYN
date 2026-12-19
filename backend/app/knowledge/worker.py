"""Persist each ingestion phase. One worker uses one parser process at a time."""
import asyncio
import itertools
import json
import logging
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from time import monotonic
from threading import Event

import httpx
import psutil

from .indexing import BINARY_VECTOR, DIMENSIONS, EMBED_DIGEST, EMBED_MODEL, MAX_CHUNKS, chunk_blocks, digest, embed, embedding_ready
from .store import record_phase

ACTIVE_STATES = ("queued", "extracting", "chunking", "keyword_indexing", "embedding")
logger = logging.getLogger(__name__)


class JobCancelled(Exception):
    pass


class JobFailure(Exception):
    pass


class Worker:
    def __init__(self, store):
        self.store = store
        self.wake = asyncio.Event()
        self.task = None
        self.latest = None

    def start(self):
        self.task = asyncio.create_task(self.loop())

    async def close(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task

    async def loop(self):
        while True:
            self.wake.clear()
            with self.store.connect() as db:
                job = db.execute("SELECT id,source_id FROM jobs WHERE status='queued' ORDER BY rowid LIMIT 1").fetchone()
            if job is None:
                try:
                    await asyncio.wait_for(self.wake.wait(), 2)
                except TimeoutError:
                    self.store.clean_files()
                continue
            try:
                await self.process(job["id"], job["source_id"])
            except JobCancelled:
                self.finish(job["id"], job["source_id"], "cancelled", "Indexing cancelled. Retry to finish.")
            except JobFailure as error:
                self.finish(job["id"], job["source_id"], "failed", str(error))
            except Exception as error:
                logger.warning("Knowledge job failed internally (%s)", type(error).__name__)
                self.finish(job["id"], job["source_id"], "failed", "The local indexer encountered an unexpected error.")

    def advance(self, db, job, source, state, progress):
        record = db.execute("SELECT cancel FROM jobs WHERE id=?", (job,)).fetchone()
        if not record or record[0]:
            raise JobCancelled()
        db.execute("UPDATE jobs SET status=?,progress=? WHERE id=?", (state, progress, job))
        record_phase(db, job, state)
        db.execute("UPDATE sources SET status=? WHERE id=?", (state, source))

    def stage(self, job, source, state, progress):
        with self.store.connect(write=True) as db:
            self.advance(db, job, source, state, progress)

    def finish(self, job, source, state, warning=None):
        with self.store.connect(write=True) as db:
            if not db.execute("SELECT 1 FROM jobs WHERE id=?", (job,)).fetchone():
                return
            db.execute("UPDATE jobs SET status=?,progress=100,warning=? WHERE id=?", (state, warning, job))
            record_phase(db, job, state)
            db.execute("UPDATE sources SET status=?,warning=? WHERE id=?", (state, warning, source))
        self.latest = (job, state, monotonic())

    def parse(self, job, source, kind, stopped):
        path = self.store.original(source)
        if path.is_symlink() or not path.is_file():
            raise JobFailure("The managed original is unavailable or linked.")
        deadline = monotonic() + 32
        with subprocess.Popen(
            [sys.executable, "-m", "app.knowledge.extract", str(path), kind],
            cwd=Path(__file__).resolve().parents[2],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ) as process:
            try:
                while True:
                    try:
                        output, _ = process.communicate(timeout=.2)
                        break
                    except subprocess.TimeoutExpired:
                        if stopped.is_set():
                            raise JobCancelled()
                        with self.store.connect() as db:
                            job_state = db.execute("SELECT cancel FROM jobs WHERE id=?", (job,)).fetchone()
                        if not job_state or job_state[0]:
                            raise JobCancelled()
                        if monotonic() >= deadline:
                            raise JobFailure("The file exceeded the local extraction time limit.")
                        with suppress(psutil.NoSuchProcess, psutil.AccessDenied):
                            if psutil.Process(process.pid).memory_info().rss > 360 * 1024**2:
                                raise JobFailure("The file exceeded the local parser memory budget.")
            except BaseException:
                if process.poll() is None:
                    with suppress(psutil.NoSuchProcess,psutil.AccessDenied):
                        for child in reversed(psutil.Process(process.pid).children(recursive=True)):
                            with suppress(psutil.NoSuchProcess,psutil.AccessDenied):
                                child.kill()
                    with suppress(ProcessLookupError):
                        process.kill()
                process.communicate()
                raise
        if process.returncode or not output or len(output) > 6_000_000:
            raise JobFailure("The parser could not safely read this file.")
        extracted = json.loads(output)
        if "error" in extracted:
            raise JobFailure(extracted["error"])
        return extracted

    async def process(self, job, source):
        self.stage(job, source, "extracting", 10)
        with self.store.connect() as db:
            record = db.execute("SELECT * FROM sources WHERE id=?", (source,)).fetchone()
        if record is None:
            raise JobCancelled()
        if record["kind"] in ("note", "fact"):
            extracted = {"blocks": [({"line": 1}, record["note"])], "warnings": []}
        else:
            stopped = Event()
            try:
                extracted = await asyncio.to_thread(self.parse, job, source, record["kind"], stopped)
            finally:
                stopped.set()
        self.stage(job, source, "chunking", 32)
        if 'page_report' in extracted:
            with self.store.connect(write=True) as db:
                db.execute("""INSERT INTO document_page_reports(source_id,outcomes) VALUES(?,?)
                           ON CONFLICT(source_id) DO UPDATE SET outcomes=excluded.outcomes""",
                           (source,json.dumps(extracted['page_report'])))
                db.execute("UPDATE sources SET page_count=? WHERE id=?", (extracted.get("page_count"), source))
        chunks = list(itertools.islice(chunk_blocks(extracted["blocks"]), MAX_CHUNKS + 1))
        warnings = list(extracted["warnings"])
        if len(chunks) > MAX_CHUNKS:
            warnings.append("Chunk limit reached; the index covers only the accepted prefix.")
            chunks = chunks[:MAX_CHUNKS]
        if not chunks:
            raise JobFailure(" ".join(warnings) if warnings else "No usable evidence was found.")
        entries = []
        for number, (location, content) in enumerate(chunks):
            encoded = json.dumps(location, ensure_ascii=False, sort_keys=True)
            entries.append((digest(f"{source}/{number}/{encoded}/{content}")[:32], source, number, encoded, content, digest(content)))
        with self.store.connect(write=True) as db:
            self.advance(db, job, source, "keyword_indexing", 42)
            db.execute("UPDATE sources SET page_count=? WHERE id=?", (extracted.get("page_count"), source))
            db.execute("DELETE FROM chunks WHERE source_id=?", (source,))
            db.executemany("INSERT INTO chunks(id,source_id,ordinal,location,text,digest) VALUES (?,?,?,?,?,?)", entries)
            frontier = db.execute("SELECT max(version) FROM sources WHERE collection_id=? AND family=? AND current=1",
                                  (record["collection_id"], record["family"])).fetchone()[0]
            if frontier is None or record["version"] >= frontier:
                db.execute("UPDATE sources SET current=(id=?) WHERE collection_id=? AND family=?",
                           (source, record["collection_id"], record["family"]))
        if not await embedding_ready():
            warnings.append("Semantic index unavailable. Keyword search remains available; reindex to retry.")
        else:
            for first in range(0, len(entries), 6):
                self.stage(job, source, "embedding", 50 + int(45 * first / len(entries)))
                batch = entries[first:first + 6]
                try:
                    vectors = await embed([entry[4] for entry in batch])
                except (httpx.HTTPError, ValueError, TypeError, KeyError):
                    warnings.append("Embedding failed. Keyword indexing succeeded; reindex to retry.")
                    break
                with self.store.connect(write=True) as db:
                    self.advance(db, job, source, "embedding", 50 + int(45 * min(first + len(batch), len(entries)) / len(entries)))
                    db.executemany("INSERT INTO vectors(chunk_id,model,model_digest,dimensions,vector) VALUES (?,?,?,?,?)",
                                   [(entry[0], EMBED_MODEL, EMBED_DIGEST, DIMENSIONS, BINARY_VECTOR.pack(*vector))
                                    for entry, vector in zip(batch, vectors, strict=True)])
        self.stage(job, source, "embedding" if not warnings else "keyword_indexing", 98)
        self.finish(job, source, "partial" if warnings else "ready", " ".join(warnings) or None)
