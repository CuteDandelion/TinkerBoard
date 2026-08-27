"""Propose node: three architecture options. No tools. Does not draw."""

from __future__ import annotations

import asyncio
import json
import logging

from app import diagram as diagram_ops
from app.llm import (
    is_window_or_timeout_error,
    log_go_error,
    make_chat_model,
    remember_llm_call,
    timeout_s,
)
from app.nodes.common import (
    architecture_brief,
    brief_from_option,
    coerce_brief,
    coerce_client_thoughts,
    constraint_ban_from_messages,
    emit_brief,
    emit_choices,
    emit_phase,
    emit_thought_delta,
    emit_todos,
    execute_phase_summary,
    fallback_options,
    infer_placement,
    is_architecture_options,
    is_reject_or_another,
    is_replace_gate,
    is_you_pick,
    plan_approval_options,
    last_user_text,
    message_text,
    node_transcript,
    option_by_choice,
    parse_options,
    preflight_plan_layout,
    recommend_option,
    rejected_option_titles,
)
from app.nodes.finish import reasoning_from_chunk
from app.state import ArchitectureBrief, BoardState, ChoiceOption, Todo

_log = logging.getLogger("tinkerboard.graph")

PROPOSE_PROMPT = """\
You are TinkerBoard's architect. Do not call tools. Do not draw.

Propose exactly 3 alternative designs in the requested placement class. Each option needs:
- short title
- 1–2 sentence summary
- tradeoffs: at least two bullets covering cost, ops, scale, or lock-in
- named trust zones (e.g. Public edge, App, Data)
- todos: board edits only (Add X at tile, Connect A to B). Real component names, never the user's essay.

Stay inside that class:
- AWS: three distinct AWS shapes (e.g. serverless / ECS / EKS). Never one AWS, one GCP, one Azure.
- GCP: three GCP shapes. Do not emit AWS ECS/EKS titles.
- Azure: three Azure shapes. Do not emit AWS ECS/EKS titles.
- on-prem: three on-prem shapes (single VM, HA pair, Kubernetes in the datacenter). No CloudFront, ALB, ECS, or EKS as the story. If the user forbids Kubernetes/EKS/k8s, none of the three may use those.
- no preference: three contrasting pickable designs. Clouds may differ across cards, not inside one card. Never three identical AWS fallbacks.

Reply with JSON only:
{"options":[{"id":"serverless","key":1,"title":"...","summary":"...","tradeoffs":["...","..."],"zones":["Public edge","App","Data"],"todos":[{"id":"1","title":"Add CloudFront at -8,4"},{"id":"2","title":"Connect CloudFront to S3"}]}]}
No markdown, no commentary.
"""

_PLACEMENT_LABEL = {
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "on-prem": "on-prem",
}


def _snapshot(diagram: dict) -> str:
    compact = diagram_ops.to_compact(diagram)
    return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))


def _phase_summary(user: str) -> str:
    placement = infer_placement(user)
    label = _PLACEMENT_LABEL.get(placement)
    if label:
        return f"Drafting three {label} designs"
    return "Drafting three designs"


def _accumulate_content(seen: str, incoming: str) -> str:
    text = incoming or ""
    if not text or text == " ":
        return seen
    if not seen:
        return text
    if text.startswith(seen):
        return text
    if seen.startswith(text):
        return seen
    return seen + text


async def astream_propose(model: object, messages: list[object]) -> tuple[str, str]:
    """Stream reasoning live. Return (thought, JSON content). Never token-SSE JSON."""
    remember_llm_call(list(messages), start=True)
    thought_seen = ""
    content_seen = ""
    async for chunk in model.astream(messages):
        remember_llm_call(usage_source=chunk)
        reason = reasoning_from_chunk(chunk)
        if reason:
            thought_seen = emit_thought_delta(thought_seen, reason)
        content_seen = _accumulate_content(content_seen, message_text(chunk))
    return thought_seen.strip(), content_seen


def _request_placement(brief: str, user: str, state: BoardState) -> str:
    placement = infer_placement(brief) or infer_placement(user)
    if placement:
        return placement
    stored = coerce_brief(state.get("brief"))
    if stored:
        return str(stored.get("placement") or "")
    return ""


def _draw_picked(
    picked: ChoiceOption,
    options: list[ChoiceOption],
    choice: int,
    *,
    messages: list | None = None,
    previous: ArchitectureBrief | dict | None = None,
    replace: bool = False,
    diagram: dict | None = None,
) -> dict:
    todos = preflight_plan_layout(
        list(picked.get("todos") or []), diagram, replace=replace
    )
    title = str(picked.get("title") or "selected design").strip() or "selected design"
    emit_phase("propose", f"Drawing {title}")
    emit_todos(todos)
    brief = brief_from_option(picked, messages)
    emit_brief(brief)
    next_options: list[ChoiceOption] = options
    if todos:
        gate = plan_approval_options(todos, replace=replace)
        emit_phase("propose", execute_phase_summary(todos))
        emit_choices(gate)
        next_options = gate
    result: dict = {
        "options": next_options,
        "todos": todos,
        "choice": choice,
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "observation": "",
        "brief": brief,
        "plan_approved": False,
    }
    prior = coerce_brief(previous)
    if (
        prior
        and brief
        and (prior.get("title") or "").strip().lower()
        != (brief.get("title") or "").strip().lower()
    ):
        result["previous_brief"] = prior
    return result


async def propose_node(state: BoardState) -> dict:
    messages = state.get("messages") or []
    user = last_user_text(messages)
    brief = architecture_brief(messages) or user
    placement = _request_placement(brief or "", user, state)
    incoming = list(state.get("options") or [])
    if is_replace_gate(incoming):
        incoming = []
    excluded: list[str] = []
    choice = state.get("choice")
    if is_architecture_options(incoming) and is_you_pick(user) and choice not in (1, 2, 3):
        picked = recommend_option(incoming)
        if picked is not None:
            previous = None
            replacing = bool(
                state.get("replace_approved") or (state.get("diagram") or {}).get("items")
            )
            if replacing:
                previous = state.get("brief")
            result = _draw_picked(
                picked,
                incoming,
                int(picked.get("key") or 2),
                messages=messages,
                previous=previous,
                replace=replacing,
                diagram=state.get("diagram") or {},
            )
            if replacing:
                result["replace_approved"] = True
            return result
    if is_reject_or_another(user, messages) and choice not in (1, 2, 3):
        excluded = rejected_option_titles(messages, incoming)
        incoming = []
    elif (
        is_architecture_options(incoming)
        and choice not in (1, 2, 3)
        and (user or "").strip()
    ):
        excluded = [str(option.get("title") or "") for option in incoming]
        incoming = []
    if choice in (1, 2, 3):
        options = (
            incoming
            if is_architecture_options(incoming)
            else fallback_options(
                placement=placement, user_text=brief or user, messages=messages
            )
        )
        picked = option_by_choice(options, choice)
        if picked is not None:
            previous = None
            replacing = bool(
                state.get("replace_approved") or (state.get("diagram") or {}).get("items")
            )
            if replacing:
                previous = state.get("brief")
            result = _draw_picked(
                picked,
                options,
                choice,
                messages=messages,
                previous=previous,
                replace=replacing,
                diagram=state.get("diagram") or {},
            )
            if replacing:
                result["replace_approved"] = True
            return result
    emit_phase("propose", _phase_summary(brief or user))
    options: list[ChoiceOption] = list(incoming) if is_architecture_options(incoming) else []
    drafted_thought = ""
    if len(options) < 3:
        try:
            model = make_chat_model()
            prompt = PROPOSE_PROMPT
            old = coerce_brief(state.get("brief"))
            replacing = bool(state.get("replace_approved") and old and old.get("title"))
            if replacing:
                prompt = PROPOSE_PROMPT.replace(
                    "Propose exactly 3 alternative designs in the requested placement class.",
                    "Propose exactly 3 alternative designs in the requested placement class "
                    "that replace the current architecture. "
                    "The board is cleared only after a design is picked.",
                )
            label = _PLACEMENT_LABEL.get(placement) or (
                "no preference — pick one class" if placement == "none" else "architecture"
            )
            system = (
                f"{prompt}\nPlacement class: {label}. All three designs stay in that class.\n"
                f"Board: {_snapshot(state.get('diagram') or {})}\n"
                f"User request: {brief or user}"
            )
            if replacing and old:
                system += (
                    f"\nThis replaces {old['title']}: {old.get('summary') or ''}. "
                    "Propose 3 contrasting designs with new titles and a different shape. "
                    "Do not treat this as a generic empty-board sketch."
                )
            if excluded:
                system += (
                    "\nDo not repeat these rejected designs — new titles, different shape: "
                    + "; ".join(excluded)
                )
            banned = constraint_ban_from_messages(messages, extra=brief or user)
            if banned:
                system += (
                    "\nHard constraint from the user: none of the three designs may use "
                    + ", ".join(sorted(banned))
                    + " in a title or summary."
                )
            payload = [{"role": "system", "content": system}, *node_transcript(state)]
            thought, raw = await asyncio.wait_for(
                astream_propose(model, payload),
                timeout=timeout_s(),
            )
            if thought:
                drafted_thought = thought
            options = parse_options(
                raw,
                user_text=brief or user,
                exclude=excluded,
                placement=placement,
                messages=messages,
            )
        except Exception as exc:
            log_go_error(_log, exc, where="propose")
            if is_window_or_timeout_error(exc):
                raise
        if len(options) < 3:
            options = parse_options(
                {"options": options},
                user_text=brief or user,
                exclude=excluded,
                placement=placement,
                messages=messages,
            )
        if len(options) < 3:
            options = fallback_options(
                exclude=excluded,
                placement=placement,
                user_text=brief or user,
                messages=messages,
            )
    emit_phase("propose", "Pick a design")
    emit_choices(options)
    result: dict = {
        "options": options,
        "todos": [],
        "choice": None,
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "observation": "",
    }
    if drafted_thought:
        prior = coerce_client_thoughts(state.get("thoughts"))
        result["thoughts"] = (prior + [drafted_thought])[-3:]
    return result
