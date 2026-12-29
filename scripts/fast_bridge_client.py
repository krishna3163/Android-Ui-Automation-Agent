#!/usr/bin/env python3
"""Persistent TCP NDJSON client with batch pipelining and latency telemetry for Android UI automation."""

from __future__ import annotations

import json
import socket
import sys
import time
import uuid
from pathlib import Path
from typing import Any


class FastBridgeClient:
    """Keep-alive NDJSON client connected over `adb forward tcp:8765 tcp:8765`."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765, timeout: float = 10.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._rfile: Any = None
        self.latencies_ms: list[float] = []

    def connect(self, retries: int = 3) -> None:
        delay = 0.05
        for attempt in range(1, retries + 1):
            try:
                sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self._sock = sock
                self._rfile = sock.makefile("r", encoding="utf-8", newline="\n")
                return
            except OSError:
                if attempt == retries:
                    raise
                time.sleep(delay)
                delay *= 2

    def close(self) -> None:
        if self._rfile is not None:
            try:
                self._rfile.close()
            except OSError:
                pass
            self._rfile = None
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def send(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self._sock is None or self._rfile is None:
            self.connect()
        assert self._sock is not None and self._rfile is not None

        req = dict(payload)
        req.setdefault("id", f"req_{uuid.uuid4().hex[:8]}")
        line = json.dumps(req, separators=(",", ":")) + "\n"

        t0 = time.perf_counter()
        self._sock.sendall(line.encode("utf-8"))
        resp_line = self._rfile.readline()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.latencies_ms.append(elapsed_ms)

        if not resp_line:
            self.close()
            raise ConnectionError("Bridge closed connection unexpectedly")
        return json.loads(resp_line)

    def run_batch(self, steps: list[dict[str, Any]], halt_on_fail: bool = True) -> dict[str, Any]:
        """Pipeline multiple deterministic steps in a single IPC round-trip."""
        return self.send({
            "op": "BATCH",
            "haltOnFail": halt_on_fail,
            "steps": steps,
        })

    def latency_summary(self) -> dict[str, float]:
        if not self.latencies_ms:
            return {"count": 0, "p50Ms": 0.0, "p95Ms": 0.0, "maxMs": 0.0}
        ordered = sorted(self.latencies_ms)
        n = len(ordered)
        p50 = ordered[int(0.50 * (n - 1))]
        p95 = ordered[int(0.95 * (n - 1))]
        return {
            "count": float(n),
            "p50Ms": round(p50, 2),
            "p95Ms": round(p95, 2),
            "maxMs": round(ordered[-1], 2),
        }


def compile_playbook_to_batch(playbook: dict[str, Any], variables: dict[str, str]) -> list[dict[str, Any]]:
    """Convert a playbook JSON into compact pipelined BATCH steps."""
    compiled: list[dict[str, Any]] = []
    for step in playbook.get("steps", []):
        sel: dict[str, Any] = {}
        selectors = step.get("selectors", [])
        if selectors:
            first = selectors[0]
            if "resourceId" in first:
                sel["r"] = first["resourceId"]
            elif "contentDescription" in first:
                sel["d"] = first["contentDescription"]
            elif "text" in first:
                sel["t"] = first["text"]
            elif "relBounds" in first:
                sel["rb"] = first["relBounds"]

        entry: dict[str, Any] = {
            "op": step["action"],
            "waitMs": int(step.get("timeoutMs", 1500)),
        }
        if sel:
            entry["sel"] = sel
        if "valueTemplate" in step:
            val = step["valueTemplate"]
            for k, v in variables.items():
                val = val.replace(f"${{{k}}}", v)
            entry["v"] = val
        if "postCondition" in step:
            entry["post"] = step["postCondition"]
        compiled.append(entry)
    return compiled


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: fast_bridge_client.py <compile|ping> [playbook.json] [var=value ...]")
        return 1

    cmd = sys.argv[1]
    if cmd == "compile":
        if len(sys.argv) < 3:
            print("compile requires playbook.json")
            return 1
        playbook = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        vars_map: dict[str, str] = {}
        for arg in sys.argv[3:]:
            if "=" in arg:
                k, v = arg.split("=", 1)
                vars_map[k] = v
        print(json.dumps({
            "op": "BATCH",
            "haltOnFail": True,
            "steps": compile_playbook_to_batch(playbook, vars_map),
        }, separators=(",", ":")))
        return 0

    if cmd == "ping":
        client = FastBridgeClient()
        try:
            resp = client.send({"op": "PING"})
            print(json.dumps({"response": resp, "latency": client.latency_summary()}, indent=2))
            return 0
        finally:
            client.close()

    print(f"Unknown command: {cmd}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
