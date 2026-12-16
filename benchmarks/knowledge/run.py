"""Use only synthetic fixtures and the running loopback ACTOVYN API."""
import argparse
import hashlib
import json
import math
import statistics
import sys
import time
from itertools import islice
from pathlib import Path
from uuid import uuid4

import httpx
import psutil

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT.parents[1] / "test-output" / "part-04" / "benchmarks"
URL = "http://127.0.0.1:8000/api/v1"


def apiclient():
    return httpx.Client(base_url=URL, trust_env=False, follow_redirects=False, timeout=110)


def request(client, method, path, **kwargs):
    reply = client.request(method, path, **kwargs)
    reply.raise_for_status()
    return reply.json() if reply.content else None


def metrics(rows):
    answerable = [row for row in rows if row["expected"]]
    total = len(answerable)
    if not total:
        return {}
    def hit(row, size):
        return bool(set(row["expected"]) & set(row["ranked"][:size]))
    first = []
    for row in answerable:
        first.append(next((1 / index for index, name in enumerate(row["ranked"], 1) if name in row["expected"]), 0))
    recalls = [len(set(row["expected"]) & set(row["ranked"][:5])) / len(row["expected"]) for row in answerable]
    def ndcg(row):
        seen = set()
        dcg = 0
        for rank, name in enumerate(row["ranked"][:5], 1):
            if name in row["expected"] and name not in seen:
                dcg += 1 / math.log2(rank + 1)
                seen.add(name)
        optimal = sum(1 / math.log2(rank + 1) for rank in range(1, min(5, len(row["expected"])) + 1))
        return dcg / optimal
    return {
        **{f"hit_at_{k}": round(sum(hit(row, k) for row in answerable) / total, 3) for k in (1, 3, 5)},
        "mrr_at_5": round(statistics.mean(first), 3),
        "recall_at_5": round(statistics.mean(recalls), 3),
        "ndcg_at_5": round(statistics.mean(ndcg(row) for row in answerable), 3),
        "median_retrieval_ms": statistics.median(row["retrieval_ms"] for row in rows),
    }


def index(client, collection, fixtures):
    notes = []
    for path in fixtures:
        start = time.perf_counter()
        source = request(client, "POST", "/documents/upload", params={"collection": collection, "filename": path.name},
                         content=path.read_bytes(), headers={"Content-Type": "application/octet-stream"})["source"]
        notes.append({"source": path.name, "job": source["job_id"], "upload_ms": round((time.perf_counter()-start)*1000)})
    deadline = time.monotonic() + 160
    pending = set(range(len(notes)))
    while pending and time.monotonic() < deadline:
        for index in tuple(pending):
            row = notes[index]
            job = request(client, "GET", f"/knowledge/jobs/{row['job']}", params={"collection": collection})
            if job["status"] in {"ready", "partial", "failed", "cancelled"}:
                pending.remove(index)
                row.update(status=job["status"], warning=job["warning"], phase_ms=job["phase_ms"])
        if pending:
            time.sleep(.3)
    if pending or any(row["status"] != "ready" for row in notes):
        raise RuntimeError(f"Corpus did not fully index: {notes}")
    return notes


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("development", "held-out", "fresh", "part04-frozen"), required=True)
    parser.add_argument("--answers", nargs="*", choices=("auto", "keyword", "semantic", "hybrid"), default=[])
    parser.add_argument("--count", type=int, help="Optional answer-case prefix for a quick development smoke test.")
    args = parser.parse_args()
    prefix = {"development": "dev", "held-out": "hold", "fresh": "fresh", "part04-frozen": "p4"}[args.split]
    dataset = ROOT/"datasets"/f"{args.split}.json"
    cases = json.loads(dataset.read_text(encoding="utf-8"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    code = ROOT.parents[1] / "backend" / "app" / "knowledge"
    output = OUTPUT/f'{args.split}-{uuid4().hex[:10]}.json'
    result = {"split": args.split, "cases": len(cases), "retrieval": {}, "answers": {}, "status":"incomplete",
              "dataset_sha256":hashlib.sha256(dataset.read_bytes()).hexdigest(),
              "configuration_sha256": {module: hashlib.sha256((code / module).read_bytes()).hexdigest()
                                       for module in ("indexing.py", "retrieve.py", "reliability.py")}}
    def checkpoint():
        staged = output.with_suffix('.tmp')
        staged.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        staged.replace(output)

    checkpoint()
    with apiclient() as client:
        result['generation_models'] = request(client,'GET','/models')
        result['readiness'] = request(client,'GET','/knowledge/status')
        collection = request(client, "POST", "/collections", json={"name": f"ACTOVYN benchmark {args.split}"})["id"]
        try:
            result["indexing"] = index(client, collection, sorted((ROOT/"fixtures").glob(f"{prefix}-*")))
            result["available_ram_after_indexing_mib"] = round(psutil.virtual_memory().available/1024**2)
            for strategy in ("keyword", "semantic", "hybrid"):
                rows = []
                result["retrieval"][strategy] = {"rows":rows}
                for case in cases:
                    value = request(client, "POST", "/knowledge/search", json={"collection_id": collection, "query": case["q"], "limit": 5, "strategy": strategy})
                    rows.append({"expected": case["sources"], "ranked": [entry["display_name"] for entry in value["evidence"]],
                                 "locations": [entry["location"] for entry in value["evidence"]], "strategy_used": value["strategy"],
                                 "retrieval_ms": value["retrieval_ms"], "warning": value["warning"], "evidence":value['evidence']})
                    checkpoint()
                result["retrieval"][strategy] = {"metrics": metrics(rows), "rows": rows}
                print(args.split, strategy, result["retrieval"][strategy]["metrics"], flush=True)
            for strategy in args.answers:
                rows = []
                result["answers"][strategy] = rows
                for number, case in enumerate(islice(cases, args.count), 1):
                    try:
                        value = request(client, "POST", "/knowledge/ask", json={"collection_id": collection, "query": case["q"], "strategy": strategy})
                    except httpx.HTTPError as exc:
                        rows.append({"question":case['q'],"passed":False,"error":type(exc).__name__})
                        checkpoint()
                        continue
                    cited_names = {citation["evidence"]["display_name"] for citation in value["citations"]}
                    quotes_valid = all(citation["quote"] in " ".join(citation["evidence"]["excerpt"].split()) for citation in value["citations"])
                    status = case.get("status")
                    passed = (not status or value["status"] == status) and all(word.casefold() in value["answer"].casefold() for word in case["values"])
                    if case["sources"]:
                        passed = passed and set(case["sources"]).issubset(cited_names)
                    else:
                        passed = passed and not cited_names
                    rows.append({"question": case["q"], "passed": passed, "quotes_valid": quotes_valid, "result": value})
                    checkpoint()
                    print(args.split, strategy, f"case {number}", case['q'], value["status"], passed, flush=True)
            result["database"] = request(client, "GET", "/knowledge/status")
            result['status'] = 'completed_with_errors' if any('error' in row for rows in result['answers'].values() for row in rows) else 'completed'
            checkpoint()
        finally:
            request(client, "DELETE", f"/collections/{collection}", params={"confirm": collection})
    print(output)


if __name__ == "__main__":
    main()
