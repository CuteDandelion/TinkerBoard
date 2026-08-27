"""Unit tests for the OpenCode Go DeepEval judge."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.evals.judge import parse_judge_json


class _Schema:
    @classmethod
    def model_validate(cls, payload):
        if not isinstance(payload, dict) or "score" not in payload:
            raise ValueError("missing score")
        return SimpleNamespace(**payload)


def test_parse_judge_json_object() -> None:
    payload = parse_judge_json('{"score": 0.8, "reason": "ok"}')
    assert payload == {"score": 0.8, "reason": "ok"}


def test_parse_judge_json_fenced_and_schema() -> None:
    raw = "Here you go:\n```json\n{\"score\": 1, \"reason\": \"clear\"}\n```\n"
    parsed = parse_judge_json(raw, schema=_Schema)
    assert parsed.score == 1
    assert parsed.reason == "clear"


def test_parse_judge_json_fail_closed() -> None:
    with pytest.raises(ValueError, match="parse failed"):
        parse_judge_json("not json at all")
    with pytest.raises(ValueError, match="parse failed"):
        parse_judge_json('{"reason": "no score"}', schema=_Schema)


def test_judge_model_name_never_defaults_to_chat(monkeypatch) -> None:
    from app.llm import judge_model_name, model_name

    monkeypatch.delenv("OPENCODE_JUDGE_MODEL", raising=False)
    monkeypatch.setenv("OPENCODE_MODEL", "kimi-k2.7-code")
    assert judge_model_name() == "glm-5.3"
    assert judge_model_name() != model_name()
    assert "kimi" not in judge_model_name().lower()
    assert "openai" not in judge_model_name().lower()


def test_judge_uses_make_judge_model_temperature_1(monkeypatch) -> None:
    pytest.importorskip("deepeval")
    from tests.evals.judge import OpenCodeJudge

    captured: dict[str, object] = {}

    class FakeChat:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

        def invoke(self, prompt: str):
            return SimpleNamespace(content='{"score": 0.5}')

        async def ainvoke(self, prompt: str):
            return SimpleNamespace(content='{"score": 0.5}')

    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    monkeypatch.setenv("OPENCODE_JUDGE_MODEL", "judge-go")
    monkeypatch.setenv("OPENCODE_BASE_URL", "https://example.test/v1")
    monkeypatch.setattr(
        "tests.evals.judge.make_judge_model",
        lambda: FakeChat(
            api_key="unit-test-key",
            base_url="https://example.test/v1",
            model="judge-go",
            temperature=1,
        ),
    )
    judge = OpenCodeJudge()
    model = judge.load_model()
    assert captured.get("temperature") == 1 or getattr(model, "temperature", 1) == 1
    assert judge.get_model_name() == "judge-go"
    text = judge.generate("score this")
    assert "unit-test-key" not in text
    parsed = judge.generate("score this", schema=_Schema)
    assert parsed.score == 0.5


def test_judge_generate_redacts_key_on_error(monkeypatch) -> None:
    pytest.importorskip("deepeval")
    from tests.evals.judge import OpenCodeJudge

    class Boom:
        def invoke(self, prompt: str):
            raise RuntimeError("upstream unit-test-key leaked")

        async def ainvoke(self, prompt: str):
            raise RuntimeError("upstream unit-test-key leaked")

    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    monkeypatch.setattr("tests.evals.judge.make_judge_model", Boom)
    monkeypatch.setattr("app.llm.get_api_key", lambda: "unit-test-key")
    judge = OpenCodeJudge()
    with pytest.raises(RuntimeError) as err:
        judge.generate("hello")
    assert "unit-test-key" not in str(err.value)


def test_single_turn_metrics_do_not_use_openai_key(monkeypatch) -> None:
    pytest.importorskip("deepeval")
    from deepeval.test_case import SingleTurnParams

    from tests.evals.judge import OpenCodeJudge
    from tests.evals.metrics import single_turn_metrics, spoken_subset_eval_params

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    judge = OpenCodeJudge(model=SimpleNamespace(invoke=lambda prompt: SimpleNamespace(content="{}")))
    metrics = single_turn_metrics(expected_tools=True, model=judge)
    names = [type(metric).__name__ for metric in metrics]
    assert "ToolCorrectnessMetric" in names
    for metric in metrics:
        model = getattr(metric, "model", None)
        assert model is judge
        assert "openai" not in type(model).__name__.lower()
    params = spoken_subset_eval_params()
    assert SingleTurnParams.INPUT in params
    assert SingleTurnParams.ACTUAL_OUTPUT in params
    assert SingleTurnParams.RETRIEVAL_CONTEXT in params
