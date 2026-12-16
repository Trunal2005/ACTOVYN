"""SQLite migrations and private source storage."""
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from ..agent_store import AGENT_SCHEMA, recover_agent
from ..studio_store import STUDIO_SCHEMA

ROOT = Path(__file__).resolve().parents[3] / "data" / "knowledge"
ACTIVE = ("queued", "extracting", "chunking", "keyword_indexing", "embedding")

SCHEMA = """
CREATE TABLE collections (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO collections(id,name,description) VALUES ('personal','Personal','Your local documents and notes.');
CREATE TABLE sources (
 id TEXT PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
 family TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, current INTEGER NOT NULL DEFAULT 1,
 kind TEXT NOT NULL, name TEXT NOT NULL, digest TEXT NOT NULL, bytes INTEGER NOT NULL,
 note TEXT, origin TEXT, status TEXT NOT NULL DEFAULT 'queued', warning TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(collection_id,family,version)
);
CREATE INDEX by_collection ON sources(collection_id,current,kind);
CREATE INDEX by_digest ON sources(collection_id,digest);
CREATE TABLE chunks (
 id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
 ordinal INTEGER NOT NULL, location TEXT NOT NULL, text TEXT NOT NULL, digest TEXT NOT NULL,
 UNIQUE(source_id,ordinal)
);
CREATE TABLE vectors (
 chunk_id TEXT PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
 model TEXT NOT NULL, model_digest TEXT NOT NULL, dimensions INTEGER NOT NULL, vector BLOB NOT NULL
);
CREATE TABLE jobs (
 id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
 status TEXT NOT NULL, progress INTEGER NOT NULL DEFAULT 0, warning TEXT,
 cancel INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX one_job_per_source ON jobs(source_id)
 WHERE status IN ('queued','extracting','chunking','keyword_indexing','embedding');
CREATE TABLE query_runs (
 id INTEGER PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
 strategy TEXT NOT NULL, duration_ms INTEGER NOT NULL, citations INTEGER NOT NULL, outcome TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE file_gc (source_id TEXT PRIMARY KEY);
"""

FTS = """
CREATE VIRTUAL TABLE chunk_fts USING fts5(id UNINDEXED, text, tokenize='unicode61');
INSERT INTO chunk_fts SELECT id,text FROM chunks;
CREATE TRIGGER chunk_added AFTER INSERT ON chunks BEGIN
 INSERT INTO chunk_fts VALUES(new.id,new.text);
END;
CREATE TRIGGER chunk_removed AFTER DELETE ON chunks BEGIN
 DELETE FROM chunk_fts WHERE id=old.id;
END;
"""
JOB_EVENTS = """
CREATE TABLE job_events (
 seq INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
 phase TEXT NOT NULL, started_ms INTEGER NOT NULL
);
CREATE INDEX job_event_order ON job_events(job_id,seq);
"""
REPOSITORIES = """
CREATE TABLE repositories (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, remote TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE repository_snapshots (
 id TEXT PRIMARY KEY REFERENCES collections(id) ON DELETE CASCADE,
 repo TEXT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
 fingerprint TEXT NOT NULL, commit_sha TEXT, graph TEXT NOT NULL,
 truncated INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(repo,fingerprint)
);
CREATE INDEX repository_snapshot_order ON repository_snapshots(repo);
CREATE TABLE repository_files (
 snapshot TEXT NOT NULL REFERENCES repository_snapshots(id) ON DELETE CASCADE,
 path TEXT NOT NULL, digest TEXT NOT NULL, content TEXT NOT NULL,
 PRIMARY KEY(snapshot,path)
);
"""
MEETINGS = """
CREATE TABLE meetings (
 id TEXT PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
 title TEXT NOT NULL, mode TEXT NOT NULL, language_hint TEXT NOT NULL, language TEXT,
 status TEXT NOT NULL, warning TEXT, audio BLOB, duration_ms INTEGER,
 version INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE meeting_versions (
 meeting TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
 version INTEGER NOT NULL, source_id TEXT UNIQUE NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
 segments TEXT NOT NULL, original_text TEXT, PRIMARY KEY(meeting,version)
);
CREATE TABLE meeting_findings (
 id TEXT PRIMARY KEY, meeting TEXT NOT NULL, version INTEGER NOT NULL,
 kind TEXT NOT NULL, title TEXT NOT NULL, quote TEXT NOT NULL, evidence_id TEXT NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
 owner TEXT, deadline TEXT, review TEXT NOT NULL DEFAULT 'proposed', association TEXT, draft TEXT,
 FOREIGN KEY(meeting,version) REFERENCES meeting_versions(meeting,version) ON DELETE CASCADE
);
"""


def record_phase(db, job, phase):
    last = db.execute("SELECT phase FROM job_events WHERE job_id=? ORDER BY seq DESC LIMIT 1", (job,)).fetchone()
    if not last or last[0] != phase:
        db.execute("INSERT INTO job_events(job_id,phase,started_ms) VALUES (?,?,?)",
                   (job, phase, time.time_ns() // 1_000_000))


def phase_durations(db, job):
    events = db.execute("SELECT phase,started_ms FROM job_events WHERE job_id=? ORDER BY seq", (job,)).fetchall()
    durations = {}
    for first, second in zip(events, events[1:]):
        durations[first[0]] = durations.get(first[0], 0) + max(0, second[1] - first[1])
    return durations


class Store:
    def __init__(self, root=None):
        self.root = Path(root or os.environ.get("ACTOVYN_KNOWLEDGE_DIR") or ROOT)
        self.originals = self.root / "originals"
        self.staging = self.root / "staging"
        self.fts = False

    @contextmanager
    def connect(self, write=False):
        connection = sqlite3.connect(self.root / "knowledge.sqlite3", timeout=5, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        try:
            if write:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            if write:
                connection.commit()
        except BaseException:
            if write:
                connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        for directory in (self.originals, self.staging):
            directory.mkdir(parents=True, exist_ok=True)
            if directory.is_symlink() or directory.is_junction() or directory.resolve().parent != self.root.resolve():
                raise RuntimeError("Managed knowledge directories must stay inside the private data root.")
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 10:
                raise RuntimeError("The knowledge database requires a newer ACTOVYN release.")
            if version == 0:
                db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "PRAGMA user_version=1; COMMIT;")
            if version < 2:
                db.executescript("BEGIN IMMEDIATE;" + JOB_EVENTS + "PRAGMA user_version=2; COMMIT;")
            if version < 3:
                db.executescript("BEGIN IMMEDIATE; ALTER TABLE sources ADD COLUMN page_count INTEGER; PRAGMA user_version=3; COMMIT;")
            if version < 4:
                db.executescript("BEGIN IMMEDIATE;" + REPOSITORIES + "PRAGMA user_version=4; COMMIT;")
            if version < 5:
                db.executescript("BEGIN IMMEDIATE; ALTER TABLE repositories ADD COLUMN metadata TEXT; PRAGMA user_version=5; COMMIT;")
            if version < 6:
                db.executescript("BEGIN IMMEDIATE;" + MEETINGS + "PRAGMA user_version=6; COMMIT;")
            if version < 7:
                db.executescript("""BEGIN IMMEDIATE;
                    ALTER TABLE meeting_versions ADD COLUMN speech_config TEXT;
                    ALTER TABLE meeting_versions ADD COLUMN reviewed_at TEXT;
                    UPDATE meeting_findings SET review='needs_review' WHERE review='approved' AND kind='action'
                    AND EXISTS (SELECT 1 FROM meetings m WHERE m.id=meeting_findings.meeting
                                AND m.mode='audio' AND m.version=meeting_findings.version);
                    PRAGMA user_version=7;
                    COMMIT;""")
            if version < 8:
                db.executescript("BEGIN IMMEDIATE;" + AGENT_SCHEMA + "PRAGMA user_version=8; COMMIT;")
            if version < 9:
                db.executescript("""BEGIN IMMEDIATE;
                    CREATE TABLE IF NOT EXISTS document_page_reports (
                        source_id TEXT PRIMARY KEY REFERENCES sources(id) ON DELETE CASCADE,
                        outcomes TEXT NOT NULL
                    );
                    PRAGMA user_version=9; COMMIT;""")
            if version < 10:
                db.executescript("BEGIN IMMEDIATE;" + STUDIO_SCHEMA + "PRAGMA user_version=10; COMMIT;")
            try:
                db.execute("CREATE VIRTUAL TABLE temp.fts_probe USING fts5(text)")
                if not db.execute("SELECT 1 FROM sqlite_master WHERE name='chunk_fts'").fetchone():
                    db.executescript("BEGIN IMMEDIATE;" + FTS + "COMMIT;")
                self.fts = True
            except sqlite3.OperationalError as exc:
                if "no such module: fts5" not in str(exc):
                    raise
        with self.connect(write=True) as db:
            recover_agent(db)
            db.execute("UPDATE meetings SET status='interrupted', warning='Previous meeting operation was interrupted. Retry when ready.' WHERE status IN ('transcribing','analyzing')")
            db.execute("""UPDATE sources SET status=CASE WHEN EXISTS(SELECT 1 FROM chunks WHERE source_id=sources.id)
                       THEN 'partial' ELSE 'failed' END,warning='Previous indexing was interrupted. Retry when ready.'
                       WHERE id IN (SELECT source_id FROM jobs WHERE status IN
                       ('extracting','chunking','keyword_indexing','embedding'))""")
            db.execute("""UPDATE jobs SET status='failed',warning='Previous indexing was interrupted.'
                       WHERE status IN ('extracting','chunking','keyword_indexing','embedding')""")
            # A crash between a managed rename and SQLite commit leaves an orphan UUID.
            present = {row[0] for row in db.execute("SELECT id FROM sources")}
            for path in self.originals.glob("*.blob"):
                if re.fullmatch(r"[a-f0-9]{32}", path.stem) and path.stem not in present:
                    db.execute("INSERT OR IGNORE INTO file_gc VALUES (?)", (path.stem,))
        for path in self.staging.glob("*.part"):
            if re.fullmatch(r"[a-f0-9]{32}", path.stem):
                path.unlink(missing_ok=True)
        self.clean_files()

    def original(self, source):
        if not re.fullmatch(r"[a-f0-9]{32}", source):
            raise ValueError("Invalid managed identifier.")
        return self.originals / (source + ".blob")

    def clean_files(self):
        with self.connect(write=True) as db:
            for row in db.execute("SELECT source_id FROM file_gc").fetchall():
                try:
                    self.original(row[0]).unlink(missing_ok=True)
                except OSError:
                    continue
                db.execute("DELETE FROM file_gc WHERE source_id=?", (row[0],))
