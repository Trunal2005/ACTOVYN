"""Benchmark the pinned local model. Run from the project root with httpx and optionally Playwright."""
import argparse
import asyncio
import json
import os
import subprocess
import sys
from threading import Event, Thread
from pathlib import Path
from time import perf_counter

import httpx
from pydantic import ValidationError

try:
    import psutil
except ImportError:
    psutil = None

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.inference import (  # noqa: E402
    CONTEXT, DEFAULT_MODEL, Extraction, InferenceError, SYSTEM_PROMPTS, api_client, eligible_models, validate_extraction,
)

CASES = (
    ("english", "What is 6 times 7? Give only the number.", "text", ("42",)),
    ("hinglish", "Hinglish mein ek line mein batao Git commit kya hota hai. 'changes' aur 'history' words use karo.", "text", ("changes", "history")),
    ("summary", "Summarize in one sentence: The team fixed the login bug and will release version 2.0 on Friday.", "text", ("login", "friday")),
    ("tasks", "Maya will publish the notes by Friday. Leo will check typography by Monday.", "extract", ("maya", "friday", "leo", "monday")),
    ("schema", "Nina must review the budget by Tuesday.", "extract", ("nina", "tuesday")),
    ("missing", "Someone needs to review the budget. No owner or due date was assigned.", "extract", ()),
    ("code", "Explain in one sentence what len([2, 4, 6]) returns in Python.", "text", ("3",)),
    ("plan", "Give three short ordered steps to review a shipped feature. Include test, evidence and report.", "text", ("test", "evidence", "report")),
)


async def sample(client, model, name, instruction, mode, required):
    prompt = {
        "model": model,
        "messages":[{"role":"system","content":SYSTEM_PROMPTS[mode]},{"role":"user","content":instruction}],
        "stream":True, "think":False, "keep_alive":"45s",
        "options":{"num_ctx":CONTEXT,"num_predict":400,"temperature":0,"num_gpu":0,"num_thread":6},
    }
    if mode == "extract":
        prompt["format"] = Extraction.model_json_schema()
    began = perf_counter()
    first = None
    chunks = []
    final = {}
    try:
        async with asyncio.timeout(85):
            async with client.stream("POST", "/api/chat", json=prompt) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    event = json.loads(line)
                    if event.get("error"):
                        raise RuntimeError("Ollama reported an error")
                    content = event.get("message", {}).get("content", "")
                    if content:
                        if first is None:
                            first = perf_counter() - began
                        chunks.append(content)
                    if event.get("done"):
                        final = event
    except (TimeoutError, httpx.HTTPError, OSError, RuntimeError, ValueError) as error:
        return {"case": name, "error": type(error).__name__}
    text = "".join(chunks).strip()
    valid = None
    correct = bool(text) and all(term in text.casefold() for term in required)
    if mode == "extract":
        try:
            parsed = validate_extraction(text, instruction)
            valid = True
            if name == "missing":
                correct = bool(parsed.items) and all(not item.owner and not item.deadline for item in parsed.items)
        except (ValidationError, InferenceError, RuntimeError, ValueError):
            valid = False
            correct = False
    generated = final.get("eval_count", 0)
    duration = final.get("eval_duration", 0)
    return {
        "case": name, "wall_s": round(perf_counter()-began, 3), "first_token_s": round(first, 3) if first is not None else None,
        "tokens": generated, "tokens_per_second": round(generated * 1e9 / duration, 2) if duration else None,
        "load_ms": round(final.get("load_duration", 0) / 1e6, 2), "schema_valid": valid,
        "rubric_pass": correct and bool(final), "response": text,
    }


def sample_memory(finished, measurements):
    if psutil is None:
        return
    try:
        owner = next((entry.pid for entry in psutil.net_connections(kind="tcp")
                      if entry.pid and entry.laddr.port == 11435 and entry.status == psutil.CONN_LISTEN), None)
    except psutil.AccessDenied:
        owner = None
    while not finished.is_set():
        total = 0
        if owner:
            try:
                root = psutil.Process(owner)
                total = sum(process.memory_info().rss for process in (root, *root.children(recursive=True)))
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                total = 0
        available = psutil.virtual_memory().available
        if total:
            measurements["ollama_and_runner_rss_bytes_peak"] = max(measurements.get("ollama_and_runner_rss_bytes_peak", 0), total)
        measurements["system_available_bytes_min"] = min(measurements.get("system_available_bytes_min", available), available)
        finished.wait(.4)


async def run(label, model):
    inventory = await eligible_models()
    candidate = next((entry for entry in inventory.models if entry.name == model), None)
    if candidate is None:
        raise RuntimeError("The pinned model was not found on the ACTOVYN Ollama loopback port.")
    finished = Event()
    memory = {}
    monitor = Thread(target=sample_memory, args=(finished, memory), daemon=True)
    monitor.start()
    try:
        async with api_client() as client:
            result = []
            if label == "baseline":
                await client.post("/api/generate", json={"model": model, "keep_alive": 0, "options": {"num_gpu": 0}})
            result.append(await sample(client, model, "warmup", "Reply with OK.", "text", ("ok",)))
            for case in CASES:
                measurement = await sample(client, model, *case)
                result.append(measurement)
                print(label, model, case[0], measurement.get("wall_s"), measurement.get("rubric_pass"), flush=True)
    finally:
        finished.set()
        monitor.join(timeout=2)
    summary = {"condition": label, "candidate": candidate.model_dump(), "samples": result, "memory": memory}
    tag = model.replace(":", "-").replace(".", "_")
    destination = ROOT / "test-output" / "part-02" / "benchmarks" / f"{label}-{tag}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--balanced", action="store_true", help="Keep balanced VYN active in an existing Chromium install.")
    parser.add_argument("--condition", choices=("baseline", "balanced"), default="baseline")
    args = parser.parse_args()
    if not args.balanced:
        asyncio.run(run(args.condition, args.model))
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("ACTOVYN_CHROMIUM") or None)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://localhost:5173/workspace")
        page.wait_for_selector("canvas[data-triangles]")
        project_python = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
        subprocess.run([str(project_python) if project_python.exists() else sys.executable, str(Path(__file__).resolve()),
                        "--condition", "balanced", "--model", args.model], check=True)
        browser.close()


if __name__ == "__main__":
    main()
