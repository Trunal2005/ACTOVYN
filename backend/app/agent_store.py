"""SQLite migration and recovery for the local agent."""

AGENT_SCHEMA = """
ALTER TABLE meeting_findings ADD COLUMN approval_revision INTEGER NOT NULL DEFAULT 0;
CREATE TABLE agent_runs (
 id TEXT PRIMARY KEY, instruction TEXT NOT NULL, context TEXT NOT NULL,
 status TEXT NOT NULL, plan TEXT, preview TEXT, payload_hash TEXT, result TEXT, error TEXT,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, completed_at TEXT,
 model_calls INTEGER NOT NULL DEFAULT 0, planning_ms INTEGER, approval_wait_ms INTEGER
);
CREATE TABLE agent_steps (
 run_id TEXT NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
 step_id INTEGER NOT NULL, tool TEXT NOT NULL, status TEXT NOT NULL,
 started_at TEXT NOT NULL, finished_at TEXT, elapsed_ms INTEGER,
 PRIMARY KEY(run_id,step_id)
);
CREATE TABLE agent_events (
 seq INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
 status TEXT NOT NULL, at TEXT NOT NULL, step_id INTEGER, message TEXT NOT NULL
);
CREATE INDEX agent_events_run ON agent_events(run_id,seq);
CREATE TABLE agent_approvals (
 run_id TEXT PRIMARY KEY REFERENCES agent_runs(id) ON DELETE CASCADE,
 step_id INTEGER NOT NULL CHECK(step_id=4), payload_hash TEXT NOT NULL,
 decision TEXT NOT NULL, created_at TEXT NOT NULL, consumed_at TEXT
);
"""


def recover_agent(db):
    message = 'Backend restarted during this run. Check any recorded local draft before starting a new run.'
    db.execute("""INSERT INTO agent_events(run_id,status,at,message)
        SELECT id,'interrupted',CURRENT_TIMESTAMP,? FROM agent_runs
        WHERE status IN ('created','planning','validating','running','awaiting_approval','executing','verifying')""",
               (message,))
    db.execute("""UPDATE agent_steps SET status='interrupted',finished_at=CURRENT_TIMESTAMP
        WHERE status='running' AND run_id IN (
            SELECT id FROM agent_runs WHERE status IN ('created','planning','validating','running',
            'awaiting_approval','executing','verifying'))""")
    db.execute("""UPDATE agent_runs SET status='interrupted',error=?,updated_at=CURRENT_TIMESTAMP,
        completed_at=CURRENT_TIMESTAMP WHERE status IN
        ('created','planning','validating','running','awaiting_approval','executing','verifying')""", (message,))
