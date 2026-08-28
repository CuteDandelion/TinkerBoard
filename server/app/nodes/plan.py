"""Plan node: write todos only. No tools."""

from __future__ import annotations

import asyncio
import json
import logging

from app import diagram as diagram_ops
from app.intent import INTENTS
from app.llm import (
    is_window_or_timeout_error,
    log_go_error,
    make_chat_model,
    remember_llm_call,
    timeout_s,
)
from app.nodes.common import (
    emit,
    emit_choices,
    emit_phase,
    emit_reasoning,
    emit_todos,
    fallback_declutter_todos,
    fallback_options,
    fallback_todos,
    node_transcript,
    execute_phase_summary,
    is_architecture_letter,
    is_architecture_options,
    is_non_board_request,
    is_plan_agreement,
    is_plan_gate,
    is_reject_or_another,
    is_replace_gate,
    is_replace_plan_gate,
    is_surgical_request,
    is_wipe_gate,
    last_user_text,
    merge_plan_todos,
    prefer_option_key,
    prefer_wipe_key,
    message_text,
    _surgical_todos,
    needs_architecture_choices,
    needs_replace_approval,
    needs_wipe_approval,
    parse_todos,
    plan_approval_options,
    plan_todos_from_options,
    preflight_plan_layout,
    replace_approval_options,
    replaces_primary_store,
    sanitize_declutter_todos,
    sanitize_todos,
    user_asked_replace,
    wipe_approval_options,
    wipe_includes_redesign,
    wipe_request_from_thread,
)
from app.state import MAX_TODOS, BoardState, Todo

_log = logging.getLogger("tinkerboard.graph")

PLAN_PROMPT = """\
You are TinkerBoard's planner. Write a short TODO list of the work trail. Do not call tools.

If the user is greeting, chitchatting, asking the weather, or otherwise not asking to design or edit the board, reply {{"todos": []}} and do not invent architecture.

If the request is layout-only (spread out, overlap, too tight), todos are Move {{name}} to {{x}},{{y}} and Connect A to B only. Keep every existing name. Sparse isometric grid, 4–6 tiles apart. Do not Add new components. Do not replace the diagram.

The client diagram is the source of truth. Empty board → architecture as todos. Existing board → surgical todos only. Plan todos are the work trail, not an essay.

Each todo is one step: Search icons for {{query}} or Search the web for {{query}} when a lookup is needed, then Add X at tile, Connect A to B, Move X, Remove X. Max {max_todos} items. Unique names. Sparse isometric grid, about 4–6 tiles apart. At most two icon searches and one web search. Do not invent a lookup for every product.

Reply with JSON only:
{{"todos": [{{"id": "1", "title": "Search icons for alb"}}, {{"id": "2", "title": "Add ALB at 0,0"}}, {{"id": "3", "title": "Connect ALB to ECS"}}]}}
No markdown, no commentary.
""".format(max_todos=MAX_TODOS)


def _snapshot(diagram: dict) -> str:
    compact = diagram_ops.to_compact(diagram)
    return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))


def _empty_plan() -> dict:
    return {
        "todos": [],
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "observation": "",
        "options": [],
        "choice": None,
        "plan_approved": False,
    }


def _mutating_plan(
    todos: list[Todo], diagram: dict, *, replace: bool = False, user_text: str = ""
) -> dict:
    todos = preflight_plan_layout(
        todos, diagram, replace=replace, user_text=user_text
    )
    gate = plan_approval_options(todos, replace=replace)
    emit_phase("plan", execute_phase_summary(todos))
    emit_choices(gate)
    emit_todos(todos)
    return {
        "todos": todos,
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "observation": "",
        "options": gate,
        "choice": None,
        "plan_approved": False,
    }


async def plan_node(state: BoardState) -> dict:
    user = last_user_text(state.get("messages") or [])
    messages = state.get("messages") or []
    intent = str(state.get("intent") or "").strip().lower()
    incoming = list(state.get("options") or [])
    diagram = state.get("diagram") or {}
    replacement_plan = bool(
        state.get("replace_approved") or is_replace_plan_gate(incoming)
    )
    agreed = bool(
        state.get("plan_approved")
        or state.get("choice") == 1
        or is_plan_agreement(user)
    )
    if is_plan_gate(incoming) and agreed:
        todos = sanitize_todos(
            list(state.get("todos") or []) or plan_todos_from_options(incoming),
            user,
            diagram=diagram,
        )
        emit_todos(todos)
        emit_phase("plan", execute_phase_summary(todos))
        return {
            "todos": todos,
            "cycle": 0,
            "tool_calls_this_wave": 0,
            "observation": "",
            "options": [],
            "choice": None,
            "plan_approved": True,
        }
    if is_plan_gate(incoming):
        existing = plan_todos_from_options(incoming) or list(state.get("todos") or [])
        if is_reject_or_another(user, messages):
            if (state.get("diagram") or {}).get("items"):
                options = replace_approval_options(state.get("brief"))
                emit_phase("plan", "Keep this board or replace it?")
                emit_choices(options)
                emit_todos([])
                return {
                    "todos": [],
                    "options": options,
                    "choice": None,
                    "cycle": 0,
                    "tool_calls_this_wave": 0,
                    "observation": "",
                }
            emit_todos([])
            return _empty_plan()
        skip_preview = intent == "chitchat" or (
            intent not in INTENTS and is_non_board_request(user, messages)
        )
        if skip_preview and prefer_option_key(user) not in (1, 2, 3):
            emit_phase("plan", "Writing a reply")
            emit_todos([])
            return _empty_plan()
        extra = _surgical_todos(user)
        todos = sanitize_todos(
            merge_plan_todos(
                existing,
                extra,
                replace_conflicting_stores=replaces_primary_store(user),
            )
            or existing,
            user,
            diagram=diagram,
        )
        if todos:
            return _mutating_plan(
                todos, diagram, replace=replacement_plan, user_text=user
            )
        incoming = []
    if intent == "chitchat" or (
        intent not in INTENTS and is_non_board_request(user, messages)
    ):
        emit_phase("plan", "Writing a reply")
        emit_todos([])
        result = _empty_plan()
        if not diagram.get("items") and is_architecture_options(incoming):
            emit_choices(incoming)
            result["options"] = incoming
        return result
    if (
        not diagram.get("items")
        and not state.get("choice")
        and (needs_architecture_choices(user, diagram) or is_architecture_letter(user))
    ):
        emit_todos([])
        return _empty_plan()
    if is_wipe_gate(incoming) or needs_wipe_approval(user, diagram, messages):
        skip_wipe = intent == "chitchat" or (
            intent not in INTENTS and is_non_board_request(user, messages)
        )
        if skip_wipe and prefer_wipe_key(user) not in (1, 2):
            emit_phase("plan", "Writing a reply")
            emit_todos([])
            return _empty_plan()
        picked = state.get("choice") if state.get("choice") in (1, 2) else prefer_wipe_key(user)
        if picked == 1:
            empty = diagram_ops.empty_model()
            title = str(diagram.get("title") or "").strip()
            if title:
                empty["title"] = title
            emit({"event": "diagram", "diagram": diagram_ops.client_diagram(empty)})
            emit_todos([])
            asked = wipe_request_from_thread(user, messages)
            redesign = wipe_includes_redesign(asked)
            emit_phase("plan", "Writing a reply" if not redesign else "Drafting three designs")
            return {
                "todos": [],
                "diagram": empty,
                "choice": None,
                "options": [],
                "replace_approved": redesign,
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "observation": "",
            }
        if picked == 2:
            emit_phase("plan", "Writing a reply")
            emit_todos([])
            return _empty_plan()
        options = wipe_approval_options()
        emit_phase("plan", "Wipe this board?")
        emit_choices(options)
        emit_todos([])
        return {
            "todos": [],
            "options": options,
            "choice": None,
            "cycle": 0,
            "tool_calls_this_wave": 0,
            "observation": "",
        }
    if is_replace_gate(state.get("options")) and state.get("choice") == 1:
        emit_phase("plan", "Working on your question")
        emit_todos([])
        return {
            "todos": [],
            "choice": 1,
            "cycle": 0,
            "tool_calls_this_wave": 0,
            "observation": "",
        }
    wants_replace = needs_replace_approval(user, diagram, messages, intent=intent)
    if wants_replace:
        choice = state.get("choice")
        if choice == 2:
            emit_todos([])
            return {
                "todos": [],
                "choice": None,
                "options": [],
                "replace_approved": True,
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "observation": "",
            }
        if choice == 1 and (
            user_asked_replace(user) or is_reject_or_another(user, messages)
        ):
            emit_todos([])
            return {
                "todos": [],
                "choice": 1,
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "observation": "",
            }
        if choice != 1:
            options = replace_approval_options(state.get("brief"))
            emit_phase("plan", "Keep this board or replace it?")
            emit_choices(options)
            emit_todos([])
            return {
                "todos": [],
                "options": options,
                "choice": None,
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "observation": "",
            }
    if intent == "declutter":
        if not diagram.get("items"):
            emit_todos([])
            return _empty_plan()
        todos: list[Todo] = []
        try:
            model = make_chat_model()
            system = (
                f"{PLAN_PROMPT}\nBoard (layout only — Move and Connect existing names; "
                f"keep ids; 4–6 tiles apart): {_snapshot(diagram)}\n"
                f"User request: {user}"
            )
            payload = [{"role": "system", "content": system}, *node_transcript(state)]
            remember_llm_call(payload, start=True)
            response = await asyncio.wait_for(
                model.ainvoke(payload),
                timeout=timeout_s(),
            )
            remember_llm_call(payload, response)
            emit_reasoning(response)
            todos = sanitize_declutter_todos(
                parse_todos(message_text(response), limit=MAX_TODOS), diagram
            )
        except Exception as exc:
            log_go_error(_log, exc, where="plan")
            if is_window_or_timeout_error(exc):
                raise
        if not todos:
            todos = fallback_declutter_todos(diagram)
        if todos:
            return _mutating_plan(
                todos, diagram, replace=replacement_plan, user_text=user
            )
        emit_todos([])
        return _empty_plan()
    if intent == "surgical" or is_surgical_request(user):
        todos = []
        try:
            model = make_chat_model()
            system = (
                f"{PLAN_PROMPT}\nBoard (existing board — surgical todos only; do not wipe): "
                f"{_snapshot(diagram)}\nUser request: {user}"
            )
            payload = [{"role": "system", "content": system}, *node_transcript(state)]
            remember_llm_call(payload, start=True)
            response = await asyncio.wait_for(
                model.ainvoke(payload),
                timeout=timeout_s(),
            )
            remember_llm_call(payload, response)
            emit_reasoning(response)
            todos = sanitize_todos(
                parse_todos(message_text(response), limit=MAX_TODOS),
                user,
                diagram=diagram,
            )
        except Exception as exc:
            log_go_error(_log, exc, where="plan")
            if is_window_or_timeout_error(exc):
                raise
            todos = fallback_todos(user)
        if todos:
            return _mutating_plan(
                todos, diagram, replace=replacement_plan, user_text=user
            )
        emit_todos([])
        return _empty_plan()
    empty = not diagram.get("items")
    if wants_replace and state.get("choice") == 2:
        empty = True
    kind = (
        "replace approved — generate architecture todos; draw surgically one item at a time"
        if empty and wants_replace
        else "empty board — generate architecture todos"
        if empty
        else "existing board — surgical todos only; do not wipe"
    )
    system = (
        f"{PLAN_PROMPT}\nBoard ({kind}): {_snapshot(diagram)}\n"
        f"User request: {user}"
    )
    todos = []
    try:
        model = make_chat_model()
        payload = [{"role": "system", "content": system}, *node_transcript(state)]
        remember_llm_call(payload, start=True)
        response = await asyncio.wait_for(
            model.ainvoke(payload),
            timeout=timeout_s(),
        )
        remember_llm_call(payload, response)
        emit_reasoning(response)
        todos = sanitize_todos(
            parse_todos(message_text(response), limit=MAX_TODOS),
            user,
            diagram=diagram,
        )
    except Exception as exc:
        log_go_error(_log, exc, where="plan")
        if is_window_or_timeout_error(exc):
            raise
    if not todos:
        if wants_replace and state.get("choice") == 2:
            todos = list(fallback_options()[1]["todos"])
        elif intent in ("update", "chitchat") or needs_architecture_choices(user, diagram):
            todos = []
        else:
            todos = fallback_todos(user)
    if todos:
        return _mutating_plan(
            todos, diagram, replace=replacement_plan, user_text=user
        )
    emit_todos([])
    return _empty_plan()
