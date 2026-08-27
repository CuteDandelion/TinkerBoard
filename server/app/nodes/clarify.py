"""Clarify node: one question before architecture options. No tools."""

from __future__ import annotations

import asyncio
import logging

from langchain.messages import AIMessage

from app.llm import (
    copy_usage,
    last_llm_usage,
    log_go_error,
    make_chat_model,
    public_error,
    timeout_s,
)
from app.nodes.common import (
    architecture_brief,
    emit,
    emit_phase,
    last_user_text,
    node_transcript,
)
from app.nodes.finish import astream_speech
from app.state import BoardState

_log = logging.getLogger("tinkerboard.graph")

CLARIFY_PROMPT = """\
You are TinkerBoard. Ask exactly one clarifying question about the missing cloud/placement or scale for this architecture ask.
If placement is unknown, ask which cloud: AWS, GCP, Azure, on-prem, or no preference.
If placement is known but scale is not, ask about users or requests.
Never mention tools, JSON, or todos. Never interview further.
"""


async def clarify_node(state: BoardState) -> dict:
    emit_phase("clarify", "Asking one question")
    messages = state.get("messages") or []
    brief = architecture_brief(messages) or last_user_text(messages)
    system = f"{CLARIFY_PROMPT}\nArchitecture ask: {brief}"
    thought = ""
    spoken = ""
    try:
        model = make_chat_model()
        thought, spoken = await asyncio.wait_for(
            astream_speech(
                model,
                [
                    {"role": "system", "content": system},
                    *node_transcript(state),
                ],
            ),
            timeout=timeout_s(),
        )
    except Exception as exc:
        log_go_error(_log, exc, where="clarify")
        emit({"event": "error", "message": public_error(exc)})
        return {
            "clarify": "",
            "todos": [],
            "choice": None,
            "cycle": 0,
            "tool_calls_this_wave": 0,
            "observation": "",
            "messages": [AIMessage(content="")],
        }
    prior = [str(item).strip() for item in (state.get("thoughts") or []) if str(item).strip()]
    thoughts = (prior + [thought.strip()])[-3:] if thought.strip() else prior
    return {
        "clarify": spoken,
        "todos": [],
        "choice": None,
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "observation": "",
        "messages": [copy_usage(AIMessage(content=spoken), last_llm_usage())],
        "thoughts": thoughts,
    }
