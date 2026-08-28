"""Execute node: the only node bound to tools. Inner ToolNode loop, cap 12."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, Literal

from langchain_core.runnables import RunnableConfig
from langchain_core.runnables.config import get_config_list
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.prebuilt.tool_node import ToolRuntime

from app import diagram as diagram_ops
from app.icons import icon_for_name, resolve_icon
from app.llm import log_go_error, make_chat_model, remember_llm_call, timeout_s
from app.nodes.common import (
    architecture_brief,
    brief_scale,
    coerce_brief,
    emit,
    emit_brief,
    emit_phase,
    emit_reasoning,
    emit_todos,
    execute_phase_summary,
    fill_empty_assistant,
    infer_scale,
    infer_scale_from_thread,
    is_placing_two_adds,
    lookup_calls_from_messages,
    lookup_query_from_tool,
    node_transcript,
    last_user_text,
    open_todos,
    parse_add_todo,
    plan_replaces_board,
    replace_pending_in_thread,
    rewrite_generic_item_descriptions,
    specific_item_description,
    tool_result_notes,
    trust_zone_labels_for_plan,
    upsert_lookup_todo,
    user_asked_replace,
)
from app.nodes.observe import connect_todo_names, move_todo_target, progress_todos
from app.state import (
    INNER_RECURSION_LIMIT,
    MAX_LOOKUPS_PER_TURN,
    MAX_TOOL_CALLS_PER_WAVE,
    BoardState,
    Todo,
)
from app.tools import TOOLS, BoardSession

_log = logging.getLogger("tinkerboard.graph")

EXECUTE_PROMPT = """\
You are TinkerBoard's executor. Run board tools for the pending todos. Do not write a user-facing reply.

Tools: search_icons, search_web, add_item, move_item, update_item, remove_item, connect, disconnect, add_rectangle, add_text, replace_diagram, get_diagram.

Rules:
- Prefer named operations so the board grows as tools complete: add_item, connect, add_rectangle. Keep prior nodes unless asked to remove them.
- Empty board + a new architecture: named add_item / connect / add_rectangle first. One replace_diagram is allowed only if the payload lands items AND connectors AND at least two trust-boundary rectangles, and only when the board is empty and no design was already approved.
- After a design is approved, draw surgically with add_item / connect / add_rectangle. Batch pending mutating tools in exact todo order, bounded by the remaining action budget. Do not dump the board with one replace_diagram.
- After approval, draw trust-boundary rectangles first, then place items inside those zones. Public vs data at minimum (>=2 rectangles). Do not skip rectangles.
- Trust zones: rectangle is {id, from:{x,y}, to:{x,y}, color} with no title. Distinct colors (never the same color twice). Zone names go in compact `b` / textBoxes {id, tile, content}. Use add_rectangle(label=zone name, color=palette id) or add_text.
- add_item requires a short role description on every item (one sentence: what this component does). When the architecture brief has scale, also include a capacity clause that names those numbers (autoscale, RPS, burst, concurrent herders, animals, gates, managed vs self-hosted). Never use "fixed size" as the only clause. Empty description fails. Surgical adds with no scale may omit the capacity clause.
- Existing board: surgical named operations. Add or move items first; connect after those items exist. Never skip connect when todos or the user asked for connections. Never replace_diagram an existing architecture away unless the user approved Replace board.
- Layout-only waves: move_item existing nodes onto a sparse 4–6 tile grid and reconnect. Keep every existing id. Do not add new components. Do not call replace_diagram.
- Do not call disconnect unless asked.
- Unique item names. Sparse isometric grid, about 4–6 tiles apart. Avoid stacking.
- Call search_icons at most twice per wave, then add_item / connect / add_rectangle. Do not search every AWS product. Unknown icons already fall back to "server".
- search_web is optional: at most once per turn, for a short public fact. It does not mutate the board. Prefer board tools.
- Batch pending mutating tools in exact todo order. They execute sequentially so SSE still paints every component. Never exceed the remaining action budget. Lookups may ride along (at most two per wave) and do not use a mutating slot. Then stop that step.
- If todos remain, you MUST call a mutating tool (add_item, move_item, add_rectangle, or connect). Never end a wave with only search_icons.
- Stop when pending todos are done. Do not chatter.
"""

LOOKUP_TOOLS = frozenset({"search_icons", "get_diagram", "search_web"})
SEARCH_TOOLS = frozenset({"search_web"})
MUTATING_TOOLS = frozenset(
    {
        "add_item",
        "move_item",
        "update_item",
        "remove_item",
        "connect",
        "disconnect",
        "add_rectangle",
        "add_text",
        "replace_diagram",
    }
)
MAX_SEARCHES_PER_TURN = 1
_ARTICLE = re.compile(r"(?i)^(an?|the)\s+")

_inner = None
_bound = None


class SequentialToolNode(ToolNode):
    """Run tool calls in order so each mutation can emit event:diagram."""

    def _func(self, input, config, runtime):  # type: ignore[no-untyped-def]
        tool_calls, input_type = self._parse_input(input)
        config_list = get_config_list(config, len(tool_calls))
        outputs = []
        for call, cfg in zip(tool_calls, config_list, strict=False):
            state = self._extract_state(input, cfg)
            tool_runtime = ToolRuntime(
                state=state,
                tool_call_id=call["id"],
                config=cfg,
                context=runtime.context,
                store=runtime.store,
                stream_writer=runtime.stream_writer,
                tools=list(self.tools_by_name.values()),
                execution_info=runtime.execution_info,
                server_info=runtime.server_info,
            )
            outputs.append(self._run_one(call, input_type, tool_runtime))
        return self._combine_tool_outputs(outputs, input_type)

    async def _afunc(self, input, config, runtime):  # type: ignore[no-untyped-def]
        tool_calls, input_type = self._parse_input(input)
        config_list = get_config_list(config, len(tool_calls))
        outputs = []
        for call, cfg in zip(tool_calls, config_list, strict=False):
            state = self._extract_state(input, cfg)
            tool_runtime = ToolRuntime(
                state=state,
                tool_call_id=call["id"],
                config=cfg,
                context=runtime.context,
                store=runtime.store,
                stream_writer=runtime.stream_writer,
                tools=list(self.tools_by_name.values()),
                execution_info=runtime.execution_info,
                server_info=runtime.server_info,
            )
            outputs.append(await self._arun_one(call, input_type, tool_runtime))
        return self._combine_tool_outputs(outputs, input_type)


def _bound_model():
    global _bound
    if _bound is None:
        _bound = make_chat_model().bind_tools(TOOLS)
    return _bound


def _board_from_config(config: RunnableConfig | None) -> BoardSession | None:
    if not config:
        return None
    configurable = config.get("configurable") if isinstance(config, dict) else None
    if isinstance(configurable, dict):
        board = configurable.get("board")
        if isinstance(board, BoardSession):
            return board
    return None


def _message_kind(message: Any) -> str:
    if isinstance(message, dict):
        role = str(message.get("role") or message.get("type") or "")
    else:
        role = str(getattr(message, "type", None) or "")
    if role in ("human", "user"):
        return "user"
    if role in ("ai", "assistant"):
        return "assistant"
    return role


def _tool_name(message: Any) -> str:
    if isinstance(message, dict):
        return str(message.get("name") or "")
    return str(getattr(message, "name", None) or "")


def _call_name(call: Any) -> str:
    if isinstance(call, dict):
        return str(call.get("name") or "")
    return str(getattr(call, "name", None) or "")


def _lookups_since_user(messages: list[Any]) -> int:
    count = 0
    for message in reversed(messages or []):
        kind = _message_kind(message)
        if kind == "user":
            break
        if kind == "tool" and _tool_name(message) in LOOKUP_TOOLS:
            count += 1
    return count


def _searches_since_user(messages: list[Any]) -> int:
    count = 0
    for message in reversed(messages or []):
        kind = _message_kind(message)
        if kind == "user":
            break
        if kind == "tool" and _tool_name(message) in SEARCH_TOOLS:
            count += 1
    return count


def _filter_tool_calls(
    response: Any,
    *,
    remaining: int,
    lookups_left: int,
    searches_left: int = MAX_SEARCHES_PER_TURN,
    allow_zone_mutations: bool = True,
) -> Any | None:
    """Keep an ordered mutation batch within the hard wave budget."""
    calls = list(getattr(response, "tool_calls", None) or [])
    if not calls or remaining <= 0:
        return None
    named_present = any(
        _call_name(call) in MUTATING_TOOLS and _call_name(call) != "replace_diagram"
        for call in calls
    )
    mutate: list[Any] = []
    lookups: list[Any] = []
    searches = 0
    for call in calls:
        name = _call_name(call)
        if not allow_zone_mutations and name in {"add_rectangle", "add_text"}:
            continue
        if name in LOOKUP_TOOLS:
            if len(lookups) >= lookups_left:
                continue
            if name in SEARCH_TOOLS:
                if searches >= searches_left:
                    continue
                searches += 1
            lookups.append(call)
            continue
        if len(mutate) >= remaining:
            continue
        if name == "replace_diagram" and named_present:
            continue
        mutate.append(call)
    # Mutate first so the board paints before a riding lookup.
    kept = mutate + lookups
    if not kept:
        return None
    if kept != calls:
        return response.model_copy(update={"tool_calls": kept})
    return response


async def execute_model(state: BoardState) -> dict:
    wave = int(state.get("tool_calls_this_wave") or 0)
    if wave >= MAX_TOOL_CALLS_PER_WAVE:
        return {}
    todos = list(state.get("todos") or [])
    if not open_todos(todos):
        return {}
    pending = [
        todo["title"]
        for todo in todos
        if todo.get("status") in ("pending", "in_progress")
    ]
    compact = json.dumps(
        diagram_ops.to_compact(state.get("diagram") or {}),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    user = last_user_text(state.get("messages") or [])
    notes = tool_result_notes(state.get("messages") or [])
    system = (
        f"{EXECUTE_PROMPT}\nPending todos:\n"
        + "\n".join(f"- {title}" for title in pending or ["(none)"])
        + f"\nBoard: {compact}\nUser request: {user}"
    )
    if state.get("plan_approved"):
        system += (
            "\nThe approved Pending todos are canonical. Their preflighted names, "
            "actions, and coordinates are the source of truth; earlier user request "
            "wording is context only and must not override their coordinates. "
            "Do not add trust-zone rectangles or labels; deterministic reconciliation "
            "owns any implicit zones after the approved component plan is complete."
        )
    chosen = _chosen_option(state)
    if chosen is not None:
        zones = [str(zone).strip() for zone in (chosen.get("zones") or []) if str(zone).strip()]
        title = str(chosen.get("title") or "").strip()
        system += (
            f"\nApproved option {chosen.get('key')}"
            + (f": {title}" if title else "")
            + (f". Trust-zone policy: {', '.join(zones)}. " if zones else ". ")
            + "Draw surgically by batching pending add_item / connect "
            "calls in exact todo order. "
            "Do not call replace_diagram. Every add_item needs a short role description."
        )
    scale = brief_scale(_brief_for_rewrite(state.get("brief"), state.get("messages")))
    if scale:
        system += (
            f"\nArchitecture scale: {scale}. Every add_item description is a short role "
            "plus a capacity clause that names those numbers (concurrent, herders, "
            "animals, gates, RPS, or managed vs self-hosted). Never 'fixed size' alone."
        )
    if state.get("replace_approved") or (user_asked_replace(user) and state.get("choice") == 2):
        system += (
            "\nReplace was approved and the board was cleared. "
            "Draw the new design with add_item / connect, "
            "batching pending calls in exact todo order. Do not call replace_diagram."
        )
    if notes:
        system += f"\n{notes}"
    remaining = MAX_TOOL_CALLS_PER_WAVE - wave
    lookups_left = max(0, MAX_LOOKUPS_PER_TURN - _lookups_since_user(state.get("messages") or []))
    searches_left = max(
        0, MAX_SEARCHES_PER_TURN - _searches_since_user(state.get("messages") or [])
    )
    transcript = node_transcript(state)
    # OpenCode Go 400s on assistant tool_calls with empty content. Continue
    # from compact board + text tool notes, not the raw ToolMessage transcript.
    model = _bound_model()

    async def _ask(system_text: str) -> Any | None:
        try:
            payload = [{"role": "system", "content": system_text}, *transcript]
            remember_llm_call(payload, start=True)
            raw = await asyncio.wait_for(
                model.ainvoke(payload),
                timeout=timeout_s(),
            )
            remember_llm_call(usage_source=raw)
        except Exception as exc:
            log_go_error(_log, exc, where="execute_model")
            return None
        emit_reasoning(raw)
        return _filter_tool_calls(
            fill_empty_assistant(raw),
            remaining=remaining,
            lookups_left=lookups_left,
            searches_left=searches_left,
            allow_zone_mutations=not bool(state.get("plan_approved")),
        )

    response = await _ask(system)
    if response is None and remaining > 0:
        response = await _ask(
            system
            + "\nDo not call search_icons, search_web, get_diagram, add_rectangle, or add_text. Call the pending add_item, move_item, or connect tools now in exact todo order, up to the remaining action budget. Deterministic reconciliation owns implicit trust zones. Do not call replace_diagram."
        )
    if response is None:
        return {}
    return {"messages": [response]}


def route_execute(state: BoardState) -> Literal["tools", "__end__"]:
    if int(state.get("tool_calls_this_wave") or 0) >= MAX_TOOL_CALLS_PER_WAVE:
        return END
    messages = state.get("messages") or []
    if not messages:
        return END
    last = messages[-1]
    calls = getattr(last, "tool_calls", None) or []
    if calls:
        return "tools"
    return END


def tally(state: BoardState, config: RunnableConfig) -> dict[str, Any]:
    count = 0
    for message in reversed(state.get("messages") or []):
        if _message_kind(message) == "tool":
            if _tool_name(message) not in LOOKUP_TOOLS:
                count += 1
        else:
            break
    board = _board_from_config(config)
    diagram = board.model if board is not None else (state.get("diagram") or {})
    todos = list(state.get("todos") or [])
    for tool, query in lookup_calls_from_messages(state.get("messages") or []):
        todos = upsert_lookup_todo(todos, tool=tool, query=query, status="done")
    update: dict[str, Any] = {
        "tool_calls_this_wave": int(state.get("tool_calls_this_wave") or 0) + count,
        "todos": progress_todos(todos, diagram),
    }
    if board is not None:
        update["diagram"] = board.model
    return update


def inner_graph():
    global _inner
    if _inner is None:
        graph = StateGraph(BoardState)
        graph.add_node("execute_model", execute_model)
        graph.add_node("tools", SequentialToolNode(TOOLS))
        graph.add_node("tally", tally)
        graph.add_edge(START, "execute_model")
        graph.add_conditional_edges("execute_model", route_execute, {"tools": "tools", END: END})
        graph.add_edge("tools", "tally")
        graph.add_edge("tally", "execute_model")
        _inner = graph.compile()
    return _inner


def _iter_stream_item(item: Any) -> tuple[str, Any]:
    if isinstance(item, dict) and "type" in item and "data" in item:
        return str(item["type"]), item["data"]
    if isinstance(item, tuple) and len(item) == 2:
        return str(item[0]), item[1]
    return "values", item


def _norm_name(name: str) -> str:
    return _ARTICLE.sub("", (name or "").strip()).strip().lower()


def _ensure_model(diagram: dict[str, Any] | None) -> dict[str, Any]:
    if diagram and (diagram.get("views") or []):
        return diagram
    base = diagram_ops.empty_model()
    items = [item for item in (diagram or {}).get("items") or [] if isinstance(item, dict)]
    if not items:
        return base
    base["items"] = items
    view = base["views"][0]
    view["items"] = [
        {"id": str(item.get("id") or ""), "tile": {"x": index * 4, "y": 0}}
        for index, item in enumerate(items)
        if item.get("id")
    ]
    return base


def _board_sig(diagram: dict[str, Any] | None) -> tuple[Any, ...]:
    model = diagram or {}
    names = tuple(str(item.get("name") or "") for item in model.get("items") or [])
    view = (model.get("views") or [{}])[0]
    tiles = tuple(
        (
            str(item.get("id") or ""),
            (item.get("tile") or {}).get("x"),
            (item.get("tile") or {}).get("y"),
        )
        for item in view.get("items") or []
    )
    return (
        names,
        tiles,
        len(view.get("connectors") or []),
        len(view.get("rectangles") or []),
    )


def _icon_for_name(name: str) -> str:
    guessed = icon_for_name(name)
    if guessed:
        return guessed
    resolved, _ = resolve_icon((name or "").split()[0] if (name or "").split() else "")
    return resolved


def _named_item(model: dict[str, Any], name: str) -> dict[str, Any] | None:
    want = _norm_name(name)
    items = list(model.get("items") or [])
    for item in items:
        if _norm_name(str(item.get("name") or "")) == want:
            return item
    for item in items:
        have = _norm_name(str(item.get("name") or ""))
        storage_roles = {"audit", "glacier", "archive", "immutable"}
        if bool(storage_roles & set(want.split())) != bool(
            storage_roles & set(have.split())
        ):
            continue
        if want and have and (want in have or have in want):
            return item
    tokens = set(want.split())
    if tokens & {"web", "app", "frontend"}:
        for item in items:
            have = _norm_name(str(item.get("name") or ""))
            if "cdn" in have or "cloudfront" in have:
                continue
            if any(key in have for key in ("web", "alb", "frontend", "load balancer")):
                return item
    return None


def _already_connected(model: dict[str, Any], left_id: str, right_id: str) -> bool:
    return diagram_ops.already_connected(model, left_id, right_id)


def _publish_board(model: dict[str, Any], board: BoardSession | None) -> None:
    if board is not None:
        with board.lock:
            board.model = model
    emit({"event": "diagram", "diagram": diagram_ops.client_diagram(model)})


def _event_label(value: Any) -> str:
    return " ".join(str(value or "").split())[:80]


def _emit_zone_deltas(
    before_model: dict[str, Any], after_model: dict[str, Any]
) -> None:
    before_view = (before_model.get("views") or [{}])[0]
    after_view = (after_model.get("views") or [{}])[0]
    before_rectangles = _view_entries_by_id(before_view.get("rectangles") or [])
    after_rectangles = _view_entries_by_id(after_view.get("rectangles") or [])
    before_labels = _view_entries_by_id(before_view.get("textBoxes") or [])
    after_labels = _view_entries_by_id(after_view.get("textBoxes") or [])
    rectangles = [
        entry for entry_id, entry in after_rectangles.items() if entry_id not in before_rectangles
    ]
    labels = [
        _event_label(entry.get("content"))
        for entry_id, entry in after_labels.items()
        if entry_id not in before_labels
    ]
    updated = sum(
        before[entry_id] != after[entry_id]
        for before, after in (
            (before_rectangles, after_rectangles),
            (before_labels, after_labels),
        )
        for entry_id in before.keys() & after.keys()
    )
    removed = sum(
        len(before.keys() - after.keys())
        for before, after in (
            (before_rectangles, after_rectangles),
            (before_labels, after_labels),
        )
    )
    if updated or removed:
        emit(
            {
                "event": "tool",
                "name": "reconcile_trust_zones",
                "summary": (
                    f"reconciled trust zones · {len(rectangles) + len(labels)} added · "
                    f"{updated} updated · {removed} removed"
                ),
            }
        )
        return
    for index, _rectangle in enumerate(rectangles):
        label = labels[index] if index < len(labels) else ""
        summary = f"added rectangle {label}" if label else "added rectangle"
        emit({"event": "tool", "name": "add_rectangle", "summary": summary})
    for label in labels[len(rectangles) :]:
        emit(
            {
                "event": "tool",
                "name": "add_text",
                "summary": f"added text {label}" if label else "added text",
            }
        )


def _view_entries_by_id(entries: list[Any]) -> dict[str, dict[str, Any]]:
    return {
        str(entry.get("id")): entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("id")
    }


def _item_tile(model: dict[str, Any], item_id: str) -> tuple[float, float] | None:
    view = (model.get("views") or [{}])[0]
    for view_item in view.get("items") or []:
        if str(view_item.get("id") or "") != item_id:
            continue
        tile = view_item.get("tile") or {}
        try:
            return float(tile.get("x")), float(tile.get("y"))
        except (TypeError, ValueError):
            return None
    return None


def _brief_for_rewrite(
    brief: dict[str, Any] | None, messages: list[Any] | None = None
) -> dict[str, Any] | None:
    parsed = coerce_brief(brief)
    letter = infer_scale_from_thread(messages)
    from_brief = brief_scale(parsed)
    scale = letter or from_brief or infer_scale(architecture_brief(messages)) or infer_scale(
        last_user_text(messages or [])
    )
    if parsed:
        if scale and scale != (parsed.get("scale") or ""):
            return {**parsed, "scale": scale[:80]}
        if scale and not parsed.get("scale"):
            return {**parsed, "scale": scale[:80]}
        return parsed
    if not scale:
        return None
    return {
        "title": "Board",
        "summary": "",
        "placement": "",
        "scale": scale,
        "tradeoffs": [],
        "zones": [],
    }


def apply_plan_todos(
    diagram: dict[str, Any] | None,
    todos: list[Todo] | None,
    board: BoardSession | None = None,
    brief: dict[str, Any] | None = None,
    messages: list[Any] | None = None,
) -> dict[str, Any]:
    """Land leftover Add/Move/Connect todos without another LLM wave."""
    next_model = _ensure_model(diagram)
    brief = _brief_for_rewrite(brief, messages)
    scale = brief_scale(brief)
    slot = 0
    for todo in todos or []:
        title = (todo.get("title") or "").strip()
        add_target = parse_add_todo(title)
        if add_target:
            name, x, y = add_target
            if not name or _named_item(next_model, name):
                continue
            if x is None or y is None:
                x, y = -8 + slot * 4, 4 if slot % 2 == 0 else -4
                slot += 1
            try:
                next_model, summary = diagram_ops.add_item(
                    next_model,
                    name,
                    _icon_for_name(name),
                    specific_item_description(name, scale),
                    x,
                    y,
                )
            except (ValueError, TypeError, KeyError, IndexError):
                continue
            emit({"event": "tool", "name": "add_item", "summary": summary})
            _publish_board(next_model, board)
            continue
        target = move_todo_target(title)
        if target:
            name, x, y = target
            item = _named_item(next_model, name)
            if item is None:
                continue
            item_id = str(item.get("id") or "")
            actual = str(item.get("name") or "")
            tile = _item_tile(next_model, item_id) if item_id else None
            if tile is not None and abs(tile[0] - x) < 0.51 and abs(tile[1] - y) < 0.51:
                continue
            if not actual:
                continue
            try:
                next_model, summary = diagram_ops.move_item(next_model, actual, x, y)
            except (ValueError, TypeError, KeyError, IndexError):
                continue
            emit({"event": "tool", "name": "move_item", "summary": summary})
            _publish_board(next_model, board)
            continue
        pair = connect_todo_names(title)
        if not pair:
            continue
        left = _named_item(next_model, pair[0])
        right = _named_item(next_model, pair[1])
        if left is None or right is None:
            continue
        left_id, right_id = str(left.get("id") or ""), str(right.get("id") or "")
        if not left_id or not right_id or _already_connected(next_model, left_id, right_id):
            continue
        try:
            next_model, summary = diagram_ops.connect(
                next_model, str(left.get("name") or ""), str(right.get("name") or "")
            )
        except (ValueError, TypeError, KeyError, IndexError):
            continue
        emit({"event": "tool", "name": "connect", "summary": summary})
        _publish_board(next_model, board)
    prior_descriptions = {
        str(item.get("id") or ""): str(item.get("description") or "")
        for item in (next_model.get("items") or [])
        if isinstance(item, dict) and item.get("id")
    }
    next_model, rewritten = rewrite_generic_item_descriptions(next_model, scale)
    if rewritten:
        for item in next_model.get("items") or []:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id") or "")
            if not item_id or prior_descriptions.get(item_id) == str(
                item.get("description") or ""
            ):
                continue
            name = str(item.get("name") or "item")
            emit(
                {
                    "event": "tool",
                    "name": "update_item",
                    "summary": f"updated {name} description",
                }
            )
        _publish_board(next_model, board)
    return next_model


def _chosen_option(state: BoardState) -> dict[str, Any] | None:
    choice = state.get("choice")
    if choice not in (1, 2, 3):
        return None
    for option in state.get("options") or []:
        if option.get("key") == choice:
            return option
    return None


def _with_trust_zones(
    state: BoardState,
    diagram: dict[str, Any],
    config: RunnableConfig | None = None,
) -> dict[str, Any]:
    items = (diagram or {}).get("items") or []
    if not items:
        return diagram or {}
    chosen = _chosen_option(state)
    zones = trust_zone_labels_for_plan(
        list(state.get("todos") or []),
        brief=state.get("brief"),
        option_zones=list((chosen or {}).get("zones") or []),
    )
    if not zones:
        return diagram or {}
    try:
        next_model = diagram_ops.ensure_trust_zones(diagram or {}, zones)
    except Exception:
        return diagram or {}
    _emit_zone_deltas(diagram or {}, next_model)
    board = _board_from_config(config)
    if board is not None:
        with board.lock:
            board.model = next_model
    if next_model != (diagram or {}):
        emit({"event": "diagram", "diagram": diagram_ops.client_diagram(next_model)})
    return next_model


def _live_diagram(config: RunnableConfig, fallback: dict[str, Any]) -> dict[str, Any]:
    board = _board_from_config(config)
    if board is not None:
        return board.model
    return fallback


def _on_live_tool(
    todos: list[Todo],
    *,
    name: str,
    summary: str,
    diagram: dict[str, Any],
    mutated: list[bool],
    query: str = "",
) -> list[Todo]:
    if name in {"search_icons", "search_web"}:
        q = lookup_query_from_tool(name=name, query=query, summary=summary)
        if not q:
            return todos
        next_todos = upsert_lookup_todo(todos, tool=name, query=q, status="in_progress")
        emit_todos(next_todos)
        emit_phase("execute", execute_phase_summary(next_todos))
        next_todos = upsert_lookup_todo(next_todos, tool=name, query=q, status="done")
        next_todos = progress_todos(next_todos, diagram)
        emit_todos(next_todos)
        if open_todos(next_todos):
            nxt = execute_phase_summary(next_todos)
            if nxt and not is_placing_two_adds(nxt):
                emit_phase("execute", nxt)
        return next_todos
    if name in LOOKUP_TOOLS:
        return todos
    if name not in MUTATING_TOOLS and not summary:
        return todos
    if summary:
        mutated[0] = True
        emit_phase("execute", re.sub(r"(\d+)\.0\b", r"\1", summary))
    next_todos = progress_todos(todos, diagram)
    emit_todos(next_todos)
    if open_todos(next_todos):
        nxt = execute_phase_summary(next_todos)
        if nxt and not is_placing_two_adds(nxt):
            emit_phase("execute", nxt)
    return next_todos


def _wipe_replaced_board(diagram: dict[str, Any] | None) -> dict[str, Any]:
    wiped = diagram_ops.empty_model()
    title = str((diagram or {}).get("title") or "").strip()
    if title:
        wiped["title"] = title
    colors = (diagram or {}).get("colors")
    if isinstance(colors, list) and colors:
        wiped["colors"] = colors
    return wiped


def start_diagram_for_execute(state: BoardState) -> tuple[dict[str, Any], bool]:
    """Empty the board when Replace was approved, then the caller draws."""
    diagram = state.get("diagram") or {}
    todos = list(state.get("todos") or [])
    should_wipe = bool(state.get("replace_approved")) or plan_replaces_board(
        todos, diagram
    )
    if not should_wipe and (diagram.get("items") or []):
        should_wipe = replace_pending_in_thread(state.get("messages"))
    if should_wipe and (diagram.get("items") or []):
        return _wipe_replaced_board(diagram), True
    return diagram, False


async def execute_node(state: BoardState, config: RunnableConfig) -> dict:
    diagram, should_wipe = start_diagram_for_execute(state)
    if should_wipe:
        board = _board_from_config(config)
        if board is not None:
            with board.lock:
                board.model = diagram
        emit({"event": "diagram", "diagram": diagram_ops.client_diagram(diagram)})
    original_todos = list(state.get("todos") or [])
    todos = progress_todos(original_todos, diagram)
    emit_phase("execute", execute_phase_summary(todos))
    emit_todos(todos)
    next_brief = _brief_for_rewrite(state.get("brief"), state.get("messages"))
    if next_brief and next_brief.get("scale"):
        emit_brief(next_brief)
    if not open_todos(todos):
        board = _board_from_config(config)
        applied = apply_plan_todos(
            diagram,
            original_todos,
            board=board,
            brief=next_brief or state.get("brief"),
            messages=state.get("messages"),
        )
        diagram = _with_trust_zones(state, applied, config)
        emit({"event": "diagram", "diagram": diagram_ops.client_diagram(diagram)})
        if board is not None:
            with board.lock:
                board.model = diagram
        todos = progress_todos(original_todos, diagram)
        emit_todos(todos)
        return {
            "todos": todos,
            "diagram": diagram,
            "tool_calls_this_wave": 0,
            "brief": next_brief or state.get("brief"),
        }
    init: BoardState = {
        "messages": list(state.get("messages") or []),
        "diagram": diagram,
        "todos": todos,
        "observation": state.get("observation") or "",
        "qa": state.get("qa") or {"ok": True, "issues": []},
        "cycle": int(state.get("cycle") or 0),
        "tool_calls_this_wave": 0,
        "choice": state.get("choice"),
        "options": list(state.get("options") or []),
        "plan_approved": bool(state.get("plan_approved")),
        "replace_approved": bool(state.get("replace_approved") or should_wipe),
        "brief": next_brief or state.get("brief"),
    }
    inner_config: dict[str, Any] = dict(config) if config is not None else {}
    inner_config["recursion_limit"] = INNER_RECURSION_LIMIT

    last: dict[str, Any] | None = None
    mutated = [False]
    live_diagram: dict[str, Any] = diagram
    try:
        async for item in inner_graph().astream(
            init,
            config=inner_config,
            stream_mode=["values", "custom"],
            version="v1",
        ):
            mode, data = _iter_stream_item(item)
            if mode == "custom" and isinstance(data, dict):
                emit(data)
                event = data.get("event")
                if event == "diagram" and isinstance(data.get("diagram"), dict):
                    live_diagram = data["diagram"]
                live_diagram = _live_diagram(config, live_diagram)
                if event == "tool":
                    todos = _on_live_tool(
                        todos,
                        name=str(data.get("name") or ""),
                        summary=str(data.get("summary") or "").strip(),
                        query=str(data.get("query") or "").strip(),
                        diagram=live_diagram,
                        mutated=mutated,
                    )
                elif event == "diagram":
                    todos = progress_todos(todos, live_diagram)
                    emit_todos(todos)
            elif mode == "values" and isinstance(data, dict):
                last = data
                if isinstance(data.get("todos"), list):
                    todos = list(data["todos"])
                if isinstance(data.get("diagram"), dict):
                    live_diagram = data["diagram"]
    except GraphRecursionError:
        # Exhausting the execution loop is terminal. Continuing into observe/QA
        # would allow a partial board to be reported as a successful result.
        raise
    except Exception as exc:
        # Inner Go/tool failures must not abort the outer graph; observe still runs.
        log_go_error(_log, exc, where="execute")
    source = (last or {}).get("diagram") or live_diagram or state.get("diagram") or {}
    todos_out = list((last or {}).get("todos") or todos)
    before_sig = _board_sig(source)
    board = _board_from_config(config)
    applied = apply_plan_todos(
        source,
        todos_out,
        board=board,
        brief=next_brief or state.get("brief"),
        messages=state.get("messages"),
    )
    diagram = _with_trust_zones(state, applied, config)
    if _board_sig(diagram) != before_sig:
        emit({"event": "diagram", "diagram": diagram_ops.client_diagram(diagram)})
        if board is not None:
            with board.lock:
                board.model = diagram
    todos_out = progress_todos(todos_out, diagram)
    emit_todos(todos_out)
    if last is None:
        return {
            "todos": todos_out,
            "diagram": diagram,
            "tool_calls_this_wave": 0,
            "brief": next_brief or state.get("brief"),
        }
    before = len(state.get("messages") or [])
    new_messages = list(last.get("messages") or [])[before:]
    return {
        "messages": new_messages,
        "diagram": diagram,
        "todos": todos_out,
        "tool_calls_this_wave": int(last.get("tool_calls_this_wave") or 0),
        "brief": next_brief or state.get("brief"),
    }
