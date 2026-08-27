"""Architecture QA critic vs the user request. No tools."""

from __future__ import annotations

import asyncio
import json
import logging

from app import diagram as diagram_ops
from app.llm import log_go_error, make_chat_model, remember_llm_call, timeout_s
from app.nodes.common import (
    constraint_ban_from_messages,
    emit,
    emit_phase,
    emit_reasoning,
    extract_json,
    go_messages,
    last_user_text,
    message_text,
)
from app.nodes.observe import (
    approved_coordinate_facts,
    is_repairable_issue,
    validate_architecture_contract,
    validate_diagram,
)
from app.state import BoardState

_log = logging.getLogger("tinkerboard.graph")

QA_PROMPT = """\
You are TinkerBoard's architecture critic. Do not call tools. Do not edit the board.

Check the board against the user request. Flag missing requested tiers, no connectors when asked, stacked tiles, unnamed items.
If edge / app / data are present, connected, and spaced, ok is true.
Do not flag extra AWS services (WAF, IAM, CloudWatch, CI/CD, NAT, VPC extras) unless the user asked for them.
Reply with JSON only:
{"ok": true, "issues": []}
or
{"ok": false, "issues": ["API is not connected to Postgres"]}
"""


async def qa_node(state: BoardState) -> dict:
    emit_phase("qa", "Reviewing the board")
    diagram = state.get("diagram") or {}
    user = last_user_text(state.get("messages") or [])
    heuristic = validate_diagram(diagram, list(state.get("todos") or []), user)
    issues: list[str] = list(heuristic)
    if state.get("plan_approved"):
        for issue in validate_architecture_contract(
            diagram,
            list(state.get("todos") or []),
            brief=state.get("brief"),
            banned=constraint_ban_from_messages(state.get("messages") or []),
        ):
            if issue not in issues:
                issues.append(issue)
    compact = json.dumps(
        diagram_ops.to_compact(diagram),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    review_context = (
        f"{QA_PROMPT}\nUser request: {user}\n"
        f"Observation: {state.get('observation') or '(none)'}\nBoard: {compact}"
    )
    if state.get("plan_approved"):
        coordinate_facts = approved_coordinate_facts(
            diagram, list(state.get("todos") or [])
        )
        if coordinate_facts:
            emit(
                {
                    "event": "facts",
                    "source": "validation",
                    "title": "Authoritative coordinates",
                    "coordinates": coordinate_facts,
                }
            )
            fact_lines = []
            for fact in coordinate_facts:
                approved = fact["approved"]
                actual = fact.get("actual")
                actual_text = (
                    f"{actual['x']:g},{actual['y']:g}" if actual is not None else "missing"
                )
                verdict = "exact match" if fact.get("match") else "mismatch"
                fact_lines.append(
                    f"{fact['name']}: approved {approved['x']:g},{approved['y']:g}; "
                    f"actual {actual_text}; {verdict}"
                )
            review_context += (
                "\nAuthoritative deterministic coordinate facts (do not reinterpret "
                "the compact Board encoding): "
                + " | ".join(fact_lines)
            )
        canonical = [
            str(todo.get("title") or "").strip()
            for todo in state.get("todos") or []
            if str(todo.get("title") or "").strip()
        ]
        review_context += (
            "\nApproved plan is canonical: "
            + "; ".join(canonical[:12])
            + ". Do not flag earlier coordinate wording that the approved layout "
            "preflight adjusted. Compare the board to this plan."
        )
    try:
        model = make_chat_model()
        payload = [
            {
                "role": "system",
                "content": review_context,
            },
            *go_messages(state.get("messages") or []),
        ]
        remember_llm_call(payload, start=True)
        response = await asyncio.wait_for(
            model.ainvoke(payload),
            timeout=timeout_s(),
        )
        remember_llm_call(usage_source=response)
        emit_reasoning(response)
        payload = extract_json(message_text(response))
        if isinstance(payload, dict):
            extra = payload.get("issues") or []
            if isinstance(extra, list):
                for item in extra:
                    text = str(item).strip()
                    if text and text not in issues and is_repairable_issue(text):
                        issues.append(text)
    except Exception as exc:
        log_go_error(_log, exc, where="qa")
    for issue in issues:
        emit(
            {
                "event": "diagnostic",
                "level": "warn",
                "source": "qa",
                "message": issue,
            }
        )
    return {"qa": {"ok": not issues, "issues": issues}}
