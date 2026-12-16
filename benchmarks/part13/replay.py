"""Run each matched cohort against an isolated service and audit persisted effects."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks' / 'part12'))
import assisted as study


def counts(db_path):
    with sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True) as db:
        return dict(db.execute("""
            SELECT 'approval_consumptions', count(*) FROM agent_approvals WHERE consumed_at IS NOT NULL
            UNION ALL SELECT 'agent_write_results', count(*) FROM agent_runs WHERE payload_hash IS NOT NULL AND result IS NOT NULL
            UNION ALL SELECT 'meeting_drafts', count(*) FROM meeting_findings WHERE draft IS NOT NULL
            UNION ALL SELECT 'memory_facts', count(*) FROM sources WHERE kind='fact'
        """))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort', choices=('regression', 'fresh'))
    options = parser.parse_args()
    output = ROOT / 'test-output' / 'part-13'
    database = output / 'isolated-knowledge' / 'knowledge.sqlite3'
    starting = counts(database)
    study.OUT = output / options.cohort
    study.OUT.mkdir(parents=True, exist_ok=True)
    if options.cohort == 'fresh':
        study.CASES = Path(__file__).with_name('assisted-cases.txt')
    # The original study reads the knowledge DB relative to its output directory.
    def evaluate(client, mode, instruction, context, expected):
        result = original_evaluate(client, mode, instruction, context, expected)
        return result | {'instruction': instruction, 'selected_context': context}

    original_evaluate = study.evaluate
    study.evaluate = evaluate
    study.sqlite3 = SimpleNamespace(connect=lambda _path, **kwargs: sqlite3.connect(database.as_uri() + '?mode=ro', **kwargs))
    try:
        study.main()
    finally:
        study.sqlite3 = sqlite3
        study.evaluate = original_evaluate
    ending = counts(database)
    delta = {key: ending[key] - starting[key] for key in starting}
    (study.OUT / 'database-effect-delta.json').write_text(json.dumps(delta, indent=2), encoding='utf-8')
    assert not any(delta.values()), delta


if __name__ == '__main__':
    main()
