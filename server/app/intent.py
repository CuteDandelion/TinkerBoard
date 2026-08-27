"""Go JSON intent classifier. One label per user line. Not a graph node."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, Literal

from app.llm import log_go_error, make_chat_model, remember_llm_call, timeout_s
from app.nodes.common import (
    coerce_brief,
    emit_reasoning,
    extract_json,
    is_architecture_options,
    is_bare_option_key,
    is_plan_agreement,
    is_plan_gate,
    is_reject_or_another,
    is_replace_gate,
    is_surgical_request,
    is_wipe_gate,
    prefer_wipe_key,
    is_you_pick,
    keeps_current_board,
    message_text,
    needs_clarify,
    prefer_option_key,
)

_log = logging.getLogger("tinkerboard.graph")

Intent = Literal[
    "declutter",
    "surgical",
    "replace",
    "update",
    "clarify",
    "chitchat",
    "you_pick",
]

INTENTS: frozenset[str] = frozenset(
    {
        "declutter",
        "surgical",
        "replace",
        "update",
        "clarify",
        "chitchat",
        "you_pick",
    }
)

CLASSIFY_PROMPT = """\
You classify one user line for an architecture whiteboard. Reply with JSON only.

Labels (pick exactly one):
- chitchat: greeting, thanks, weather, time, lunch, who-are-you, bye, ok, never mind. Not a board edit. Filled boards still chitchat.
- clarify: architecture ask that is underspecified (missing placement, or missing scale/workload) on an EMPTY board. Do not interview a filled board. If the line already has a cloud/on-prem AND a scale (users/RPS), it is not clarify.
- you_pick: you pick / surprise me / just recommend one.
- surgical: named add / connect / move / remove / rename / place a component. Typos count (postgers, reddis). "Add a queue named Jobs" is surgical. The word queue is a component, not layout.
- declutter: layout only — overlap, spread out, too tight, hard to read, restack. No new architecture.
- update: keep this architecture; edit in place (constraints, cheaper on this board, description change, "update this board").
- replace: new architecture, other designs, wipe, topic-class change (this should be on Azure), dislike / none of these / another / cheaper as a new design.

Examples (examples only, not extra products):
- "what's the weather" / "thanks" / "what's for lunch" / "hello" → chitchat (empty or filled)
- "the design is too cluttered together" / "spread the boxes out, they overlap" → declutter
- "actually this should be on Azure" / "I don't like this design" → replace
- "Add a CDN" / "add postgers" → surgical
- "spread these out and put it on Azure" → replace (any class/wipe half wins)
- "move the CDN left and add Redis" → surgical
- "design a payments API" on empty → clarify
- "photo-sharing app for about 50k users ... on AWS" on empty → replace (specified; propose 3)
- a 2–4 paragraph letter that asks to sketch a system (even if it mentions a local queue or printer) on empty → replace (propose 3). Not surgical.
- "you pick" → you_pick
- a long runbook/ops paste that says keep the board / do NOT wipe / do NOT replace → update on a filled board. Not replace.

Rules:
- One label. If any part is a new architecture / class / wipe, the label is replace.
- A keep-the-board / do-not-wipe runbook on a filled board is update, never replace.
- Layout-only is declutter. Do not treat weather, thanks, or lunch as a board edit.
- A chitchat label stays chitchat even if the line mentions Azure, API, or queue.
- A long empty-board design letter is replace, never surgical, even if it says queue/printer/Starlink.

Reply:
{"intent": "declutter"|"surgical"|"replace"|"update"|"clarify"|"chitchat"|"you_pick"}
No markdown, no commentary.
"""

# Parse-fail helper only. Not the product router. Do not grow per complaint.
_LAYOUT_MARK = re.compile(
    r"(?i)\b("
    r"overlap(?:s|ping|ped)?|"
    r"spread(?:ing)?|"
    r"too\s+tight|tight\s+together|"
    r"hard\s+to\s+read|"
    r"restack|"
    r"spacing|"
    r"crowd(?:ed|ing)|"
    r"too\s+close"
    r")\b"
)
_BOARD_MENTION = re.compile(
    r"(?i)\b("
    r"board|diagram|canvas|draw(?:ing)?|"
    r"add|connect|move|remove|delete|rename|place|put|"
    r"architect(?:ure)?|design|"
    r"aws|amazon|azure|gcp|google cloud|kubernetes|k8s|"
    r"cdn|cloudfront|alb|api|postgres|redis|lambda|ecs|rds|s3|"
    r"raspberry|mosquitto|mqtt|vineyard|gateway|broker|"
    r"component|node|box(?:es)?"
    r")\b"
)
_USE_OPTION = re.compile(r"(?i)^use option\s*([123])\b")
_OPTION_KEY = re.compile(r"(?i)\boption\s*([123])\b")


def parse_intent(raw: Any) -> str | None:
    payload = raw
    if isinstance(raw, str):
        payload = extract_json(raw)
    if not isinstance(payload, dict):
        return None
    label = str(payload.get("intent") or "").strip().lower()
    if label in INTENTS:
        return label
    return None


def compact_board_facts(
    diagram: dict[str, Any] | None,
    brief: Any = None,
    options: list[Any] | None = None,
) -> dict[str, Any]:
    items = (diagram or {}).get("items") or []
    names = [
        str(item.get("name") or "").strip()
        for item in items
        if str(item.get("name") or "").strip()
    ][:12]
    gate = "none"
    if is_wipe_gate(options):
        gate = "wipe"
    elif is_replace_gate(options):
        gate = "replace"
    elif is_plan_gate(options):
        gate = "plan"
    elif is_architecture_options(options):
        gate = "architecture"
    parsed = coerce_brief(brief) if isinstance(brief, dict) else None
    title = str((parsed or {}).get("title") or "").strip()
    return {
        "empty": not bool(items),
        "count": len(items),
        "names": names,
        "brief_title": title,
        "gate": gate,
    }


def fail_closed_intent(
    user_text: str,
    diagram: dict[str, Any] | None,
    messages: list[Any] | None = None,
) -> str:
    """Defaults when JSON is missing. Never returns replace."""
    text = (user_text or "").strip()
    items = (diagram or {}).get("items") or []
    filled = bool(items)
    layout = bool(_LAYOUT_MARK.search(text))
    if layout and not is_surgical_request(text):
        return "declutter"
    if filled and keeps_current_board(text):
        return "update"
    if is_you_pick(text):
        return "you_pick"
    if is_reject_or_another(text, messages):
        return ""
    mentions = bool(_BOARD_MENTION.search(text) or is_surgical_request(text) or layout)
    if not filled and needs_clarify(user_text, messages, diagram):
        return "clarify"
    if not mentions:
        return "chitchat"
    if is_surgical_request(text):
        return "surgical"
    return ""


def skip_classify(
    user_text: str,
    choice: int | None,
    options: list[Any] | None,
) -> bool:
    text = (user_text or "").strip()
    if is_plan_gate(options) and (choice == 1 or is_plan_agreement(text)):
        return True
    if is_plan_gate(options) and prefer_option_key(text) in (1, 2, 3):
        return True
    if is_replace_gate(options) and prefer_option_key(text) in (1, 2, 3):
        return True
    if is_wipe_gate(options) and prefer_wipe_key(text) in (1, 2):
        return True
    if is_architecture_options(options) and prefer_option_key(text) in (1, 2, 3):
        return True
    if is_architecture_options(options) and _OPTION_KEY.search(text):
        return True
    if choice in (1, 2, 3):
        return (
            (not text)
            or bool(_USE_OPTION.match(text))
            or is_bare_option_key(text)
        )
    return False


async def classify_intent(
    user_text: str,
    diagram: dict[str, Any] | None,
    messages: list[Any] | None = None,
    brief: Any = None,
    options: list[Any] | None = None,
) -> str:
    closed = fail_closed_intent(user_text, diagram, messages)
    facts = compact_board_facts(diagram, brief, options)
    system = (
        f"{CLASSIFY_PROMPT}\n"
        f"User line: {user_text or ''}\n"
        f"Board facts: {json.dumps(facts, ensure_ascii=False)}"
    )
    try:
        model = make_chat_model()
        payload = [
            {"role": "system", "content": system},
            {"role": "user", "content": (user_text or " ").strip() or " "},
        ]
        remember_llm_call(payload, start=True)
        response = await asyncio.wait_for(
            model.ainvoke(payload),
            timeout=timeout_s(),
        )
        remember_llm_call(usage_source=response)
        emit_reasoning(response)
        label = parse_intent(message_text(response))
        if label:
            filled = bool((diagram or {}).get("items"))
            if (
                filled
                and is_surgical_request(user_text)
                and label in {"update", "chitchat", "clarify", "declutter"}
            ):
                return "surgical"
            return label
    except Exception as exc:
        log_go_error(_log, exc, where="classify")
    return closed


async def resolve_turn_intent(
    user_text: str,
    diagram: dict[str, Any] | None,
    messages: list[Any] | None,
    choice: int | None,
    options: list[Any] | None,
    brief: Any = None,
) -> str:
    picked = choice if choice in (1, 2, 3) else None
    if picked is None:
        inferred = prefer_option_key(user_text)
        if inferred in (1, 2, 3) and is_architecture_options(options):
            picked = inferred
        elif inferred in (1, 2) and is_replace_gate(options):
            picked = inferred
        elif prefer_wipe_key(user_text) in (1, 2) and is_wipe_gate(options):
            picked = prefer_wipe_key(user_text)
        elif inferred == 1 and is_plan_gate(options):
            picked = inferred
    if skip_classify(user_text, picked, options):
        return ""
    if keeps_current_board(user_text) and bool((diagram or {}).get("items")):
        return "update"
    return await classify_intent(
        user_text, diagram, messages, brief=brief, options=options
    )
