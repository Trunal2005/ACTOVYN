"""Inspect established TCP connections of ACTOVYN and its dedicated Ollama process during one run."""
import ipaddress
import json
from pathlib import Path
from time import monotonic, sleep

import httpx
import psutil

URL = "http://127.0.0.1:8000/api/v1"
PORTS = {8000, 11435}


def listeners():
    return {
        entry.laddr.port: entry.pid for entry in psutil.net_connections(kind="tcp")
        if entry.pid and entry.status == psutil.CONN_LISTEN and entry.laddr.ip == "127.0.0.1" and entry.laddr.port in PORTS
    }


def sample(pids):
    external = 0
    loopback = 0
    inaccessible = 0
    observations = set()
    for pid in pids:
        try:
            process = psutil.Process(pid)
            family = [process, *process.children(recursive=True)]
            for member in family:
                for socket in member.net_connections(kind="tcp"):
                    if socket.raddr and socket.status == psutil.CONN_ESTABLISHED:
                        observations.add((socket.laddr, socket.raddr))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            inaccessible += 1
    for _, peer in observations:
        if ipaddress.ip_address(peer.ip).is_loopback:
            loopback += 1
        else:
            external += 1
    return loopback, external, inaccessible


def run():
    processes = listeners()
    if set(processes) != PORTS:
        raise RuntimeError("The two dedicated loopback listeners are required.")
    with httpx.Client(trust_env=False, timeout=5.0, base_url=URL) as client:
        info = client.get("/models")
        info.raise_for_status()
        model = info.json()["default"]
        created = client.post("/ai/runs", json={
            "prompt": "Explain in six concise sentences how to review a small code change.",
            "mode": "text", "model": model,
        })
        created.raise_for_status()
        identifier = created.json()["id"]
        checks = []
        begin = monotonic()
        while monotonic() - begin < 90:
            checks.append(sample(processes.values()))
            state = client.get(f"/ai/runs/{identifier}")
            state.raise_for_status()
            data = state.json()
            if data["status"] in ("completed", "cancelled", "error"):
                break
            sleep(.18)
        else:
            raise RuntimeError("Run did not finish before the sample deadline.")
    report = {
        "model": model,
        "status": data["status"],
        "elapsed_s": round(monotonic() - begin, 2),
        "samples": len(checks),
        "max_established_loopback_sockets": max(entry[0] for entry in checks),
        "max_established_non_loopback_sockets": max(entry[1] for entry in checks),
        "max_inaccessible_process_groups": max(entry[2] for entry in checks),
        "method": "TCP snapshots of the loopback backend, dedicated Ollama listener and their children. No firewall changes.",
    }
    output = Path("test-output/part-02/measurements/loopback-inference.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert report["status"] == "completed" and report["max_established_non_loopback_sockets"] == 0


if __name__ == "__main__":
    run()
