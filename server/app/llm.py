"""OpenCode Go chat model factory. The key never leaves the server."""

from __future__ import annotations

import json
import logging
import math
import os
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

_APP_FILE = Path(__file__).resolve()
load_dotenv(_APP_FILE.parents[2] / ".env")
load_dotenv(_APP_FILE.parents[1] / ".env")

DEFAULT_BASE_URL = "https://opencode.ai/zen/go/v1"
OPENCODE_BASE_URL = DEFAULT_BASE_URL
DEFAULT_MODEL = "kimi-k2.7-code"
DEFAULT_JUDGE_MODEL = "glm-5.3"
JUDGE_FALLBACK_MODEL = "deepseek-v4-flash"
DEFAULT_TIMEOUT_S = 70.0
MISSING_KEY_ERROR = "The server has no OPENCODE_KEY."
CONTEXT_WINDOW_TOKENS = 128_000
CONTEXT_LENGTH_ERROR = "The request is too long for the model's context window."
TIMEOUT_ERROR = "The agent timed out."
_CONTEXT_LENGTH_TOKENS = (
    "context length",
    "context_length",
    "maximum context",
    "max context",
    "context window",
    "too many tokens",
    "prompt is too long",
    "prompt too long",
    "reduce the length of the messages",
    "maximum number of tokens",
    "exceeds the context",
    "exceeded the context",
    "requested a too large",
)
_TIMEOUT_TOKENS = ("timed out", "timeout", "deadline exceeded")


@dataclass
class _LlmTracker:
    messages: list[Any] | None = None
    usage: dict[str, int] | None = None
    call_count: int = 0
    run_prompt_tokens: int = 0
    run_completion_tokens: int = 0
    peak_prompt_tokens: int = 0
    calls: dict[int, dict[str, int]] | None = None


_llm_tracker: ContextVar[_LlmTracker | None] = ContextVar(
    "tinkerboard_llm_tracker", default=None
)


def get_api_key() -> str | None:
    raw = os.environ.get("OPENCODE_KEY") or os.environ.get("OPENCODE_API_KEY")
    if raw is None:
        return None
    key = raw.strip()
    return key or None


def model_name() -> str:
    return os.environ.get("OPENCODE_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def base_url() -> str:
    raw = os.environ.get("OPENCODE_BASE_URL", "").strip()
    return raw or DEFAULT_BASE_URL


def timeout_s() -> float:
    raw = os.environ.get("OPENCODE_TIMEOUT_S", "").strip()
    if not raw:
        return DEFAULT_TIMEOUT_S
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_TIMEOUT_S
    if value <= 0:
        return DEFAULT_TIMEOUT_S
    return value


def judge_model_name() -> str:
    """DeepEval judge. Never the chat model — empty env is glm-5.3, not OPENCODE_MODEL."""
    raw = os.environ.get("OPENCODE_JUDGE_MODEL", "").strip()
    if raw:
        return raw
    return DEFAULT_JUDGE_MODEL


def _reason_value(value: Any) -> str:
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, dict):
        return _reason_value(
            value.get("text") or value.get("content") or value.get("thinking")
        )
    if isinstance(value, list):
        return "".join(_reason_value(item) for item in value)
    return ""


def reasoning_delta_from_openai_chunk(chunk: dict[str, Any] | None) -> str:
    """Provider reasoning ChatOpenAI drops from OpenCode Go / Kimi deltas."""
    if not isinstance(chunk, dict):
        return ""
    nested = chunk.get("chunk")
    if isinstance(nested, dict) and not chunk.get("choices"):
        chunk = nested
    choices = chunk.get("choices") or []
    if not isinstance(choices, list) or not choices:
        return _reason_value(chunk.get("reasoning_content") or chunk.get("reasoning"))
    first = choices[0] if isinstance(choices[0], dict) else {}
    delta = first.get("delta") if isinstance(first.get("delta"), dict) else {}
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    payload = delta or message
    return _reason_value(
        payload.get("reasoning_content")
        or payload.get("reasoning")
        or payload.get("reasoning_details")
        or message.get("reasoning_content")
        or message.get("reasoning")
    )


def attach_go_reasoning(generation: Any, chunk: dict[str, Any] | None) -> Any:
    reason = reasoning_delta_from_openai_chunk(chunk)
    if not reason or generation is None:
        return generation
    message = getattr(generation, "message", None)
    if message is None:
        return generation
    extra = dict(getattr(message, "additional_kwargs", None) or {})
    extra["reasoning_content"] = reason
    extra["reasoning"] = reason
    try:
        message.additional_kwargs = extra
    except Exception:
        existing = getattr(message, "additional_kwargs", None)
        if isinstance(existing, dict):
            existing.update(extra)
    return generation


def reasoning_effort() -> str:
    """OpenCode Go / Moonshot Kimi: low|medium|high. xhigh/max clamp to high."""
    raw = os.environ.get("OPENCODE_REASONING_EFFORT", "high").strip().lower()
    if raw in {"xhigh", "max"}:
        return "high"
    if raw in {"low", "medium", "high"}:
        return raw
    return "high"


def make_chat_model() -> ChatOpenAI:
    key = get_api_key()
    if not key:
        raise RuntimeError(MISSING_KEY_ERROR)
    seconds = timeout_s()
    effort = reasoning_effort()

    class GoChatOpenAI(ChatOpenAI):
        """Keep Kimi/OpenCode Go reasoning_content that ChatOpenAI otherwise drops."""

        def _convert_chunk_to_generation_chunk(
            self,
            chunk: dict[str, Any],
            default_chunk_class: type,
            base_generation_info: dict[str, Any] | None,
        ) -> Any:
            convert = getattr(super(), "_convert_chunk_to_generation_chunk", None)
            generation = (
                convert(chunk, default_chunk_class, base_generation_info)
                if callable(convert)
                else None
            )
            if isinstance(chunk, dict):
                return attach_go_reasoning(generation, chunk)
            return generation

    return GoChatOpenAI(
        api_key=key,
        base_url=base_url(),
        model=model_name(),
        streaming=True,
        stream_usage=True,
        # kimi-k2.7-code on OpenCode Go rejects any temperature other than 1.
        temperature=1,
        timeout=seconds,
        max_retries=0,
        stream_chunk_timeout=seconds,
        extra_body={"thinking": {"type": "enabled"}},
        reasoning_effort=effort,
    )


def make_judge_model() -> ChatOpenAI:
    """DeepEval judge. Same OPENCODE_KEY as chat. Temperature 1. Not Kimi, not OpenAI."""
    key = get_api_key()
    if not key:
        raise RuntimeError(MISSING_KEY_ERROR)
    return ChatOpenAI(
        api_key=key,
        base_url=base_url(),
        model=judge_model_name(),
        streaming=True,
        temperature=1,
    )


def _redact(value: Any) -> str:
    text = "" if value is None else str(value)
    key = get_api_key()
    if key:
        text = text.replace(key, "")
    if len(text) > 2000:
        text = text[:2000] + "…"
    return text


def _exc_status_body(exc: BaseException) -> tuple[Any, Any]:
    status = getattr(exc, "status_code", None)
    body = getattr(exc, "body", None)
    response = getattr(exc, "response", None)
    if body is None and response is not None:
        body = getattr(response, "text", None) or getattr(response, "content", None)
        if status is None:
            status = getattr(response, "status_code", None)
    return status, body


def log_go_error(log: logging.Logger, exc: BaseException, *, where: str) -> None:
    """Log OpenCode Go status/body. SSE still uses public_error."""
    status, body = _exc_status_body(exc)
    cause = exc.__cause__ or exc.__context__
    if status is None and isinstance(cause, BaseException):
        nested_status, nested_body = _exc_status_body(cause)
        status = nested_status
        if body is None:
            body = nested_body
    log.exception("%s failed status=%s body=%s", where, status, _redact(body))


def read_usage(message: Any) -> dict[str, Any]:
    """Fail-closed token counts. Missing provider fields stay 'unknown'."""
    unknown: dict[str, Any] = {
        "prompt_tokens": "unknown",
        "completion_tokens": "unknown",
    }
    if message is None or isinstance(message, (str, int, float, bool)):
        return unknown
    meta: Any = None
    if isinstance(message, dict):
        meta = message.get("usage_metadata") or message.get("response_metadata")
    else:
        meta = getattr(message, "usage_metadata", None)
        if not meta:
            meta = getattr(message, "response_metadata", None)
    if not isinstance(meta, dict):
        return unknown
    if isinstance(meta.get("token_usage"), dict):
        meta = meta["token_usage"]
    elif isinstance(meta.get("usage"), dict):
        meta = meta["usage"]

    def as_count(value: Any) -> Any:
        try:
            number = int(value)
        except (TypeError, ValueError):
            return "unknown"
        return number if number >= 0 else "unknown"

    return {
        "prompt_tokens": as_count(meta.get("prompt_tokens", meta.get("input_tokens"))),
        "completion_tokens": as_count(
            meta.get("completion_tokens", meta.get("output_tokens"))
        ),
    }


def prompt_bytes(messages: list[Any] | None) -> int:
    """UTF-8 size of the outbound message payload. Never logs the key."""
    return payload_bytes(messages or [])


def payload_bytes(value: Any) -> int:
    """UTF-8 size of a JSON payload slice. Never logs the key. None is 0."""
    if value is None:
        return 0
    try:
        blob = json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        return 0
    return len(blob.encode("utf-8"))


def estimate_tokens(value: Any) -> int:
    """ceil(utf-8 char count / 4). Labeled est until provider usage exists."""
    if value is None:
        return 0
    try:
        blob = json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        blob = "" if value is None else str(value)
    if not blob:
        return 0
    return math.ceil(len(blob) / 4)


def _payload_role(message: Any) -> str:
    if isinstance(message, dict):
        role = str(message.get("role") or "")
    else:
        role = str(getattr(message, "type", None) or getattr(message, "role", None) or "")
    if role in ("human", "user"):
        return "user"
    if role in ("ai", "assistant"):
        return "assistant"
    return role


def _payload_text(message: Any) -> str:
    if isinstance(message, dict):
        content = message.get("content")
    else:
        content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if content is None:
        return ""
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text") or ""))
        return "".join(parts)
    return str(content)


def _split_system_board(text: str) -> tuple[str, str, str]:
    raw = text or ""
    idx = -1
    for marker in ("\nBoard:", "\nBoard ("):
        found = raw.find(marker)
        if found != -1 and (idx == -1 or found < idx):
            idx = found
    if idx == -1 and raw.startswith("Board:"):
        idx = 0
    if idx == -1:
        return raw, "", ""
    prefix = raw[:idx]
    rest = raw[idx:]
    brace = rest.find("{")
    if brace == -1:
        return prefix, rest, ""
    try:
        _obj, end = json.JSONDecoder().raw_decode(rest[brace:])
    except json.JSONDecodeError:
        return prefix, rest, ""
    return prefix, rest[: brace + end], rest[brace + end :]


def mix_from_llm_messages(messages: list[Any] | None) -> dict[str, int]:
    """Est. mix of the LLM payload: system, board compact, transcript, injected thoughts."""
    system = history = diagram = thought = 0
    for message in messages or []:
        role = _payload_role(message)
        text = _payload_text(message)
        if role in ("user", "assistant"):
            history += estimate_tokens(text)
            continue
        if role == "tool":
            continue
        if text.startswith("Prior thought:"):
            thought += estimate_tokens(text)
            continue
        if text.startswith("Board context:"):
            diagram += estimate_tokens(text)
            continue
        prefix, board, suffix = _split_system_board(text)
        if prefix:
            system += estimate_tokens(prefix)
        if suffix:
            system += estimate_tokens(suffix)
        if board:
            diagram += estimate_tokens(board)
    return {
        "system": system,
        "history": history,
        "diagram": diagram,
        "thought": thought,
    }


def _usage_ints(source: Any) -> dict[str, int]:
    if source is None:
        return {}
    if isinstance(source, dict) and (
        "prompt_tokens" in source
        or "completion_tokens" in source
        or "input_tokens" in source
        or "output_tokens" in source
    ):
        read = {
            "prompt_tokens": source.get("prompt_tokens", source.get("input_tokens")),
            "completion_tokens": source.get(
                "completion_tokens", source.get("output_tokens")
            ),
        }
    else:
        read = read_usage(source)
    return {key: value for key, value in read.items() if isinstance(value, int)}


def copy_usage(dst: Any, src: Any) -> Any:
    """Copy provider usage onto dst. Never invent counts."""
    ints = _usage_ints(src)
    if not ints or dst is None:
        return dst
    prompt = ints.get("prompt_tokens")
    completion = ints.get("completion_tokens")
    token_usage: dict[str, int] = {}
    if isinstance(prompt, int):
        token_usage["prompt_tokens"] = prompt
    if isinstance(completion, int):
        token_usage["completion_tokens"] = completion
    usage_metadata: dict[str, int] | None = None
    if isinstance(prompt, int) and isinstance(completion, int):
        usage_metadata = {
            "input_tokens": prompt,
            "output_tokens": completion,
            "total_tokens": prompt + completion,
        }
    if isinstance(dst, dict):
        if usage_metadata:
            dst["usage_metadata"] = usage_metadata
        extra = dict(dst.get("response_metadata") or {})
        extra["token_usage"] = token_usage
        dst["response_metadata"] = extra
        return dst
    if usage_metadata is not None:
        try:
            dst.usage_metadata = usage_metadata
        except Exception:
            pass
    extra = dict(getattr(dst, "response_metadata", None) or {})
    extra["token_usage"] = token_usage
    try:
        dst.response_metadata = extra
    except Exception:
        existing = getattr(dst, "response_metadata", None)
        if isinstance(existing, dict):
            existing.update(extra)
    return dst


def remember_llm_call(
    messages: list[Any] | None = None,
    usage_source: Any = None,
    *,
    clear: bool = False,
    start: bool = False,
) -> None:
    if clear:
        _llm_tracker.set(_LlmTracker())
        return
    tracker = _llm_tracker.get()
    if tracker is None:
        tracker = _LlmTracker()
        _llm_tracker.set(tracker)
    if start:
        tracker.call_count += 1
        tracker.usage = None
        if tracker.calls is None:
            tracker.calls = {}
        tracker.calls[tracker.call_count] = {"call_count": tracker.call_count}
    if messages is not None:
        tracker.messages = list(messages)
    ints = _usage_ints(usage_source)
    if ints:
        if tracker.call_count == 0:
            # Supports provider usage found on graph output when the model call
            # itself is outside the instrumented helper path.
            tracker.call_count = 1
        prior = tracker.usage or {}
        merged = dict(prior)
        prompt = ints.get("prompt_tokens")
        completion = ints.get("completion_tokens")
        if isinstance(prompt, int):
            tracker.run_prompt_tokens += prompt - int(prior.get("prompt_tokens") or 0)
            tracker.peak_prompt_tokens = max(tracker.peak_prompt_tokens, prompt)
        if isinstance(completion, int):
            tracker.run_completion_tokens += completion - int(
                prior.get("completion_tokens") or 0
            )
        merged.update(ints)
        tracker.usage = merged
        current_prompt = merged.get("prompt_tokens")
        current_completion = merged.get("completion_tokens")
        if tracker.calls is None:
            tracker.calls = {}
        call_record = dict(
            tracker.calls.get(
                tracker.call_count,
                {"call_count": tracker.call_count},
            )
        )
        if isinstance(current_prompt, int):
            call_record["tokens_in"] = current_prompt
        if isinstance(current_completion, int):
            call_record["tokens_out"] = current_completion
        tracker.calls[tracker.call_count] = call_record


def last_llm_messages() -> list[Any] | None:
    tracker = _llm_tracker.get()
    return list(tracker.messages) if tracker and tracker.messages is not None else None


def last_llm_usage() -> dict[str, int] | None:
    tracker = _llm_tracker.get()
    return dict(tracker.usage) if tracker and tracker.usage is not None else None


def llm_call_records() -> list[dict[str, int]]:
    """Return one record for every model call, preserving unavailable usage."""
    tracker = _llm_tracker.get()
    if not tracker or not tracker.calls:
        return []
    return [dict(tracker.calls[key]) for key in sorted(tracker.calls)]


def llm_run_usage() -> dict[str, int]:
    tracker = _llm_tracker.get() or _LlmTracker()
    return {
        "call_count": tracker.call_count,
        "run_prompt_tokens": tracker.run_prompt_tokens,
        "run_completion_tokens": tracker.run_completion_tokens,
        "peak_prompt_tokens": tracker.peak_prompt_tokens,
    }


def _error_blob(exc: BaseException) -> str:
    text = str(exc)
    status, body = _exc_status_body(exc)
    blob = " ".join(str(part) for part in (text, status, body) if part is not None)
    key = get_api_key()
    if key:
        blob = blob.replace(key, "")
    return blob


def _is_context_length_text(lowered: str) -> bool:
    return any(token in lowered for token in _CONTEXT_LENGTH_TOKENS)


def _is_timeout_text(lowered: str) -> bool:
    return any(token in lowered for token in _TIMEOUT_TOKENS)


def is_window_or_timeout_error(exc: BaseException) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    lowered = _error_blob(exc).lower()
    return _is_context_length_text(lowered) or _is_timeout_text(lowered)


def public_error(exc: BaseException) -> str:
    blob = _error_blob(exc)
    lowered = blob.lower()
    if "recursion" in lowered:
        return "The agent hit the step limit."
    if _is_context_length_text(lowered):
        return CONTEXT_LENGTH_ERROR
    if isinstance(exc, TimeoutError) or _is_timeout_text(lowered):
        return TIMEOUT_ERROR
    if any(token in lowered for token in ("api key", "apikey", "401", "403", "auth", "unauthorized")):
        return "Couldn't reach the agent. Check OPENCODE_KEY."
    return "Couldn't reach the agent."
