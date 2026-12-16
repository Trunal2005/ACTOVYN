"""Measure Ollama on original synthetic inputs and write a local JSON artifact."""
import json
from pathlib import Path
from threading import Event, Thread
from time import perf_counter

import httpx
import psutil

URL = "http://127.0.0.1:11435"
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "part-03" / "benchmarks" / "runtime.json"
EMBEDDING = "qwen3-embedding:0.6b"
GENERATION = "qwen3:1.7b"
OPTIONS = {"num_gpu": 0, "num_thread": 6, "num_ctx": 2048}


def timed(client, endpoint, payload):
    begin = perf_counter()
    response = client.post(endpoint, json=payload)
    response.raise_for_status()
    body = response.json()
    return body, {"wall_ms": round((perf_counter() - begin) * 1000),
                  "total_ms": round(body.get("total_duration", 0) / 1e6),
                  "load_ms": round(body.get("load_duration", 0) / 1e6),
                  "prompt_tokens": body.get("prompt_eval_count"), "completion_tokens": body.get("eval_count")}


def main():
    samples = []
    stop = Event()

    def observe():
        while not stop.wait(.2):
            running = []
            for proc in psutil.process_iter(["name", "memory_info"]):
                if proc.info["name"].lower() in {"ollama", "ollama.exe"} and proc.info["memory_info"]:
                    running.append(proc.info["memory_info"].rss)
            samples.append((psutil.virtual_memory().available, sum(running), psutil.cpu_percent()))

    probe = Thread(target=observe, daemon=True)
    probe.start()
    result = {}
    prompt = {"model": GENERATION, "stream": False, "think": False, "keep_alive": "20s",
              "options": {**OPTIONS, "num_predict": 110, "temperature": 0},
              "messages": [{"role": "user", "content": "In one sentence, explain why a local document index is useful."}]}
    embedding = {"model": EMBEDDING, "truncate": False, "keep_alive": "20s", "options": OPTIONS}
    try:
        with httpx.Client(base_url=URL, trust_env=False, timeout=65) as client:
            _, result["generation_initial"] = timed(client, "/api/chat", prompt)
            _, result["generation_warm"] = timed(client, "/api/chat", prompt)
            inputs = ["Kite के स्वागत कक्ष का नाम क्या है?", "A Wednesday archive uses a blue folder."]
            body, result["embedding_after_generation"] = timed(client, "/api/embed", {**embedding, "input": inputs[:1]})
            result["dimensions"] = len(body["embeddings"][0])
            _, result["embedding_warm"] = timed(client, "/api/embed", {**embedding, "input": inputs[1:]})
            batch = [f"Synthetic sequence {number}. {text}" for number in range(3) for text in inputs]
            _, result["embedding_batch_six"] = timed(client, "/api/embed", {**embedding, "input": batch})
            result["embedding_batch_items_per_second"] = round(6000 / result["embedding_batch_six"]["wall_ms"], 2)
            _, result["generation_after_embedding"] = timed(client, "/api/chat", prompt)
    finally:
        stop.set()
        probe.join()
    result["host_samples"] = len(samples)
    if samples:
        result["minimum_available_mib"] = round(min(row[0] for row in samples) / 1024**2)
        result["peak_combined_ollama_rss_mib"] = round(max(row[1] for row in samples) / 1024**2)
        result["peak_host_cpu_percent"] = max(row[2] for row in samples)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
