"""Live OpenCode Go check: one tiny prompt that must call a board tool."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server"
sys.path.insert(0, str(SERVER))

from fastapi.testclient import TestClient  # noqa: E402

from app.llm import get_api_key, model_name  # noqa: E402
from app.main import app  # noqa: E402


PROMPT = "Add one item named Probe at tile 0,0 with icon server. Call add_item. Then stop."


def _parse_sse(text: str) -> list[tuple[str, object]]:
    events: list[tuple[str, object]] = []
    event_name = "message"
    data_lines: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        if line == "":
            if data_lines:
                payload = "\n".join(data_lines)
                try:
                    parsed = json.loads(payload)
                except json.JSONDecodeError:
                    parsed = payload
                events.append((event_name, parsed))
            event_name = "message"
            data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            event_name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    if data_lines:
        payload = "\n".join(data_lines)
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError:
            parsed = payload
        events.append((event_name, parsed))
    return events


def main() -> int:
    if not get_api_key():
        print("OPENCODE_KEY missing; live chat was not verified.")
        return 2
    print(f"live model={model_name()}")
    body = {
        "messages": [{"role": "user", "content": PROMPT}],
        "diagram": {"items": [], "views": [{"items": [], "connectors": []}]},
    }
    client = TestClient(app)
    with client.stream("POST", "/api/chat/stream", json=body, timeout=180.0) as response:
        if response.status_code != 200:
            print(f"HTTP {response.status_code}: {response.read().decode()}")
            return 1
        raw = "".join(response.iter_text())
    events = _parse_sse(raw)
    kinds = [name for name, _payload in events]
    tools = [
        payload.get("name") if isinstance(payload, dict) else None
        for name, payload in events
        if name == "tool"
    ]
    tools = [name for name in tools if name]
    items: list[str] = []
    for name, payload in events:
        if name != "diagram" or not isinstance(payload, dict):
            continue
        items = [item.get("name") for item in payload.get("items") or [] if item.get("name")]
    print("events:", " ".join(kinds) or "(none)")
    print("tools:", ", ".join(tools) or "(none)")
    print("items:", ", ".join(items) or "(none)")
    phases = [
        payload.get("phase")
        for name, payload in events
        if name == "phase" and isinstance(payload, dict)
    ]
    phases = [phase for phase in phases if isinstance(phase, str)]
    print("phases:", " ".join(phases) or "(none)")
    mutating = {"add_item", "replace_diagram", "move_item", "connect", "update_item"}
    called = bool(mutating.intersection(tools)) or "Probe" in items
    finished = "done" in kinds

    def has_seq(seen: list[str], required: list[str]) -> bool:
        iterator = iter(seen)
        return all(item in iterator for item in required)

    if "error" in kinds:
        err = next(payload for name, payload in events if name == "error")
        print("error:", err)
        return 1
    if not has_seq(phases, ["plan", "execute", "observe"]):
        print("live call did not walk plan -> execute -> observe")
        return 1
    if not called:
        print("live call did not use a board tool")
        return 1
    if not finished:
        print("stream ended without done")
        return 1
    print("live tool call ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
