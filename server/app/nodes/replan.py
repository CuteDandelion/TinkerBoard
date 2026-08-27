"""Replan node: repair leftover todos; cycle += 1. No tools."""

from __future__ import annotations

import asyncio
import json
import logging
import re

from app import diagram as diagram_ops
from app.llm import log_go_error, make_chat_model, remember_llm_call, timeout_s
from app.nodes.common import (
    emit_phase,
    emit_reasoning,
    emit_todos,
    fallback_declutter_todos,
    go_messages,
    is_impossible_board_todo,
    last_user_text,
    message_text,
    parse_todos,
    sanitize_todos,
    _ADD_TITLE,
    _CONNECT_TITLE,
    _MOVE_TITLE,
)
from app.state import MAX_TODOS, BoardState, Todo

_log = logging.getLogger("tinkerboard.graph")

REPLAN_PROMPT = """\
You are TinkerBoard's replanner. Do not call tools. Do not repeat completed work.

Given the current board, leftover todos, and observation, write remaining todos only.
Repair stacked tiles and missing connectors. Do not add extra components the user did not ask for (WAF, IAM, CloudWatch, CI/CD).
Keep titles as one step each (Search icons for {{query}}, Search the web for {{query}}, Add X, Connect A to B, Move X to x,y with numbers). Never Move a box to a zone name. Do not drop lookup titles. Max {max_todos} incomplete todos.

Reply with JSON only:
{{"todos": [{{"id": "1", "title": "Connect API to Postgres"}}]}}
""".format(max_todos=MAX_TODOS)


def _done(todos: list[Todo]) -> list[Todo]:
    return [todo for todo in todos if todo.get("status") == "done"]


async def replan_node(state: BoardState) -> dict:
    emit_phase("replan", "Revising leftover board edits")
    existing = list(state.get("todos") or [])
    kept = _done(existing)
    leftovers = [
        todo
        for todo in existing
        if todo.get("status") in ("pending", "in_progress", "failed")
    ]
    user = last_user_text(state.get("messages") or [])
    compact = json.dumps(
        diagram_ops.to_compact(state.get("diagram") or {}),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    leftover_blob = json.dumps(
        [{"id": t.get("id"), "title": t.get("title"), "status": t.get("status")} for t in leftovers],
        ensure_ascii=False,
    )
    qa = state.get("qa") or {}
    qa_blob = ", ".join(
        str(item).strip() for item in (qa.get("issues") or []) if str(item).strip()
    )
    system = (
        f"{REPLAN_PROMPT}\nBoard: {compact}\nObservation: {state.get('observation') or '(none)'}\n"
        f"QA issues: {qa_blob or '(none)'}\n"
        f"Leftover todos: {leftover_blob}\nUser request: {user}"
    )
    suggested: list[Todo] = []
    try:
        model = make_chat_model()
        payload = [
            {"role": "system", "content": system},
            *go_messages(state.get("messages") or []),
        ]
        remember_llm_call(payload, start=True)
        response = await asyncio.wait_for(
            model.ainvoke(payload),
            timeout=timeout_s(),
        )
        remember_llm_call(usage_source=response)
        emit_reasoning(response)
        suggested = sanitize_todos(
            parse_todos(message_text(response), limit=MAX_TODOS),
            user,
            diagram=state.get("diagram"),
            known=leftovers,
        )
    except Exception as exc:
        log_go_error(_log, exc, where="replan")
    if not suggested:
        suggested = [
            {
                "id": todo.get("id") or str(index + 1),
                "title": todo.get("title") or "",
                "status": "pending",
            }
            for index, todo in enumerate(leftovers)
            if todo.get("title")
            and not is_impossible_board_todo(
                str(todo.get("title") or ""), state.get("diagram"), leftovers
            )
        ]
    leftover_titles = {
        str(todo.get("title") or "").strip().lower() for todo in leftovers if todo.get("title")
    }
    leftover_adds = set()
    for todo in leftovers:
        match = _ADD_TITLE.match((todo.get("title") or "").strip())
        if match and match.group(1).strip():
            leftover_adds.add(match.group(1).strip().lower())
    seen_titles = {str(todo.get("title") or "").strip().lower() for todo in kept}
    incomplete: list[Todo] = []
    for index, todo in enumerate(suggested):
        if len(incomplete) >= MAX_TODOS:
            break
        title = (todo.get("title") or "").strip()
        key = title.lower()
        if not title or key in seen_titles:
            continue
        add_match = _ADD_TITLE.match(title)
        if add_match:
            added = add_match.group(1).strip().lower()
            if key not in leftover_titles and added not in leftover_adds:
                continue
        elif re.match(r"(?i)^move\b", title):
            if not _MOVE_TITLE.match(title):
                continue
            if is_impossible_board_todo(title, state.get("diagram"), leftovers + suggested):
                continue
        elif _CONNECT_TITLE.match(title):
            if is_impossible_board_todo(title, state.get("diagram"), leftovers + suggested):
                continue
        elif not (
            key in leftover_titles
            or re.match(r"(?i)^(remove|delete)\b", title)
        ):
            continue
        seen_titles.add(key)
        incomplete.append(
            {
                "id": todo.get("id") or f"r{index + 1}",
                "title": title[:80],
                "status": "pending",
            }
        )
    if not incomplete and "stacked" in (state.get("observation") or "").lower():
        for extra in fallback_declutter_todos(state.get("diagram")):
            title = (extra.get("title") or "").strip()
            key = title.lower()
            if not title or key in seen_titles or not _MOVE_TITLE.match(title):
                continue
            if len(incomplete) >= MAX_TODOS:
                break
            seen_titles.add(key)
            incomplete.append(
                {
                    "id": extra.get("id") or f"r{len(incomplete) + 1}",
                    "title": title[:80],
                    "status": "pending",
                }
            )
    todos = kept + incomplete
    emit_todos(todos)
    return {
        "todos": todos,
        "cycle": int(state.get("cycle") or 0) + 1,
        "tool_calls_this_wave": 0,
    }
