"""Derive scalar results from the recorded cases without calling a model."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parents[1] / "test-output" / "part-03" / "benchmarks"


def summary(split):
    path = OUTPUT / f"{split}.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    cases = json.loads((ROOT / "datasets" / f"{split}.json").read_text(encoding="utf-8"))
    stats = {"cases": len(cases), "corpus_sources": len(records["indexing"]),
             "retrieval": {mode: score["metrics"] for mode, score in records["retrieval"].items()},
             "database_bytes": records["database"]["database_bytes"], "vectors": records["database"]["vectors"],
             "embedding_payload_bytes": records["database"]["vectors"] * 4096}
    durations = {}
    for row in records["indexing"]:
        for stage, duration in {"upload": row["upload_ms"], **row["phase_ms"]}.items():
            durations.setdefault(stage, []).append(duration)
    stats["median_indexing_ms"] = {stage: statistics.median(values) for stage, values in durations.items()}
    stats["answers"] = {}
    for strategy, rows in records["answers"].items():
        answers = Counter()
        failures = []
        for row, case in zip(rows, cases):
            result = row["result"]
            answered = bool(result["citations"])
            answers["correct"] += row["passed"]
            answers["generation_calls"] += result["model"] is not None
            answers["correct_answerable"] += bool(case["sources"]) and row["passed"]
            answers["answerable"] += bool(case["sources"])
            answers["correct_abstentions"] += not case["sources"] and row["passed"]
            answers["unanswerable"] += not case["sources"]
            answers["unsupported_on_unanswerable"] += not case["sources"] and answered
            answers["responses_with_citations"] += answered
            for citation in result["citations"]:
                item = citation["evidence"]
                answers["citations"] += 1
                answers["literal_quotes"] += citation["quote"] in " ".join(item["excerpt"].split())
                answers["matching_excerpt_hashes"] += item["content_hash"] == sha256(item["excerpt"].encode()).hexdigest()
            if not row["passed"]:
                failures.append({"case": case["q"], "answer": result["answer"], "status": result["status"]})
        stats["answers"][strategy] = {**answers, "median_retrieval_ms": statistics.median(row["result"]["retrieval_ms"] for row in rows),
                                      "median_generation_ms": statistics.median(row["result"]["generation_ms"] for row in rows),
                                      "median_total_ms": statistics.median(row["result"]["retrieval_ms"] + row["result"]["generation_ms"] for row in rows),
                                      "failures": failures}
    return stats


if __name__ == "__main__":
    result = {split: summary(split) for split in ("development", "held-out", "fresh") if (OUTPUT / f"{split}.json").exists()}
    report = json.dumps(result, indent=2, ensure_ascii=False)
    (OUTPUT / "summary.json").write_text(report, encoding="utf-8")
    print(report)
