"""Shared helpers for ReACT nodes. No tool bindings here."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from langchain.messages import AIMessage

from app import diagram as diagram_ops
from app.state import MAX_TODOS, ArchitectureBrief, ChoiceOption, Todo

_log = logging.getLogger("tinkerboard.graph")

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def emit(payload: dict[str, Any]) -> None:
    try:
        from langgraph.config import get_stream_writer

        writer = get_stream_writer()
    except Exception:
        return
    if callable(writer):
        try:
            writer(payload)
        except Exception:
            _log.debug("stream writer failed", exc_info=True)


def message_reasoning(message: Any) -> str:
    extra: Any = None
    if isinstance(message, dict):
        extra = message.get("additional_kwargs")
    else:
        extra = getattr(message, "additional_kwargs", None)
    if not isinstance(extra, dict):
        return ""
    value = extra.get("reasoning_content") or extra.get("reasoning")
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, dict):
        nested = value.get("text") or value.get("content") or value.get("thinking")
        if isinstance(nested, str) and nested.strip():
            return nested
    return ""


def thought_payload(text: str) -> dict[str, Any]:
    payload: dict[str, Any] = {"event": "thought", "text": text}
    try:
        from app.llm import llm_run_usage

        call_count = llm_run_usage().get("call_count")
        if isinstance(call_count, int) and call_count > 0:
            payload["call_count"] = call_count
    except Exception:
        pass
    return payload


def emit_thought(text: str) -> None:
    if not text:
        return
    payload = thought_payload(text)
    emit(payload)


def emit_reasoning(message: Any) -> str:
    text = message_reasoning(message)
    if text.strip():
        emit_thought(text)
    return text


def emit_thought_delta(seen: str, incoming: str) -> str:
    """Emit thought SSE as deltas. incoming may be a suffix or a cumulative snapshot."""
    text = incoming or ""
    if not text:
        return seen
    if seen and text.startswith(seen):
        piece = text[len(seen) :]
        if piece:
            emit_thought(piece)
        return text
    if seen and seen.startswith(text):
        return seen
    emit_thought(text)
    return seen + text if seen else text


MAX_POST_THOUGHTS = 3
MAX_THOUGHT_CHARS = 400


def coerce_client_thoughts(raw: Any) -> list[str]:
    if isinstance(raw, str):
        items: list[Any] = [raw]
    elif isinstance(raw, list):
        items = raw
    else:
        items = []
    out: list[str] = []
    for item in items:
        text = str(item or "").strip()
        if text:
            out.append(text[:MAX_THOUGHT_CHARS])
    return out[-MAX_POST_THOUGHTS:]


_PHASE_SUMMARY = {
    "plan": "Working on your question",
    "propose": "Drafting three designs",
    "clarify": "Asking one question",
    "execute": "Working on your question",
    "observe": "Reviewing the board",
    "replan": "Revising leftover board edits",
    "qa": "Reviewing the board",
    "finish": "Writing a reply",
}
_GENERIC_PHASE = frozenset(
    {
        "thinking",
        "planning",
        "working",
        "checking",
        "updating the board",
        "do it or change the plan?",
        "do it or change the plan",
        "what should change?",
        "what should change",
    }
)
_PHASE_FALLBACK = "Working on your question"


def emit_phase(phase: str, summary: str | None = None) -> None:
    text = (summary or "").strip() or _PHASE_SUMMARY.get(phase) or _PHASE_FALLBACK
    if text.lower() in _GENERIC_PHASE:
        text = _PHASE_SUMMARY.get(phase) or _PHASE_FALLBACK
    emit({"event": "phase", "phase": phase, "summary": text})


def emit_choices(options: list[ChoiceOption] | None) -> None:
    payload = []
    for option in options or []:
        payload.append(
            {
                "id": option.get("id") or "",
                "key": int(option.get("key") or 0),
                "title": option.get("title") or "",
                "summary": option.get("summary") or "",
                "tradeoffs": list(option.get("tradeoffs") or []),
                "zones": list(option.get("zones") or []),
                "todos": [
                    {
                        "id": str(todo.get("id") or index + 1),
                        "title": str(todo.get("title") or ""),
                        "status": todo.get("status") or "pending",
                    }
                    for index, todo in enumerate(option.get("todos") or [])
                    if str(todo.get("title") or "").strip()
                ],
            }
        )
    emit({"event": "choices", "options": payload})


def fill_empty_assistant(message: Any) -> Any:
    """OpenCode Go rejects assistant messages with empty content, even with tool calls."""
    if isinstance(message, dict):
        role = str(message.get("role") or "")
        content = message.get("content")
        empty = content is None or content == "" or content == []
        if role == "assistant" and empty:
            return {**message, "content": " "}
        return message
    if not isinstance(message, AIMessage):
        return message
    content = message.content
    if content is None or content == "" or content == []:
        return message.model_copy(update={"content": " "})
    return message


def fill_messages(messages: list[Any]) -> list[Any]:
    return [fill_empty_assistant(message) for message in messages]


def _message_role(message: Any) -> str:
    if isinstance(message, dict):
        role = str(message.get("role") or "")
    else:
        role = str(getattr(message, "type", None) or "")
    if role in ("human", "user"):
        return "user"
    if role in ("ai", "assistant"):
        return "assistant"
    if role in ("system", "tool"):
        return role
    return role


def _is_tool_message(message: Any) -> bool:
    if _message_role(message) == "tool":
        return True
    if isinstance(message, dict):
        return bool(message.get("tool_call_id")) and _message_role(message) != "assistant"
    return False


def _has_tool_calls(message: Any) -> bool:
    if isinstance(message, dict):
        return bool(message.get("tool_calls"))
    if getattr(message, "tool_calls", None):
        return True
    extra = getattr(message, "additional_kwargs", None) or {}
    return isinstance(extra, dict) and bool(extra.get("tool_calls"))


def tool_result_notes(messages: list[Any], *, limit: int = 12) -> str:
    notes: list[str] = []
    for message in messages or []:
        if not _is_tool_message(message):
            continue
        if isinstance(message, dict):
            name = str(message.get("name") or "tool")
        else:
            name = str(getattr(message, "name", None) or "tool")
        text = message_text(message).replace("\n", " ").strip()
        if len(text) > 160:
            text = text[:157] + "..."
        notes.append(f"- {name}: {text}" if text else f"- {name}")
    if not notes:
        return ""
    clipped = notes[-limit:]
    return "Recent tool results:\n" + "\n".join(clipped)


def go_messages(messages: list[Any]) -> list[dict[str, str]]:
    """Dict transcript for OpenCode Go: no tool_calls rows, never empty assistant content."""
    out: list[dict[str, str]] = []
    for message in messages or []:
        if _is_tool_message(message) or _has_tool_calls(message):
            continue
        role = _message_role(message)
        if role not in ("user", "assistant", "system"):
            continue
        text = message_text(message)
        if role == "assistant":
            out.append({"role": "assistant", "content": text if (text or "").strip() else " "})
            continue
        if not (text or "").strip():
            continue
        out.append({"role": role, "content": text})
    return out


_TRIO_HEAD = re.compile(r"(?is)pick a design|here are (?:three|3) (?:designs|options)")


def _option_title_line(line: str) -> str:
    text = (line or "").strip()
    for sep in (" — ", " – ", " - ", ": "):
        if sep in text:
            text = text.split(sep, 1)[0].strip()
            break
    return text[:60]


def summarize_trio_listing(text: str) -> str | None:
    titles: list[str] = []
    seen: set[str] = set()
    for match in _LISTING_LINE.finditer(text or ""):
        title = _option_title_line(match.group(2))
        key = title.lower()
        if not title or key in seen:
            continue
        seen.add(key)
        titles.append(title)
    if len(titles) >= 2:
        return "Earlier designs: " + "; ".join(titles[:3]) + "."
    if _TRIO_HEAD.search(text or "") and len(text or "") > 240:
        return "Earlier designs were offered."
    return None


def compact_turn_facts(
    *,
    brief: Any = None,
    diagram: dict[str, Any] | None = None,
    choice: int | None = None,
    options: list[Any] | None = None,
) -> str:
    items = (diagram or {}).get("items") or []
    names = [
        str(item.get("name") or "").strip()
        for item in items
        if str(item.get("name") or "").strip()
    ][:12]
    parsed = coerce_brief(brief) if isinstance(brief, dict) else None
    title = str((parsed or {}).get("title") or "").strip()
    pick_title = ""
    if choice in (1, 2, 3):
        for option in options or []:
            if int(option.get("key") or 0) == choice:
                pick_title = str(option.get("title") or "").strip()
                break
    parts: list[str] = ["empty" if not items else f"items={len(items)}"]
    if names:
        parts.append("names=" + ", ".join(names))
    if title:
        parts.append(f"brief={title}")
    if choice in (1, 2, 3):
        label = f"last pick={choice}"
        if pick_title:
            label += f" {pick_title}"
        parts.append(label)
    return "Board context: " + "; ".join(parts) + "."


def compact_go_messages(
    messages: list[Any],
    *,
    brief: Any = None,
    diagram: dict[str, Any] | None = None,
    choice: int | None = None,
    options: list[Any] | None = None,
    thoughts: list[Any] | None = None,
) -> list[dict[str, str]]:
    """Full spoken thread plus compact BOARD facts. Does not trim talk."""
    rows = go_messages(messages)
    facts = compact_turn_facts(
        brief=brief, diagram=diagram, choice=choice, options=options
    )
    out: list[dict[str, str]] = []
    if facts:
        out.append({"role": "system", "content": facts})
    prior = coerce_client_thoughts(thoughts)
    for text in prior:
        out.append({"role": "system", "content": f"Prior thought: {text}"})
    out.extend(rows)
    return out


def node_transcript(state: dict[str, Any] | None) -> list[dict[str, str]]:
    payload = state or {}
    return compact_go_messages(
        payload.get("messages") or [],
        brief=payload.get("brief"),
        diagram=payload.get("diagram"),
        choice=payload.get("choice"),
        options=payload.get("options"),
        thoughts=payload.get("thoughts"),
    )


def message_text(message: Any) -> str:
    if isinstance(message, dict):
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return _blocks_text(content)
        return "" if content is None else str(content)
    text = getattr(message, "text", None)
    if isinstance(text, str) and text:
        return text
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return _blocks_text(content)
    return ""


def _blocks_text(blocks: list[Any]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict):
            if block.get("type") in ("text", "output_text") or "text" in block:
                parts.append(str(block.get("text") or ""))
    return "".join(parts)


def last_user_text(messages: list[Any]) -> str:
    for message in reversed(messages or []):
        if isinstance(message, dict):
            role = str(message.get("role") or "")
            if role in ("user", "human"):
                return message_text(message)
            continue
        mtype = getattr(message, "type", None)
        if mtype in ("human", "user"):
            return message_text(message)
    return ""


def extract_json(text: str) -> Any:
    raw = (text or "").strip()
    if not raw:
        return None
    raw = _FENCE.sub("", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    for opener, closer in (("{", "}"), ("[", "]")):
        start = raw.find(opener)
        end = raw.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                continue
    return None


def parse_todos(raw: Any, *, limit: int = MAX_TODOS) -> list[Todo]:
    payload = raw
    if isinstance(raw, str):
        payload = extract_json(raw)
    items: list[Any]
    if isinstance(payload, dict):
        items = payload.get("todos") or payload.get("items") or []
    elif isinstance(payload, list):
        items = payload
    else:
        items = []
    todos: list[Todo] = []
    for index, item in enumerate(items):
        if len(todos) >= limit:
            break
        if isinstance(item, str):
            title = item.strip()
            if not title:
                continue
            todos.append({"id": str(index + 1), "title": title[:80], "status": "pending"})
            continue
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("text") or "").strip()
        if not title:
            continue
        todo_id = str(item.get("id") or index + 1)
        todos.append({"id": todo_id, "title": title[:80], "status": "pending"})
    return todos


_CHITCHAT = re.compile(
    r"(?is)^\s*("
    r"hello|hi+|hey+|yo|sup|"
    r"thanks?(?:\s+you)?|thank\s+you|"
    r"good\s+(?:morning|afternoon|evening|night)|"
    r"how(?:'s|s| is| are)\s+(?:it\s+going|you|things)|"
    r"what(?:'s|s| is)\s+(?:up|the\s+weather(?:\s+like)?|the\s+time|time is it)|"
    r"(?:what(?:'s| is)\s+)?the\s+weather|"
    r"who are you|what can you do|"
    r"ok(?:ay)?|cool|nice|great|bye|goodbye|see ya|"
    r"never mind"
    r")[\s!.?]*$"
)
_THANKS_START = re.compile(r"(?i)^\s*thanks?\b")
_SMALL_TALK = re.compile(
    r"(?i)\b("
    r"never mind|"
    r"game last night|"
    r"after lunch|"
    r"what(?:'s| is) for lunch"
    r")\b"
)
_BOARD_HINT = re.compile(
    r"(?i)\b("
    r"add|connect|move|remove|delete|design|architect(?:ure)?|deploy|"
    r"board|diagram|canvas|draw|"
    r"aws|amazon|azure|gcp|google cloud|kubernetes|k8s|"
    r"on[-\s]?prem(?:ise)?|self[-\s]?hosted|no preference|"
    r"cdn|cloudfront|alb|api|postgres|redis|lambda|ecs|rds|s3|"
    r"build|set\s*up|place|edit|"
    r"wiki|platform|service|system|payments?|iot"
    r")\b"
)


def is_non_board_request(user_text: str, messages: list[Any] | None = None) -> bool:
    text = (user_text or "").strip()
    if not text:
        return True
    if _CHITCHAT.match(text):
        return True
    if (
        is_reject_or_another(text, messages)
        or prefer_option_key(text) is not None
        or is_you_pick(text)
    ):
        return False
    if _BOARD_HINT.search(text):
        return False
    if _THANKS_START.match(text) or _SMALL_TALK.search(text):
        return True
    if messages and architecture_brief(messages):
        return False
    return len(text.split()) <= 6


_SURGICAL_START = re.compile(
    r"(?i)^\s*(?:now\s+|then\s+|please\s+|can you\s+|could you\s+|would you\s+)?"
    r"(?:add|connect|move|remove|delete|place|put|rename|update)\b"
)
_DESIGN = re.compile(
    r"(?i)\b("
    r"architect(?:ure)?|best architecture|"
    r"photo[- ]sharing|"
    r"design (?:a|an|the|my|this)|"
    r"how should i set(?:\s*it)?\s*up|"
    r"deploy(?:ment)? on|"
    r"build (?:a|an|me|this)|"
    r"please sketch|sketch something|"
    r"could actually run|can actually run"
    r")\b"
)
_ADD_TITLE = re.compile(
    r"(?i)^add\s+(?:an?\s+|the\s+)?(.+?)"
    r"(?:\s+at\s+([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?))?"
    r"\s*[.!?]*$"
)
_CONNECT_TITLE = re.compile(r"(?i)^connect\s+.+?\s+to\s+.+$")
_IN_FRONT = re.compile(r"(?i)\bin front of\b|\bbefore\b|\bahead of\b")
_PREFIX = r"(?i)^\s*(?:now\s+|then\s+|please\s+|can you\s+|could you\s+|would you\s+)?"
_SURGICAL_CONNECT = re.compile(
    _PREFIX + r"connect\s+(?:an?\s+|the\s+)?(.+?)\s+to\s+(?:an?\s+|the\s+)?(.+?)\s*[.!?]*$"
)
_SURGICAL_FRONT = re.compile(
    _PREFIX
    + r"add\s+(?:an?\s+|the\s+)?(.+?)\s+(?:in front of|before|ahead of)\s+(?:the\s+|an?\s+)?(.+?)\s*[.!?]*$"
)
_SURGICAL_ADD = re.compile(
    _PREFIX + r"add\s+(?:an?\s+|the\s+)?(.+?)\s*[.!?]*$"
)
_SURGICAL_RENAME = re.compile(
    _PREFIX
    + r"rename\s+(?:the\s+|an?\s+)?(.+?)\s+to\s+(?:an?\s+|the\s+)?(.+?)\s*[.!?]*$"
)
_NAME_ALIASES = {
    "cdn": "CloudFront CDN",
    "a cdn": "CloudFront CDN",
    "cloudfront": "CloudFront CDN",
    "cloudfront cdn": "CloudFront CDN",
    "web app": "Web App",
    "webapp": "Web App",
    "frontend": "Web App",
    "redis": "Redis",
    "postgres": "Postgres",
    "postgresql": "Postgres",
    "rds": "RDS",
    "alb": "ALB",
    "s3": "S3",
    "lambda": "Lambda",
    "api": "API",
    "api gateway": "API Gateway",
    "bff": "BFF",
    "raspberry pi": "Raspberry Pi Vineyard Gateway",
    "raspberry pi vineyard gateway": "Raspberry Pi Vineyard Gateway",
    "vineyard gateway": "Raspberry Pi Vineyard Gateway",
    "mosquitto": "Mosquitto MQTT Broker",
    "mosquitto mqtt broker": "Mosquitto MQTT Broker",
    "mqtt broker": "Mosquitto MQTT Broker",
}
_NAMED_COMPONENT_SPECS: tuple[tuple[str, str], ...] = (
    (r"raspberry\s*pi(?:\s+vineyard\s+gateway)?", "Raspberry Pi Vineyard Gateway"),
    (r"vineyard\s+gateway", "Raspberry Pi Vineyard Gateway"),
    (r"mosquitto(?:\s+mqtt)?(?:\s+broker)?", "Mosquitto MQTT Broker"),
    (r"mqtt\s+broker", "Mosquitto MQTT Broker"),
)
_NAMED_COMPONENT = re.compile(
    r"(?i)\b("
    r"raspberry\s*pi|"
    r"mosquitto|"
    r"mqtt\s+broker|"
    r"vineyard\s+gateway"
    r")\b"
)


def names_new_component(user_text: str) -> bool:
    return bool(_NAMED_COMPONENT.search(user_text or ""))


_UPDATE_BOARD = re.compile(r"(?i)^\s*(?:please\s+|now\s+)?update this board\b")


def is_surgical_request(user_text: str) -> bool:
    text = (user_text or "").strip()
    if not text or _DESIGN.search(text):
        return False
    if _UPDATE_BOARD.match(text):
        return False
    if is_architecture_letter(text):
        return False
    if names_new_component(text):
        return True
    return bool(_SURGICAL_START.match(text))


def is_architecture_letter(user_text: str) -> bool:
    """Long design letters (named people, constraints) are 3-design, not surgical."""
    text = (user_text or "").strip()
    if not text or is_non_board_request(text):
        return False
    if _DESIGN.search(text):
        return True
    paragraphs = [part for part in re.split(r"\n\s*\n", text) if part.strip()]
    if len(text) < 280 and len(paragraphs) < 2:
        return False
    return bool(
        infer_placement(text)
        or _WORKLOAD.search(text)
        or _BOARD_HINT.search(text)
        or _SCALE.search(text)
    )


def needs_architecture_choices(user_text: str, diagram: dict[str, Any] | None) -> bool:
    if is_non_board_request(user_text):
        return False
    items = (diagram or {}).get("items") or []
    if items:
        return False
    if is_architecture_letter(user_text):
        return True
    if is_surgical_request(user_text):
        return False
    return True


_REPLACE_ASK = re.compile(
    r"(?i)\b("
    r"replace (?:the )?(?:board|diagram|architecture)|"
    r"start over|clear the board|wipe the board|from scratch|"
    r"blank board|scrap this|clean replace|"
    r"redraw (?:the )?(?:whole |entire )?(?:board|diagram|architecture)"
    r")\b"
)
_NEGATED_WIPE = re.compile(
    r"(?i)(?:do\s+not|don['\u2019]?t|never)\s+"
    r"(?:"
    r"wipe(?:\s+(?:the\s+)?(?:board|diagram|architecture))?|"
    r"replace(?:\s+(?:the\s+)?(?:board|diagram|architecture))?|"
    r"clear(?:\s+(?:the\s+)?board)?|"
    r"redraw(?:\s+(?:the\s+)?(?:whole\s+|entire\s+)?(?:board|diagram|architecture))?"
    r"(?:\s+from\s+scratch)?|"
    r"start over"
    r")"
)
_KEEP_BOARD = re.compile(
    r"(?i)("
    r"keep\s+(?:this\s+|the\s+)?board|"
    r"that['\u2019]?s just the runbook|"
    r"just the runbook|"
    r"ingest this.{0,80}runbook|"
    r"do\s+not\s+(?:wipe|replace)|"
    r"don['\u2019]?t\s+(?:wipe|replace)"
    r")"
)
_REJECT = re.compile(
    r"(?i)("
    r"\bdon['\u2019]?t like\b|\bdo not like\b|"
    r"\bnone of (?:these|them|this)\b|"
    r"\bsomething cheaper\b|\bmake it cheaper\b|\bnot (?:these|this|that)\b|"
    r"\banother (?:architecture|design|option)\b|"
    r"\bother (?:architecture|designs?|options?)\b|"
    r"\bsuggest (?:another|more)\b|\bshow me (?:other|another)\b|"
    r"\btry (?:another|a different)\b|\bi prefer\b"
    r")"
)
_SHORT_NO = re.compile(r"(?i)^\s*(no|nope|nah)[\s!.?]*$")
_OPTION_KEY = re.compile(r"(?i)\boption\s*([123])\b")
_OPTION_REVISION = re.compile(
    r"(?i)(?:"
    r"\b(?:revise|adjust|modify|fix|correct|rework|update|change)\s+"
    r"(?:the\s+)?option\s*[123]\b|"
    r"\bmake\s+(?:the\s+)?option\s*[123]\s+"
    r"(?:use|include|add|remove|replace|keep|avoid)\b|"
    r"\boption\s*[123]\s+(?:needs?|requires?)\s+"
    r"(?:revision|changes?|fix(?:ing)?|correction)\b|"
    r"\boption\s*[123]\s+(?:should|must)\s+"
    r"(?:use|include|add|remove|replace|keep|avoid)\b|"
    r"\boption\s*[123]\s+(?:is|still)\s+"
    r"(?:wrong|invalid|incomplete|missing|violat\w*)\b"
    r")"
)
_REPLACE_TITLES = frozenset(
    {
        "update this board",
        "replace with a new design",
        "keep surgical",
        "replace board",
        "keep this board",
    }
)
_WIPE_TITLES = frozenset({"confirm wipe"})
_WIPE_IDS = frozenset({"confirm-wipe", "keep-board"})
_WIPE_REDESIGN = re.compile(
    r"(?i)\b("
    r"start over|from scratch|"
    r"replace (?:the )?(?:board|diagram|architecture)|"
    r"blank board|scrap this|clean replace|"
    r"redraw (?:the )?(?:whole |entire )?(?:board|diagram|architecture)"
    r")\b"
)
_CLOUD = re.compile(r"(?i)\b(aws|amazon|azure|gcp|google cloud)\b")
_SCALE = re.compile(
    r"(?i)\b("
    r"\d[\d,]*\s*k\s*(?:users?|viewers?|requests?)|"
    r"users?|viewers?|qps|requests?|rps|"
    r"concurrent|tickets(?:/hour)?|listeners?|visits?"
    r")\b"
)
_WORKLOAD = re.compile(
    r"(?i)\b("
    r"photo[- ]sharing|photo|video|streaming|iot|"
    r"wiki|payments?|factory|sensors?|sharing"
    r")\b"
)
_CLARIFY_MARK = re.compile(
    r"(?i)which cloud|how many users|aws, gcp, or azure|on-prem, or no preference"
)
_YOU_PICK = re.compile(
    r"(?is)^\s*("
    r"you pick(?:\s+one)?|"
    r"just pick one|"
    r"just recommend one|"
    r"you choose|"
    r"you decide|"
    r"surprise me|"
    r"i['\u2019]ll take whatever|"
    r"pick (?:one|whichever) for me|"
    r"recommend one"
    r")\b"
)
_K8S_NAME = r"(?:kubernetes|kubernet\w*|k8s|eks|gke|aks)"
_NO_K8S = re.compile(
    r"(?i)\b(?:no|without|avoid)\s+(?:" + _K8S_NAME + r"|containers?|ecs|serverless)\b"
)
_BAN_K8S = re.compile(
    r"(?i)("
    r"\b(?:no|without|avoid|skip)\s+" + _K8S_NAME + r"\b|"
    r"\b(?:must not|will not|won['\u2019]?t|cannot|can['\u2019]?t|do not|don['\u2019]?t)\s+"
    r"(?:run\s+|use\s+|hire\s+.{0,24})?" + _K8S_NAME + r"\b|"
    r"\bhate(?:s)?\s+" + _K8S_NAME + r"\b|"
    r"\b" + _K8S_NAME + r"\s+is\s+a\s+non[- ]starter\b|"
    r"(?:please\s+)?don['\u2019]?t suggest\s+" + _K8S_NAME + r"\b"
    r")"
)
_BAN_CONTAINERS = re.compile(
    r"(?i)\b(?:no|without|avoid)\s+(?:containers?|ecs)\b"
)
_BAN_SERVERLESS = re.compile(r"(?i)\b(?:no|without|avoid)\s+serverless\b")
_K8S_TOKENS = frozenset({"kubernetes", "k8s", "eks", "gke", "aks"})
_LISTING_LINE = re.compile(r"(?m)^\s*([123])\.\s+(.+?)\s*$")


def constraint_ban(user_text: str) -> frozenset[str]:
    text = user_text or ""
    banned: set[str] = set()
    if _BAN_K8S.search(text):
        banned.update(_K8S_TOKENS)
    if _BAN_CONTAINERS.search(text):
        banned.update({"container", "containers", "ecs"})
    if _BAN_SERVERLESS.search(text):
        banned.update({"serverless", "lambda"})
    return frozenset(banned)


def constraint_ban_from_messages(
    messages: list[Any] | None = None, extra: str = ""
) -> frozenset[str]:
    banned: set[str] = set(constraint_ban(extra))
    for text in _user_texts(messages):
        banned.update(constraint_ban(text))
    return frozenset(banned)


def option_hits_ban(option: dict[str, Any] | ChoiceOption, banned: frozenset[str]) -> bool:
    if not banned:
        return False
    parts = [str(option.get("title") or ""), str(option.get("summary") or "")]
    for todo in option.get("todos") or []:
        if isinstance(todo, dict):
            parts.append(str(todo.get("title") or ""))
        else:
            parts.append(str(todo))
    blob = " ".join(parts)
    for token in banned:
        if re.search(rf"(?i)\b{re.escape(token)}\b", blob):
            return True
    return False


def user_asked_wipe(user_text: str) -> bool:
    stripped = _NEGATED_WIPE.sub(" ", user_text or "")
    return bool(_REPLACE_ASK.search(stripped))


def user_asked_replace(user_text: str) -> bool:
    return user_asked_wipe(user_text)


def wipe_includes_redesign(user_text: str) -> bool:
    stripped = _NEGATED_WIPE.sub(" ", user_text or "")
    return bool(_WIPE_REDESIGN.search(stripped))


def wipe_request_from_thread(user_text: str, messages: list[Any] | None = None) -> str:
    found = user_text or ""
    if user_asked_wipe(found):
        return found
    for text in _user_texts(messages):
        if user_asked_wipe(text):
            found = text
    return found


def keeps_current_board(user_text: str) -> bool:
    text = user_text or ""
    if not _KEEP_BOARD.search(text):
        return False
    stripped = _NEGATED_WIPE.sub(" ", text)
    return not _REPLACE_ASK.search(stripped)


def is_reject_or_another(user_text: str, messages: list[Any] | None = None) -> bool:
    text = user_text or ""
    if _REJECT.search(text):
        return True
    if not _SHORT_NO.match(text):
        return False
    if not messages:
        return False
    for item in _user_texts(messages):
        if item.strip() == text.strip():
            continue
        if (
            is_surgical_request(item)
            or _DESIGN.search(item)
            or _WORKLOAD.search(item)
            or _BOARD_HINT.search(item)
        ):
            return True
    for item in _assistant_texts(messages):
        lowered = item.lower()
        if (
            _CLARIFY_MARK.search(item)
            or "pick a design" in lowered
            or "keep this board" in lowered
        ):
            return True
    return False


_BARE_KEY = re.compile(r"^\s*([123])\s*[.!?]*\s*$")


def prefer_option_key(user_text: str) -> int | None:
    text = (user_text or "").strip()
    if _OPTION_REVISION.search(text):
        return None
    match = _OPTION_KEY.search(text)
    if match:
        return int(match.group(1))
    bare = _BARE_KEY.match(text)
    if bare:
        return int(bare.group(1))
    if is_you_pick(text) or _NO_K8S.search(text) or _BAN_K8S.search(text):
        return None
    lower = text.lower()
    if re.search(r"(?i)\bserverless\b", lower):
        return 1
    if re.search(r"(?i)\b(containers?|ecs)\b", lower):
        return 2
    if re.search(r"(?i)\b(kubernetes|eks)\b", lower):
        return 3
    return None


def is_bare_option_key(user_text: str) -> bool:
    return bool(_BARE_KEY.match((user_text or "").strip()))


def is_you_pick(user_text: str) -> bool:
    return bool(_YOU_PICK.match((user_text or "").strip()))


def recommend_option(options: list[ChoiceOption] | None) -> ChoiceOption | None:
    items = [option for option in (options or []) if option.get("title")]
    if not items:
        return None
    for option in items:
        if option.get("key") == 2:
            return option
    if len(items) > 1:
        return items[1]
    return items[0]


def is_architecture_specified(text: str) -> bool:
    blob = text or ""
    if not infer_placement(blob):
        return False
    return bool(_SCALE.search(blob) or _WORKLOAD.search(blob))


def _user_texts(messages: list[Any] | None) -> list[str]:
    out: list[str] = []
    for message in messages or []:
        role = _message_role(message)
        if role in ("user", "human"):
            text = message_text(message).strip()
            if text:
                out.append(text)
    return out


def architecture_brief(messages: list[Any] | None) -> str:
    users = _user_texts(messages)
    if not users:
        return ""
    if is_surgical_request(users[-1]):
        return users[-1]
    idx: int | None = None
    for index in range(len(users) - 1, -1, -1):
        text = users[index]
        if is_surgical_request(text):
            continue
        if is_reject_or_another(text) or prefer_option_key(text) is not None:
            continue
        if _SHORT_NO.match(text):
            continue
        rich = bool(
            _DESIGN.search(text)
            or _WORKLOAD.search(text)
            or (_BOARD_HINT.search(text) and len(text.split()) > 3)
        )
        if rich:
            idx = index
            break
        if idx is None and not is_non_board_request(text):
            idx = index
    if idx is None:
        return users[-1]
    parts = [users[idx]]
    for later in users[idx + 1 :]:
        if is_reject_or_another(later) or prefer_option_key(later) is not None:
            continue
        if _SHORT_NO.match(later):
            continue
        if is_surgical_request(later):
            break
        parts.append(later)
    result = " ".join(parts)
    if infer_scale(result):
        return result
    scaled = [
        text
        for text in users
        if is_architecture_letter(text) and infer_scale(text)
    ]
    if scaled:
        return max(scaled, key=len)
    return result


def _assistant_texts(messages: list[Any] | None) -> list[str]:
    out: list[str] = []
    for message in messages or []:
        if _message_role(message) in ("assistant", "ai"):
            text = message_text(message).strip()
            if text:
                out.append(text)
    return out


def needs_clarify(
    user_text: str,
    messages: list[Any] | None,
    diagram: dict[str, Any] | None,
) -> bool:
    if (diagram or {}).get("items"):
        return False
    if is_surgical_request(user_text):
        return False
    if user_asked_replace(user_text):
        return False
    if is_reject_or_another(user_text, messages) or prefer_option_key(user_text) is not None:
        return False
    if is_non_board_request(user_text, messages):
        return False
    assistants = _assistant_texts(messages)
    if assistants and _CLARIFY_MARK.search(assistants[-1]):
        return False
    brief = architecture_brief(messages) or (user_text or "")
    if is_architecture_specified(brief):
        return False
    if is_architecture_letter(brief) or is_architecture_letter(user_text):
        if (
            infer_scale(brief)
            or infer_scale(user_text)
            or infer_placement(brief)
            or infer_placement(user_text)
            or constraint_ban(brief)
            or constraint_ban(user_text)
        ):
            return False
    if not needs_architecture_choices(user_text, {"items": []}) and not needs_architecture_choices(
        brief, {"items": []}
    ):
        return False
    return True


def is_wipe_gate(options: list[ChoiceOption] | None) -> bool:
    ids = {str(option.get("id") or "") for option in options or []}
    if ids & _WIPE_IDS:
        return True
    titles = {str(option.get("title") or "").strip().lower() for option in options or []}
    return "confirm wipe" in titles


def prefer_wipe_key(user_text: str) -> int | None:
    text = (user_text or "").strip()
    inferred = prefer_option_key(text)
    if inferred in (1, 2):
        return inferred
    if re.search(r"(?i)confirm wipe", text):
        return 1
    if _SHORT_NO.match(text):
        return 2
    return None


def is_replace_gate(options: list[ChoiceOption] | None) -> bool:
    if is_wipe_gate(options):
        return False
    ids = {str(option.get("id") or "") for option in options or []}
    if "keep-surgical" in ids or "replace-board" in ids:
        return True
    titles = {str(option.get("title") or "").strip().lower() for option in options or []}
    return bool(titles & _REPLACE_TITLES)


PLAN_PREVIEW_HINT = (
    "Here is what I would change — send another message to adjust, or confirm to draw."
)
PLAN_CONFIRM_TITLE = "Confirm"
_PLAN_AGREE = re.compile(
    r"(?i)^\s*(?:"
    r"yes(?:\s+please)?|"
    r"yep|yeah|yup|"
    r"ok(?:ay)?|"
    r"sure|"
    r"go\s+ahead|"
    r"looks\s+good(?:\s+to\s+me)?|"
    r"sounds\s+good|"
    r"do\s+it|"
    r"please\s+do(?:\s+it)?|"
    r"confirm|"
    r"let['\u2019]?s\s+go|"
    r"proceed|"
    r"draw\s+(?:it|that)|"
    r"use\s+option\s*1\s*:\s*(?:confirm|do\s+it)"
    r")\s*[.!?]*\s*$"
)
_PLAN_GATE_TITLES = frozenset({"do it", "change the plan", "confirm", "looks good"})
_SEARCH_ICONS_TITLE = re.compile(r"(?i)^search icons for (.+)$")
_SEARCH_WEB_TITLE = re.compile(r"(?i)^search the web for (.+)$")


def is_plan_gate(options: list[ChoiceOption] | None) -> bool:
    ids = {str(option.get("id") or "") for option in options or []}
    if "do-it" in ids or "do-it-replace" in ids or "change-plan" in ids:
        return True
    titles = {str(option.get("title") or "").strip().lower() for option in options or []}
    return bool(titles & _PLAN_GATE_TITLES)


def is_replace_plan_gate(options: list[ChoiceOption] | None) -> bool:
    return any(str(option.get("id") or "") == "do-it-replace" for option in (options or []))


def is_plan_agreement(user_text: str) -> bool:
    return bool(_PLAN_AGREE.match((user_text or "").strip()))


_REPLACE_CHOSEN_LINE = re.compile(
    r"(?i)(?:use option\s*2:\s*)?replace with a new design"
)
_UPDATE_CHOSEN_LINE = re.compile(
    r"(?i)(?:use option\s*1:\s*)?update this board"
)
_DESIGN_PICK_LINE = re.compile(r"(?i)^\s*use option\s*[123]:\s*(?!confirm\b).+")
_NEVER_MIND_LINE = re.compile(r"(?i)^\s*never mind\b")


def _is_confirm_agreement(user_text: str) -> bool:
    text = (user_text or "").strip()
    if not text:
        return False
    if _REPLACE_CHOSEN_LINE.search(text) or _UPDATE_CHOSEN_LINE.search(text):
        return False
    if _DESIGN_PICK_LINE.match(text):
        return False
    return is_plan_agreement(text)


def replace_pending_in_thread(messages: list[Any] | None) -> bool:
    """True when Replace was chosen and this turn is the Confirm, not a later surgical."""
    users = _user_texts(messages)
    pending = False
    for index, text in enumerate(users):
        if _REPLACE_CHOSEN_LINE.search(text):
            pending = True
            continue
        if _UPDATE_CHOSEN_LINE.search(text) or _NEVER_MIND_LINE.match(text):
            pending = False
            continue
        if pending and _is_confirm_agreement(text):
            if index == len(users) - 1:
                return True
            pending = False
    return pending


def is_architecture_options(options: list[ChoiceOption] | None) -> bool:
    items = [option for option in (options or []) if option.get("title")]
    if len(items) < 2:
        return False
    return (
        not is_replace_gate(items)
        and not is_plan_gate(items)
        and not is_wipe_gate(items)
    )


def needs_wipe_approval(
    user_text: str,
    diagram: dict[str, Any] | None,
    messages: list[Any] | None = None,
) -> bool:
    items = (diagram or {}).get("items") or []
    if not items:
        return False
    if keeps_current_board(user_text):
        return False
    return user_asked_wipe(user_text)


def needs_replace_approval(
    user_text: str,
    diagram: dict[str, Any] | None,
    messages: list[Any] | None = None,
    intent: str | None = None,
) -> bool:
    items = (diagram or {}).get("items") or []
    if not items:
        return False
    if keeps_current_board(user_text):
        return False
    if user_asked_wipe(user_text):
        return False
    if is_reject_or_another(user_text, messages) or prefer_option_key(user_text) is not None:
        return True
    label = (intent or "").strip().lower()
    if label in {
        "declutter",
        "surgical",
        "replace",
        "update",
        "clarify",
        "chitchat",
        "you_pick",
    }:
        return label == "replace"
    return False


_PLACEMENTS = frozenset({"aws", "gcp", "azure", "on-prem", "none"})
_ONPREM = re.compile(r"(?i)\b(on[-\s]?prem(?:ise)?|self[-\s]?hosted)\b")
_NO_PREF = re.compile(
    r"(?i)\bno preference|doesn['\u2019]?t matter|\byou pick(?: the cloud)?\b|\beither\b"
)
_SCALE_PHRASE = re.compile(
    r"(?i)("
    r"\d[\d,]*\s*k\s*(?:users?|viewers?|requests?|qps|rps)|"
    r"\d[\d,]*\s*(?:users?|viewers?|requests?|qps|rps|"
    r"concurrent(?:\s+(?:cellar\s+hands?|herder\s+tablets?|staff|users?|"
    r"operators?|clients?|mill\s+hands?))?|"
    r"tickets(?:/hour)?|listeners?|visits?|"
    r"bottles?|samples?(?:/min)?|cellar hands?|"
    r"herders?|tablets?|(?:chute[- ]?)?gates?)|"
    r"(?:about\s+)?\d{1,3},\d{3}\s*(?:animals?|reindeer)|"
    r"about\s+\d[\d,]*\s*(?:animals?|reindeer)"
    r")"
)


_SITE_ONPREM = re.compile(
    r"(?i)\b("
    r"synology|foxpro|datacent(?:er|re)|mill\b|"
    r"on[-\s]?prem|self[-\s]?hosted"
    r")\b"
)


def infer_placement(text: str) -> str:
    blob = text or ""
    blob = re.sub(
        r"(?i)\bazure\s+(ad|active directory|entra(?:\s+id)?)\b",
        " ",
        blob,
    )
    if _ONPREM.search(blob):
        return "on-prem"
    if re.search(r"(?i)\bazure\b", blob):
        return "azure"
    if re.search(r"(?i)\b(gcp|google cloud)\b", blob):
        return "gcp"
    if re.search(r"(?i)\b(aws|amazon)\b", blob):
        return "aws"
    if _NO_PREF.search(blob):
        return "none"
    if _SITE_ONPREM.search(blob):
        return "on-prem"
    return ""


def infer_scale(text: str) -> str:
    found: list[str] = []
    seen: set[str] = set()
    for match in _SCALE_PHRASE.finditer(text or ""):
        phrase = re.sub(r"\s+", " ", match.group(1).strip())
        key = phrase.lower()
        if not phrase or key in seen:
            continue
        seen.add(key)
        found.append(phrase)
    if not found:
        return ""

    def _rank(phrase: str) -> tuple[int, int]:
        lower = phrase.lower()
        if "concurrent" in lower:
            return (0, -len(phrase))
        if "user" in lower or "tablet" in lower:
            return (1, -len(phrase))
        if "rps" in lower or "qps" in lower:
            return (2, -len(phrase))
        if "herder" in lower:
            return (3, -len(phrase))
        return (4, -len(phrase))

    found.sort(key=_rank)
    return ", ".join(found)


def infer_scale_from_thread(messages: list[Any] | None) -> str:
    """Scale numbers from the architecture letter, even after redraw/Update lines."""
    intake = architecture_brief(messages)
    got = infer_scale(intake)
    if got:
        return got
    best = ""
    best_rank = 99
    for text in _user_texts(messages):
        scale = infer_scale(text)
        if not scale:
            continue
        rank = 0 if "concurrent" in scale.lower() else 1
        if rank < best_rank or (rank == best_rank and len(scale) > len(best)):
            best = scale
            best_rank = rank
    return best


_CAPACITY_TOKEN = re.compile(
    r"(?i)\b(autoscale[ds]?|rps|qps|users?|viewers?|burst|"
    r"managed|self-hosted|instance|concurrent|tickets|listeners?|visits?|"
    r"bottles?|samples?(?:/min)?|cellar hands?|herders?|tablets?)\b"
)
_CONFIG_LEAD = re.compile(
    r"(?i)\b(?:autoscale[ds]?|sized for|size for|single-az|not autoscaled|"
    r"managed|self-hosted|absorbs read burst|caches burst|object store sized|"
    r"handles ~|instance class|burst|rps|qps|samples?/min|bottles?)\b"
)
_CAPACITY_NUMBER = re.compile(
    r"\d[\d,]*(?:\s*k)?(?:\s*[-–]\s*\d[\d,]*(?:\s*k)?)?", re.IGNORECASE
)
_SCALE_NUM = re.compile(
    r"(?i)(?P<num>\d[\d,]*)\s*(?P<k>k)?\s*"
    r"(?P<unit>users?|viewers?|requests?|qps|rps|"
    r"concurrent(?:\s+(?:cellar\s+hands?|herder\s+tablets?|staff|users?|"
    r"operators?|clients?|mill\s+hands?))?|"
    r"tickets(?:/hour)?|listeners?|visits?|bottles?|samples?(?:/min)?|"
    r"cellar hands?|herders?|tablets?|animals?|reindeer|(?:chute[- ]?)?gates?)?"
)
_ARTICLE_NAME = re.compile(r"(?i)^(an?|the)\s+")


def has_capacity_clause(text: str) -> bool:
    blob = text or ""
    return bool(_CAPACITY_TOKEN.search(blob) and _CAPACITY_NUMBER.search(blob))


def brief_scale(brief: Any) -> str:
    if isinstance(brief, str):
        return brief.strip()
    parsed = coerce_brief(brief) if isinstance(brief, dict) else None
    if parsed and parsed.get("scale"):
        return str(parsed["scale"]).strip()
    if isinstance(brief, dict):
        return str(brief.get("scale") or "").strip()
    return ""


def parse_scale(scale: str) -> dict[str, Any]:
    raw = (scale or "").strip()
    if not raw:
        return {"raw": "", "users": 0, "rps": 0, "unit": ""}
    match = None
    for candidate in _SCALE_NUM.finditer(raw):
        unit = (candidate.group("unit") or "").lower()
        # 4K video is not 4k users — require a unit when a k-suffix is present.
        if candidate.group("k") and not unit:
            continue
        match = candidate
        break
    if not match:
        return {"raw": raw, "users": 0, "rps": 0, "unit": ""}
    n = int(match.group("num").replace(",", ""))
    if match.group("k"):
        n *= 1000
    unit = (match.group("unit") or "").lower()
    if unit in {"rps", "qps", "requests", "request", "tickets", "tickets/hour"}:
        rps = max(1, n)
        users = rps * 100
    elif unit in {
        "listeners",
        "listener",
        "visits",
        "visit",
        "concurrent",
        "concurrent cellar hands",
        "concurrent cellar hand",
        "concurrent herder tablets",
        "concurrent mill hands",
        "concurrent mill hand",
        "concurrent staff",
        "concurrent users",
        "concurrent operators",
        "concurrent operator",
        "concurrent clients",
        "concurrent client",
        "cellar hands",
        "cellar hand",
        "mill hands",
        "mill hand",
        "herders",
        "herder",
        "tablets",
        "tablet",
        "herder tablets",
        "herder tablet",
        "animals",
        "animal",
        "reindeer",
        "chute-gates",
        "chute-gate",
        "chute gates",
        "chute gate",
        "gates",
        "gate",
        "bottles",
        "bottle",
        "samples",
        "sample",
        "samples/min",
        "sample/min",
    }:
        users = n
        rps = max(1, n if n < 100 else n // 100)
    else:
        users = n
        rps = max(1, n // 100)
    return {"raw": raw, "users": users, "rps": rps, "unit": unit}


def _pretty_count(n: int, unit: str) -> str:
    if n >= 1000 and n % 1000 == 0:
        k = n // 1000
        if k >= 1000 and k % 1000 == 0:
            return f"{k // 1000}m {unit}"
        return f"{k}k {unit}"
    return f"{n} {unit}"


def _task_range(rps: int) -> tuple[int, int]:
    lo = max(2, rps // 250)
    hi = max(lo + 2, rps // 125, 4)
    return lo, hi


def _capacity_kind(name: str) -> str:
    key = _ARTICLE_NAME.sub("", (name or "").strip()).strip().lower()
    needles: tuple[tuple[str, str], ...] = (
        ("cloudfront", "cdn"),
        ("cdn", "cdn"),
        ("starlink", "wan"),
        ("modem", "wan"),
        ("pfsense", "firewall"),
        ("firewall", "firewall"),
        ("nginx", "proxy"),
        ("mosquitto", "gateway"),
        ("mqtt", "gateway"),
        ("raspberry", "gateway"),
        ("vineyard gateway", "gateway"),
        ("synology", "nas"),
        ("postgres", "store"),
        ("postgresql", "store"),
        ("rds", "store"),
        ("mysql", "store"),
        ("aurora", "store"),
        ("dynamodb", "store"),
        ("redis", "cache"),
        ("elasticache", "cache"),
        ("s3", "object"),
        ("api gateway", "edge"),
        ("alb", "edge"),
        ("haproxy", "edge"),
        ("keepalived", "edge"),
        ("load balancer", "edge"),
        ("app vm", "host"),
        ("app server", "host"),
        ("ecs", "compute"),
        ("fargate", "compute"),
        ("lambda", "compute"),
        ("api", "compute"),
        ("web app", "web"),
        ("frontend", "web"),
    )
    for needle, kind in needles:
        if needle in key:
            return kind
    return "default"


def _count_in_scale(scale: str, unit_pat: str) -> int | None:
    match = re.search(rf"(?i)(\d[\d,]*)\s*(k)?\s*{unit_pat}", scale or "")
    if not match:
        return None
    n = int(match.group(1).replace(",", ""))
    if match.group(2):
        n *= 1000
    return n


def _users_label(parsed: dict[str, Any]) -> str:
    raw_scale = (parsed.get("raw") or "").lower()
    unit = str(parsed.get("unit") or "").lower()
    n = int(parsed.get("users") or 0)
    if n and "sample" in unit:
        return _pretty_count(n, "samples/min")
    if n and "bottle" in unit:
        return _pretty_count(n, "bottles")
    if n and ("cellar hand" in unit or "cellar hand" in raw_scale):
        return _pretty_count(n, "concurrent cellar hands")
    if n and ("mill hand" in unit or "mill hand" in raw_scale):
        return _pretty_count(n, "concurrent mill hands")
    if n and "herder" in unit:
        return _pretty_count(n, "herders")
    if n and "tablet" in unit:
        return _pretty_count(n, "herder tablets")
    if n and "gate" in unit:
        return _pretty_count(n, "chute-gates")
    if n and ("animal" in unit or "reindeer" in unit):
        return _pretty_count(n, "animals")
    if n and "concurrent" in unit:
        return _pretty_count(n, "concurrent")
    if n and "ticket" in unit:
        return _pretty_count(n, "tickets")
    if n and re.search(r"listeners?", unit or raw_scale):
        return _pretty_count(n, "listeners")
    if n:
        return _pretty_count(n, "users")
    return str(parsed.get("raw") or "")


def capacity_clause(name: str, scale: str) -> str:
    parsed = parse_scale(scale)
    if not parsed["users"] and not parsed["rps"] and not parsed["raw"]:
        return ""
    raw_scale = parsed["raw"].lower()
    users_label = _users_label(parsed)
    rps = int(parsed["rps"] or 0)
    lo, hi = _task_range(rps or 1)
    kind = _capacity_kind(name)
    samples = _count_in_scale(scale, r"samples?(?:/min)?")
    bottles = _count_in_scale(scale, r"bottles?")
    if kind == "cdn":
        return f"Absorbs read burst at {users_label}."
    if kind == "store":
        key = _ARTICLE_NAME.sub("", (name or "").strip()).strip().lower()
        hosted = (
            "Managed"
            if any(token in key for token in ("rds", "aurora", "dynamodb"))
            else "Self-hosted"
        )
        return f"{hosted} Single-AZ, not autoscaled; size for {users_label}."
    if kind == "cache":
        return f"Caches burst at {users_label}."
    if kind == "object":
        return f"Object store sized for {users_label}."
    if kind == "edge":
        return f"Autoscale ~{rps} rps at {users_label}."
    if kind == "compute":
        return f"Autoscale {lo}–{hi} tasks, ~{rps} rps."
    if kind == "web":
        return f"Handles ~{users_label}."
    if kind == "wan":
        return f"Carries operator sessions for {users_label}."
    if kind == "firewall":
        return f"Self-hosted perimeter filter sized for {users_label}."
    if kind == "proxy":
        return f"Self-hosted HTTP front for {users_label}."
    if kind == "host":
        return f"Self-hosted VM capacity for {users_label}."
    if kind == "gateway":
        if samples:
            return f"Ingests {_pretty_count(samples, 'samples/min')} on the plant LAN."
        return f"On-prem ingest sized for {users_label}."
    if kind == "nas":
        if bottles:
            return f"Local records for {_pretty_count(bottles, 'bottles')}."
        return f"On-prem NAS sized for {users_label}."
    hosted = "Self-hosted" if "on-prem" in raw_scale or "self-hosted" in raw_scale else ""
    if hosted:
        return f"{hosted}; sized for {users_label}."
    return f"Sized for {users_label}."


_FIXED_SIZE_TAIL = re.compile(r"(?i)(?:,\s*|\s+)fixed size\.?\s*$")


def covers_letter_scale(text: str, scale: str) -> bool:
    """True when the description already names the brief's primary scale number."""
    raw = (text or "").strip()
    if not (scale or "").strip():
        return has_capacity_clause(raw)
    parsed = parse_scale(scale)
    n = int(parsed.get("users") or 0)
    blob = raw.replace(",", "")
    if n:
        if re.search(rf"(?<!\d){n}(?!\d)", blob):
            return True
        if n >= 1000 and n % 1000 == 0 and re.search(
            rf"(?i)(?<!\d){n // 1000}k(?!\d)", raw
        ):
            return True
        comma = f"{n:,}"
        if comma in raw:
            return True
    return False


def with_capacity_clause(description: str, name: str, scale: str) -> str:
    original = (description or "").strip()
    role = _FIXED_SIZE_TAIL.sub(".", original).strip()
    if role.endswith(".."):
        role = role[:-1]
    if not role:
        return ""
    if is_generic_description(role, name):
        role = role_description(name)
    elif scale and covers_letter_scale(role, scale):
        return original if covers_letter_scale(original, scale) else role
    elif not scale and has_capacity_clause(role):
        return original
    elif has_capacity_clause(role) and not re.search(r"(?i)fixed size", original):
        return original
    clause = capacity_clause(name, scale)
    if not clause:
        return role
    if scale and covers_letter_scale(role, scale):
        return role
    if role.endswith("."):
        return f"{role} {clause}"
    return f"{role}. {clause}"


_GENERIC_WHOLE = frozenset(
    {
        "server",
        "a cloud service",
        "component",
        "service",
        "a service",
        "stores application data",
        "in-memory cache in front of the primary store",
    }
)
_IN_THIS_ARCHITECTURE = re.compile(
    r"(?i)^(?:an? |the )?.+ in this architecture\.?$"
)
_LAZY_WORKLOAD = re.compile(
    r"(?i)handles this architecture['\u2019]?s .+ workload"
)
_SIZED_FOR_4K = re.compile(r"(?i)\bsized for 4k users\b")
_DEDICATED_NODE = re.compile(r"(?i)is a dedicated .+ node in this design")
_COVERS_ROLE = re.compile(r"(?i)covers the .+ role for this site")
_INFLATED_USERS = re.compile(r"(?i)tens of thousands of users|millions of users")
_PLANT_SPECIFIC = re.compile(
    r"(?i)carries plant-specific .+ work operators actually run"
)
_DEDICATED_CAPACITY_WHOLE = re.compile(
    r"(?i)^dedicated .+ capacity for .+\.?$"
)
_RUNS_SITE_VM = re.compile(
    r"(?i)^runs the site application on a dedicated vm\.?$"
)
_ROLE_BY_NEEDLE: tuple[tuple[str, str], ...] = (
    ("cloudfront", "Caches and serves content at the edge."),
    ("cdn", "Caches and serves content at the edge."),
    ("web app", "Serves the frontend application to end users."),
    ("api gateway", "Public HTTP gateway for application APIs."),
    ("haproxy", "Load-balances incoming sessions onto the app pair."),
    ("keepalived", "Holds a floating VIP so the pair fails over without clients noticing."),
    ("nginx", "Reverse-proxies HTTP onto the app process on this host."),
    ("app server", "Runs the site application next to the database on this host."),
    ("app vm", "Runs cellar and customer workloads on a dedicated VM."),
    ("starlink", "Satellite WAN uplink that keeps the cellar online when fibre drops."),
    ("modem", "WAN modem that carries plant telemetry and operator sessions off-site."),
    ("pfsense", "Edge firewall and NAT in front of the plant LAN."),
    ("firewall", "Filters north-south traffic onto the plant LAN."),
    ("mosquitto", "MQTT broker for tank and vineyard telemetry on the plant LAN."),
    ("mqtt", "MQTT broker for tank and vineyard telemetry on the plant LAN."),
    ("raspberry", "On-prem vineyard gateway for tank-logger and sensor telemetry."),
    ("vineyard gateway", "On-prem vineyard gateway for tank-logger and sensor telemetry."),
    ("azure ad", "Staff identity only — not where application records live."),
    ("synology", "On-prem NAS for lot photos and local records."),
    ("intel nuc", "Small on-prem host for the site application."),
    ("postgres", "Self-hosted relational store for application records."),
    ("postgresql", "Self-hosted relational store for application records."),
    ("rds", "Managed relational database for application records."),
    ("mysql", "Self-hosted relational store for application records."),
    ("aurora", "Managed relational database for application records."),
    ("dynamodb", "Managed key-value store for application records."),
    ("elasticache", "Managed in-memory cache that absorbs cellar-hand lookup bursts."),
    ("redis", "Caches cellar-hand lookups and burst reads so the primary store is not stampeded."),
    ("s3", "Object storage for application assets."),
    ("alb", "Distributes incoming HTTP traffic across app tasks."),
    ("load balancer", "Distributes incoming HTTP traffic across app tasks."),
    ("cognito", "Handles user authentication and authorization."),
    ("lambda", "Runs application handlers without managing servers."),
    ("fargate", "Runs container tasks without managing instances."),
    ("ecs", "Runs container tasks for the application."),
    ("route 53", "Routes user DNS to the public edge."),
    ("route53", "Routes user DNS to the public edge."),
    ("osirix", "On-prem DICOM PACS for clinic imaging studies."),
    ("pacs", "On-prem picture archive for imaging studies."),
    ("proxmox", "On-prem hypervisor host for clinic VMs."),
    ("cups", "LAN print spooler that keeps discharging through WAN blips."),
    ("brother", "LAN printer that must keep printing through a Starlink outage."),
    ("zebra", "Packing-line label printer on the LAN."),
    ("lorawan", "Site radio gateway for sensor telemetry."),
    ("rabbitmq", "On-prem message broker that buffers jobs through an outage."),
    ("scaleway", "Cheap EU cloud for the public archive and portal."),
    ("wasabi", "Object store for long-retention video archives."),
    ("hetzner", "Cheap EU VM for the public portal."),
    ("google workspace", "Existing identity and email for staff."),
    ("upload jobs", "Burst ingest queue in front of compute."),
    ("sqs", "Managed queue that absorbs burst so compute is not stampeded."),
    ("print", "Local print queue that survives a WAN outage."),
    ("queue", "Named work queue that absorbs burst and outage replay."),
    ("icecast", "Live audio stream for the studio mix."),
    ("api", "Handles application requests from clients."),
)


def role_description(name: str) -> str:
    key = _ARTICLE_NAME.sub("", (name or "").strip()).strip().lower()
    for needle, sentence in _ROLE_BY_NEEDLE:
        if needle in key:
            return sentence
    label = (name or "").strip() or "component"
    return f"{label} runs as a dedicated on-prem service for this site."


def is_generic_description(text: str, name: str = "") -> bool:
    raw = re.sub(r"\s+", " ", (text or "").strip())
    if not raw:
        return True
    if _LAZY_WORKLOAD.search(raw) or _SIZED_FOR_4K.search(raw):
        return True
    if _DEDICATED_NODE.search(raw) or _INFLATED_USERS.search(raw):
        return True
    if _COVERS_ROLE.search(raw) or _PLANT_SPECIFIC.search(raw):
        return True
    if _DEDICATED_CAPACITY_WHOLE.match(raw) or _RUNS_SITE_VM.match(raw):
        return True
    role, _config = split_role_and_config(raw)
    blob = (role or raw).strip().lower().rstrip(".")
    if blob in _GENERIC_WHOLE:
        return True
    if _RUNS_SITE_VM.match(blob):
        return True
    if _IN_THIS_ARCHITECTURE.match(blob):
        return True
    if _DEDICATED_CAPACITY_WHOLE.match(blob):
        return True
    if len(re.findall(r"[a-z0-9]+", blob)) <= 2:
        return True
    key = _ARTICLE_NAME.sub("", (name or "").strip()).strip().lower()
    if key and blob == f"{key} in this architecture":
        return True
    return False


def specific_item_description(name: str, scale: str = "") -> str:
    role = role_description(name)
    return with_capacity_clause(role, name, scale) or role


def rewrite_generic_item_descriptions(
    model: dict[str, Any] | None, scale: str = ""
) -> tuple[dict[str, Any], bool]:
    next_model = model or {}
    items = [item for item in (next_model.get("items") or []) if isinstance(item, dict)]
    if not items:
        return next_model, False
    changed = False
    used: set[str] = set()
    for item in items:
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        desc = str(item.get("description") or "").strip()
        if is_generic_description(desc, name):
            desc = specific_item_description(name, scale)
        elif scale and not covers_letter_scale(desc, scale):
            desc = with_capacity_clause(desc, name, scale) or specific_item_description(
                name, scale
            )
        elif not scale and not has_capacity_clause(desc):
            desc = with_capacity_clause(desc, name, scale) or desc
        key = desc.strip().lower()
        if key in used:
            desc = specific_item_description(name, scale)
            key = desc.strip().lower()
            if key in used:
                desc = with_capacity_clause(
                    f"{name} — {role_description(name).rstrip('.')}.",
                    name,
                    scale,
                )
                key = desc.strip().lower()
        used.add(key)
        if desc != str(item.get("description") or "").strip():
            item["description"] = desc
            changed = True
    return next_model, changed


def split_role_and_config(description: str) -> tuple[str, str]:
    """Split a description into role vs suggested-configuration clause."""
    text = re.sub(r"\s+", " ", (description or "").strip())
    if not text:
        return "", ""
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    if len(sentences) >= 2 and (
        has_capacity_clause(sentences[-1]) or _CONFIG_LEAD.search(sentences[-1])
    ):
        return " ".join(sentences[:-1]), sentences[-1]
    match = _CONFIG_LEAD.search(text)
    if match and match.start() > 0:
        role = text[: match.start()].strip().rstrip(",;")
        config = text[match.start() :].strip()
        if role:
            return role, config
    if has_capacity_clause(text) or _CONFIG_LEAD.search(text):
        return "", text
    return text, ""


def coerce_brief(raw: Any) -> ArchitectureBrief | None:
    if not isinstance(raw, dict):
        return None
    title = str(raw.get("title") or "").strip()
    if not title:
        return None
    placement = str(raw.get("placement") or "").strip().lower()
    if placement not in _PLACEMENTS:
        placement = infer_placement(title + " " + str(raw.get("summary") or ""))
    scale = str(raw.get("scale") or "").strip()
    summary = str(raw.get("summary") or "").strip()
    return {
        "title": title[:80],
        "summary": summary[:280],
        "placement": placement,
        "scale": scale[:80],
        "tradeoffs": _string_list(raw.get("tradeoffs"), limit=6),
        "zones": _string_list(raw.get("zones"), limit=6),
    }


def brief_from_option(
    option: ChoiceOption | dict[str, Any] | None,
    messages: list[Any] | None = None,
    existing: ArchitectureBrief | dict[str, Any] | None = None,
) -> ArchitectureBrief | None:
    if not isinstance(option, dict):
        return None
    title = str(option.get("title") or "").strip()
    if not title:
        return None
    prior = coerce_brief(existing)
    intake = architecture_brief(messages) if messages else ""
    placement = infer_placement(intake) or (prior.get("placement") if prior else "") or infer_placement(
        title + " " + str(option.get("summary") or "")
    )
    scale = (
        infer_scale_from_thread(messages)
        or infer_scale(intake)
        or (prior.get("scale") if prior else "")
        or infer_scale(str(option.get("summary") or ""))
    )
    return {
        "title": title[:80],
        "summary": str(option.get("summary") or "").strip()[:280],
        "placement": placement if placement in _PLACEMENTS else "",
        "scale": scale[:80],
        "tradeoffs": _string_list(option.get("tradeoffs"), limit=6),
        "zones": _string_list(option.get("zones"), limit=6),
    }


def emit_brief(brief: ArchitectureBrief | dict[str, Any] | None) -> None:
    payload = coerce_brief(brief)
    if not payload:
        return
    emit({"event": "brief", "brief": dict(payload)})


def coerce_client_options(
    raw: list[dict[str, Any]] | None,
    *,
    user_text: str = "",
    brief: ArchitectureBrief | dict[str, Any] | None = None,
) -> list[ChoiceOption]:
    if not raw:
        return []
    if is_wipe_gate(raw):
        return wipe_approval_options()
    if is_replace_gate(raw):
        return replace_approval_options(brief)
    if is_plan_gate(raw):
        return _coerce_plan_gate_options(raw)
    return parse_options({"options": raw}, user_text=user_text)


def plan_approval_options(
    todos: list[Todo] | None, *, replace: bool = False
) -> list[ChoiceOption]:
    copied: list[Todo] = []
    titles: list[str] = []
    for index, todo in enumerate(todos or [], start=1):
        title = _canonical_model_todo_title(todo.get("title"))
        if not title:
            continue
        copied.append(
            {
                "id": str(todo.get("id") or index),
                "title": title[:80],
                "status": todo.get("status") or "pending",
            }
        )
        titles.append(title[:80])
    return [
        {
            "id": "do-it-replace" if replace else "do-it",
            "key": 1,
            "title": PLAN_CONFIRM_TITLE,
            "summary": PLAN_PREVIEW_HINT,
            "tradeoffs": ["Wipes existing nodes"] if replace else [],
            "zones": [],
            "todos": copied,
        },
    ]


def plan_todos_from_options(options: list[ChoiceOption] | None) -> list[Todo]:
    for option in options or []:
        ident = str(option.get("id") or "")
        if ident in {"do-it", "do-it-replace"} or option.get("key") == 1:
            return [
                {
                    **todo,
                    "title": _canonical_model_todo_title(todo.get("title")),
                }
                for todo in parse_todos(option.get("todos") or [])
                if _canonical_model_todo_title(todo.get("title"))
            ]
    return []


def _coerce_plan_gate_options(raw: list[dict[str, Any]]) -> list[ChoiceOption]:
    return plan_approval_options(
        plan_todos_from_options(raw),  # type: ignore[arg-type]
        replace=is_replace_plan_gate(raw),  # type: ignore[arg-type]
    )


def replace_approval_options(
    brief: ArchitectureBrief | dict[str, Any] | None = None,
) -> list[ChoiceOption]:
    parsed = coerce_brief(brief)
    title = (parsed or {}).get("title") or ""
    summary = (parsed or {}).get("summary") or ""
    one = summary.split(".")[0].strip().rstrip(".")
    if title and one:
        keep = f"Keep the {title} ({one}) and edit in place."
        replace = f"Replace the {title}; you'll pick a new architecture next."
    elif title:
        keep = f"Keep the {title} and edit in place."
        replace = f"Replace the {title}; you'll pick a new architecture next."
    else:
        keep = "Keep this architecture and edit it in place."
        replace = "Replace this architecture; you'll pick a new one next."
    return [
        {
            "id": "keep-surgical",
            "key": 1,
            "title": "Update this board",
            "summary": keep,
            "tradeoffs": ["Prior nodes stay", "No full redraw"],
            "zones": [],
            "todos": [],
        },
        {
            "id": "replace-board",
            "key": 2,
            "title": "Replace with a new design",
            "summary": replace,
            "tradeoffs": ["Wipes existing nodes", "Fresh layout"],
            "zones": [],
            "todos": [],
        },
    ]


def wipe_approval_options() -> list[ChoiceOption]:
    return [
        {
            "id": "confirm-wipe",
            "key": 1,
            "title": "Confirm wipe",
            "summary": "Remove every item on this board this turn.",
            "tradeoffs": ["Empties the canvas"],
            "zones": [],
            "todos": [],
        },
        {
            "id": "keep-board",
            "key": 2,
            "title": "No",
            "summary": "Leave the current architecture in place.",
            "tradeoffs": ["Board unchanged"],
            "zones": [],
            "todos": [],
        },
    ]


def _todo_from_title(index: int, title: str) -> Todo | None:
    text = (title or "").strip()
    if not text:
        return None
    return {"id": str(index), "title": text[:80], "status": "pending"}


def is_lookup_todo_title(title: str) -> bool:
    text = (title or "").strip()
    return bool(_SEARCH_ICONS_TITLE.match(text) or _SEARCH_WEB_TITLE.match(text))


def lookup_todo_title(tool: str, query: str) -> str | None:
    q = re.sub(r"\s+", " ", (query or "").strip())
    if not q:
        return None
    if tool == "search_icons":
        return f"Search icons for {q}"[:80]
    if tool == "search_web":
        return f"Search the web for {q}"[:80]
    return None


_SEARCHING_ICONS_SUMMARY = re.compile(r"(?i)^searching icons for (.+)$")
_SEARCHING_WEB_SUMMARY = re.compile(r"(?i)^searching the web for (.+)$")


def lookup_query_from_tool(*, name: str, query: str = "", summary: str = "") -> str:
    q = re.sub(r"\s+", " ", (query or "").strip())
    if q:
        return q[:80]
    text = (summary or "").strip()
    if name == "search_icons":
        match = _SEARCHING_ICONS_SUMMARY.match(text)
        return match.group(1).strip()[:80] if match and match.group(1).strip() else ""
    if name == "search_web":
        match = _SEARCHING_WEB_SUMMARY.match(text)
        return match.group(1).strip()[:80] if match and match.group(1).strip() else ""
    return ""


def lookup_calls_from_messages(messages: list[Any] | None) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for message in messages or []:
        calls: Any = None
        if isinstance(message, dict):
            calls = message.get("tool_calls")
            extra = message.get("additional_kwargs")
            if not calls and isinstance(extra, dict):
                calls = extra.get("tool_calls")
        else:
            calls = getattr(message, "tool_calls", None)
            if not calls:
                extra = getattr(message, "additional_kwargs", None)
                if isinstance(extra, dict):
                    calls = extra.get("tool_calls")
        for call in calls or []:
            if isinstance(call, dict):
                name = str(call.get("name") or "")
                args = call.get("args") or call.get("arguments") or {}
            else:
                name = str(getattr(call, "name", "") or "")
                args = getattr(call, "args", None) or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except (json.JSONDecodeError, TypeError, ValueError):
                    args = {}
            if not isinstance(args, dict):
                args = {}
            query = str(args.get("query") or "").strip()
            if name in {"search_icons", "search_web"} and query:
                key = (name, query.lower())
                if key in seen:
                    continue
                seen.add(key)
                found.append((name, query))
    return found


def upsert_lookup_todo(
    todos: list[Todo] | None,
    *,
    tool: str,
    query: str,
    status: str = "in_progress",
) -> list[Todo]:
    title = lookup_todo_title(tool, query)
    next_todos: list[Todo] = []
    for todo in todos or []:
        next_todos.append(
            {
                "id": str(todo.get("id") or ""),
                "title": str(todo.get("title") or ""),
                "status": todo.get("status") or "pending",
            }
        )
    if not title:
        return next_todos
    key = title.strip().lower()
    found = False
    for todo in next_todos:
        if (todo.get("title") or "").strip().lower() == key:
            todo["title"] = title
            todo["status"] = status  # type: ignore[typeddict-item]
            found = True
        elif status == "in_progress" and todo.get("status") == "in_progress":
            todo["status"] = "pending"
    if found:
        return next_todos
    if len(next_todos) >= MAX_TODOS:
        return next_todos
    insert_at = 0
    for index, todo in enumerate(next_todos):
        if is_lookup_todo_title(todo.get("title") or ""):
            insert_at = index + 1
            continue
        insert_at = index
        break
    used = {str(todo.get("id") or "") for todo in next_todos}
    ident = 1
    while str(ident) in used:
        ident += 1
    next_todos.insert(
        insert_at,
        {"id": str(ident), "title": title, "status": status},  # type: ignore[typeddict-item]
    )
    return next_todos


def _board_edit_todo(index: int, title: str) -> Todo | None:
    todo = _todo_from_title(index, title)
    if todo is None:
        return None
    text = todo["title"]
    if is_lookup_todo_title(text):
        return todo
    if _IN_FRONT.search(text):
        return None
    if _ADD_TITLE.match(text) or _CONNECT_TITLE.match(text):
        return todo
    if re.match(r"(?i)^(move|remove|delete|rename|update)\b", text):
        return todo
    return None


_CALL_IT = re.compile(
    r"(?i)call(?:ed)?\s+it\s+[—\-:]*\s*"
    r"([A-Za-z][\w]*(?:\s+[A-Za-z][\w]*){0,5})"
)
_NAMED_AS = re.compile(
    r"(?i)\bnamed\s+[—\-:]*\s*"
    r"([A-Za-z][\w]*(?:\s+[A-Za-z][\w]*){0,5})"
)


def _component_name(raw: str) -> str:
    text = (raw or "").strip().strip(".!?")
    text = re.sub(
        r"(?i)\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+(?:\.\d+)?$",
        "",
        text,
    ).strip()
    text = re.sub(r"(?i)^(an?|the)\s+", "", text).strip()
    key = re.sub(r"\s+", " ", text.lower())
    if key in _NAME_ALIASES:
        return _NAME_ALIASES[key]
    if not text:
        return ""
    words = text.split()
    if len(words) > 6:
        text = " ".join(words[:6])
    parts: list[str] = []
    for part in text.split():
        lower = part.lower()
        if lower in {"cdn", "alb", "api", "rds", "s3", "ecs", "eks", "bff", "sqs"}:
            parts.append(part.upper())
        else:
            parts.append(part.capitalize())
    return " ".join(parts)[:40]


def _named_from_letter(text: str) -> str:
    match = _CALL_IT.search(text or "") or _NAMED_AS.search(text or "")
    if not match:
        return ""
    raw = match.group(1).strip().strip(".,;:—-")
    key = re.sub(r"\s+", " ", raw.lower())
    if key in _NAME_ALIASES:
        return _NAME_ALIASES[key]
    return raw[:40]


def _named_components_from_prose(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    blob = text or ""
    for pattern, name in _NAMED_COMPONENT_SPECS:
        if re.search(rf"(?i)\b{pattern}\b", blob):
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(name)
    return found


def _surgical_todos(user_text: str) -> list[Todo]:
    text = (user_text or "").strip()
    named = _named_from_letter(text)
    if named:
        return [{"id": "1", "title": f"Add {named} at 0,0", "status": "pending"}]
    prose_names = _named_components_from_prose(text)
    if prose_names and not _SURGICAL_START.match(text):
        todos: list[Todo] = []
        for index, name in enumerate(prose_names):
            x = 8 if index == 0 else 8
            y = 4 - index * 4
            todos.append(
                {
                    "id": str(index + 1),
                    "title": f"Add {name} at {x},{y}",
                    "status": "pending",
                }
            )
        if len(todos) >= 2:
            todos.append(
                {
                    "id": str(len(todos) + 1),
                    "title": f"Connect {prose_names[0]} to {prose_names[1]}",
                    "status": "pending",
                }
            )
        return todos
    rename_match = _SURGICAL_RENAME.match(text)
    if rename_match:
        old = _component_name(rename_match.group(1))
        new = _component_name(rename_match.group(2))
        if old and new:
            return [{"id": "1", "title": f"Rename {old} to {new}", "status": "pending"}]
    connect_match = _SURGICAL_CONNECT.match(text)
    if connect_match:
        left = _component_name(connect_match.group(1))
        right = _component_name(connect_match.group(2))
        if left and right:
            return [{"id": "1", "title": f"Connect {left} to {right}", "status": "pending"}]
    front_match = _SURGICAL_FRONT.match(text)
    if front_match:
        added = _component_name(front_match.group(1))
        target = _component_name(front_match.group(2))
        if added and target:
            return [
                {"id": "1", "title": f"Add {added} at -4,4", "status": "pending"},
                {"id": "2", "title": f"Connect {added} to {target}", "status": "pending"},
            ]
    add_match = _SURGICAL_ADD.match(text)
    if add_match:
        added = _component_name(add_match.group(1))
        if added:
            return [{"id": "1", "title": f"Add {added} at 0,0", "status": "pending"}]
    lower = text.lower()
    for needle, name in (
        ("cloudfront", "CloudFront CDN"),
        ("cdn", "CloudFront CDN"),
        ("redis", "Redis"),
        ("postgres", "Postgres"),
        ("rds", "RDS"),
        ("alb", "ALB"),
    ):
        if re.search(rf"\b{re.escape(needle)}\b", lower):
            return [{"id": "1", "title": f"Add {name} at 0,0", "status": "pending"}]
    return []


_GENERIC_ADD_NAMES = frozenset(
    {
        "service",
        "a service",
        "the service",
        "component",
        "a component",
        "the component",
        "server",
        "a server",
        "box",
        "a box",
    }
)


def _retarget_generic_add(title: str, user_text: str) -> str:
    match = _ADD_TITLE.match((title or "").strip())
    if not match:
        return title
    raw_name = match.group(1).strip()
    key = re.sub(r"(?i)^(an?|the)\s+", "", raw_name).strip().lower()
    if key not in _GENERIC_ADD_NAMES:
        return title
    named = _named_from_letter(user_text)
    if not named:
        return title
    coords = re.search(
        r"(?i)\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+(?:\.\d+)?\s*$",
        title,
    )
    if coords:
        return f"Add {named}{coords.group(0)}"
    return f"Add {named} at 0,0"


def _norm_component_name(name: str) -> str:
    return re.sub(r"(?i)^(an?|the)\s+", "", (name or "").strip()).strip().lower()


def _board_name_set(diagram: dict[str, Any] | None) -> set[str]:
    names: set[str] = set()
    for item in (diagram or {}).get("items") or []:
        name = _norm_component_name(str(item.get("name") or ""))
        if name:
            names.add(name)
    return names


def _pending_add_names(todos: list[Todo] | None) -> set[str]:
    names: set[str] = set()
    for todo in todos or []:
        match = _ADD_TITLE.match((todo.get("title") or "").strip())
        if match and match.group(1).strip():
            names.add(_norm_component_name(match.group(1)))
    return names


def _name_known(needle: str, board: set[str], pending: set[str]) -> bool:
    want = _norm_component_name(needle)
    if not want:
        return False
    pool = board | pending
    if want in pool:
        return True
    for have in pool:
        if want == have or want in have or have in want:
            return True
    return False


_CONNECT_PAIR = re.compile(r"(?i)^connect\s+(.+?)\s+to\s+(.+)$")
_MOVE_ANY = re.compile(r"(?i)^move\s+(?:an?\s+|the\s+)?(.+?)\s+to\s+")
def connect_title_names(title: str) -> tuple[str, str] | None:
    match = _CONNECT_PAIR.match((title or "").strip())
    if not match:
        return None
    return match.group(1).strip(), match.group(2).strip()


def parse_add_todo(title: str) -> tuple[str, float | None, float | None] | None:
    """Parse an Add todo, including optional coordinates and terminal punctuation."""
    match = _ADD_TITLE.match((title or "").strip())
    if not match:
        return None
    name = match.group(1).strip()
    if not name:
        return None
    if match.group(2) is None or match.group(3) is None:
        return name, None, None
    return name, float(match.group(2)), float(match.group(3))


_EXPLICIT_TILE = re.compile(
    r"(?i)([A-Za-z][A-Za-z0-9 /+._-]{0,60}?)\s+at\s+"
    r"([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)"
)
_EXPLICIT_NAME_PREFIX = re.compile(
    r"(?i)\b(?:add|place|put|use|with|plus|and|then|keep)\b"
)
_EXPLICIT_CONNECT = re.compile(
    r"(?i)\bconnect\s+(?:an?\s+|the\s+)?(.+?)\s+to\s+"
    r"(?:an?\s+|the\s+)?(.+?)(?=\s+and\s+connect\b|[.;\n]|$)"
)
_EXPLICIT_USE_CLAUSE = re.compile(
    r"(?is)\b(?:revise|change|correct)\b.{0,96}?\bto\s+use\s+(.+?)\s+with\b"
)
_EXPLICIT_COMPONENT_SPECS: tuple[tuple[str, str], ...] = (
    (r"\bapi\s+gateway\b", "API Gateway"),
    (r"\blambda\b", "Lambda"),
    (r"\bapp\s+runner\b", "App Runner"),
    (r"\belastic\s+beanstalk\b", "Elastic Beanstalk"),
    (r"\becs(?:\s+fargate)?\b", "ECS Fargate"),
    (r"\bec2(?:\s+auto\s+scaling(?:\s+group)?)?\b", "EC2 Auto Scaling Group"),
)
_REPLACEABLE_COMPUTE = re.compile(
    r"(?i)\b(?:api\s+gateway|lambda|app\s+runner|elastic\s+beanstalk|"
    r"ecs(?:\s+fargate)?|ec2(?:\s+auto\s+scaling(?:\s+group)?)?)\b"
)
_EXPLICIT_REMOVE_BEFORE = re.compile(
    r"(?i)\b(?:remove|removing|replace|replacing|delete|drop)\s+"
    r"(?:(?:the|our|my|this|that|current|old|original|previous|existing)\s+){0,3}$"
)


def _literal_component_name(raw: str) -> str:
    text = re.sub(r"\s+", " ", (raw or "").strip().strip(" ,:;.!?"))
    text = re.sub(r"(?i)^(?:an?|the)\s+", "", text).strip()
    return text[:40]


def _same_component_name(left: str, right: str) -> bool:
    one = _norm_component_name(left)
    two = _norm_component_name(right)
    return bool(one and two and (one == two or one in two or two in one))


def _component_name_score(left: str, right: str) -> int:
    one = _norm_component_name(left)
    two = _norm_component_name(right)
    if not one or not two:
        return 0
    if one == two:
        return 2
    return 1 if one in two or two in one else 0


def _unique_best_index(scores: list[tuple[int, int]]) -> int | None:
    if not scores:
        return None
    best = max(score for score, _ in scores)
    winners = [index for score, index in scores if score == best and score > 0]
    return winners[0] if len(winners) == 1 else None


def _connector_match_score(
    pair: tuple[str, str], left: str, right: str
) -> int:
    forward = (
        _component_name_score(pair[0], left),
        _component_name_score(pair[1], right),
    )
    reverse = (
        _component_name_score(pair[0], right),
        _component_name_score(pair[1], left),
    )
    scores = [sum(values) for values in (forward, reverse) if all(values)]
    return max(scores, default=0)


def _explicit_plan_facts(user_text: str) -> tuple[list[tuple[str, float, float]], list[tuple[str, str]]]:
    text = user_text or ""
    adds: list[tuple[str, float, float]] = []
    for match in _EXPLICIT_TILE.finditer(text):
        raw_name = _EXPLICIT_NAME_PREFIX.split(match.group(1))[-1]
        name = _literal_component_name(raw_name)
        if name:
            adds.append((name, float(match.group(2)), float(match.group(3))))
    connects: list[tuple[str, str]] = []
    for match in _EXPLICIT_CONNECT.finditer(text):
        left = _literal_component_name(match.group(1))
        right = _literal_component_name(match.group(2))
        if left and right:
            connects.append((left, right))
    return adds, connects


def _explicit_replacement_components(user_text: str) -> list[str]:
    match = _EXPLICIT_USE_CLAUSE.search(user_text or "")
    if not match:
        return []
    clause = match.group(1)
    matches: list[tuple[int, str]] = []
    for pattern, name in _EXPLICIT_COMPONENT_SPECS:
        found = re.search(pattern, clause, re.IGNORECASE)
        if found:
            matches.append((found.start(), name))
    return [name for _, name in sorted(matches)]


def _explicit_removed_components(user_text: str) -> set[str]:
    """Return compute components explicitly removed anywhere in the correction."""
    text = user_text or ""
    removed: set[str] = set()
    for pattern, name in _EXPLICIT_COMPONENT_SPECS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            before = text[max(0, match.start() - 48) : match.start()]
            if _EXPLICIT_REMOVE_BEFORE.search(before):
                removed.add(name)
                break
    return removed


def _explicit_kept_components(user_text: str) -> list[str]:
    """Return compute components the correction explicitly says to preserve."""
    text = user_text or ""
    removed = _explicit_removed_components(text)
    kept: list[tuple[int, str]] = []
    for pattern, name in _EXPLICIT_COMPONENT_SPECS:
        if name in removed:
            continue
        for match in re.finditer(pattern, text, re.IGNORECASE):
            before = text[max(0, match.start() - 48) : match.start()]
            after = text[match.end() : match.end() + 32]
            remove_before = _EXPLICIT_REMOVE_BEFORE.search(before)
            keep_before = re.search(
                r"(?i)\b(?:keep|kept|leave|preserve|retain)\s+(?:the\s+)?"
                r"(?:existing\s+)?$",
                before,
            )
            keep_after = re.search(
                r"(?i)^\s*(?:unchanged|as[- ]is|in\s+place|preserved)\b",
                after,
            )
            keeps_property = re.search(r"^\s*['’]s\b", after)
            if not remove_before and not keeps_property and (keep_before or keep_after):
                kept.append((match.start(), name))
                break
    return [name for _, name in sorted(kept)]


def reconcile_explicit_plan_facts(
    todos: list[Todo] | None, user_text: str
) -> list[Todo]:
    """Make explicit user names, coordinates, and edge directions authoritative."""
    out = [dict(todo) for todo in todos or []]
    replacement_components = _explicit_replacement_components(user_text)
    if replacement_components:
        kept_components = _explicit_kept_components(user_text)
        stale_compute = {
            _norm_component_name(parsed[0])
            for todo in out
            if (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
            and _REPLACEABLE_COMPUTE.search(parsed[0])
            and not any(
                _same_component_name(parsed[0], replacement)
                for replacement in replacement_components
            )
            and not any(
                _same_component_name(parsed[0], kept)
                for kept in kept_components
            )
        }

        def stale(todo: Todo) -> bool:
            title = str(todo.get("title") or "")
            parsed = parse_add_todo(title)
            if parsed and _norm_component_name(parsed[0]) in stale_compute:
                return True
            pair = connect_title_names(title)
            return bool(
                pair
                and (
                    _norm_component_name(pair[0]) in stale_compute
                    or _norm_component_name(pair[1]) in stale_compute
                )
            )

        out = [todo for todo in out if not stale(todo)]
    adds, connects = _explicit_plan_facts(user_text)
    for name, x, y in adds:
        replacement = f"Add {name} at {x:g},{y:g}"
        found = _unique_best_index(
            [
                (_component_name_score(parsed[0], name), index)
                for index, todo in enumerate(out)
                if (parsed := parse_add_todo(str(todo.get("title") or "")))
            ]
        )
        if found is not None:
            out[found] = {**out[found], "title": replacement}
        elif len(out) < MAX_TODOS:
            connector_index = next(
                (
                    index
                    for index, todo in enumerate(out)
                    if connect_title_names(str(todo.get("title") or "")) is not None
                ),
                len(out),
            )
            out.insert(
                connector_index,
                {"id": str(len(out) + 1), "title": replacement, "status": "pending"},
            )
    for name in replacement_components:
        if any(
            _same_component_name(parsed[0], name)
            for todo in out
            if (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
        ):
            continue
        connector_index = next(
            (
                index
                for index, todo in enumerate(out)
                if connect_title_names(str(todo.get("title") or "")) is not None
            ),
            len(out),
        )
        out.insert(
            connector_index,
            {"id": str(len(out) + 1), "title": f"Add {name}", "status": "pending"},
        )
    if len(replacement_components) >= 2:
        implied = f"Connect {replacement_components[0]} to {replacement_components[1]}"
        if not any(
            str(todo.get("title") or "").strip().lower() == implied.lower()
            for todo in out
        ) and len(out) < MAX_TODOS:
            out.append(
                {"id": str(len(out) + 1), "title": implied, "status": "pending"}
            )
    for left, right in connects:
        replacement = f"Connect {left} to {right}"
        found = _unique_best_index(
            [
                (
                    _connector_match_score(pair, left, right),
                    index,
                )
                for index, todo in enumerate(out)
                if (pair := connect_title_names(str(todo.get("title") or "")))
            ]
        )
        if found is not None:
            out[found] = {**out[found], "title": replacement}
        elif len(out) < MAX_TODOS:
            out.append(
                {"id": str(len(out) + 1), "title": replacement, "status": "pending"}
            )
    return out[:MAX_TODOS]


def trust_zone_labels_for_plan(
    todos: list[Todo] | None,
    *,
    brief: dict[str, Any] | None = None,
    option_zones: list[str] | None = None,
) -> list[str]:
    """Return the canonical implicit zones genuinely required by an approved plan."""
    brief_zones = list(brief.get("zones") or []) if isinstance(brief, dict) else []
    for candidate in (option_zones, brief_zones):
        explicit = diagram_ops.canonical_zone_labels(candidate)
        if len(explicit) >= 2:
            return explicit
    planned_adds = {
        parsed[0].casefold()
        for todo in todos or []
        if (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
    }
    if len(planned_adds) >= 4:
        return ["Public edge", "Data"]
    return []


def is_impossible_board_todo(
    title: str,
    diagram: dict[str, Any] | None,
    todos: list[Todo] | None = None,
) -> bool:
    board = _board_name_set(diagram)
    pending = _pending_add_names(todos)
    if not board and not pending:
        return False
    pair = connect_title_names(title)
    if pair:
        return not _name_known(pair[0], board, pending) or not _name_known(
            pair[1], board, pending
        )
    move = _MOVE_ANY.match((title or "").strip())
    if move:
        return not _name_known(move.group(1), board, pending)
    return False


def _planned_item_tile(
    diagram: dict[str, Any], name: str
) -> tuple[float, float] | None:
    item_id = next(
        (
            str(item.get("id") or "")
            for item in diagram.get("items") or []
            if str(item.get("name") or "").strip().lower() == name.strip().lower()
        ),
        "",
    )
    if not item_id:
        return None
    view = (diagram.get("views") or [{}])[0]
    for view_item in view.get("items") or []:
        if str(view_item.get("id") or "") != item_id:
            continue
        tile = view_item.get("tile") or {}
        try:
            return float(tile.get("x")), float(tile.get("y"))
        except (TypeError, ValueError):
            return None
    return None


def preflight_plan_layout(
    todos: list[Todo] | None,
    diagram: dict[str, Any] | None,
    *,
    replace: bool = False,
    user_text: str = "",
) -> list[Todo]:
    """Resolve Add coordinates with the same spacing rules used by execution."""
    if replace:
        planned = diagram_ops.empty_model()
    else:
        try:
            planned = diagram_ops.coerce_diagram(diagram)
        except (ValueError, TypeError, KeyError, IndexError):
            if (diagram or {}).get("items"):
                return [dict(todo) for todo in todos or []]
            planned = diagram_ops.empty_model()
    out: list[Todo] = []
    slot = 0
    known = {
        str(item.get("name") or "").strip().lower()
        for item in planned.get("items") or []
        if str(item.get("name") or "").strip()
    }
    explicit_adds, _ = _explicit_plan_facts(user_text)
    planned_names = {
        _norm_component_name(parsed[0])
        for todo in todos or []
        if (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
    }
    reserved: dict[str, tuple[str, float, float]] = {}
    for name, x, y in explicit_adds:
        if _norm_component_name(name) not in planned_names:
            continue
        try:
            planned, _ = diagram_ops.add_item(
                planned,
                name,
                "server",
                "Explicit user position reserved during layout preflight.",
                x,
                y,
            )
        except (ValueError, TypeError, KeyError, IndexError):
            continue
        actual = _planned_item_tile(planned, name)
        reserved[_norm_component_name(name)] = (
            name,
            actual[0] if actual is not None else x,
            actual[1] if actual is not None else y,
        )
    for todo in todos or []:
        next_todo: Todo = dict(todo)
        parsed = parse_add_todo(str(todo.get("title") or ""))
        if parsed is None:
            out.append(next_todo)
            continue
        name, x, y = parsed
        protected = reserved.get(_norm_component_name(name))
        if protected is not None:
            exact_name, exact_x, exact_y = protected
            next_todo["title"] = f"Add {exact_name} at {exact_x:g},{exact_y:g}"
            known.add(exact_name.lower())
            out.append(next_todo)
            continue
        if not name or name.lower() in known:
            out.append(next_todo)
            continue
        if x is None or y is None:
            x, y = -8 + slot * 4, 4 if slot % 2 == 0 else -4
            slot += 1
        try:
            planned, _ = diagram_ops.add_item(
                planned,
                name,
                "server",
                "Layout preflight only.",
                x,
                y,
            )
        except (ValueError, TypeError, KeyError, IndexError):
            out.append(next_todo)
            continue
        tile = _planned_item_tile(planned, name)
        if tile is not None:
            next_todo["title"] = f"Add {name} at {tile[0]:g},{tile[1]:g}"
        known.add(name.lower())
        out.append(next_todo)
    return out


def sanitize_todos(
    todos: list[Todo] | None,
    user_text: str,
    diagram: dict[str, Any] | None = None,
    known: list[Todo] | None = None,
) -> list[Todo]:
    user_dump = (user_text or "").strip()[:80]
    user_full = (user_text or "").strip()
    out: list[Todo] = []
    seen: set[str] = set()
    incoming = list(todos or [])
    name_source = list(known or []) + incoming

    def push(todo: Todo) -> None:
        cleaned = _board_edit_todo(len(out) + 1, todo.get("title") or "")
        if cleaned is None:
            return
        title = _retarget_generic_add(cleaned["title"], user_full)
        cleaned = {**cleaned, "title": title}
        key = title.strip().lower()
        if not title or key in seen or title == user_dump or title == user_full:
            return
        if diagram is not None and is_impossible_board_todo(title, diagram, name_source):
            return
        if len(out) >= MAX_TODOS:
            return
        cleaned["id"] = todo.get("id") or cleaned["id"]
        seen.add(key)
        out.append(cleaned)

    for todo in incoming:
        title = (todo.get("title") or "").strip()
        if not title:
            continue
        rewritten = _retarget_generic_add(title, user_full)
        if rewritten != title:
            push({**todo, "title": rewritten})
            continue
        if title == user_dump or title == user_full or _board_edit_todo(1, title) is None:
            for extra in fallback_todos(user_full or title):
                push(extra)
            continue
        push(todo)
    return reconcile_explicit_plan_facts(out, user_full)


_STORE_NAME = re.compile(r"(?i)\b(postgres|postgresql|rds|mysql|aurora|sql|db)\b")
_PRIMARY_STORE_NAME = re.compile(
    r"(?i)\b(?:postgres|postgresql|rds|mysql|aurora|sql|database|db|"
    r"dynamodb|mongodb|cosmos(?:\s+db)?|firestore)\b"
)
_REPLACE_PRIMARY_STORE = re.compile(
    r"(?i)\b(?:"
    r"replace|instead\s+of|switch|migrate|violat\w*|"
    r"(?:change|correct)\b.{0,80}\bto\s+use"
    r")\b"
)


def replaces_primary_store(user_text: str) -> bool:
    return bool(_REPLACE_PRIMARY_STORE.search(user_text or ""))


def merge_plan_todos(
    existing: list[Todo] | None,
    extra: list[Todo] | None,
    *,
    replace_conflicting_stores: bool = False,
) -> list[Todo]:
    out: list[Todo] = []
    seen: set[str] = set()

    replacement_stores = [
        parsed[0]
        for todo in extra or []
        if replace_conflicting_stores
        and (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
        and _PRIMARY_STORE_NAME.search(parsed[0])
        and "audit" not in parsed[0].lower()
    ]
    conflicting_stores = {
        _norm_component_name(parsed[0])
        for todo in existing or []
        if replacement_stores
        and (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
        and _PRIMARY_STORE_NAME.search(parsed[0])
        and not any(
            _norm_component_name(parsed[0]) == _norm_component_name(new)
            for new in replacement_stores
        )
    }

    def conflicts_with_replacement(todo: Todo) -> bool:
        title = str(todo.get("title") or "")
        parsed = parse_add_todo(title)
        if parsed and _norm_component_name(parsed[0]) in conflicting_stores:
            return True
        pair = connect_title_names(title)
        return bool(
            pair
            and (
                _norm_component_name(pair[0]) in conflicting_stores
                or _norm_component_name(pair[1]) in conflicting_stores
            )
        )

    def push(todo: Todo) -> None:
        title = (todo.get("title") or "").strip()
        key = title.lower()
        if not title or key in seen or len(out) >= MAX_TODOS:
            return
        seen.add(key)
        out.append(
            {
                "id": str(todo.get("id") or len(out) + 1),
                "title": title[:80],
                "status": todo.get("status") or "pending",
            }
        )

    for todo in existing or []:
        if not conflicts_with_replacement(todo):
            push(todo)
    existing_adds: list[str] = []
    for todo in out:
        match = _ADD_TITLE.match((todo.get("title") or "").strip())
        if match and match.group(1).strip():
            existing_adds.append(match.group(1).strip())
    for todo in extra or []:
        title = (todo.get("title") or "").strip()
        add_match = _ADD_TITLE.match(title)
        push(todo)
        if not add_match:
            continue
        new_name = add_match.group(1).strip()
        if not new_name or not existing_adds:
            if new_name:
                existing_adds.append(new_name)
            continue
        target = None
        for name in reversed(existing_adds):
            if _STORE_NAME.search(name):
                target = name
                break
        if target is None:
            target = existing_adds[-1]
        push(
            {
                "id": str(len(out) + 1),
                "title": f"Connect {new_name} to {target}",
                "status": "pending",
            }
        )
        existing_adds.append(new_name)
    return out


def plan_replaces_board(
    todos: list[Todo] | None, diagram: dict[str, Any] | None
) -> bool:
    items = (diagram or {}).get("items") or []
    if len(items) < 2:
        return False
    existing: set[str] = set()
    for item in items:
        name = re.sub(r"(?i)^(an?|the)\s+", "", str(item.get("name") or "").strip()).lower()
        if name:
            existing.add(name)
    adds: list[str] = []
    n_connect = 0
    for todo in todos or []:
        title = (todo.get("title") or "").strip()
        add_match = _ADD_TITLE.match(title)
        if add_match and add_match.group(1).strip():
            adds.append(
                re.sub(r"(?i)^(an?|the)\s+", "", add_match.group(1).strip()).lower()
            )
        elif _CONNECT_TITLE.match(title):
            n_connect += 1
    if len(adds) < 3 or n_connect < 2:
        return False

    def _hits(left: str, right: str) -> bool:
        return bool(left and right and (left == right or left in right or right in left))

    kept = sum(1 for have in existing if any(_hits(have, added) for added in adds))
    return kept <= 1


_PLACING_TWO = re.compile(r"(?i)^placing .+ and .+$")


def is_placing_two_adds(summary: str) -> bool:
    return bool(_PLACING_TWO.match((summary or "").strip()))


def execute_phase_summary(todos: list[Todo] | None) -> str:
    """Execute start label: current todo, never 'Placing A and B' from the first two Adds."""
    active: Todo | None = None
    for todo in todos or []:
        if todo.get("status") == "in_progress":
            active = todo
            break
    if active is None:
        for todo in todos or []:
            if (todo.get("status") or "pending") == "pending":
                active = todo
                break
    title = (active.get("title") if active else "") or ""
    title = title.strip()
    search_icons = _SEARCH_ICONS_TITLE.match(title)
    if search_icons and search_icons.group(1).strip():
        return f"Searching icons for {search_icons.group(1).strip()}"[:80]
    search_web = _SEARCH_WEB_TITLE.match(title)
    if search_web and search_web.group(1).strip():
        return f"Searching the web for {search_web.group(1).strip()}"[:80]
    match = _ADD_TITLE.match(title)
    if match:
        name = match.group(1).strip()
        if name:
            return f"Adding {name}"
    if _CONNECT_TITLE.match(title):
        return title[:80]
    if title:
        return title[:80]
    return "Working on your question"


_MODEL_WORD_THEN_NUM = re.compile(
    r"(?i)\b(about|around|at|for|from|your|with|option|to|sends?|retains?|"
    r"keeps?|keeping|serves?|steady|sustained|bursts?|the)(\d)"
)
_MODEL_LETTER_THEN_SCALE = re.compile(r"(?i)([a-z])(\d+\s*k\b)")
_CONNECT_ENDPOINT_COORD = re.compile(
    r"(?i)\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+(?:\.\d+)?\s*$"
)
_ADD_COORD_CHAIN = re.compile(
    r"(?i)^add\s+(.+?)\s+at\s+([-+]?\d+(?:\.\d+)?)\s*,\s*"
    r"([-+]?\d+(?:\.\d+)?)(?:\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*"
    r"[-+]?\d+(?:\.\d+)?)+\s*$"
)


def _readable_model_text(value: Any) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    text = _MODEL_WORD_THEN_NUM.sub(r"\1 \2", text)
    return _MODEL_LETTER_THEN_SCALE.sub(r"\1 \2", text)


def _canonical_model_todo_title(value: Any) -> str:
    title = _readable_model_text(value)
    add_chain = _ADD_COORD_CHAIN.match(title)
    if add_chain:
        return f"Add {add_chain.group(1).strip()} at {add_chain.group(2)},{add_chain.group(3)}"
    pair = connect_title_names(title)
    if pair is None:
        return title
    left = _CONNECT_ENDPOINT_COORD.sub("", pair[0]).strip()
    right = _CONNECT_ENDPOINT_COORD.sub("", pair[1]).strip()
    if not left or not right:
        return title
    return f"Connect {left} to {right}"


def _clip_model_text(value: Any, limit: int) -> str:
    text = _readable_model_text(value)
    if len(text) <= limit:
        return text
    clipped = text[: max(1, limit - 1)].rstrip()
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0].rstrip(" ,.;:-")
    return clipped + "…"


def _string_list(value: Any, *, limit: int = 6) -> list[str]:
    if isinstance(value, str):
        text = _readable_model_text(value)
        return [text] if text else []
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = _readable_model_text(item) if item is not None else ""
        if text:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def _option_todos(raw: Any, *, user_text: str, limit: int = MAX_TODOS) -> list[Todo]:
    parsed = parse_todos(raw, limit=limit)
    user_dump = (user_text or "").strip()[:80]
    out: list[Todo] = []
    for todo in parsed:
        title = _canonical_model_todo_title(todo.get("title"))
        if not title or title == user_dump:
            continue
        cleaned = _board_edit_todo(len(out) + 1, title)
        if cleaned is None:
            continue
        cleaned["id"] = todo.get("id") or cleaned["id"]
        out.append(cleaned)
    return out


def _placement_class(placement: str | None) -> str:
    key = (placement or "").strip().lower()
    if key in {"gcp", "azure", "on-prem", "none"}:
        return key
    return "aws"


_POSTGRES_REQUIREMENT = re.compile(r"(?i)\b(?:postgres|postgresql)\b")
_AUDIT_YEARS = re.compile(
    r"(?i)(?:\baudit\b.{0,48}?\b(\d+)\s*[- ]?years?\b|"
    r"\b(\d+)\s*[- ]?years?\b.{0,48}?\baudit\b)"
)
_RPS_BURST = re.compile(
    r"(?i)\b(\d[\d,]*)\s*(?:requests?\s+per\s+second|rps)\b"
    r".{0,64}?\bbursts?\s+(?:up\s+)?to\s+(\d[\d,]*)\b"
)
_ONE_AWS_EU_REGION = re.compile(
    r"(?i)\b(?:aws\s+in\s+one|one\s+aws)\s+eu\s+region\b"
)
_FALLBACK_STORE = re.compile(r"(?i)\b(?:dynamodb|rds)(?!\s+postgresql)\b")
_K8S_REFERENCE = re.compile(r"(?i)\b(?:kubernetes|k8s|eks|gke|aks)\b")


def _fallback_constraint_context(
    user_text: str, messages: list[Any] | None
) -> str:
    return "\n".join([*_user_texts(messages), user_text or ""])


def _constrain_fallback_option(
    option: ChoiceOption,
    *,
    placement: str,
    context: str,
) -> ChoiceOption:
    """Carry explicit hard requirements into deterministic proposal fallbacks."""
    copied: ChoiceOption = {
        **option,
        "tradeoffs": list(option.get("tradeoffs") or []),
        "zones": list(option.get("zones") or []),
        "todos": [dict(todo) for todo in option.get("todos") or []],
    }
    if placement != "aws":
        return copied

    needs_postgres = bool(_POSTGRES_REQUIREMENT.search(context))
    audit_match = _AUDIT_YEARS.search(context)
    rps_match = _RPS_BURST.search(context)
    one_eu_region = bool(_ONE_AWS_EU_REGION.search(context))
    audit_years = next(
        (group for group in (audit_match.groups() if audit_match else ()) if group),
        "",
    )

    def rewrite_store(text: str) -> str:
        if not needs_postgres:
            return text
        return _FALLBACK_STORE.sub("RDS PostgreSQL", text)

    def rewrite_description(text: str) -> str:
        rewritten = rewrite_store(text)
        if constraint_ban(context) & _K8S_TOKENS:
            rewritten = _K8S_REFERENCE.sub("cluster orchestration", rewritten)
        return rewritten

    copied["summary"] = rewrite_description(str(copied.get("summary") or ""))
    copied["tradeoffs"] = [
        rewrite_description(str(item)) for item in copied.get("tradeoffs") or []
    ]
    todos: list[Todo] = []
    for todo in copied.get("todos") or []:
        todos.append({**todo, "title": rewrite_store(str(todo.get("title") or ""))})

    source = ""
    if needs_postgres:
        for todo in todos:
            pair = connect_title_names(str(todo.get("title") or ""))
            if pair and _norm_component_name(pair[1]) == _norm_component_name(
                "RDS PostgreSQL"
            ):
                source = pair[0]
                break
    if audit_years and not any(
        "s3 glacier audit store" in str(todo.get("title") or "").lower()
        for todo in todos
    ):
        if not source:
            planned = [
                parsed[0]
                for todo in todos
                if (parsed := parse_add_todo(str(todo.get("title") or ""))) is not None
                and not _STORE_NAME.search(parsed[0])
            ]
            source = planned[-1] if planned else "Application"
        if len(todos) < MAX_TODOS:
            todos.append(
                {
                    "id": str(len(todos) + 1),
                    "title": "Add S3 Glacier Audit Store at 6,4",
                    "status": "pending",
                }
            )
        if len(todos) < MAX_TODOS:
            todos.append(
                {
                    "id": str(len(todos) + 1),
                    "title": f"Connect {source} to S3 Glacier Audit Store",
                    "status": "pending",
                }
            )
    copied["todos"] = todos

    constraints: list[str] = []
    if needs_postgres:
        constraints.append("PostgreSQL")
    if audit_years:
        constraints.append(f"{audit_years}-year audit retention")
    if rps_match:
        constraints.append(
            f"{rps_match.group(1)} RPS with bursts to {rps_match.group(2)} RPS"
        )
    if one_eu_region:
        constraints.append("one AWS EU region")
    if constraints:
        summary = str(copied.get("summary") or "").rstrip(". ")
        copied["summary"] = f"{summary}. Hard constraints: {'; '.join(constraints)}."
    return copied


def fallback_options(
    *,
    exclude: list[str] | None = None,
    placement: str = "",
    user_text: str = "",
    messages: list[Any] | None = None,
) -> list[ChoiceOption]:
    klass = _placement_class(placement)
    constraint_context = _fallback_constraint_context(user_text, messages)
    primary = [_canned_option(1, klass), _canned_option(2, klass), _canned_option(3, klass)]
    alt = [
        _alt_canned_option(1, klass),
        _alt_canned_option(2, klass),
        _alt_canned_option(3, klass),
    ]
    supplemental = [_supplemental_aws_option()] if klass == "aws" else []
    excluded = {title.strip().lower() for title in (exclude or []) if title and title.strip()}
    banned = constraint_ban_from_messages(messages, extra=user_text)
    picked: list[ChoiceOption] = []
    seen: set[str] = set()
    for option in primary + alt + supplemental:
        title = (option.get("title") or "").strip().lower()
        if not title or title in seen or title in excluded:
            continue
        if option_hits_ban(option, banned):
            continue
        seen.add(title)
        copied = _constrain_fallback_option(
            option,
            placement=klass,
            context=constraint_context,
        )
        copied["key"] = len(picked) + 1
        picked.append(copied)  # type: ignore[arg-type]
        if len(picked) == 3:
            return picked
    if picked:
        return picked
    return primary if not banned else []


def rejected_option_titles(
    messages: list[Any] | None = None,
    options: list[ChoiceOption] | None = None,
) -> list[str]:
    titles: list[str] = []
    seen: set[str] = set()

    def push(title: str) -> None:
        text = (title or "").strip()
        key = text.lower()
        if not text or key in seen:
            return
        seen.add(key)
        titles.append(text)

    for option in options or []:
        push(str(option.get("title") or ""))
    for item in _assistant_texts(messages):
        lowered = item.lower()
        if "pick a design" not in lowered and not _LISTING_LINE.search(item):
            continue
        for match in _LISTING_LINE.finditer(item):
            push(match.group(2))
    return titles


def _with_option_key(option: ChoiceOption, key: int) -> ChoiceOption:
    copied = dict(option)
    copied["key"] = key
    return copied  # type: ignore[return-value]


def _alt_canned_option(key: int, placement: str = "aws") -> ChoiceOption:
    klass = _placement_class(placement)
    if klass == "gcp":
        return _alt_gcp_option(key)
    if klass == "azure":
        return _alt_azure_option(key)
    if klass == "on-prem":
        return _alt_onprem_option(key)
    if klass == "none":
        return _alt_none_option(key)
    return _alt_aws_option(key)


def _alt_aws_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "event-driven-async",
            "key": 2,
            "title": "Event-driven async serverless",
            "summary": "S3 events and SQS feed Lambda workers, with DynamoDB for metadata and CloudFront at the edge.",
            "tradeoffs": [
                "Decoupled scale and low idle cost; harder tracing than a request/response API.",
                "Async by default; less fit if you need synchronous photo uploads.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
                {"id": "2", "title": "Add S3 at -4,4", "status": "pending"},
                {"id": "3", "title": "Add SQS at -4,0", "status": "pending"},
                {"id": "4", "title": "Add Lambda at 0,0", "status": "pending"},
                {"id": "5", "title": "Add DynamoDB at 6,-4", "status": "pending"},
                {"id": "6", "title": "Connect CloudFront to S3", "status": "pending"},
                {"id": "7", "title": "Connect S3 to SQS", "status": "pending"},
                {"id": "8", "title": "Connect SQS to Lambda", "status": "pending"},
                {"id": "9", "title": "Connect Lambda to DynamoDB", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "amplify-apprunner",
            "key": 3,
            "title": "Amplify plus App Runner rapid build",
            "summary": "Amplify hosts the web app, App Runner runs the API, and managed RDS plus S3 hold data.",
            "tradeoffs": [
                "Fastest path to a working stack; less control over networking than ECS/EKS.",
                "AWS-managed runtimes cut ops; scaling knobs are coarser.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Amplify at -4,0", "status": "pending"},
                {"id": "3", "title": "Add App Runner at 0,0", "status": "pending"},
                {"id": "4", "title": "Add S3 at -4,4", "status": "pending"},
                {"id": "5", "title": "Add RDS at 6,-4", "status": "pending"},
                {"id": "6", "title": "Connect CloudFront to Amplify", "status": "pending"},
                {"id": "7", "title": "Connect Amplify to App Runner", "status": "pending"},
                {"id": "8", "title": "Connect App Runner to RDS", "status": "pending"},
                {"id": "9", "title": "Connect App Runner to S3", "status": "pending"},
            ],
        }
    return {
        "id": "ec2-classic-rds",
        "key": 1,
        "title": "EC2 classic with RDS and ALB",
        "summary": "An ALB fronts EC2 app servers, with RDS and Redis in private subnets.",
        "tradeoffs": [
            "Familiar VMs and predictable cost; you patch and scale instances yourself.",
            "Weaker burst than Lambda; simpler than Kubernetes.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add ALB at -8,4", "status": "pending"},
            {"id": "2", "title": "Add EC2 App at 0,0", "status": "pending"},
            {"id": "3", "title": "Add RDS at 6,-4", "status": "pending"},
            {"id": "4", "title": "Add Redis at 2,-4", "status": "pending"},
            {"id": "5", "title": "Connect ALB to EC2 App", "status": "pending"},
            {"id": "6", "title": "Connect EC2 App to RDS", "status": "pending"},
            {"id": "7", "title": "Connect EC2 App to Redis", "status": "pending"},
        ],
    }


def _supplemental_aws_option() -> ChoiceOption:
    return {
        "id": "elastic-beanstalk-rds",
        "key": 1,
        "title": "Elastic Beanstalk with RDS",
        "summary": (
            "CloudFront and an ALB front an Elastic Beanstalk application, with RDS "
            "as the managed data store."
        ),
        "tradeoffs": [
            "A conventional deployment model with lower platform work than raw EC2.",
            "Less runtime control than ECS, but familiar scaling and rollback mechanics.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
            {"id": "2", "title": "Add ALB at -4,0", "status": "pending"},
            {"id": "3", "title": "Add Elastic Beanstalk at 0,0", "status": "pending"},
            {"id": "4", "title": "Add RDS at 6,-4", "status": "pending"},
            {"id": "5", "title": "Connect CloudFront to ALB", "status": "pending"},
            {"id": "6", "title": "Connect ALB to Elastic Beanstalk", "status": "pending"},
            {"id": "7", "title": "Connect Elastic Beanstalk to RDS", "status": "pending"},
        ],
    }


def _canned_option(key: int, placement: str = "aws") -> ChoiceOption:
    klass = _placement_class(placement)
    if klass == "gcp":
        return _gcp_option(key)
    if klass == "azure":
        return _azure_option(key)
    if klass == "on-prem":
        return _onprem_option(key)
    if klass == "none":
        return _none_option(key)
    return _aws_option(key)


def _none_option(key: int) -> ChoiceOption:
    if key == 2:
        return _with_option_key(_gcp_option(2), 2)
    if key == 3:
        return _with_option_key(_azure_option(1), 3)
    return _with_option_key(_aws_option(1), 1)


def _alt_none_option(key: int) -> ChoiceOption:
    if key == 2:
        return _with_option_key(_azure_option(2), 2)
    if key == 3:
        return _with_option_key(_gcp_option(1), 3)
    return _with_option_key(_aws_option(3), 1)


def _aws_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "containers-ecs",
            "key": 2,
            "title": "Containers on ECS",
            "summary": "Put the web app and API on ECS behind an ALB, with RDS and ElastiCache in private subnets.",
            "tradeoffs": [
                "Steady cost from always-on tasks; simpler than Kubernetes at this scale.",
                "You operate patching and autoscaling; less AWS lock-in than Lambda+DynamoDB.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add ALB at -8,4", "status": "pending"},
                {"id": "2", "title": "Add ECS Web at -4,0", "status": "pending"},
                {"id": "3", "title": "Add ECS API at 0,0", "status": "pending"},
                {"id": "4", "title": "Add RDS at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add ElastiCache at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect ALB to ECS Web", "status": "pending"},
                {"id": "7", "title": "Connect ECS Web to ECS API", "status": "pending"},
                {"id": "8", "title": "Connect ECS API to RDS", "status": "pending"},
                {"id": "9", "title": "Connect ECS API to ElastiCache", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "eks-kubernetes",
            "key": 3,
            "title": "Kubernetes on EKS",
            "summary": "Run workloads on EKS behind CloudFront and an ALB, with RDS and Redis as managed data stores.",
            "tradeoffs": [
                "Highest ops load (cluster upgrades, networking) and stronger scale headroom.",
                "Portable workloads; more moving parts than ECS or serverless.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
                {"id": "2", "title": "Add ALB at -4,4", "status": "pending"},
                {"id": "3", "title": "Add EKS at 0,0", "status": "pending"},
                {"id": "4", "title": "Add RDS at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add Redis at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect CloudFront to ALB", "status": "pending"},
                {"id": "7", "title": "Connect ALB to EKS", "status": "pending"},
                {"id": "8", "title": "Connect EKS to RDS", "status": "pending"},
                {"id": "9", "title": "Connect EKS to Redis", "status": "pending"},
            ],
        }
    return {
        "id": "serverless-aws",
        "key": 1,
        "title": "Serverless on AWS",
        "summary": "CloudFront and S3 at the edge, API Gateway and Lambda for the app, DynamoDB for data.",
        "tradeoffs": [
            "Low idle cost and little server ops; request pricing can spike with traffic.",
            "Tight AWS lock-in (Lambda, API Gateway, DynamoDB) versus containers.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
            {"id": "2", "title": "Add S3 at -4,4", "status": "pending"},
            {"id": "3", "title": "Add API Gateway at -4,0", "status": "pending"},
            {"id": "4", "title": "Add Lambda at 0,0", "status": "pending"},
            {"id": "5", "title": "Add DynamoDB at 6,-4", "status": "pending"},
            {"id": "6", "title": "Connect CloudFront to S3", "status": "pending"},
            {"id": "7", "title": "Connect CloudFront to API Gateway", "status": "pending"},
            {"id": "8", "title": "Connect API Gateway to Lambda", "status": "pending"},
            {"id": "9", "title": "Connect Lambda to DynamoDB", "status": "pending"},
        ],
    }


def parse_options(
    raw: Any,
    *,
    user_text: str = "",
    exclude: list[str] | None = None,
    placement: str = "",
    messages: list[Any] | None = None,
) -> list[ChoiceOption]:
    payload = raw
    if isinstance(raw, str):
        payload = extract_json(raw)
    items: list[Any] = []
    if isinstance(payload, dict):
        items = payload.get("options") or payload.get("choices") or []
    elif isinstance(payload, list):
        items = payload
    excluded = {title.strip().lower() for title in (exclude or []) if title and title.strip()}
    banned = constraint_ban_from_messages(messages, extra=user_text)
    canned = fallback_options(
        exclude=exclude, placement=placement, user_text=user_text, messages=messages
    )
    parsed: list[ChoiceOption] = []
    seen_titles: set[str] = set()
    for item in items:
        if len(parsed) >= 3:
            break
        if not isinstance(item, dict):
            continue
        title = _readable_model_text(item.get("title") or item.get("name"))
        if title and title.lower() in excluded:
            continue
        summary = _readable_model_text(
            item.get("summary") or item.get("description")
        )
        if option_hits_ban({"title": title, "summary": summary}, banned):
            continue
        tradeoffs = _string_list(item.get("tradeoffs") or item.get("trade_offs"), limit=6)
        zones = _string_list(item.get("zones") or item.get("trust_zones"), limit=6)
        todos = _option_todos(item.get("todos") or item.get("plan"), user_text=user_text)
        fallback = (
            canned[len(parsed)]
            if canned and len(parsed) < len(canned)
            else canned[-1]
            if canned
            else None
        )
        if not title:
            if not fallback:
                continue
            title = fallback["title"]
        if not summary:
            if not fallback:
                continue
            summary = fallback["summary"]
        if len(tradeoffs) < 2:
            if not fallback:
                continue
            tradeoffs = list(fallback["tradeoffs"])
        if len(zones) < 2:
            if not fallback:
                continue
            zones = list(fallback["zones"])
        if len(todos) < 2:
            if not fallback:
                continue
            todos = list(fallback["todos"])
        key = item.get("key")
        if key not in (1, 2, 3):
            key = len(parsed) + 1
        option_id = str(item.get("id") or (fallback["id"] if fallback else f"opt-{len(parsed)+1}"))
        title_key = title.strip().lower()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        parsed.append(
            {
                "id": option_id,
                "key": int(key),
                "title": _clip_model_text(title, 80),
                "summary": _clip_model_text(summary, 280),
                "tradeoffs": tradeoffs,
                "zones": zones,
                "todos": todos,
            }
        )
    for option in canned:
        if len(parsed) >= 3:
            break
        title = (option["title"] or "").strip().lower()
        if title in seen_titles:
            continue
        parsed.append(option)
        seen_titles.add(title)
    parsed = parsed[:3]
    for index, option in enumerate(parsed):
        option["key"] = index + 1
    return parsed


def option_by_choice(options: list[ChoiceOption], choice: int | None) -> ChoiceOption | None:
    if choice not in (1, 2, 3):
        return None
    for option in options:
        if option.get("key") == choice:
            return option
    if 1 <= choice <= len(options):
        return options[choice - 1]
    return None


def emit_todos(todos: list[Todo] | None) -> None:
    payload = [
        {
            "id": str(todo.get("id") or index + 1),
            "title": str(todo.get("title") or ""),
            "status": todo.get("status") or "pending",
        }
        for index, todo in enumerate(todos or [])
    ]
    emit({"event": "todos", "todos": payload})


def fallback_todos(user_text: str) -> list[Todo]:
    if is_non_board_request(user_text):
        return []
    if needs_architecture_choices(user_text, {"items": []}):
        return []
    text = (user_text or "").strip()
    if not text:
        return []
    surgical = _surgical_todos(text)
    if surgical and str(surgical[0].get("title") or "").lower().startswith("rename "):
        return surgical
    if _board_edit_todo(1, text) is not None:
        return [{"id": "1", "title": text[:80], "status": "pending"}]
    return surgical


_MOVE_TITLE = re.compile(
    r"(?i)^move\s+(?:an?\s+|the\s+)?(.+?)\s+to\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+"
)
_DECLUTTER_CONNECT = re.compile(
    r"(?i)^connect\s+(?:an?\s+|the\s+)?(.+?)\s+to\s+(?:an?\s+|the\s+)?(.+?)\s*[.!?]*$"
)


def _item_names_on_board(diagram: dict[str, Any] | None) -> list[str]:
    names: list[str] = []
    for item in (diagram or {}).get("items") or []:
        name = str(item.get("name") or "").strip()
        if name:
            names.append(name)
    return names


def _name_on_board(needle: str, names: list[str]) -> str | None:
    want = re.sub(r"(?i)^(an?|the)\s+", "", (needle or "").strip()).strip().lower()
    if not want:
        return None
    for name in names:
        lower = name.lower()
        if want == lower or want in lower or lower in want:
            return name
    return None


def fallback_declutter_todos(diagram: dict[str, Any] | None) -> list[Todo]:
    names = _item_names_on_board(diagram)
    if not names:
        return []
    todos: list[Todo] = []
    for index, name in enumerate(names):
        x = -8 + (index % 6) * 6
        y = 4 - (index // 6) * 6
        todos.append(
            {
                "id": str(len(todos) + 1),
                "title": f"Move {name} to {x},{y}",
                "status": "pending",
            }
        )
        if len(todos) >= MAX_TODOS:
            return todos
    id_to_name = {
        str(item.get("id")): str(item.get("name") or "").strip()
        for item in (diagram or {}).get("items") or []
        if item.get("id") and str(item.get("name") or "").strip()
    }
    seen: set[tuple[str, str]] = set()
    for view in (diagram or {}).get("views") or []:
        for connector in view.get("connectors") or []:
            ids: list[str] = []
            for anchor in connector.get("anchors") or []:
                ref = anchor.get("ref") or {}
                item_id = ref.get("item")
                if item_id:
                    ids.append(str(item_id))
            if len(ids) < 2:
                continue
            left = id_to_name.get(ids[0])
            right = id_to_name.get(ids[1])
            if not left or not right:
                continue
            key = tuple(sorted((left.lower(), right.lower())))
            if key in seen:
                continue
            seen.add(key)  # type: ignore[arg-type]
            todos.append(
                {
                    "id": str(len(todos) + 1),
                    "title": f"Connect {left} to {right}",
                    "status": "pending",
                }
            )
            if len(todos) >= MAX_TODOS:
                return todos
    return todos


def sanitize_declutter_todos(
    todos: list[Todo] | None, diagram: dict[str, Any] | None
) -> list[Todo]:
    names = _item_names_on_board(diagram)
    out: list[Todo] = []
    seen: set[str] = set()
    for todo in todos or []:
        title = (todo.get("title") or "").strip()
        if not title:
            continue
        move = _MOVE_TITLE.match(title)
        connect = _DECLUTTER_CONNECT.match(title)
        kept: Todo | None = None
        if move and _name_on_board(move.group(1), names):
            kept = _board_edit_todo(len(out) + 1, title)
        elif connect:
            left = _name_on_board(connect.group(1), names)
            right = _name_on_board(connect.group(2), names)
            if left and right:
                kept = _board_edit_todo(len(out) + 1, title)
        if kept is None:
            continue
        key = kept["title"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        kept["id"] = todo.get("id") or kept["id"]
        out.append(kept)
        if len(out) >= MAX_TODOS:
            break
    return out if out else fallback_declutter_todos(diagram)


def open_todos(todos: list[Todo] | None) -> list[Todo]:
    return [
        todo
        for todo in (todos or [])
        if todo.get("status") in ("pending", "in_progress", "failed")
    ]


def _gcp_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "gke-containers",
            "key": 2,
            "title": "Containers on GKE",
            "summary": "Put the web app and API on GKE behind a global load balancer, with Cloud SQL and Memorystore in private subnets.",
            "tradeoffs": [
                "Steady cost from always-on pods; more cluster ops than Cloud Run at this scale.",
                "Portable workloads; you operate node upgrades and networking.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Cloud Load Balancing at -8,4", "status": "pending"},
                {"id": "2", "title": "Add GKE Web at -4,0", "status": "pending"},
                {"id": "3", "title": "Add GKE API at 0,0", "status": "pending"},
                {"id": "4", "title": "Add Cloud SQL at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add Memorystore at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect Cloud Load Balancing to GKE Web", "status": "pending"},
                {"id": "7", "title": "Connect GKE Web to GKE API", "status": "pending"},
                {"id": "8", "title": "Connect GKE API to Cloud SQL", "status": "pending"},
                {"id": "9", "title": "Connect GKE API to Memorystore", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "gce-mig",
            "key": 3,
            "title": "Compute Engine managed group",
            "summary": "A global HTTPS load balancer fronts a Compute Engine MIG, with Cloud SQL and Memorystore for data.",
            "tradeoffs": [
                "Familiar VMs and predictable cost; you patch and scale instances yourself.",
                "Weaker burst than Cloud Run; simpler than GKE.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Cloud Load Balancing at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Compute Engine at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Cloud SQL at 6,-4", "status": "pending"},
                {"id": "4", "title": "Add Memorystore at 2,-4", "status": "pending"},
                {"id": "5", "title": "Connect Cloud Load Balancing to Compute Engine", "status": "pending"},
                {"id": "6", "title": "Connect Compute Engine to Cloud SQL", "status": "pending"},
                {"id": "7", "title": "Connect Compute Engine to Memorystore", "status": "pending"},
            ],
        }
    return {
        "id": "cloud-run-serverless",
        "key": 1,
        "title": "Serverless on Cloud Run",
        "summary": "Cloud CDN and Cloud Storage at the edge, Cloud Run for the app, Firestore for data.",
        "tradeoffs": [
            "Low idle cost and little server ops; request pricing can spike with traffic.",
            "Tight GCP lock-in versus a GKE cluster you can move.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Cloud CDN at -8,4", "status": "pending"},
            {"id": "2", "title": "Add Cloud Storage at -4,4", "status": "pending"},
            {"id": "3", "title": "Add API Gateway at -4,0", "status": "pending"},
            {"id": "4", "title": "Add Cloud Run at 0,0", "status": "pending"},
            {"id": "5", "title": "Add Firestore at 6,-4", "status": "pending"},
            {"id": "6", "title": "Connect Cloud CDN to Cloud Storage", "status": "pending"},
            {"id": "7", "title": "Connect Cloud CDN to API Gateway", "status": "pending"},
            {"id": "8", "title": "Connect API Gateway to Cloud Run", "status": "pending"},
            {"id": "9", "title": "Connect Cloud Run to Firestore", "status": "pending"},
        ],
    }


def _alt_gcp_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "pubsub-dataflow",
            "key": 2,
            "title": "Event-driven Pub/Sub and Dataflow",
            "summary": "Cloud Storage events and Pub/Sub feed Cloud Run workers, with Bigtable for metadata and Cloud CDN at the edge.",
            "tradeoffs": [
                "Decoupled scale and low idle cost; harder tracing than a request/response API.",
                "Async by default; less fit if you need synchronous uploads.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Cloud CDN at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Cloud Storage at -4,4", "status": "pending"},
                {"id": "3", "title": "Add Pub/Sub at -4,0", "status": "pending"},
                {"id": "4", "title": "Add Cloud Run at 0,0", "status": "pending"},
                {"id": "5", "title": "Add Bigtable at 6,-4", "status": "pending"},
                {"id": "6", "title": "Connect Cloud CDN to Cloud Storage", "status": "pending"},
                {"id": "7", "title": "Connect Cloud Storage to Pub/Sub", "status": "pending"},
                {"id": "8", "title": "Connect Pub/Sub to Cloud Run", "status": "pending"},
                {"id": "9", "title": "Connect Cloud Run to Bigtable", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "app-engine-sql",
            "key": 3,
            "title": "App Engine plus Cloud SQL",
            "summary": "App Engine hosts the web app and API, Cloud SQL and Cloud Storage hold data, Cloud CDN at the edge.",
            "tradeoffs": [
                "Fastest path to a working GCP stack; less control over networking than GKE.",
                "Managed runtimes cut ops; scaling knobs are coarser.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Cloud CDN at -8,4", "status": "pending"},
                {"id": "2", "title": "Add App Engine at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Cloud Storage at -4,4", "status": "pending"},
                {"id": "4", "title": "Add Cloud SQL at 6,-4", "status": "pending"},
                {"id": "5", "title": "Connect Cloud CDN to App Engine", "status": "pending"},
                {"id": "6", "title": "Connect App Engine to Cloud SQL", "status": "pending"},
                {"id": "7", "title": "Connect App Engine to Cloud Storage", "status": "pending"},
            ],
        }
    return {
        "id": "cloud-functions-firestore",
        "key": 1,
        "title": "Cloud Functions plus Firestore",
        "summary": "Cloud Functions handle the API, Firestore holds documents, Cloud Storage and Cloud CDN serve the front end.",
        "tradeoffs": [
            "Lowest ops and idle cost; cold starts and vendor lock-in versus Cloud Run.",
            "Fits bursty APIs; weaker for long-lived websocket work.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Cloud CDN at -8,4", "status": "pending"},
            {"id": "2", "title": "Add Cloud Storage at -4,4", "status": "pending"},
            {"id": "3", "title": "Add Cloud Functions at 0,0", "status": "pending"},
            {"id": "4", "title": "Add Firestore at 6,-4", "status": "pending"},
            {"id": "5", "title": "Connect Cloud CDN to Cloud Storage", "status": "pending"},
            {"id": "6", "title": "Connect Cloud CDN to Cloud Functions", "status": "pending"},
            {"id": "7", "title": "Connect Cloud Functions to Firestore", "status": "pending"},
        ],
    }


def _azure_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "aks-containers",
            "key": 2,
            "title": "Containers on AKS",
            "summary": "Put the web app and API on AKS behind Azure Front Door and an Azure Load Balancer, with Azure SQL and Redis.",
            "tradeoffs": [
                "Steady cost from always-on pods; more cluster ops than Container Apps.",
                "Portable workloads; you operate node upgrades and networking.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Azure Front Door at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Azure Load Balancer at -4,4", "status": "pending"},
                {"id": "3", "title": "Add AKS at 0,0", "status": "pending"},
                {"id": "4", "title": "Add Azure SQL at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add Azure Redis at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect Azure Front Door to Azure Load Balancer", "status": "pending"},
                {"id": "7", "title": "Connect Azure Load Balancer to AKS", "status": "pending"},
                {"id": "8", "title": "Connect AKS to Azure SQL", "status": "pending"},
                {"id": "9", "title": "Connect AKS to Azure Redis", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "container-apps",
            "key": 3,
            "title": "Azure Container Apps",
            "summary": "Azure Front Door fronts Container Apps for the web and API, with Azure SQL and Blob Storage for data.",
            "tradeoffs": [
                "Less cluster ops than AKS; scale-to-zero is easier.",
                "Fewer networking knobs than a full AKS cluster.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Azure Front Door at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Container Apps at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Blob Storage at -4,4", "status": "pending"},
                {"id": "4", "title": "Add Azure SQL at 6,-4", "status": "pending"},
                {"id": "5", "title": "Connect Azure Front Door to Container Apps", "status": "pending"},
                {"id": "6", "title": "Connect Container Apps to Azure SQL", "status": "pending"},
                {"id": "7", "title": "Connect Container Apps to Blob Storage", "status": "pending"},
            ],
        }
    return {
        "id": "azure-functions-serverless",
        "key": 1,
        "title": "Serverless on Azure Functions",
        "summary": "Azure Front Door and Blob Storage at the edge, API Management and Functions for the app, Cosmos DB for data.",
        "tradeoffs": [
            "Low idle cost and little server ops; request pricing can spike with traffic.",
            "Tight Azure lock-in versus containers you can move.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Azure Front Door at -8,4", "status": "pending"},
            {"id": "2", "title": "Add Blob Storage at -4,4", "status": "pending"},
            {"id": "3", "title": "Add API Management at -4,0", "status": "pending"},
            {"id": "4", "title": "Add Azure Functions at 0,0", "status": "pending"},
            {"id": "5", "title": "Add Cosmos DB at 6,-4", "status": "pending"},
            {"id": "6", "title": "Connect Azure Front Door to Blob Storage", "status": "pending"},
            {"id": "7", "title": "Connect Azure Front Door to API Management", "status": "pending"},
            {"id": "8", "title": "Connect API Management to Azure Functions", "status": "pending"},
            {"id": "9", "title": "Connect Azure Functions to Cosmos DB", "status": "pending"},
        ],
    }


def _alt_azure_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "event-grid-functions",
            "key": 2,
            "title": "Event Grid plus Functions",
            "summary": "Blob events and Event Grid feed Azure Functions, with Cosmos DB for metadata and Front Door at the edge.",
            "tradeoffs": [
                "Decoupled scale and low idle cost; harder tracing than a request/response API.",
                "Async by default; less fit if you need synchronous uploads.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Azure Front Door at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Blob Storage at -4,4", "status": "pending"},
                {"id": "3", "title": "Add Event Grid at -4,0", "status": "pending"},
                {"id": "4", "title": "Add Azure Functions at 0,0", "status": "pending"},
                {"id": "5", "title": "Add Cosmos DB at 6,-4", "status": "pending"},
                {"id": "6", "title": "Connect Azure Front Door to Blob Storage", "status": "pending"},
                {"id": "7", "title": "Connect Blob Storage to Event Grid", "status": "pending"},
                {"id": "8", "title": "Connect Event Grid to Azure Functions", "status": "pending"},
                {"id": "9", "title": "Connect Azure Functions to Cosmos DB", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "app-service-sql",
            "key": 3,
            "title": "App Service plus Azure SQL",
            "summary": "App Service hosts the web app and API, Azure SQL and Blob Storage hold data, Front Door at the edge.",
            "tradeoffs": [
                "Fastest path to a working Azure stack; less control over networking than AKS.",
                "Managed runtimes cut ops; scaling knobs are coarser.",
            ],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Azure Front Door at -8,4", "status": "pending"},
                {"id": "2", "title": "Add App Service at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Blob Storage at -4,4", "status": "pending"},
                {"id": "4", "title": "Add Azure SQL at 6,-4", "status": "pending"},
                {"id": "5", "title": "Connect Azure Front Door to App Service", "status": "pending"},
                {"id": "6", "title": "Connect App Service to Azure SQL", "status": "pending"},
                {"id": "7", "title": "Connect App Service to Blob Storage", "status": "pending"},
            ],
        }
    return {
        "id": "static-web-swa",
        "key": 1,
        "title": "Static Web Apps plus Functions",
        "summary": "Static Web Apps host the front end, Functions run the API, Cosmos DB and Blob Storage hold data.",
        "tradeoffs": [
            "Lowest ops for a web plus API; less fit for long-running workers.",
            "Azure-managed front door is included; custom networking is limited.",
        ],
        "zones": ["Public edge", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Static Web Apps at -4,0", "status": "pending"},
            {"id": "2", "title": "Add Azure Functions at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Blob Storage at -4,4", "status": "pending"},
            {"id": "4", "title": "Add Cosmos DB at 6,-4", "status": "pending"},
            {"id": "5", "title": "Connect Static Web Apps to Azure Functions", "status": "pending"},
            {"id": "6", "title": "Connect Azure Functions to Cosmos DB", "status": "pending"},
            {"id": "7", "title": "Connect Azure Functions to Blob Storage", "status": "pending"},
        ],
    }


def _onprem_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "ha-pair-vms",
            "key": 2,
            "title": "HA pair of VMs",
            "summary": "Two app VMs behind HAProxy with keepalived, plus a Postgres primary and replica in the datacenter.",
            "tradeoffs": [
                "Survives a single VM failure; you still patch and fail over by hand.",
                "More hardware than one VM; less orchestration than Kubernetes.",
            ],
            "zones": ["Perimeter", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add HAProxy at -8,4", "status": "pending"},
                {"id": "2", "title": "Add App VM A at -4,0", "status": "pending"},
                {"id": "3", "title": "Add App VM B at 0,0", "status": "pending"},
                {"id": "4", "title": "Add Postgres Primary at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add Postgres Replica at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect HAProxy to App VM A", "status": "pending"},
                {"id": "7", "title": "Connect HAProxy to App VM B", "status": "pending"},
                {"id": "8", "title": "Connect App VM A to Postgres Primary", "status": "pending"},
                {"id": "9", "title": "Connect Postgres Primary to Postgres Replica", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "k8s-in-dc",
            "key": 3,
            "title": "Kubernetes in the datacenter",
            "summary": "An on-prem load balancer fronts a Kubernetes cluster, with Postgres and Redis on dedicated nodes in the DC.",
            "tradeoffs": [
                "Highest ops load (cluster upgrades, networking) and stronger scale headroom.",
                "Portable workloads; more moving parts than a VM pair.",
            ],
            "zones": ["Perimeter", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Load Balancer at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Kubernetes at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Postgres at 6,-4", "status": "pending"},
                {"id": "4", "title": "Add Redis at 2,-4", "status": "pending"},
                {"id": "5", "title": "Connect Load Balancer to Kubernetes", "status": "pending"},
                {"id": "6", "title": "Connect Kubernetes to Postgres", "status": "pending"},
                {"id": "7", "title": "Connect Kubernetes to Redis", "status": "pending"},
            ],
        }
    return {
        "id": "single-vm-dc",
        "key": 1,
        "title": "Single VM in the datacenter",
        "summary": "One VM runs Nginx, the app, and Postgres in the datacenter — simplest on-prem shape.",
        "tradeoffs": [
            "Lowest hardware and ops cost; a single host is the failure domain.",
            "No horizontal scale until you split the VM or add a pair.",
        ],
        "zones": ["Perimeter", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Nginx at -8,4", "status": "pending"},
            {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,-4", "status": "pending"},
            {"id": "4", "title": "Connect Nginx to App Server", "status": "pending"},
            {"id": "5", "title": "Connect App Server to Postgres", "status": "pending"},
        ],
    }


def _alt_onprem_option(key: int) -> ChoiceOption:
    if key == 2:
        return {
            "id": "active-passive-appliances",
            "key": 2,
            "title": "Active-passive appliance pair",
            "summary": "A pair of reverse-proxy appliances fronts a pair of app VMs, with shared storage for Postgres.",
            "tradeoffs": [
                "Appliance failover is familiar to DC ops; licenses cost more than HAProxy.",
                "Active-passive wastes a standby; simpler than a full cluster.",
            ],
            "zones": ["Perimeter", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Reverse Proxy A at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Reverse Proxy B at -8,0", "status": "pending"},
                {"id": "3", "title": "Add App VM A at -4,0", "status": "pending"},
                {"id": "4", "title": "Add App VM B at 0,0", "status": "pending"},
                {"id": "5", "title": "Add Postgres at 6,-4", "status": "pending"},
                {"id": "6", "title": "Connect Reverse Proxy A to App VM A", "status": "pending"},
                {"id": "7", "title": "Connect Reverse Proxy B to App VM B", "status": "pending"},
                {"id": "8", "title": "Connect App VM A to Postgres", "status": "pending"},
            ],
        }
    if key == 3:
        return {
            "id": "nomad-in-dc",
            "key": 3,
            "title": "Nomad cluster in the DC",
            "summary": "Nomad schedules app jobs across VMs, Consul for service discovery, Postgres and Redis on dedicated hosts.",
            "tradeoffs": [
                "Lighter than Kubernetes; fewer operators know Nomad.",
                "Still a cluster to patch; more moving parts than a VM pair.",
            ],
            "zones": ["Perimeter", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add Load Balancer at -8,4", "status": "pending"},
                {"id": "2", "title": "Add Nomad at 0,0", "status": "pending"},
                {"id": "3", "title": "Add Consul at -4,0", "status": "pending"},
                {"id": "4", "title": "Add Postgres at 6,-4", "status": "pending"},
                {"id": "5", "title": "Add Redis at 2,-4", "status": "pending"},
                {"id": "6", "title": "Connect Load Balancer to Nomad", "status": "pending"},
                {"id": "7", "title": "Connect Nomad to Consul", "status": "pending"},
                {"id": "8", "title": "Connect Nomad to Postgres", "status": "pending"},
            ],
        }
    return {
        "id": "bare-metal-app",
        "key": 1,
        "title": "Bare-metal app plus Postgres",
        "summary": "A dedicated app server and a dedicated Postgres host behind Nginx, no hypervisor.",
        "tradeoffs": [
            "Predictable performance; you own hardware refresh and overnight patches.",
            "No VM mobility; scale means buying another box.",
        ],
        "zones": ["Perimeter", "App", "Data"],
        "todos": [
            {"id": "1", "title": "Add Nginx at -8,4", "status": "pending"},
            {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,-4", "status": "pending"},
            {"id": "4", "title": "Connect Nginx to App Server", "status": "pending"},
            {"id": "5", "title": "Connect App Server to Postgres", "status": "pending"},
        ],
    }
