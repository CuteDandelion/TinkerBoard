"""Finish node: one spoken reply. No tools."""

from __future__ import annotations

import asyncio
import json
import logging
import re

from langchain.messages import AIMessage

from app import diagram as diagram_ops
from app.llm import (
    copy_usage,
    last_llm_usage,
    log_go_error,
    make_chat_model,
    public_error,
    remember_llm_call,
    timeout_s,
)
from app.nodes.common import (
    brief_scale,
    coerce_brief,
    constraint_ban_from_messages,
    emit,
    emit_phase,
    emit_todos,
    fill_empty_assistant,
    is_non_board_request,
    node_transcript,
    is_replace_gate,
    infer_scale_from_thread,
    last_user_text,
    message_text,
    thought_payload,
)
from app.nodes.observe import observe_todos, validate_architecture_contract
from app.state import MAX_CYCLES, MAX_TOOL_CALLS_PER_WAVE, BoardState, Todo

_log = logging.getLogger("tinkerboard.graph")

FINISH_PROMPT = """\
You are TinkerBoard. Reply in one or two short sentences. Always write a spoken reply.
Board edits and validation are already complete when this prompt runs. Do not call,
request, or discuss tools. Only summarize the supplied Board and internal notes.
Never mention icon ids, tool names, JSON, or todos.
Never mention a drawing limit, tool-call cap, or "12 steps". Never say Done.

If the board is empty and there were no board-edit todos (greeting, chitchat, off-topic), answer the user in one sentence: greet back, or reply to the weather/game/thanks. Never say you only edit this architecture board. Never say you cannot help with X but you can edit this architecture board. Never mention a partial architecture, drawing limit, or tools.
If intent is chitchat (weather, thanks, lunch, hello, bye, never mind, game last night) on an empty OR filled board, reply in one short natural sentence. Do not mention keeping or replacing the board. Do not list components. Do not say you only edit this architecture board.
If the user asks for a constraint, requirement, or decision recap, summarize the retained requirements in one or two sentences. Do not mutate the board or imply that pending architecture choices were cleared.
If they rejected a design (don't like this, none of these, cheaper, another, option N) and have not confirmed Update this board, never say you only edit this architecture board. Treat it as design feedback.
If they confirmed Update this board, or intent is update or declutter, do not list alternative architectures. Speak Kept {brief title} and any delta (or that you spread the existing nodes). Never a numbered trio.
If they confirmed a wipe, speak that the board is empty now. If they declined a wipe, speak that you kept the board.

If they asked to design or edit the board and the board still has no items, say you couldn't draw that — try again.
If they asked you to pick a design (you pick, just recommend one), say which design you chose and why in terms of scale, ops, cost, or latency.
If they asked to design or edit the board and the board has items, talk about those components (AWS names are fine) and include why they are there in terms of scale, ops, cost, or latency — not only a name list. Name at least one real component on the board. Do not shrug ("Glad it fits"). Do not claim the board is empty. Do not name components that are not on the board.
If an architecture brief is provided, speak that brief (title plus one or two sentences) and a short delta of what this turn added, moved, or replaced — not a component name list. Greetings and empty-board clarifying questions skip the brief.
If this turn replaced a prior design, restate the new brief and mention the old title only as replaced.
If a component was just added this turn, describe it as newly placed — never that it was already there.
Keep a space between words and numbers (50k users, not For50k).
If work stopped early or the board is incomplete, say so in one short clause.
"""

_ADD_TODO = re.compile(r"(?i)^add\s+(.+?)(?:\s+at\s+[-+]?\d|\s*$)")
_LETTER_THEN_SCALE = re.compile(r"(?i)([a-z])(\d+\s*k\b)")
_WORD_THEN_NUM = re.compile(
    r"(?i)\b(about|around|at|for|from|your|with|option|to|sends?|retains?|"
    r"keeps?|keeping|serves?|steady|sustained|bursts?|the)(\d)"
)
_DIGIT_THEN_I = re.compile(r"(\d)(I['\u2019])")


def turn_rationale(state: BoardState) -> str:
    """Short user-facing why, never model chain-of-thought or tool JSON."""
    intent = str(state.get("intent") or "").strip().lower()
    messages = state.get("messages") or []
    user = last_user_text(messages)
    if intent == "chitchat" or is_non_board_request(user, messages):
        return ""
    names = _item_names(state)
    if not names and not (state.get("todos") or []):
        return ""
    parts: list[str] = []
    brief = coerce_brief(state.get("brief")) or {}
    title = str(brief.get("title") or "").strip()
    if title:
        parts.append(f"This board uses {title}.")
    delta = _delta_sentence(state, names)
    if delta:
        parts.append(delta)
    issues = (state.get("qa") or {}).get("issues") or []
    if issues:
        parts.append("I reviewed the layout for spacing and connections.")
    text = " ".join(parts[:3]).strip()
    if not text or "{" in text or "[" in text or "thought" in text.lower():
        return ""
    return text


def spoken_spaces(text: str) -> str:
    spaced = _WORD_THEN_NUM.sub(r"\1 \2", text or "")
    spaced = _DIGIT_THEN_I.sub(r"\1 \2", spaced)
    return _LETTER_THEN_SCALE.sub(r"\1 \2", spaced)


def collapse_restart(text: str) -> str:
    raw = text or ""
    if len(raw) < 60:
        return raw
    for size in (48, 36, 24):
        head = raw[:size]
        if len(head.strip()) < 16:
            continue
        idx = raw.find(head, size)
        if idx != -1:
            first, second = raw[:idx], raw[idx:]
            return second if len(second) >= len(first) else first
    return raw


def tidy_spoken(text: str) -> str:
    return spoken_spaces(collapse_restart(text or "")).strip()


def _kept_this_board(state: BoardState) -> bool:
    if state.get("choice") != 1:
        return False
    if not _item_names(state):
        return False
    if state.get("replace_approved"):
        return False
    return is_replace_gate(state.get("options"))


def token_delta(seen: str, incoming: str) -> tuple[str, str]:
    """Turn a stream chunk into a delta. OpenAI-style chunks are suffixes;
    some providers repeat the full text so far."""
    text = incoming or ""
    if not text or text == " ":
        return "", seen
    if seen and text.startswith(seen):
        return text[len(seen) :], text
    return text, seen + text


_THOUGHT_OPEN = "<thought>"
_THOUGHT_CLOSE = "</thought>"
_THOUGHT_BLOCK_TYPES = frozenset(
    {"thinking", "reasoning", "reasoning_content", "reasoning_text"}
)


def _reason_text(value: object) -> str:
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, dict):
        return _reason_text(
            value.get("text") or value.get("content") or value.get("thinking")
        )
    if isinstance(value, list):
        return "".join(_reason_text(item) for item in value)
    return ""


def _thought_from_blocks(blocks: list[object]) -> str:
    parts: list[str] = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        kind = str(block.get("type") or "")
        if kind in _THOUGHT_BLOCK_TYPES or "thinking" in block or "reasoning" in block:
            text = _reason_text(
                block.get("thinking")
                or block.get("reasoning")
                or block.get("text")
                or block.get("content")
            )
            if text:
                parts.append(text)
    return "".join(parts)


def reasoning_from_chunk(chunk: object) -> str:
    extra = getattr(chunk, "additional_kwargs", None)
    if extra is None and isinstance(chunk, dict):
        extra = chunk.get("additional_kwargs")
    if not isinstance(extra, dict):
        extra = {}
    for key in ("reasoning_content", "reasoning"):
        value = extra.get(key)
        found = _reason_text(value)
        if found:
            return found
    for attr in ("reasoning_content", "reasoning"):
        found = _reason_text(getattr(chunk, attr, None))
        if found:
            return found
    meta = getattr(chunk, "response_metadata", None)
    if isinstance(meta, dict):
        for key in ("reasoning_content", "reasoning"):
            found = _reason_text(meta.get(key))
            if found:
                return found
    content = chunk.get("content") if isinstance(chunk, dict) else getattr(chunk, "content", None)
    if isinstance(content, list):
        found = _thought_from_blocks(content)
        if found:
            return found
    blocks = getattr(chunk, "content_blocks", None)
    if isinstance(blocks, list):
        found = _thought_from_blocks(blocks)
        if found:
            return found
    return ""


def split_thought_spoken(raw: str) -> tuple[str, str, bool]:
    text = raw or ""
    lower = text.lower()
    start = lower.find(_THOUGHT_OPEN)
    if start == -1:
        return "", text, False
    inner = start + len(_THOUGHT_OPEN)
    end = lower.find(_THOUGHT_CLOSE, inner)
    if end == -1:
        return text[inner:], "", False
    thought = text[inner:end]
    spoken = text[end + len(_THOUGHT_CLOSE) :]
    return thought, spoken, True


def _spoken_blocks(blocks: list[object]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, str):
            parts.append(block)
            continue
        if not isinstance(block, dict):
            continue
        kind = str(block.get("type") or "")
        if kind in _THOUGHT_BLOCK_TYPES:
            continue
        if kind in ("text", "output_text") or (not kind and "text" in block):
            parts.append(str(block.get("text") or ""))
    return "".join(parts)


def spoken_from_chunk(chunk: object) -> str:
    content = chunk.get("content") if isinstance(chunk, dict) else getattr(chunk, "content", None)
    if isinstance(content, list):
        return _spoken_blocks(content)
    return message_text(chunk)


def _spoken_without_markup(text: str) -> str:
    """Spoken text with complete <thought> tags stripped. Incomplete markup is held."""
    raw = text or ""
    lower = raw.lower()
    start = lower.find(_THOUGHT_OPEN)
    if start == -1:
        return raw
    inner = start + len(_THOUGHT_OPEN)
    end = lower.find(_THOUGHT_CLOSE, inner)
    if end == -1:
        return raw[:start]
    after = raw[end + len(_THOUGHT_CLOSE) :]
    return raw[:start] + _spoken_without_markup(after)


def _advance_content(seen: str, incoming: str) -> str:
    """Rebuild model content from suffix deltas or cumulative snapshots."""
    text = incoming or ""
    if not text:
        return seen
    if not seen:
        return text
    if text.startswith(seen):
        return text
    if seen.startswith(text):
        return seen
    spoken = _spoken_without_markup(seen)
    if spoken and text.startswith(spoken):
        close_at = seen.lower().find(_THOUGHT_CLOSE)
        if close_at != -1:
            return seen[: close_at + len(_THOUGHT_CLOSE)] + text
        return text
    if spoken and spoken.startswith(text):
        return seen
    return seen + text


def _emit_thought(seen: str, incoming: str) -> str:
    delta, full = token_delta(seen, incoming)
    if delta:
        emit(thought_payload(delta))
    return full


def _emit_spoken(seen: str, incoming: str) -> str:
    spaced = spoken_spaces(incoming or "")
    if not spaced:
        return seen
    if spaced.startswith(seen):
        piece = spaced[len(seen) :]
        if piece:
            emit({"event": "token", "text": piece})
        return spaced
    if seen.startswith(spaced):
        return seen
    emit({"event": "token", "text": spaced})
    return seen + spaced


_MISSING_THOUGHT_NOTE = "No reasoning field from the model."


async def astream_speech(model: object, messages: list[object]) -> tuple[str, str]:
    """Stream thought then spoken. Spoken is required; thought is best-effort."""
    remember_llm_call(list(messages), start=True)
    thought_seen = ""
    spoken_seen = ""
    raw_seen = ""
    usage_src: object | None = None
    async for chunk in model.astream(messages):
        remember_llm_call(usage_source=chunk)
        usage_src = chunk
        reason = reasoning_from_chunk(chunk)
        if reason:
            thought_seen = _emit_thought(thought_seen, reason)
        filled = fill_empty_assistant(chunk)
        text = spoken_from_chunk(filled)
        if not text:
            continue
        raw_seen = _advance_content(raw_seen, text)
        spoken_now = _spoken_without_markup(raw_seen)
        if spoken_now:
            spoken_seen = _emit_spoken(spoken_seen, spoken_now)
    leftover = _spoken_without_markup(raw_seen)
    if not spoken_seen.strip() and leftover.strip():
        spoken_seen = _emit_spoken(spoken_seen, leftover)
    if not thought_seen.strip() and spoken_seen.strip():
        thought_seen = _emit_thought("", _MISSING_THOUGHT_NOTE)
    if usage_src is not None:
        remember_llm_call(usage_source=usage_src)
    return thought_seen.strip(), tidy_spoken(spoken_seen)


def _item_names(state: BoardState) -> list[str]:
    return [
        str(item.get("name") or "").strip()
        for item in (state.get("diagram") or {}).get("items") or []
        if item.get("name")
    ]


def _why_clause(names: list[str]) -> str:
    blob = " ".join(names).lower()
    if any(token in blob for token in ("osirix", "pacs", "dicom")):
        return "so imaging stays on-prem and the archive can sit in one cloud"
    if any(token in blob for token in ("proxmox", "cups", "brother", "print")):
        return "so the clinic LAN keeps printing through a Starlink blip"
    if any(token in blob for token in ("cloudfront", "cdn", "cache", "elasticache")):
        return "to cut latency with an edge cache at this scale"
    if any(token in blob for token in ("alb", "load balancer", "api gateway")):
        return "to keep the API layer operable at this scale"
    if any(token in blob for token in ("rds", "aurora", "dynamodb", "postgres")):
        return "so data ops stay available as traffic grows"
    if any(token in blob for token in ("s3",)):
        return "to keep object storage cost and ops in check"
    if any(token in blob for token in ("ecs", "fargate", "eks", "ec2", "lambda")):
        return "so compute can scale without extra ops cost"
    return "to cover scale, ops, cost, and latency"


def _unfinished(todos: list[Todo] | None) -> list[Todo]:
    return [
        todo
        for todo in (todos or [])
        if todo.get("status") in ("pending", "in_progress")
    ]


def _empty_design(state: BoardState) -> bool:
    messages = state.get("messages") or []
    user = last_user_text(messages)
    if is_non_board_request(user, messages):
        return False
    if _item_names(state):
        return False
    return bool(state.get("todos"))


def _close_todos(state: BoardState) -> list[Todo]:
    diagram = state.get("diagram") or {}
    user = last_user_text(state.get("messages") or [])
    closed, _ = observe_todos(diagram, list(state.get("todos") or []), user)
    final: list[Todo] = []
    for todo in closed:
        status = todo.get("status") or "pending"
        if status in ("pending", "in_progress"):
            status = "failed"
        final.append(
            {
                "id": todo.get("id") or "",
                "title": todo.get("title") or "",
                "status": status,
            }
        )
    return final


def _on_canvas(component: str, names: list[str]) -> str | None:
    needle = (component or "").strip().lower()
    if not needle:
        return None
    for name in names:
        lower = name.lower()
        if needle in lower or lower in needle:
            return name
    return None


def _delta_sentence(state: BoardState, names: list[str]) -> str:
    added: list[str] = []
    for todo in state.get("todos") or []:
        match = _ADD_TODO.match((todo.get("title") or "").strip())
        if not match:
            continue
        found = _on_canvas(match.group(1), names)
        if found and found not in added:
            added.append(found)
    if added:
        why = _why_clause(added)
        if len(added) == 1:
            return f"Added {added[0]} {why}."
        return f"Added {', '.join(added)} {why}."
    intent = str(state.get("intent") or "").strip().lower()
    if _kept_this_board(state) or intent == "update":
        scale = brief_scale(state.get("brief")) or infer_scale_from_thread(
            state.get("messages")
        )
        if scale:
            return f"Updated descriptions for {scale}."
    return ""


async def finish_node(state: BoardState) -> dict:
    closed = _close_todos(state)
    emit_todos(closed)
    finished: BoardState = {**state, "todos": closed}
    if (finished.get("clarify") or "").strip():
        return {"todos": closed}
    user = last_user_text(finished.get("messages") or [])
    messages = finished.get("messages") or []
    emit_phase("finish", "Writing a reply")
    issues = (finished.get("qa") or {}).get("issues") or []
    failed = [todo for todo in closed if todo.get("status") == "failed"]
    contract_issues = (
        validate_architecture_contract(
            finished.get("diagram") or {},
            closed,
            brief=finished.get("brief"),
            banned=constraint_ban_from_messages(messages),
        )
        if finished.get("plan_approved")
        else []
    )
    if contract_issues:
        for issue in contract_issues:
            emit(
                {
                    "event": "diagnostic",
                    "level": "error",
                    "source": "validation",
                    "message": issue,
                }
            )
        emit(
            {
                "event": "error",
                "message": "Architecture validation failed: " + "; ".join(contract_issues[:3]),
            }
        )
        return {"messages": [AIMessage(content="")], "todos": closed}
    if int(finished.get("cycle") or 0) >= MAX_CYCLES and (
        failed or issues
    ):
        emit(
            {
                "event": "error",
                "message": "The agent could not complete the approved plan before its step limit.",
            }
        )
        return {"messages": [AIMessage(content="")], "todos": closed}
    leftover = _unfinished(closed)
    names = _item_names(finished)
    wave = int(finished.get("tool_calls_this_wave") or 0)
    note = ""
    if finished.get("plan_approved"):
        canonical = [
            str(todo.get("title") or "").strip()
            for todo in closed
            if str(todo.get("title") or "").strip()
        ]
        if canonical:
            note += (
                " Approved plan is canonical: "
                + "; ".join(canonical[:12])
                + ". The board and this plan are coordinate truth; earlier coordinate "
                "wording must not override them."
            )
    if wave >= MAX_TOOL_CALLS_PER_WAVE and (leftover or not names):
        note += f" Tool-call cap ({MAX_TOOL_CALLS_PER_WAVE}) was hit."
    if leftover:
        note += " Leftover todos: " + "; ".join(t["title"] for t in leftover[:6])
    if issues:
        note += " QA: " + "; ".join(str(item) for item in issues[:6])
    if _empty_design(finished):
        note += " Board is empty after a design request. Say you couldn't draw that — try again."
    elif names:
        note += " Board has: " + ", ".join(names[:12]) + "."
        note += " Only these names may be spoken."
    brief = coerce_brief(finished.get("brief"))
    previous = coerce_brief(finished.get("previous_brief"))
    intent = str(finished.get("intent") or "").strip().lower()
    if intent:
        note += f" Classified intent: {intent}."
    if (
        brief
        and brief.get("title")
        and names
        and intent != "chitchat"
        and not is_non_board_request(user, messages)
    ):
        note += (
            f" Architecture brief: {brief['title']}. {brief.get('summary') or ''}."
            f" Placement: {brief.get('placement') or ''}. Scale: {brief.get('scale') or ''}."
        )
        if previous and previous.get("title") and previous["title"] != brief["title"]:
            note += f" Replaced prior brief: {previous['title']}."
        delta = _delta_sentence(finished, names)
        if delta:
            note += f" This turn: {delta}"
        note += " Speak the brief plus the delta, not a component list."
    compact = json.dumps(
        diagram_ops.to_compact(finished.get("diagram") or {}),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    system = (
        f"{FINISH_PROMPT}\nBoard: {compact}"
        + (f"\nInternal notes (do not quote):{note}" if note else "")
    )
    thought = ""
    spoken = ""
    payload = [
        {"role": "system", "content": system},
        *node_transcript(finished),
    ]
    try:
        model = make_chat_model()
        thought, spoken = await asyncio.wait_for(
            astream_speech(model, payload),
            timeout=timeout_s(),
        )
    except Exception as exc:
        log_go_error(_log, exc, where="finish")
        emit({"event": "error", "message": public_error(exc)})
        return {"messages": [AIMessage(content="")], "todos": closed}
    if not thought.strip() and spoken.strip():
        thought = _MISSING_THOUGHT_NOTE
        emit(thought_payload(thought))
    if not spoken.strip():
        emit({"event": "error", "message": public_error(RuntimeError("empty spoken reply"))})
        return {"messages": [AIMessage(content="")], "todos": closed}
    prior = [str(item).strip() for item in (finished.get("thoughts") or []) if str(item).strip()]
    thoughts = (prior + [thought.strip()])[-3:]
    spoken_msg = copy_usage(AIMessage(content=spoken), last_llm_usage())
    return {
        "messages": [spoken_msg],
        "todos": closed,
        "thoughts": thoughts,
    }
