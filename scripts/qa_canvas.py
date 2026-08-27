"""Live OpenCode check: surgical prompt must grow the board across diagram events."""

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


PROMPT = "Add a web app, an API, and Postgres, connected."
DUMP = ROOT / "docs" / "qa-reports" / "evals" / "live-surgical-dump.json"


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


def _counts(diagram: dict) -> tuple[int, int]:
    view = (diagram.get("views") or [{}])[0]
    return len(diagram.get("items") or []), len(view.get("connectors") or [])


def main() -> int:
    if not get_api_key():
        print("OPENCODE_KEY missing; live canvas was not verified.")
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
        payload.get("name")
        for name, payload in events
        if name == "tool" and isinstance(payload, dict)
    ]
    tools = [name for name in tools if isinstance(name, str) and name]
    diagrams: list[dict] = []
    todo_snaps: list[list[dict]] = []
    for name, payload in events:
        if name == "diagram" and isinstance(payload, dict):
            diagrams.append(payload)
        elif name == "todos" and isinstance(payload, dict):
            raw = payload.get("todos")
            if isinstance(raw, list):
                todo_snaps.append(
                    [
                        {"title": item.get("title"), "status": item.get("status")}
                        for item in raw
                        if isinstance(item, dict)
                    ]
                )
    counts = [_counts(diagram) for diagram in diagrams]
    growing = [
        nxt
        for prev, nxt in zip(counts, counts[1:])
        if nxt[0] > prev[0] or nxt[1] > prev[1]
    ]
    phases = [
        (payload.get("phase"), payload.get("summary"))
        for name, payload in events
        if name == "phase" and isinstance(payload, dict)
    ]
    execute_summaries = [
        str(summary)
        for phase, summary in phases
        if phase == "execute" and summary
    ]
    placing_two = [
        summary
        for summary in execute_summaries
        if summary.lower().startswith("placing ") and " and " in summary.lower()
    ]
    names = []
    if diagrams:
        names = [
            item.get("name")
            for item in diagrams[-1].get("items") or []
            if isinstance(item, dict) and item.get("name")
        ]
    print("events:", " ".join(kinds) or "(none)")
    print("tools:", ", ".join(tools) or "(none)")
    print("diagram counts:", counts)
    print("items:", ", ".join(str(name) for name in names) or "(none)")
    print("execute:", " | ".join(execute_summaries) or "(none)")
    if "error" in kinds:
        err = next(payload for name, payload in events if name == "error")
        print("error:", err)
        return 1
    if "finish" not in [phase for phase, _summary in phases] and "done" not in kinds:
        print("stream ended without finish/done")
        return 1
    if any(name == "replace_diagram" for name in tools) and not any(
        name in {"add_item", "connect"} for name in tools
    ):
        print("live canvas used replace_diagram without named ops")
        return 1
    if len(growing) < 2:
        print("need ≥2 strictly increasing event:diagram before finish")
        return 1
    if placing_two:
        print("chip froze on first-two-Add:", placing_two)
        return 1
    all_in_progress = any(
        snap
        and all(item.get("status") == "in_progress" for item in snap)
        and len(snap) > 1
        for snap in todo_snaps
    )
    add_done_after_item = any(
        item.get("status") == "done" and str(item.get("title") or "").lower().startswith("add ")
        for snap in todo_snaps
        for item in snap
    )
    if all_in_progress or not add_done_after_item:
        print("todos were not incremental after add_item")
        return 1
    DUMP.write_text(
        json.dumps(
            {
                "prompt": PROMPT,
                "slice": "surgical",
                "phases": [{"phase": phase, "summary": summary} for phase, summary in phases],
                "tools": [
                    payload
                    for name, payload in events
                    if name == "tool" and isinstance(payload, dict)
                ],
                "todo_snaps": todo_snaps,
                "diagrams": [
                    {
                        "items": item_n,
                        "connectors": conn_n,
                        "rectangles": len((diagram.get("views") or [{}])[0].get("rectangles") or []),
                        "names": [
                            item.get("name")
                            for item in diagram.get("items") or []
                            if isinstance(item, dict) and item.get("name")
                        ],
                    }
                    for diagram, (item_n, conn_n) in zip(diagrams, counts)
                ],
                "gates": {
                    "H_placing_two": placing_two,
                    "H_execute_summaries": execute_summaries,
                    "I_increasing_diagrams": len(growing),
                    "I_diagram_count": len(diagrams),
                    "J_all_in_progress": all_in_progress,
                    "J_add_done_after_item": add_done_after_item,
                    "mutating_tools": [name for name in tools if name != "search_icons" and name != "get_diagram"],
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("live canvas ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
