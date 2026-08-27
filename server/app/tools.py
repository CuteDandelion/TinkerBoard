"""Isoflow board tools. Bound only onto the execute node."""

from __future__ import annotations

import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from langchain.messages import ToolMessage
from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from app import diagram as diagram_ops
from app.icons import search_icons as lookup_icons

_log = logging.getLogger("tinkerboard.tools")


@dataclass
class BoardSession:
    model: dict[str, Any]
    lock: threading.Lock = field(default_factory=threading.Lock)


_board: ContextVar[BoardSession | None] = ContextVar("tinkerboard_board", default=None)


def set_board(session: BoardSession):
    return _board.set(session)


def reset_board(token: Any) -> None:
    _board.reset(token)


def current_board() -> BoardSession | None:
    return _board.get()


def _session(runtime: ToolRuntime) -> BoardSession:
    ctx = runtime.context
    if isinstance(ctx, BoardSession):
        return ctx
    cfg = runtime.config or {}
    configurable = cfg.get("configurable") if isinstance(cfg, dict) else None
    if isinstance(configurable, dict):
        board = configurable.get("board")
        if isinstance(board, BoardSession):
            return board
    board = _board.get()
    if board is not None:
        return board
    raise RuntimeError("no board in scope")


def _tool_message(runtime: ToolRuntime, name: str, content: str) -> ToolMessage:
    return ToolMessage(content=content, tool_call_id=runtime.tool_call_id, name=name)


def _emit(runtime: ToolRuntime, payload: dict[str, Any]) -> None:
    writer = getattr(runtime, "stream_writer", None)
    if callable(writer):
        try:
            writer(payload)
        except Exception:
            _log.debug("stream_writer failed", exc_info=True)


def _live_model(runtime: ToolRuntime, fallback: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        board = _session(runtime)
    except RuntimeError:
        board = current_board()
    if board is not None:
        return board.model
    return fallback


def _message_text(message: Any) -> str:
    if isinstance(message, dict):
        content = message.get("content")
        return content if isinstance(content, str) else ""
    content = getattr(message, "content", None)
    return content if isinstance(content, str) else ""


def _brief_scale(runtime: ToolRuntime) -> str:
    from app.nodes.common import brief_scale, infer_scale_from_thread

    state = getattr(runtime, "state", None)
    if not isinstance(state, dict):
        return ""
    scale = brief_scale(state.get("brief"))
    if scale and re.search(r"\d", scale):
        return scale
    return infer_scale_from_thread(state.get("messages")) or scale


def _last_user_text(runtime: ToolRuntime) -> str:
    state = getattr(runtime, "state", None)
    messages = state.get("messages") if isinstance(state, dict) else []
    for message in reversed(messages or []):
        if isinstance(message, dict):
            role = str(message.get("role") or "")
            if role in ("user", "human"):
                return _message_text(message)
            continue
        if getattr(message, "type", None) in ("human", "user"):
            return _message_text(message)
    return ""


def _user_asked_replace(runtime: ToolRuntime) -> bool:
    from app.nodes.common import user_asked_replace

    return user_asked_replace(_last_user_text(runtime))


def _choice(runtime: ToolRuntime) -> int | None:
    state = getattr(runtime, "state", None)
    if not isinstance(state, dict):
        return None
    choice = state.get("choice")
    return choice if choice in (1, 2, 3) else None


def _architecture_options(runtime: ToolRuntime) -> bool:
    state = getattr(runtime, "state", None)
    if not isinstance(state, dict):
        return False
    from app.nodes.common import is_architecture_options

    return is_architecture_options(state.get("options") or [])


def _replace_approved(runtime: ToolRuntime) -> bool:
    state = getattr(runtime, "state", None)
    if isinstance(state, dict) and state.get("replace_approved"):
        return True
    return _user_asked_replace(runtime) and _choice(runtime) == 2


def _emit_replace_approval(runtime: ToolRuntime) -> None:
    from app.nodes.common import replace_approval_options

    payload = []
    state = getattr(runtime, "state", None)
    brief = state.get("brief") if isinstance(state, dict) else None
    for option in replace_approval_options(brief):
        payload.append(
            {
                "id": option.get("id") or "",
                "key": int(option.get("key") or 0),
                "title": option.get("title") or "",
                "summary": option.get("summary") or "",
                "tradeoffs": list(option.get("tradeoffs") or []),
                "zones": list(option.get("zones") or []),
            }
        )
    _emit(runtime, {"event": "choices", "options": payload})


def _board_counts(model: dict[str, Any] | None) -> tuple[int, int, int]:
    payload = model or {}
    views = payload.get("views") or []
    view = views[0] if views and isinstance(views[0], dict) else {}
    return (
        len(payload.get("items") or []),
        len(view.get("connectors") or []),
        len(view.get("rectangles") or []),
    )


def _replace_refusal(runtime: ToolRuntime, current: dict[str, Any], preview: dict[str, Any]) -> str | None:
    if _choice(runtime) in (1, 2, 3) and _architecture_options(runtime):
        return "use add_item, connect, and add_rectangle"
    if _replace_approved(runtime):
        return None
    if current.get("items"):
        if _user_asked_replace(runtime):
            _emit_replace_approval(runtime)
        return "kept existing board; use add_item, connect, or add_rectangle"
    if _choice(runtime) in (1, 2, 3) and not _user_asked_replace(runtime):
        return "use add_item, connect, and add_rectangle"
    items, connectors, rectangles = _board_counts(preview)
    if items and connectors and rectangles >= 2:
        return None
    return "use add_item, connect, and add_rectangle"


def _finish(
    runtime: ToolRuntime,
    name: str,
    *,
    model_content: str,
    summary: str,
    model: dict[str, Any] | None = None,
    query: str | None = None,
) -> Command:
    payload: dict[str, Any] = {"event": "tool", "name": name, "summary": summary}
    q = (query or "").strip()
    if q:
        payload["query"] = q
    _emit(runtime, payload)
    snapshot = _live_model(runtime, model) if model is not None else None
    if snapshot is not None:
        _emit(runtime, {"event": "diagram", "diagram": diagram_ops.client_diagram(snapshot)})
    update: dict[str, Any] = {"messages": [_tool_message(runtime, name, model_content)]}
    if snapshot is not None:
        update["diagram"] = snapshot
    return Command(update=update)


def _fail(runtime: ToolRuntime, name: str, exc: BaseException) -> Command:
    _log.warning("tool %s failed: %s", name, exc, exc_info=True)
    summary = (
        "could not apply that diagram"
        if name == "replace_diagram"
        else "could not apply that change"
    )
    return _finish(runtime, name, model_content=summary, summary=summary)


def _apply(runtime: ToolRuntime, name: str, mutator) -> Command:
    board = _session(runtime)
    try:
        with board.lock:
            next_model, summary = mutator(board.model)
            board.model = next_model
    except (ValueError, TypeError, KeyError, IndexError, RuntimeError) as exc:
        return _fail(runtime, name, exc)
    return _finish(runtime, name, model_content=summary, summary=summary, model=next_model)


@tool
def search_icons(query: str, runtime: ToolRuntime) -> Command:
    """Search the Isoflow icon catalog. Returns matching icon ids, names, and collections."""
    q = re.sub(r"\s+", " ", (query or "").strip())[:80]
    hits = lookup_icons(q)
    summary = f"Searching icons for {q}" if q else "Searching icons"
    if not hits:
        content = f"no icons matched {q!r}"
        return _finish(
            runtime, "search_icons", model_content=content, summary=summary, query=q or None
        )
    lines = [f"{hit['id']} ({hit['collection']})" for hit in hits]
    content = "\n".join(lines)
    return _finish(
        runtime, "search_icons", model_content=content, summary=summary, query=q or None
    )


_SEARCH_HOST = "api.duckduckgo.com"
MAX_SEARCH_CHARS = 600
SEARCH_TIMEOUT_S = 4.0
_SECRET_KEY = re.compile(r"sk-[A-Za-z0-9_-]{8,}")
_OPENCODE_ASSIGN = re.compile(r"(?i)OPENCODE_KEY\s*=\s*\S+")


def _scrub_search(text: str) -> str:
    out = text or ""
    try:
        from app.llm import get_api_key

        key = get_api_key()
    except Exception:
        key = None
    if key:
        out = out.replace(key, "")
    out = _SECRET_KEY.sub("", out)
    out = _OPENCODE_ASSIGN.sub("OPENCODE_KEY=", out)
    return out


def search_web_lookup(query: str) -> str:
    """HTTP GET Instant Answer lookup. Query string only; no secrets; no board mutation."""
    q = re.sub(r"\s+", " ", (query or "").strip())[:200]
    if not q:
        return "no search results"
    params = urllib.parse.urlencode(
        {
            "q": q,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1",
            "no_redirect": "1",
        }
    )
    url = f"https://{_SEARCH_HOST}/?{params}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "TinkerBoard/1.0", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=SEARCH_TIMEOUT_S) as resp:
            raw = resp.read(64_000)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return "no search results"
    try:
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except (json.JSONDecodeError, UnicodeError, AttributeError):
        return "no search results"
    if not isinstance(payload, dict):
        return "no search results"
    parts: list[str] = []
    heading = str(payload.get("Heading") or "").strip()
    if heading:
        parts.append(heading)
    for key in ("Answer", "AbstractText", "Definition"):
        text = str(payload.get(key) or "").strip()
        if text and text not in parts:
            parts.append(text)
    for related in payload.get("RelatedTopics") or []:
        if not isinstance(related, dict):
            continue
        text = str(related.get("Text") or "").strip()
        if text:
            parts.append(text)
        if sum(len(part) for part in parts) >= MAX_SEARCH_CHARS:
            break
    blob = _scrub_search(re.sub(r"\s+", " ", " ".join(parts)).strip())
    if not blob:
        return "no search results"
    if len(blob) > MAX_SEARCH_CHARS:
        return blob[: MAX_SEARCH_CHARS - 1].rstrip() + "…"
    return blob


@tool
def search_web(query: str, runtime: ToolRuntime) -> Command:
    """Look up a short public fact. Does not change the board. At most once per turn."""
    q = re.sub(r"\s+", " ", (query or "").strip())[:80]
    text = search_web_lookup(query)
    summary = f"Searching the web for {q}" if q else "Searching the web"
    return _finish(runtime, "search_web", model_content=text, summary=summary, query=q or None)


@tool
def add_item(
    name: str,
    icon: str,
    x: float,
    y: float,
    description: str,
    runtime: ToolRuntime,
) -> Command:
    """Add a uniquely named item at isometric tile (x, y). description is required: one-sentence role, plus a capacity clause naming the brief's scale numbers when scale is known. Never 'fixed size' alone."""
    text = str(description or "").strip()
    if not text:
        summary = "description is required"
        return _finish(runtime, "add_item", model_content=summary, summary=summary)
    from app.nodes.common import (
        is_generic_description,
        specific_item_description,
        with_capacity_clause,
    )

    scale = _brief_scale(runtime)
    if is_generic_description(text, name):
        text = specific_item_description(name, scale)
    else:
        text = with_capacity_clause(text, name, scale)
    return _apply(
        runtime,
        "add_item",
        lambda model: diagram_ops.add_item(model, name, icon, text, x, y),
    )


@tool
def move_item(name: str, x: float, y: float, runtime: ToolRuntime) -> Command:
    """Move an existing item to isometric tile (x, y)."""
    return _apply(runtime, "move_item", lambda model: diagram_ops.move_item(model, name, x, y))


@tool
def update_item(
    name: str,
    runtime: ToolRuntime,
    description: str | None = None,
    icon: str | None = None,
    new_name: str | None = None,
) -> Command:
    """Update an item's description, icon, or name. Omit fields you are not changing."""
    next_description = description
    if description is not None:
        from app.nodes.common import (
            is_generic_description,
            specific_item_description,
            with_capacity_clause,
        )

        text = str(description).strip()
        scale = _brief_scale(runtime)
        if not text or is_generic_description(text, name):
            next_description = specific_item_description(name, scale)
        else:
            next_description = with_capacity_clause(text, name, scale)
    return _apply(
        runtime,
        "update_item",
        lambda model: diagram_ops.update_item(
            model, name, description=next_description, icon=icon, new_name=new_name
        ),
    )


@tool
def remove_item(name: str, runtime: ToolRuntime) -> Command:
    """Remove an item and any connectors attached to it."""
    return _apply(runtime, "remove_item", lambda model: diagram_ops.remove_item(model, name))


@tool
def connect(
    from_name: str,
    to_name: str,
    runtime: ToolRuntime,
    label: str | None = None,
) -> Command:
    """Connect two existing items by name."""
    return _apply(
        runtime,
        "connect",
        lambda model: diagram_ops.connect(model, from_name, to_name, label),
    )


@tool
def disconnect(from_name: str, to_name: str, runtime: ToolRuntime) -> Command:
    """Remove connectors between two items."""
    return _apply(
        runtime,
        "disconnect",
        lambda model: diagram_ops.disconnect(model, from_name, to_name),
    )


@tool
def add_rectangle(
    from_x: float,
    from_y: float,
    to_x: float,
    to_y: float,
    runtime: ToolRuntime,
    color: str | None = None,
    label: str | None = None,
) -> Command:
    """Add a trust-boundary rectangle. No title on the rectangle; pass label for a textBoxes name."""
    return _apply(
        runtime,
        "add_rectangle",
        lambda model: diagram_ops.add_rectangle(
            model, from_x, from_y, to_x, to_y, color=color, label=label
        ),
    )


@tool
def add_text(x: float, y: float, content: str, runtime: ToolRuntime) -> Command:
    """Add a textBoxes label at isometric tile (x, y). Use for trust-zone names."""
    return _apply(runtime, "add_text", lambda model: diagram_ops.add_text(model, x, y, content))


@tool
def replace_diagram(diagram: dict, runtime: ToolRuntime) -> Command:
    """Replace the whole board. Named add_item / connect / add_rectangle come first.

    Use only when the board is empty and the payload lands items, connectors, and at
    least two trust-boundary rectangles. A non-empty board never applies until the
    user approves Replace board (Keep surgical vs Replace board). After a 3-design
    approval, draw surgically instead of dumping via replace_diagram.

    Pass FossFLOW compact JSON: {t, i: [[name, icon, description], ...],
    v: [[[index, x, y], ...], [[from_index, to_index], ...]],
    r: [[from_x, from_y, to_x, to_y, color], ...],
    b: [[x, y, zone_name], ...]} or a full Isoflow model.
    Rectangles are {id, from, to, color} with no title; zone names go in textBoxes.
    """
    payload = diagram
    if isinstance(diagram, str):
        try:
            payload = json.loads(diagram)
        except json.JSONDecodeError as exc:
            return _fail(runtime, "replace_diagram", exc)
    try:
        preview, _summary = diagram_ops.replace_diagram(payload)
    except (ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError) as exc:
        return _fail(runtime, "replace_diagram", exc)
    board = _session(runtime)
    refusal = _replace_refusal(runtime, board.model, preview)
    if refusal:
        return _finish(runtime, "replace_diagram", model_content=refusal, summary=refusal)
    return _apply(runtime, "replace_diagram", lambda _model: diagram_ops.replace_diagram(payload))


@tool
def get_diagram(runtime: ToolRuntime) -> Command:
    """Return the current board as compact FossFLOW JSON."""
    board = _session(runtime)
    compact = diagram_ops.to_compact(board.model)
    content = json.dumps(compact, ensure_ascii=False, separators=(",", ":"))
    count = len(board.model.get("items") or [])
    return _finish(runtime, "get_diagram", model_content=content, summary=f"read diagram · {count} items")


TOOLS = [
    search_icons,
    search_web,
    add_item,
    move_item,
    update_item,
    remove_item,
    connect,
    disconnect,
    add_rectangle,
    add_text,
    replace_diagram,
    get_diagram,
]
