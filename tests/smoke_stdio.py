"""Quick end-to-end smoke test of the stdio MCP server.

Boots ``python -m python_patterns_mcp`` as a subprocess, sends a small
sequence of JSON-RPC frames, and prints the parsed responses.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    proc = subprocess.Popen(
        [sys.executable, "-m", "python_patterns_mcp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        cwd=Path(__file__).resolve().parent.parent,
    )
    assert proc.stdin and proc.stdout and proc.stderr

    def send(msg: dict) -> None:
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    detect_source = (
        "import threading\n"
        "class Logger:\n"
        "    _instance = None\n"
        "    _lock = threading.Lock()\n"
        "    def __new__(cls):\n"
        "        if cls._instance is None:\n"
        "            with cls._lock:\n"
        "                if cls._instance is None:\n"
        "                    cls._instance = super().__new__(cls)\n"
        "        return cls._instance\n"
        "    @classmethod\n"
        "    def get_instance(cls):\n"
        "        return cls()\n"
    )

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "smoke", "version": "0.0.1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "ping", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "list_patterns", "arguments": {"category": "Creational"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "detect_pattern", "arguments": {"source": detect_source}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
         "params": {"name": "generate_pattern",
                    "arguments": {"pattern": "singleton", "type_name": "Config"}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
         "params": {"name": "pattern_examples",
                    "arguments": {"pattern": "iterator", "include_source": False}}},
    ]

    for req in requests:
        send(req)
    proc.stdin.flush()

    deadline = time.time() + 10
    expected_ids = {r["id"] for r in requests if "id" in r}
    responses: dict[int, dict] = {}
    while time.time() < deadline and set(responses) < expected_ids:
        line = proc.stdout.readline()
        if not line:
            break
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "id" in obj and obj["id"] is not None:
            responses[obj["id"]] = obj

    # Now that we've collected everything we wanted, signal the server to stop.
    try:
        proc.stdin.close()
    except BrokenPipeError:
        pass

    proc.wait(timeout=5)

    print(f"Received {len(responses)} response(s) on stdout")
    print()

    def show(rid: int, label: str, render):
        obj = responses.get(rid)
        if obj is None:
            print(f"[{label}] MISSING")
            return
        if "error" in obj:
            print(f"[{label}] ERROR: {obj['error']}")
            return
        try:
            render(obj["result"])
        except Exception as e:  # noqa: BLE001
            print(f"[{label}] could not render: {e}; raw: {obj['result']}")

    show(1, "initialize",
         lambda r: print(f"[initialize] serverInfo={r['serverInfo']}"))
    show(2, "tools/list",
         lambda r: print(f"[tools/list] {len(r['tools'])} tools: "
                         + ", ".join(t["name"] for t in r["tools"])))
    show(3, "ping",
         lambda r: print(f"[ping] {json.loads(r['content'][0]['text'])}"))
    show(4, "list_patterns(Creational)",
         lambda r: print(f"[list_patterns] {json.loads(r['content'][0]['text'])['count']} entries"))
    show(5, "detect_pattern", _render_detect)
    show(6, "generate_pattern(Config)", _render_gen)
    show(7, "pattern_examples(iterator)", _render_examples)

    if proc.stderr:
        err = proc.stderr.read()
        if err.strip():
            print("\n--- server stderr ---")
            print(err)

    return 0 if len(responses) >= 7 else 1


def _render_detect(result: dict) -> None:
    data = json.loads(result["content"][0]["text"])
    print(f"[detect_pattern] {data['hit_count']} hit(s); errors={data['errors']}")
    for h in data["hits"]:
        print(f"  • {h['pattern']} @ {h['location']} "
              f"(conf={h['confidence']}, signals={len(h['signals'])})")


def _render_gen(result: dict) -> None:
    data = json.loads(result["content"][0]["text"])
    print(f"[generate_pattern] produced {data['file_count']} file: "
          f"{data['files'][0]['file_name']}")
    snippet = data["files"][0]["source"].splitlines()[:5]
    for line in snippet:
        print(f"     | {line}")
    print("     | ...")


def _render_examples(result: dict) -> None:
    data = json.loads(result["content"][0]["text"])
    print(f"[pattern_examples] pattern={data['pattern']['id']}, "
          f"files={data['example_count']}: "
          + ", ".join(f["file_name"] for f in data["files"]))


if __name__ == "__main__":
    sys.exit(main())
