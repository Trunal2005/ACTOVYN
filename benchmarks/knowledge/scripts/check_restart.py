"""Start and restart an isolated backend using one temporary knowledge directory."""
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import httpx

BACKEND = Path(__file__).resolve().parents[3] / "backend"


@contextmanager
def backend(client, port, storage):
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
                               cwd=BACKEND, env={**os.environ, "ACTOVYN_KNOWLEDGE_DIR": storage},
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("The isolated backend exited before startup.")
            try:
                if client.get("/health").is_success:
                    break
            except httpx.TransportError:
                time.sleep(.1)
        else:
            raise RuntimeError("The isolated backend did not start.")
        yield
    finally:
        process.terminate()
        process.wait(timeout=15)


def main():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    with TemporaryDirectory(prefix="actovyn-restart-") as storage, httpx.Client(
        base_url=f"http://127.0.0.1:{port}/api/v1", trust_env=False, timeout=5
    ) as client:
        with backend(client, port, storage):
            created = client.post("/documents/upload", params={"collection": "personal", "filename": "restart.txt"},
                                  headers={"Content-Type": "application/octet-stream"},
                                  content=b"Persistence probe identifier PRISM-467.")
            created.raise_for_status()
            source = created.json()["source"]
            for _ in range(150):
                job = client.get(f"/knowledge/jobs/{source['job_id']}", params={"collection": "personal"}).json()
                if job["status"] in {"ready", "partial"}:
                    break
                if job["status"] in {"failed", "cancelled"}:
                    raise RuntimeError(job["warning"])
                time.sleep(.2)
            else:
                raise RuntimeError("The restart fixture did not index in time.")

        payload = {"collection_id": "personal", "query": "PRISM-467", "strategy": "keyword"}
        with backend(client, port, storage):
            evidence = client.post("/knowledge/search", json=payload).json()["evidence"]
            assert len(evidence) == 1 and evidence[0]["source_id"] == source["id"]
            assert client.delete(f"/documents/{source['id']}", params={"collection": "personal"}).status_code == 204
            assert client.post("/knowledge/search", json=payload).json()["evidence"] == []
            assert client.get(f"/knowledge/evidence/{evidence[0]['evidence_id']}", params={"collection": "personal"}).status_code == 404
    print("The isolated HTTP backend preserved evidence across a process restart and removed it after deletion.")


if __name__ == "__main__":
    main()
