"""Part 09 private storage within the existing SQLite knowledge database."""

STUDIO_SCHEMA = """
CREATE TABLE IF NOT EXISTS artifacts (
 id TEXT PRIMARY KEY,
 collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 legacy_id TEXT,
 UNIQUE(collection_id, legacy_id)
);
CREATE INDEX IF NOT EXISTS artifacts_by_collection ON artifacts(collection_id, updated_at);
CREATE TABLE IF NOT EXISTS artifact_revisions (
 artifact_id TEXT NOT NULL REFERENCES artifacts(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL,
 content TEXT NOT NULL,
 provenance TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(artifact_id, revision)
);
CREATE TABLE IF NOT EXISTS artifact_exports (
 id TEXT PRIMARY KEY,
 artifact_id TEXT NOT NULL,
 revision INTEGER NOT NULL,
 format TEXT NOT NULL,
 filename TEXT NOT NULL,
 content BLOB NOT NULL,
 sha256 TEXT NOT NULL,
 bytes INTEGER NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(artifact_id,revision,format),
 FOREIGN KEY(artifact_id,revision) REFERENCES artifact_revisions(artifact_id,revision) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS workflow_templates (
 id TEXT PRIMARY KEY,
 revision INTEGER NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS workflow_template_revisions (
 template_id TEXT NOT NULL REFERENCES workflow_templates(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL,
 name TEXT NOT NULL,
 description TEXT NOT NULL,
 workflow TEXT NOT NULL,
 workflow_version INTEGER NOT NULL,
 contract TEXT NOT NULL,
 source_run TEXT,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(template_id, revision)
);
CREATE TABLE IF NOT EXISTS workflow_template_runs (
 request_id TEXT PRIMARY KEY,
 template_id TEXT NOT NULL,
 revision INTEGER NOT NULL,
 fingerprint TEXT NOT NULL,
 run_id TEXT UNIQUE NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
 FOREIGN KEY(template_id,revision) REFERENCES workflow_template_revisions(template_id,revision) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS repository_git_history (
 repo TEXT PRIMARY KEY REFERENCES repositories(id) ON DELETE CASCADE,
 data TEXT NOT NULL,
 imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS repository_public_details (
 repo TEXT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
 kind TEXT NOT NULL,
 number INTEGER NOT NULL,
 data TEXT NOT NULL,
 fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(repo,kind,number)
);
"""
