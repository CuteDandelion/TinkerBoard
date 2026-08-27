"""OpenCode Go DeepEval judge. Key stays on the server; never logged."""

from __future__ import annotations

from typing import Any

from app.llm import _redact, judge_model_name, make_judge_model
from app.nodes.common import extract_json

try:
    from deepeval.models import DeepEvalBaseLLM
except ImportError:  # pragma: no cover - eval extra not installed
    class DeepEvalBaseLLM:  # type: ignore[no-redef]
        pass


def parse_judge_json(text: str, schema: Any = None) -> Any:
    """Parse judge JSON. Fail closed — do not invent scores on parse failure."""
    payload = extract_json(text)
    if payload is None:
        raise ValueError("judge JSON parse failed")
    if schema is None:
        return payload
    validator = getattr(schema, "model_validate", None) or getattr(schema, "parse_obj", None)
    if validator is None:
        return payload
    try:
        return validator(payload)
    except Exception as exc:
        raise ValueError("judge JSON parse failed") from exc


def _content(response: Any) -> str:
    raw = getattr(response, "content", "") or ""
    if isinstance(raw, list):
        parts: list[str] = []
        for item in raw:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("text"):
                parts.append(str(item.get("text")))
            else:
                parts.append(str(item))
        raw = "".join(parts)
    return str(raw)


class OpenCodeJudge(DeepEvalBaseLLM):
    """DeepEvalBaseLLM wrapping ChatOpenAI via app.llm.make_judge_model."""

    def __init__(self, model: Any = None) -> None:
        self._model = model

    def load_model(self) -> Any:
        if self._model is None:
            self._model = make_judge_model()
        return self._model

    def get_model_name(self) -> str:
        return judge_model_name()

    def generate(self, prompt: str, schema: Any = None) -> Any:
        return self._complete(prompt, schema, async_mode=False)

    async def a_generate(self, prompt: str, schema: Any = None) -> Any:
        return await self._complete_async(prompt, schema)

    def _with_json_instruction(self, prompt: str, schema: Any) -> str:
        if schema is None:
            return prompt
        return (
            prompt
            + "\n\nReply with a JSON object only. You may wrap it in a json fence. "
            "Do not invent a perfect score if you cannot judge."
        )

    def _complete(self, prompt: str, schema: Any, *, async_mode: bool) -> Any:
        del async_mode
        try:
            model = self.load_model()
            response = model.invoke(self._with_json_instruction(prompt, schema))
            text = _content(response)
            if schema is None:
                return text
            return parse_judge_json(text, schema=schema)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(_redact(str(exc))) from None

    async def _complete_async(self, prompt: str, schema: Any) -> Any:
        try:
            model = self.load_model()
            response = await model.ainvoke(self._with_json_instruction(prompt, schema))
            text = _content(response)
            if schema is None:
                return text
            return parse_judge_json(text, schema=schema)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(_redact(str(exc))) from None
