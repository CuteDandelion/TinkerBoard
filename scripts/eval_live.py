"""Live OpenCode Go evals against POST /api/chat/stream. Fail closed without a key.

n=10/20/50 is a stratified sample (`sample_prompt_bank`), not PROMPT_BANK[:n].
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from copy import deepcopy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server"
DUMP_DIR = ROOT / "docs" / "qa-reports" / "evals" / "live"
BREAK_DIR = ROOT / "docs" / "qa-reports" / "trust-break"
sys.path.insert(0, str(SERVER))
sys.path.insert(0, str(ROOT / "scripts"))

from fastapi.testclient import TestClient  # noqa: E402

from app.diagram import coerce_diagram  # noqa: E402
from app.eval_scorer import (  # noqa: E402
    MUTATING_TOOLS,
    extract_from_model,
    extract_predicted,
    gate_k_failures,
    score_fixture,
)
from app.llm import get_api_key, model_name  # noqa: E402
from app.main import app  # noqa: E402
from eval_prompts import PROMPT_BANK, sample_prompt_bank  # noqa: E402
from eval_report import load_fixtures, write_report  # noqa: E402

LIVE_N = (10, 20, 50)
TIMEOUT_S = 600.0
SEED_COMPACT = {
    "t": "Eval seed",
    "i": [
        ["Web App", "desktop", "Serves the UI"],
        ["API", "server", "JSON API"],
        ["Postgres", "storage", "Primary store"],
    ],
    "v": [[[[0, -4.0, 0.0], [1, 0.0, 0.0], [2, 6.0, 0.0]], [[0, 1], [1, 2]]]],
}
SEED_CDN_WEB = {
    "t": "Eval seed CDN",
    "i": [
        ["CloudFront CDN", "network", "Edge cache for the web app"],
        ["Web App", "desktop", "Serves the UI"],
    ],
    "v": [[[[0, -4.0, 0.0], [1, 2.0, 0.0]], [[0, 1]]]],
}


def _remap_ids(model: dict[str, Any], prior_ids: list[str]) -> dict[str, Any]:
    items = [item for item in (model.get("items") or []) if isinstance(item, dict)]
    if not prior_ids or len(prior_ids) != len(items):
        return model
    mapping = {str(item.get("id")): prior_ids[index] for index, item in enumerate(items) if item.get("id")}
    for index, item in enumerate(items):
        item["id"] = prior_ids[index]
    views = model.get("views") or []
    view = views[0] if views and isinstance(views[0], dict) else None
    if not isinstance(view, dict):
        return model
    for view_item in view.get("items") or []:
        if not isinstance(view_item, dict):
            continue
        old = str(view_item.get("id") or "")
        if old in mapping:
            view_item["id"] = mapping[old]
    for connector in view.get("connectors") or []:
        if not isinstance(connector, dict):
            continue
        for anchor in connector.get("anchors") or []:
            if not isinstance(anchor, dict):
                continue
            ref = anchor.get("ref")
            if isinstance(ref, dict) and str(ref.get("item") or "") in mapping:
                ref["item"] = mapping[str(ref.get("item"))]
    return model


def seed_model(name: str | None, prior_ids: list[str] | None = None) -> dict[str, Any]:
    if not name:
        return coerce_diagram({"items": [], "views": [{"items": [], "connectors": []}]})
    if name == "web-api-postgres":
        model = coerce_diagram(deepcopy(SEED_COMPACT))
        return _remap_ids(model, list(prior_ids or []))
    if name == "cdn-web":
        model = coerce_diagram(deepcopy(SEED_CDN_WEB))
        return _remap_ids(model, list(prior_ids or []))
    raise ValueError(f"unknown seed {name}")


def _parse_frame(frame: str) -> tuple[str, Any] | None:
    event_name = "message"
    data_lines: list[str] = []
    for raw in frame.splitlines():
        line = raw.rstrip("\r")
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            event_name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    if not data_lines:
        return None
    payload = "\n".join(data_lines)
    try:
        parsed: Any = json.loads(payload)
    except json.JSONDecodeError:
        parsed = payload
    return event_name, parsed


def _redact(value: Any, key: str | None) -> Any:
    if not key:
        return value
    if isinstance(value, str):
        return value.replace(key, "")
    if isinstance(value, list):
        return [_redact(item, key) for item in value]
    if isinstance(value, dict):
        return {str(k): _redact(v, key) for k, v in value.items()}
    return value


def _snapshot(model: dict[str, Any] | None) -> dict[str, Any]:
    extracted = extract_from_model(model if isinstance(model, dict) else None)
    view = {}
    if isinstance(model, dict):
        views = model.get("views") or []
        view = views[0] if views and isinstance(views[0], dict) else {}
    return {
        "items": len(extracted["items"]),
        "connectors": len(extracted["connectors"]),
        "rectangles": extracted["rectangles"],
        "names": list(extracted["items"]),
        "item_ids": list(extracted["item_ids"]),
        "descriptions": list(extracted["descriptions"]),
        "icons": list(extracted["icons"]),
        "tiles": [list(tile) for tile in extracted["tiles"]],
        "rectangle_colors": list(extracted["rectangle_colors"]),
        "text_boxes": list(extracted["text_boxes"]),
        "connectors_named": list(extracted["connectors"]),
        "textBox_count": len(view.get("textBoxes") or []) if isinstance(view, dict) else 0,
    }


def _collect(
    events: list[tuple[str, Any]],
    *,
    prompt: str,
    spec: dict[str, Any],
    duration_ms: int,
    prior_ids: list[str],
    stopped: bool,
    http_status: int,
    fallback_model: dict[str, Any] | None = None,
) -> dict[str, Any]:
    phases: list[dict[str, Any]] = []
    tools: list[dict[str, Any]] = []
    diagrams: list[dict[str, Any]] = []
    todo_snaps: list[list[dict[str, Any]]] = []
    tokens: list[str] = []
    choices: list[Any] = []
    model: dict[str, Any] | None = None
    done_payload: dict[str, Any] = {}
    error: Any = None
    for name, payload in events:
        if name == "phase" and isinstance(payload, dict):
            phases.append(
                {"phase": payload.get("phase"), "summary": payload.get("summary")}
            )
        elif name == "tool" and isinstance(payload, dict):
            tools.append(
                {"name": payload.get("name"), "summary": payload.get("summary")}
            )
        elif name == "diagram" and isinstance(payload, dict):
            model = payload
            diagrams.append(_snapshot(payload))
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
        elif name == "token" and isinstance(payload, dict):
            text = payload.get("text")
            if text:
                tokens.append(str(text))
        elif name == "choices" and isinstance(payload, dict):
            choices.append(payload.get("options") or [])
        elif name == "done" and isinstance(payload, dict):
            done_payload = payload
        elif name == "error":
            error = payload
    spoken = "".join(tokens)
    if model is None and isinstance(fallback_model, dict):
        model = fallback_model
    last_todos: list[str] = []
    if todo_snaps:
        last_todos = [str(item.get("title") or "") for item in todo_snaps[-1]]
    tool_names = [str(item.get("name") or "") for item in tools if item.get("name")]
    awaiting = done_payload.get("await") == "choice" or bool(choices)
    dump = {
        "id": spec["id"],
        "prompt": prompt,
        "slice": spec["slice"],
        "duration_ms": duration_ms,
        "http_status": http_status,
        "stopped": stopped,
        "phases": phases,
        "tools": tools,
        "diagrams": diagrams,
        "todo_snaps": todo_snaps,
        "todos": last_todos,
        "chips": [
            str(item.get("summary") or "")
            for item in phases
            if item.get("phase") == "execute" and item.get("summary")
        ],
        "spoken": spoken,
        "choices": choices,
        "awaitingChoice": awaiting,
        "awaiting_choice": awaiting,
        "replace_diagram_used": "replace_diagram" in tool_names,
        "prior_ids": list(prior_ids),
        "model": model,
        "error": error,
        "done": done_payload,
        "expects_replace_gate": bool(spec.get("expects_replace_gate")),
        "forbidden_icon_prefixes": list(spec.get("forbidden_icon_prefixes") or []),
        "source": "live",
    }
    if model is not None:
        extracted = extract_from_model(model)
        dump["itemNames"] = extracted["items"]
        dump["descriptions"] = extracted["descriptions"]
        dump["icons"] = extracted["icons"]
        dump["connectors"] = extracted["connectors"]
        dump["rectangle_colors"] = extracted["rectangle_colors"]
        dump["text_boxes"] = extracted["text_boxes"]
        dump["item_ids"] = extracted["item_ids"]
        dump["tiles"] = [list(tile) for tile in extracted["tiles"]]
    return dump


def post_stream(
    client: TestClient,
    *,
    messages: list[dict[str, str]],
    diagram: dict[str, Any],
    choice: int | None = None,
    stop_after_first_diagram: bool = False,
) -> tuple[list[tuple[str, Any]], int, int, bool]:
    body: dict[str, Any] = {"messages": messages, "diagram": diagram}
    if choice is not None:
        body["choice"] = choice
    events: list[tuple[str, Any]] = []
    stopped = False
    started = time.perf_counter()
    with client.stream("POST", "/api/chat/stream", json=body, timeout=TIMEOUT_S) as response:
        status = int(response.status_code)
        if status != 200:
            raw = response.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {"message": raw}
            events.append(("error", parsed))
            events.append(("done", {}))
            duration_ms = int((time.perf_counter() - started) * 1000)
            return events, duration_ms, status, False
        buf = ""
        for chunk in response.iter_text():
            buf += chunk
            while "\n\n" in buf:
                frame, buf = buf.split("\n\n", 1)
                parsed_event = _parse_frame(frame)
                if parsed_event is None:
                    continue
                events.append(parsed_event)
                if stop_after_first_diagram and parsed_event[0] == "diagram":
                    stopped = True
                    duration_ms = int((time.perf_counter() - started) * 1000)
                    return events, duration_ms, status, True
        if buf.strip():
            parsed_event = _parse_frame(buf)
            if parsed_event is not None:
                events.append(parsed_event)
    duration_ms = int((time.perf_counter() - started) * 1000)
    return events, duration_ms, status, stopped


def _merge_events(*groups: list[tuple[str, Any]]) -> list[tuple[str, Any]]:
    merged: list[tuple[str, Any]] = []
    for group in groups:
        merged.extend(group)
    return merged


def run_spec(client: TestClient, spec: dict[str, Any]) -> dict[str, Any]:
    diagram = seed_model(spec.get("seed"))
    prior_ids = [str(item.get("id")) for item in (diagram.get("items") or []) if item.get("id")]
    messages = [{"role": "user", "content": spec["prompt"]}]
    events, duration_ms, status, stopped = post_stream(
        client,
        messages=messages,
        diagram=diagram,
        stop_after_first_diagram=bool(spec.get("stop_after_first_diagram")),
    )
    dump = _collect(
        events,
        prompt=spec["prompt"],
        spec=spec,
        duration_ms=duration_ms,
        prior_ids=prior_ids,
        stopped=stopped,
        http_status=status,
        fallback_model=diagram,
    )
    auto = spec.get("auto_choice")
    if (
        auto in (1, 2, 3)
        and dump.get("awaiting_choice")
        and not spec.get("expects_replace_gate")
        and not stopped
    ):
        choice_events, choice_ms, choice_status, choice_stopped = post_stream(
            client,
            messages=messages,
            diagram=dump.get("model") or diagram,
            choice=int(auto),
        )
        events = _merge_events(events, choice_events)
        dump = _collect(
            events,
            prompt=spec["prompt"],
            spec=spec,
            duration_ms=duration_ms + choice_ms,
            prior_ids=prior_ids,
            stopped=choice_stopped,
            http_status=choice_status,
            fallback_model=dump.get("model") or diagram,
        )
    follow = str(spec.get("follow_up") or "").strip()
    if follow and not stopped:
        spoken = str(dump.get("spoken") or "").strip() or " "
        follow_messages = [
            {"role": "user", "content": spec["prompt"]},
            {"role": "assistant", "content": spoken},
            {"role": "user", "content": follow},
        ]
        follow_diagram = dump.get("model") or diagram
        follow_prior = [
            str(item.get("id"))
            for item in ((follow_diagram or {}).get("items") or [])
            if isinstance(item, dict) and item.get("id")
        ]
        follow_events, follow_ms, follow_status, follow_stopped = post_stream(
            client,
            messages=follow_messages,
            diagram=follow_diagram,
        )
        dump = _collect(
            follow_events,
            prompt=follow,
            spec=spec,
            duration_ms=dump.get("duration_ms", 0) + follow_ms,
            prior_ids=follow_prior,
            stopped=follow_stopped,
            http_status=follow_status,
            fallback_model=follow_diagram,
        )
        dump["prompt"] = f"{spec['prompt']} → {follow}"
        dump["first_turn_awaiting_choice"] = bool(dump.get("awaiting_choice"))
    dump["mutating_tools"] = [
        name
        for name in (
            item.get("name") if isinstance(item, dict) else None for item in dump.get("tools") or []
        )
        if name in MUTATING_TOOLS
    ]
    return dump


def bind_live(dump: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    has_board = bool(dump.get("items") or dump.get("names") or dump.get("itemNames"))
    if (
        not isinstance(dump.get("model"), dict)
        and spec.get("seed")
        and not has_board
    ):
        dump = {
            **dump,
            "model": seed_model(spec.get("seed"), list(dump.get("prior_ids") or [])),
        }
    predicted = extract_predicted(dump)
    fixture = {
        "id": spec["id"],
        "prompt": dump.get("prompt") or spec["prompt"],
        "slice": spec["slice"],
        "source": "live",
        "expected_items": list(spec.get("expected_items") or []),
        "expected_connectors": list(spec.get("expected_connectors") or []),
        "min_rectangles": int(spec.get("min_rectangles") or 0),
        "spoken_allowlist": list(spec.get("spoken_allowlist") or []),
        "expects_replace_gate": bool(spec.get("expects_replace_gate")),
        "forbidden_icon_prefixes": list(spec.get("forbidden_icon_prefixes") or []),
        "placement": str(spec.get("placement") or ""),
        "scale": str(spec.get("scale") or ""),
        "expects_choices": spec.get("expects_choices"),
        "prior_ids": list(dump.get("prior_ids") or []),
        "todos": list(dump.get("todos") or []),
        "predicted": predicted,
        "model": dump.get("model"),
        "diagrams": dump.get("diagrams") or [],
        "awaiting_choice": bool(dump.get("awaiting_choice")),
        "replace_diagram_used": bool(dump.get("replace_diagram_used")),
    }
    if spec.get("expected_tools") is not None:
        fixture["expected_tools"] = list(spec.get("expected_tools") or [])
    return fixture


def save_dump(dump: dict[str, Any]) -> Path:
    DUMP_DIR.mkdir(parents=True, exist_ok=True)
    path = DUMP_DIR / f"{dump['id']}.json"
    key = get_api_key()
    path.write_text(json.dumps(_redact(dump, key), indent=2, default=str) + "\n", encoding="utf-8")
    return path


def _break_dump_paths(spec: dict[str, Any]) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for raw in re.split(r"[\s/,]+", str(spec.get("dump") or "")):
        token = raw.strip()
        if not token.endswith(".json"):
            continue
        name = Path(token).name
        dump_blob = str(spec.get("dump") or "")
        folder = BREAK_DIR / "patch" if "patch" in dump_blob else BREAK_DIR
        path = folder / name
        if path.is_file() and path not in seen:
            seen.add(path)
            found.append(path)
    return found


def _normalize_break_dump(payload: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    names = [str(name) for name in (payload.get("names") or payload.get("itemNames") or []) if name]
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    if not names:
        names = [
            str(item.get("name") or "")
            for item in items
            if isinstance(item, dict) and item.get("name")
        ]
    spoken = str(
        payload.get("spoken")
        or payload.get("lastAssistant")
        or ""
    ).strip()
    if not spoken:
        assistants = payload.get("assistants") or []
        if assistants:
            spoken = str(assistants[-1] or "").strip()
    if not spoken:
        titles = [
            str(choice.get("title") or "")
            for choice in (payload.get("choices") or [])
            if isinstance(choice, dict) and choice.get("title")
        ]
        if titles:
            spoken = "Pick a design:\n" + "\n".join(
                f"{index}. {title}" for index, title in enumerate(titles, start=1)
            )
    descriptions = []
    for item in items:
        if isinstance(item, dict):
            descriptions.append(str(item.get("description") or ""))
    tools = []
    for line in payload.get("activity") or []:
        text = str(line).lower()
        if text.startswith("searching icons"):
            tools.append("search_icons")
        elif text.startswith("searching the web"):
            tools.append("search_web")
        elif text.startswith("added "):
            tools.append("add_item")
        elif text.startswith("connected "):
            tools.append("connect")
        elif "rectangle" in text:
            tools.append("add_rectangle")
    todos = payload.get("todos") or []
    return {
        "id": spec.get("id"),
        "prompt": spec.get("prompt") or payload.get("lastUser") or "",
        "slice": spec.get("slice"),
        "http_status": 200,
        "spoken": spoken,
        "itemNames": names,
        "names": names,
        "items": items,
        "descriptions": descriptions,
        "todos": todos,
        "choices": payload.get("choices") or [],
        "awaitingChoice": bool(payload.get("awaitingChoice")),
        "awaiting_choice": bool(payload.get("awaitingChoice")),
        "tools": [{"name": name} for name in tools],
        "phases": [
            {"summary": str(row.get("chip") or "")}
            for row in (payload.get("sampledChips") or [])
            if isinstance(row, dict)
        ],
        "predicted": {
            "items": names,
            "spoken": spoken,
            "descriptions": descriptions,
            "tools": tools,
            "awaiting_choice": bool(payload.get("awaitingChoice")),
        },
        "source": "trust-break",
        "dump": spec.get("dump"),
    }


def load_existing(spec: dict[str, Any]) -> dict[str, Any] | None:
    path = DUMP_DIR / f"{spec['id']}.json"
    payload: dict[str, Any] | None = None
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = None
        if isinstance(loaded, dict) and not loaded.get("error"):
            if loaded.get("http_status") in (None, 200):
                payload = loaded
    if payload is None:
        break_paths = _break_dump_paths(spec)
        if break_paths:
            try:
                loaded = json.loads(break_paths[-1].read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                loaded = None
            if isinstance(loaded, dict):
                payload = _normalize_break_dump(loaded, spec)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live OpenCode evals (n=10/20/50).")
    parser.add_argument("--n", type=int, default=20, choices=LIVE_N)
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Re-run even when a dump already exists under docs/qa-reports/evals/live/",
    )
    args = parser.parse_args(argv)
    if not get_api_key():
        print("OPENCODE_KEY missing; live eval skipped.")
        return 2
    n = int(args.n)
    if len(PROMPT_BANK) < 50:
        print(f"prompt bank has {len(PROMPT_BANK)} entries; need >= 50")
        return 1
    # n=50 live is out of this DeepEval phase; sampler still accepts 50.
    specs = sample_prompt_bank(n)
    print(f"live model={model_name()} n={n} bank={len(PROMPT_BANK)} stratified={len(specs)}")
    client = TestClient(app)
    live_rows: list[dict[str, Any]] = []
    for index, spec in enumerate(specs, start=1):
        print(f"[{index}/{n}] {spec['id']} {spec['slice']}: {spec['prompt'][:80]}", flush=True)
        dump = None if args.fresh else load_existing(spec)
        if dump is not None:
            print(f"  resume {spec['id']}.json", flush=True)
        try:
            if dump is None:
                dump = run_spec(client, spec)
        except Exception as exc:
            dump = {
                "id": spec["id"],
                "prompt": spec["prompt"],
                "slice": spec["slice"],
                "error": {"message": str(exc)},
                "source": "live",
                "diagrams": [],
                "tools": [],
                "phases": [],
                "model": None,
                "prior_ids": [],
                "awaiting_choice": False,
                "replace_diagram_used": False,
                "spoken": "",
                "duration_ms": 0,
            }
            print(f"  error: {exc}", flush=True)
        path = save_dump(dump)
        row = score_fixture(bind_live(dump, spec))
        live_rows.append(row)
        err = dump.get("error")
        print(
            f"  itemF1={row['item_f1']:.2f} connF1={row['connector_f1']:.2f} "
            f"desc={row['description_coverage']:.2f} one={row['one_at_a_time']:.0f} "
            f"ms={dump.get('duration_ms')} dump={path.name}"
            + (f" err={err}" if err else ""),
            flush=True,
        )
    gold = [score_fixture(fixture) for fixture in load_fixtures()]
    rows = gold + live_rows
    write_report(rows, live=True, n=n)
    failures = gate_k_failures(rows, live=True)
    if failures:
        for item in failures:
            print("fail:", item)
        return 1
    print("live eval ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
