"""LangGraph StateGraph harness. Explicit named nodes, not a hidden agent loop."""

from __future__ import annotations

import logging
import math
import os
import time
from collections.abc import AsyncIterator
from typing import Any, Literal

# DeepEval CallbackHandler posts to Confident AI / PostHog unless opted out.
# First-turn sync telemetry hung the uvicorn loop (health returned 0 bytes).
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")
os.environ.setdefault("CONFIDENT_TRACE_VERBOSE", "0")

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph

from app import diagram as diagram_ops
from app.llm import (
    CONTEXT_WINDOW_TOKENS,
    estimate_tokens,
    last_llm_messages,
    last_llm_usage,
    llm_call_records,
    llm_run_usage,
    log_go_error,
    mix_from_llm_messages,
    public_error,
    read_usage,
    remember_llm_call,
)
from app.nodes import (
    clarify_node,
    execute_node,
    finish_node,
    observe_node,
    plan_node,
    propose_node,
    qa_node,
    replan_node,
)
from app.intent import INTENTS, resolve_turn_intent
from app.nodes.observe import is_impossible_missing_name, is_repairable_issue
from app.nodes.common import (
    coerce_brief,
    coerce_client_options,
    coerce_client_thoughts,
    go_messages,
    is_architecture_letter,
    is_architecture_options,
    is_non_board_request,
    is_plan_agreement,
    is_plan_gate,
    is_reject_or_another,
    is_replace_gate,
    is_surgical_request,
    is_wipe_gate,
    prefer_wipe_key,
    is_you_pick,
    is_bare_option_key,
    is_impossible_board_todo,
    last_user_text,
    needs_architecture_choices,
    needs_clarify,
    open_todos,
    plan_replaces_board,
    plan_todos_from_options,
    prefer_option_key,
    is_replace_plan_gate,
    replace_pending_in_thread,
)
from app.state import (
    MAX_CYCLES,
    RECURSION_LIMIT,
    BoardState,
    ChoiceOption,
    Todo,
)
from app.tools import BoardSession, reset_board, set_board

_log = logging.getLogger("tinkerboard.graph")

_graph = None

GRAPH_NODES = (
    "plan",
    "propose",
    "clarify",
    "await_choice",
    "execute",
    "observe",
    "replan",
    "qa",
    "finish",
)


def _debug_payload(
    *,
    system_tokens: int | None = None,
    history_tokens: int | None = None,
    diagram_tokens: int | None = None,
    brief_tokens: int | None = None,
    options_tokens: int | None = None,
    thought_tokens: int | None = None,
    conversation_tokens: int | None = None,
    usage: dict[str, Any] | None = None,
    run_usage: dict[str, Any] | None = None,
    model_calls: list[dict[str, int]] | None = None,
    estimated: bool = True,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    slices: dict[str, dict[str, Any]] = {}
    for name, size in (
        ("system", system_tokens),
        ("history", history_tokens),
        ("diagram", diagram_tokens),
        ("brief", brief_tokens),
        ("options", options_tokens),
        ("thought", thought_tokens),
    ):
        if isinstance(size, int) and size >= 0:
            item: dict[str, Any] = {"tokens": size}
            if estimated:
                item["est"] = True
            slices[name] = item
    total = sum(int(item["tokens"]) for item in slices.values())
    if slices and total >= 0:
        remainder = 100
        keys = list(slices)
        for index, name in enumerate(keys):
            if total == 0:
                percent = 0
            elif index == len(keys) - 1:
                percent = remainder
            else:
                percent = round(100 * slices[name]["tokens"] / total)
                remainder -= percent
            slices[name]["percent"] = max(0, percent)
        payload["slices"] = slices
    if usage:
        tokens_in = usage.get("prompt_tokens")
        tokens_out = usage.get("completion_tokens")
        if isinstance(tokens_in, int) and tokens_in >= 0:
            payload["tokens_in"] = tokens_in
            payload["window"] = min(1.0, tokens_in / CONTEXT_WINDOW_TOKENS)
        if isinstance(tokens_out, int) and tokens_out >= 0:
            payload["tokens_out"] = tokens_out
    if isinstance(conversation_tokens, int) and conversation_tokens >= 0:
        payload["conversation_tokens"] = conversation_tokens
        payload["conversation_window"] = min(
            1.0, conversation_tokens / CONTEXT_WINDOW_TOKENS
        )
    if run_usage:
        for source, target in (
            ("call_count", "call_count"),
            ("run_prompt_tokens", "run_tokens_in"),
            ("run_completion_tokens", "run_tokens_out"),
            ("peak_prompt_tokens", "peak_tokens_in"),
        ):
            value = run_usage.get(source)
            if isinstance(value, int) and value >= 0:
                payload[target] = value
    if model_calls:
        payload["model_calls"] = [dict(item) for item in model_calls]
    return payload


def after_start(state: BoardState) -> Literal["plan", "propose", "clarify"]:
    user = last_user_text(state.get("messages") or [])
    messages = state.get("messages") or []
    diagram = state.get("diagram") or {}
    options = list(state.get("options") or [])
    choice = state.get("choice")
    intent = str(state.get("intent") or "").strip().lower()
    filled = bool(diagram.get("items") or [])
    if is_plan_gate(options):
        if state.get("plan_approved") or choice == 1 or is_plan_agreement(user):
            return "plan"
        if is_reject_or_another(user, messages) and not filled:
            return "propose"
        return "plan"
    if is_architecture_options(options) and choice in (1, 2, 3):
        return "propose"
    if is_architecture_options(options) and (
        intent == "you_pick" or (intent not in INTENTS and is_you_pick(user))
    ):
        return "propose"
    if is_wipe_gate(options):
        return "plan"
    if state.get("replace_approved") and choice not in (1, 2, 3):
        return "propose"
    if is_replace_gate(options) and choice == 2:
        return "propose"
    if is_replace_gate(options) and (choice == 1 or intent == "replace"):
        return "plan"
    if intent == "chitchat":
        return "plan"
    if intent == "clarify":
        if filled:
            return "plan"
        if needs_clarify(user, messages, diagram):
            return "clarify"
        return "propose"
    if (
        not filled
        and intent != "chitchat"
        and is_architecture_letter(user)
    ):
        if needs_clarify(user, messages, diagram):
            return "clarify"
        return "propose"
    if intent == "you_pick":
        if is_architecture_options(options):
            return "propose"
        if needs_clarify(user, messages, diagram):
            return "clarify"
        if not filled:
            return "propose"
        return "plan"
    if intent in ("surgical", "declutter", "update"):
        if (
            intent in ("surgical", "update")
            and not filled
            and (
                needs_architecture_choices(user, diagram)
                or is_architecture_letter(user)
            )
        ):
            return "propose"
        return "plan"
    if intent == "replace":
        if is_architecture_options(options) and choice not in (1, 2, 3):
            return "propose"
        return "plan" if filled else "propose"
    if is_replace_gate(options) and choice in (1, 2):
        return "plan" if choice == 1 else "propose"
    if is_non_board_request(user, messages):
        return "plan"
    if is_surgical_request(user):
        return "plan"
    if needs_clarify(user, messages, diagram):
        return "clarify"
    if needs_architecture_choices(user, diagram):
        return "propose"
    if is_reject_or_another(user, messages) and not filled:
        return "propose"
    return "plan"


def _awaiting_choice(state: BoardState) -> bool:
    if state.get("plan_approved"):
        return False
    if state.get("choice") in (1, 2, 3):
        return False
    return bool(state.get("options"))


def after_plan(state: BoardState) -> Literal["execute", "finish", "await_choice", "propose"]:
    if (
        str(state.get("intent") or "").strip().lower() == "chitchat"
        and not open_todos(list(state.get("todos") or []))
    ):
        return "finish"
    if _awaiting_choice(state):
        return "await_choice"
    if open_todos(list(state.get("todos") or [])):
        if state.get("plan_approved") or int(state.get("cycle") or 0) > 0:
            return "execute"
        return "await_choice"
    if state.get("replace_approved") and not state.get("choice"):
        return "propose"
    return "finish"


def after_propose(state: BoardState) -> Literal["execute", "finish", "await_choice"]:
    if _awaiting_choice(state):
        return "await_choice"
    if open_todos(list(state.get("todos") or [])):
        if state.get("plan_approved") or int(state.get("cycle") or 0) > 0:
            return "execute"
        return "await_choice"
    return "finish"


def await_choice_node(_state: BoardState) -> dict:
    return {}


def after_observe(state: BoardState) -> Literal["replan", "qa"]:
    cycle = int(state.get("cycle") or 0)
    if cycle >= MAX_CYCLES:
        return "qa"
    todos = list(state.get("todos") or [])
    diagram = state.get("diagram") or {}
    parts = [
        part.strip()
        for part in (state.get("observation") or "").split(";")
        if part.strip()
    ]
    observation = "; ".join(
        part
        for part in parts
        if not is_impossible_missing_name(part, todos, diagram)
    )
    live_open = [
        todo
        for todo in open_todos(todos)
        if not is_impossible_board_todo(str(todo.get("title") or ""), diagram, todos)
    ]
    if live_open or observation:
        return "replan"
    return "qa"


def _repairable_qa_issues(issues: list[str]) -> bool:
    return any(is_repairable_issue(item) for item in issues)


def after_qa(state: BoardState) -> Literal["replan", "finish"]:
    cycle = int(state.get("cycle") or 0)
    if cycle >= MAX_CYCLES:
        return "finish"
    qa = state.get("qa") or {}
    issues = [str(item).strip() for item in (qa.get("issues") or []) if str(item).strip()]
    todos = list(state.get("todos") or [])
    diagram = state.get("diagram") or {}
    remaining = [
        item
        for item in issues
        if not is_impossible_missing_name(item, todos, diagram)
    ]
    ok = qa.get("ok")
    if remaining and (_repairable_qa_issues(remaining) or ok is False):
        return "replan"
    if ok is False and not issues:
        return "replan"
    return "finish"


def compile_graph():
    builder = StateGraph(BoardState)
    builder.add_node("plan", plan_node)
    builder.add_node("propose", propose_node)
    builder.add_node("clarify", clarify_node)
    builder.add_node("await_choice", await_choice_node)
    builder.add_node("execute", execute_node)
    builder.add_node("observe", observe_node)
    builder.add_node("replan", replan_node)
    builder.add_node("qa", qa_node)
    builder.add_node("finish", finish_node)
    builder.add_conditional_edges(
        START,
        after_start,
        {"plan": "plan", "propose": "propose", "clarify": "clarify"},
    )
    builder.add_conditional_edges(
        "plan",
        after_plan,
        {
            "execute": "execute",
            "finish": "finish",
            "await_choice": "await_choice",
            "propose": "propose",
        },
    )
    builder.add_edge("clarify", "finish")
    builder.add_conditional_edges(
        "propose",
        after_propose,
        {"execute": "execute", "finish": "finish", "await_choice": "await_choice"},
    )
    builder.add_edge("await_choice", END)
    builder.add_edge("execute", "observe")
    builder.add_conditional_edges("observe", after_observe, {"replan": "replan", "qa": "qa"})
    builder.add_edge("replan", "execute")
    builder.add_conditional_edges("qa", after_qa, {"replan": "replan", "finish": "finish"})
    builder.add_edge("finish", END)
    return builder.compile()


def get_graph():
    global _graph
    if _graph is None:
        _graph = compile_graph()
    return _graph


def _history(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    history: list[dict[str, str]] = []
    for raw in messages:
        if not isinstance(raw, dict):
            continue
        role = str(raw.get("role") or "user")
        if role == "system":
            continue
        if role not in ("user", "assistant", "tool"):
            role = "user"
        content = raw.get("content")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, dict) and block.get("text") is not None:
                    parts.append(str(block["text"]))
            text = "".join(parts)
        else:
            text = "" if content is None else str(content)
        if role == "assistant" and not text.strip():
            continue
        history.append({"role": role, "content": text})
    return history


def _iter_stream_item(item: Any) -> tuple[str, Any]:
    if isinstance(item, dict) and "type" in item and "data" in item:
        return str(item["type"]), item["data"]
    if isinstance(item, tuple) and len(item) == 2:
        return str(item[0]), item[1]
    return "updates", item


def _has_tool_call_chunks(message: Any) -> bool:
    chunks = getattr(message, "tool_call_chunks", None)
    if chunks:
        return True
    calls = getattr(message, "tool_calls", None)
    return bool(calls)


def _custom_event(data: Any) -> tuple[str, Any] | None:
    if not isinstance(data, dict):
        return None
    event = data.get("event")
    if event == "phase" and data.get("phase"):
        payload = {"phase": data["phase"]}
        if data.get("summary"):
            payload["summary"] = data["summary"]
        return "phase", payload
    if event == "choices" and data.get("options") is not None:
        return "choices", {"options": data["options"]}
    if event == "brief" and data.get("brief") is not None:
        return "brief", {"brief": data["brief"]}
    if event == "token":
        text = data.get("text")
        if text:
            return "token", {"text": text}
        return None
    if event == "thought":
        text = data.get("text")
        if text:
            payload = {"text": text}
            call_count = data.get("call_count")
            if isinstance(call_count, int) and call_count > 0:
                payload["call_count"] = call_count
            return "thought", payload
        return None
    if event == "facts" and isinstance(data.get("coordinates"), list):
        coordinates: list[dict[str, Any]] = []
        for raw in data["coordinates"][:20]:
            if not isinstance(raw, dict):
                continue
            name = str(raw.get("name") or "").strip()[:80]
            approved = _coordinate_pair(raw.get("approved"))
            actual_raw = raw.get("actual")
            actual = _coordinate_pair(actual_raw) if actual_raw is not None else None
            if not name or approved is None or (actual_raw is not None and actual is None):
                continue
            coordinates.append(
                {
                    "name": name,
                    "approved": approved,
                    "actual": actual,
                    "match": actual == approved,
                }
            )
        if coordinates:
            return "facts", {
                "source": "validation",
                "title": str(data.get("title") or "Authoritative facts")[:80],
                "coordinates": coordinates,
            }
        return None
    if event == "trace":
        payload = {
            "name": data.get("name") or "node",
            "type": data.get("type") or "chain",
            "parent": data.get("parent"),
            "status": data.get("status") or "end",
        }
        if data.get("started") is not None:
            payload["started"] = data["started"]
        if data.get("ended") is not None:
            payload["ended"] = data["ended"]
        return "trace", payload
    if event == "error":
        return "error", {"message": data.get("message") or "Couldn't reach the agent."}
    if event == "diagnostic":
        message = data.get("message")
        if not isinstance(message, str) or not message.strip():
            return None
        level = str(data.get("level") or "info").strip().lower()
        if level not in ("info", "warn", "error"):
            level = "info"
        source = str(data.get("source") or "run").strip().lower()
        if source not in ("run", "qa", "validation"):
            source = "run"
        return "diagnostic", {
            "level": level,
            "source": source,
            "message": message.strip(),
        }
    if event == "tool":
        payload = {
            "name": data.get("name") or "tool",
            "summary": data.get("summary") or "",
        }
        query = data.get("query")
        if isinstance(query, str) and query.strip():
            payload["query"] = query.strip()
        return "tool", payload
    if event == "diagram" and data.get("diagram") is not None:
        return "diagram", data["diagram"]
    if event == "todos" and data.get("todos") is not None:
        return "todos", {"todos": data["todos"]}
    if event == "rationale":
        text = data.get("text")
        if isinstance(text, str) and text.strip():
            return "rationale", {"text": text.strip()}
        return None
    if event == "debug":
        return "debug", {key: value for key, value in data.items() if key != "event"}
    return None


def _coordinate_pair(value: Any) -> dict[str, float] | None:
    if not isinstance(value, dict):
        return None
    x, y = value.get("x"), value.get("y")
    if (
        isinstance(x, bool)
        or not isinstance(x, (int, float))
        or not math.isfinite(x)
        or isinstance(y, bool)
        or not isinstance(y, (int, float))
        or not math.isfinite(y)
    ):
        return None
    return {"x": float(x), "y": float(y)}


def _initial_state(
    messages: list[dict[str, Any]],
    model: dict[str, Any],
    choice: int | None = None,
    options: list[dict[str, Any]] | None = None,
    brief: dict[str, Any] | None = None,
    intent: str | None = None,
    thoughts: list[str] | None = None,
) -> BoardState:
    empty_todos: list[Todo] = []
    history = _history(messages)
    user = last_user_text(history)
    parsed_brief = coerce_brief(brief)
    parsed: list[ChoiceOption] = coerce_client_options(
        options, user_text=user, brief=parsed_brief
    )
    explicit_choice = choice in (1, 2, 3)
    picked = choice if explicit_choice else None
    replace_approved = False
    plan_approved = False
    todos: list[Todo] = empty_todos
    if picked is None:
        inferred = prefer_option_key(user)
        if inferred in (1, 2, 3) and is_architecture_options(parsed):
            picked = inferred
        elif inferred in (1, 2) and is_replace_gate(parsed):
            picked = inferred
        elif is_wipe_gate(parsed) and prefer_wipe_key(user) in (1, 2):
            picked = prefer_wipe_key(user)
        elif (
            inferred in (1, 2, 3)
            and not parsed
            and not (model.get("items") or [])
            and not is_bare_option_key(user)
        ):
            picked = inferred
    if is_replace_gate(parsed) and picked == 2:
        replace_approved = True
        picked = None
        parsed = []
    elif is_plan_gate(parsed):
        todos = plan_todos_from_options(parsed)
        if (explicit_choice and picked == 1) or is_plan_agreement(user):
            plan_approved = True
        else:
            picked = None
        if plan_approved and (
            is_replace_plan_gate(parsed)
            or plan_replaces_board(todos, model)
            or (
                bool(model.get("items") or [])
                and replace_pending_in_thread(history)
            )
        ):
            replace_approved = True
    if is_architecture_options(parsed) and picked in (1, 2, 3) and (model.get("items") or []):
        replace_approved = True
    label = (intent or "").strip().lower()
    if label not in INTENTS:
        label = ""
    return {
        "messages": history,
        "diagram": model,
        "todos": todos,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": picked,
        "options": parsed,
        "clarify": "",
        "replace_approved": replace_approved,
        "plan_approved": plan_approved,
        "intent": label,
        "brief": parsed_brief,
        "previous_brief": None,
        "thoughts": coerce_client_thoughts(thoughts),
    }


def _trace_callbacks() -> list[Any]:
    handlers: list[Any] = []
    os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")
    os.environ.setdefault("CONFIDENT_TRACE_VERBOSE", "0")
    try:
        from deepeval.config.settings import get_settings

        settings = get_settings()
        settings.DEEPEVAL_TELEMETRY_OPT_OUT = True
        settings.CONFIDENT_TRACE_VERBOSE = False
    except Exception:
        pass
    try:
        from deepeval.integrations.langchain import CallbackHandler

        handlers.append(CallbackHandler(metrics=None))
    except Exception:
        pass
    try:
        from langchain_core.callbacks import BaseCallbackHandler
    except Exception:
        try:
            from langchain.callbacks.base import BaseCallbackHandler
        except Exception:
            return handlers

    class BoardTraceHandler(BaseCallbackHandler):
        def __init__(self) -> None:
            super().__init__()
            self._started: dict[str, float] = {}
            self._names: dict[str, str] = {}
            self._parents: dict[str, str] = {}
            self._kinds: dict[str, str] = {}

        def _name(self, serialized: dict[str, Any] | None, name: str | None) -> str:
            if name:
                return str(name)
            if isinstance(serialized, dict):
                raw = serialized.get("name") or serialized.get("id") or "run"
                if isinstance(raw, (list, tuple)):
                    raw = raw[-1] if raw else "run"
                return str(raw)
            return "run"

        def _parent_name(self, parent_run_id: Any) -> str | None:
            if not parent_run_id:
                return None
            return self._names.get(str(parent_run_id)) or str(parent_run_id)

        def _emit(
            self,
            *,
            name: str,
            kind: str,
            parent: str | None,
            status: str,
            run_id: Any,
        ) -> None:
            now = time.time()
            key = str(run_id or name)
            if status == "start":
                self._started[key] = now
                self._names[key] = name
                self._kinds[key] = kind
                if parent:
                    self._parents[key] = parent
            started = self._started.get(key)
            stored_name = self._names.get(key, name)
            stored_kind = self._kinds.get(key, kind)
            stored_parent = self._parents.get(key, parent)
            from app.nodes.common import emit

            emit(
                {
                    "event": "trace",
                    "name": stored_name,
                    "type": stored_kind,
                    "parent": stored_parent,
                    "status": status,
                    "started": started if status != "start" else now,
                    "ended": now if status in ("end", "error") else None,
                }
            )

        def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, name=None, **_k):
            self._emit(
                name=self._name(serialized, name),
                kind="chain",
                parent=self._parent_name(parent_run_id),
                status="start",
                run_id=run_id,
            )

        def on_chain_end(self, outputs, *, run_id, **_k):
            self._emit(name="chain", kind="chain", parent=None, status="end", run_id=run_id)

        def on_chat_model_start(self, serialized, messages, *, run_id, parent_run_id=None, name=None, **_k):
            self._emit(
                name=self._name(serialized, name) or "llm",
                kind="llm",
                parent=self._parent_name(parent_run_id),
                status="start",
                run_id=run_id,
            )

        def on_llm_start(self, serialized, prompts, *, run_id, parent_run_id=None, name=None, **_k):
            self._emit(
                name=self._name(serialized, name) or "llm",
                kind="llm",
                parent=self._parent_name(parent_run_id),
                status="start",
                run_id=run_id,
            )

        def on_llm_end(self, response, *, run_id, **_k):
            self._emit(name="llm", kind="llm", parent=None, status="end", run_id=run_id)

        def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, name=None, **_k):
            self._emit(
                name=self._name(serialized, name) or "tool",
                kind="tool",
                parent=self._parent_name(parent_run_id),
                status="start",
                run_id=run_id,
            )

        def on_tool_end(self, output, *, run_id, **_k):
            self._emit(name="tool", kind="tool", parent=None, status="end", run_id=run_id)

    handlers.append(BoardTraceHandler())
    return handlers


async def stream_chat(
    messages: list[dict[str, Any]],
    diagram: dict[str, Any] | None,
    choice: int | None = None,
    options: list[dict[str, Any]] | None = None,
    brief: dict[str, Any] | None = None,
    thoughts: list[str] | None = None,
) -> AsyncIterator[tuple[str, Any]]:
    session = BoardSession(model=diagram_ops.coerce_diagram(diagram))
    token = set_board(session)
    snapshot_fn = None
    try:
        remember_llm_call(clear=True)
        history = _history(messages)
        user = last_user_text(history)
        parsed_brief = coerce_brief(brief)
        parsed_options = coerce_client_options(
            options, user_text=user, brief=parsed_brief
        )
        conversation_tokens = estimate_tokens(go_messages(history))

        def snapshot() -> dict[str, Any]:
            usage = last_llm_usage()
            run_usage = llm_run_usage()
            model_calls = llm_call_records()
            payload_messages = last_llm_messages()
            if payload_messages:
                mix = mix_from_llm_messages(payload_messages)
                return _debug_payload(
                    system_tokens=mix["system"] or None,
                    history_tokens=mix["history"],
                    diagram_tokens=mix["diagram"] or None,
                    thought_tokens=mix["thought"] or None,
                    conversation_tokens=conversation_tokens,
                    usage=usage,
                    run_usage=run_usage,
                    model_calls=model_calls,
                    estimated=True,
                )
            return _debug_payload(
                history_tokens=estimate_tokens(go_messages(history)),
                diagram_tokens=estimate_tokens(diagram_ops.to_compact(session.model)),
                conversation_tokens=conversation_tokens,
                usage=usage,
                run_usage=run_usage,
                model_calls=model_calls,
                estimated=True,
            )

        snapshot_fn = snapshot
        intent = await resolve_turn_intent(
            user,
            session.model,
            history,
            choice if choice in (1, 2, 3) else None,
            parsed_options,
            parsed_brief,
        )
        graph = get_graph()
        callbacks = _trace_callbacks()
        stream = graph.astream(
            _initial_state(
                messages, session.model, choice, options, brief, intent, thoughts
            ),
            config={
                "recursion_limit": RECURSION_LIMIT,
                "configurable": {"board": session},
                **({"callbacks": callbacks} if callbacks else {}),
            },
            stream_mode=["updates", "custom"],
            version="v1",
        )
        async for item in stream:
            mode, data = _iter_stream_item(item)
            if mode == "custom":
                parsed = _custom_event(data)
                if parsed is not None:
                    event, payload = parsed
                    if event == "tool" and isinstance(payload, dict):
                        yield parsed
                        yield "debug", snapshot()
                    else:
                        yield parsed
            elif mode == "updates" and isinstance(data, dict):
                now = time.time()
                for node_name, payload in data.items():
                    yield "trace", {
                        "name": str(node_name),
                        "type": "chain",
                        "parent": None,
                        "status": "end",
                        "started": None,
                        "ended": now,
                    }
                    if not isinstance(payload, dict):
                        continue
                    msg_list = payload.get("messages")
                    if isinstance(msg_list, list) and msg_list:
                        read = read_usage(msg_list[-1])
                        tokens_in = read.get("prompt_tokens")
                        tokens_out = read.get("completion_tokens")
                        if isinstance(tokens_in, int) or isinstance(tokens_out, int):
                            usage_values = {
                                key: value
                                for key, value in read.items()
                                if isinstance(value, int)
                            }
                            remember_llm_call(usage_source=usage_values)
                    if payload.get("diagram") is not None:
                        yield "diagram", diagram_ops.client_diagram(payload["diagram"])
                yield "debug", snapshot()
        yield "debug", snapshot()
    except GraphRecursionError as exc:
        _log.warning("stream_chat recursion: %s", public_error(exc))
        if snapshot_fn is not None:
            yield "debug", snapshot_fn()
        yield "error", {"message": public_error(exc)}
    except Exception as exc:
        log_go_error(_log, exc, where="stream_chat")
        if snapshot_fn is not None:
            yield "debug", snapshot_fn()
        yield "error", {"message": public_error(exc)}
    finally:
        reset_board(token)
