from pathlib import Path

from types import SimpleNamespace

from app.llm import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT_S,
    _redact,
    attach_go_reasoning,
    base_url,
    copy_usage,
    estimate_tokens,
    is_window_or_timeout_error,
    judge_model_name,
    llm_call_records,
    llm_run_usage,
    last_llm_usage,
    make_chat_model,
    mix_from_llm_messages,
    model_name,
    payload_bytes,
    prompt_bytes,
    public_error,
    read_usage,
    remember_llm_call,
    reasoning_delta_from_openai_chunk,
    timeout_s,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_base_url_defaults(monkeypatch) -> None:
    monkeypatch.delenv("OPENCODE_BASE_URL", raising=False)
    assert base_url() == DEFAULT_BASE_URL
    assert DEFAULT_BASE_URL == "https://opencode.ai/zen/go/v1"


def test_base_url_override(monkeypatch) -> None:
    monkeypatch.setenv("OPENCODE_BASE_URL", "https://example.test/v1")
    assert base_url() == "https://example.test/v1"
    monkeypatch.setenv("OPENCODE_BASE_URL", "   ")
    assert base_url() == DEFAULT_BASE_URL


def test_timeout_s_default_and_override(monkeypatch) -> None:
    monkeypatch.delenv("OPENCODE_TIMEOUT_S", raising=False)
    assert timeout_s() == DEFAULT_TIMEOUT_S
    assert DEFAULT_TIMEOUT_S == 70
    monkeypatch.setenv("OPENCODE_TIMEOUT_S", "12")
    assert timeout_s() == 12.0
    monkeypatch.setenv("OPENCODE_TIMEOUT_S", "0")
    assert timeout_s() == DEFAULT_TIMEOUT_S
    monkeypatch.setenv("OPENCODE_TIMEOUT_S", "-3")
    assert timeout_s() == DEFAULT_TIMEOUT_S
    monkeypatch.setenv("OPENCODE_TIMEOUT_S", "nope")
    assert timeout_s() == DEFAULT_TIMEOUT_S


def test_judge_model_defaults_to_glm_not_chat(monkeypatch) -> None:
    monkeypatch.delenv("OPENCODE_JUDGE_MODEL", raising=False)
    monkeypatch.setenv("OPENCODE_MODEL", "kimi-k2.7-code")
    assert model_name() == "kimi-k2.7-code"
    assert judge_model_name() == "glm-5.3"
    assert judge_model_name() != model_name()
    monkeypatch.setenv("OPENCODE_JUDGE_MODEL", "deepseek-v4-flash")
    assert judge_model_name() == "deepseek-v4-flash"
    assert "kimi" not in judge_model_name().lower()
    monkeypatch.setenv("OPENCODE_JUDGE_MODEL", "   ")
    assert judge_model_name() == "glm-5.3"
    assert judge_model_name() != model_name()


def test_make_chat_model_uses_env_base_url(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class Fake:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    monkeypatch.setenv("OPENCODE_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("OPENCODE_MODEL", "kimi-k2.7-code")
    monkeypatch.setattr("app.llm.ChatOpenAI", Fake)
    make_chat_model()
    assert captured["base_url"] == "https://example.test/v1"
    assert captured["temperature"] == 1
    assert captured["model"] == "kimi-k2.7-code"
    assert captured["api_key"] == "unit-test-key"
    assert captured["timeout"] == timeout_s()
    assert captured["max_retries"] == 0
    assert captured["stream_chunk_timeout"] == timeout_s()
    assert captured["extra_body"] == {"thinking": {"type": "enabled"}}
    assert captured["reasoning_effort"] == "high"
    assert captured["stream_usage"] is True


def test_make_chat_model_reasoning_effort_env(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class Fake:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    monkeypatch.setenv("OPENCODE_REASONING_EFFORT", "low")
    monkeypatch.setattr("app.llm.ChatOpenAI", Fake)
    make_chat_model()
    assert captured["reasoning_effort"] == "low"
    monkeypatch.setenv("OPENCODE_REASONING_EFFORT", "max")
    captured.clear()
    make_chat_model()
    assert captured["reasoning_effort"] == "high"


def test_message_reasoning_reads_kwargs() -> None:
    from app.nodes.common import message_reasoning

    message = SimpleNamespace(additional_kwargs={"reasoning_content": "User greeted."})
    assert message_reasoning(message) == "User greeted."
    assert message_reasoning(SimpleNamespace(additional_kwargs={})) == ""


def test_reasoning_delta_from_openai_chunk() -> None:
    assert (
        reasoning_delta_from_openai_chunk(
            {"choices": [{"delta": {"content": "Hi", "reasoning_content": "User greeted."}}]}
        )
        == "User greeted."
    )
    assert (
        reasoning_delta_from_openai_chunk(
            {"choices": [{"delta": {"content": "Hi", "reasoning": "Go field."}}]}
        )
        == "Go field."
    )
    assert reasoning_delta_from_openai_chunk({"choices": [{"delta": {"content": "Hi"}}]}) == ""


def test_attach_go_reasoning_copies_delta() -> None:
    message = SimpleNamespace(additional_kwargs={})
    generation = SimpleNamespace(message=message)
    attach_go_reasoning(
        generation,
        {"choices": [{"delta": {"content": "Hi", "reasoning_content": "User greeted."}}]},
    )
    assert message.additional_kwargs["reasoning_content"] == "User greeted."
    assert message.additional_kwargs["reasoning"] == "User greeted."


def test_make_chat_model_keeps_kimi_reasoning_on_chunks(monkeypatch) -> None:
    class Fake:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def _convert_chunk_to_generation_chunk(
            self, chunk: object, default_chunk_class: object, base_generation_info: object
        ) -> object:
            return SimpleNamespace(message=SimpleNamespace(additional_kwargs={}))

    monkeypatch.setenv("OPENCODE_KEY", "unit-test-key")
    monkeypatch.setattr("app.llm.ChatOpenAI", Fake)
    model = make_chat_model()
    generation = model._convert_chunk_to_generation_chunk(
        {"choices": [{"delta": {"content": "Hi", "reasoning_content": "Hello thought"}}]},
        object,
        None,
    )
    assert generation.message.additional_kwargs["reasoning_content"] == "Hello thought"


def test_public_error_redacts_key_and_stays_one_line(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    text = public_error(RuntimeError("boom sk-live-secret\nTraceback (most recent call last):"))
    assert text == "Couldn't reach the agent."
    assert "sk-live-secret" not in text
    assert "\n" not in text
    assert "Traceback" not in text


def test_public_error_auth_and_recursion(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    auth = public_error(RuntimeError("401 unauthorized sk-live-secret"))
    assert auth == "Couldn't reach the agent. Check OPENCODE_KEY."
    assert "sk-live-secret" not in auth
    assert public_error(RuntimeError("GraphRecursionError")) == "The agent hit the step limit."


def test_public_error_timeout_and_context_length(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    timeout_line = public_error(TimeoutError())
    assert timeout_line == "The agent timed out."
    assert timeout_line != "Couldn't reach the agent."
    assert "sk-live-secret" not in timeout_line
    context = public_error(
        RuntimeError("This model's maximum context length is 128000 tokens sk-live-secret")
    )
    assert context == "The request is too long for the model's context window."
    assert context != "Couldn't reach the agent."
    assert "sk-live-secret" not in context
    assert "OPENCODE_KEY" not in context
    assert public_error(RuntimeError("boom")) == "Couldn't reach the agent."
    assert is_window_or_timeout_error(TimeoutError())
    assert is_window_or_timeout_error(RuntimeError("prompt is too long for the context window"))
    assert not is_window_or_timeout_error(RuntimeError("no live model in unit test"))


def test_copy_usage_onto_spoken_message() -> None:
    from langchain.messages import AIMessage

    spoken = AIMessage(content="Which cloud or")
    source = SimpleNamespace(
        usage_metadata={"input_tokens": 40, "output_tokens": 8, "total_tokens": 48}
    )
    copied = copy_usage(spoken, source)
    assert copied is spoken
    assert copied.content == "Which cloud or"
    assert read_usage(copied) == {"prompt_tokens": 40, "completion_tokens": 8}
    assert copy_usage(AIMessage(content="Hi"), None).content == "Hi"
    assert read_usage(copy_usage(AIMessage(content="Hi"), SimpleNamespace())) == {
        "prompt_tokens": "unknown",
        "completion_tokens": "unknown",
    }


def test_remember_llm_call_tracks_current_peak_and_run_totals_once() -> None:
    remember_llm_call(clear=True)
    first = [{"role": "user", "content": "first"}]
    second = [{"role": "user", "content": "second"}]

    remember_llm_call(
        first,
        {"prompt_tokens": 32_000, "completion_tokens": 1_200},
        start=True,
    )
    # Streaming/final metadata can repeat. It must replace this call's usage,
    # not count as another model call.
    remember_llm_call(
        usage_source={"prompt_tokens": 32_000, "completion_tokens": 1_200}
    )
    assert last_llm_usage() == {
        "prompt_tokens": 32_000,
        "completion_tokens": 1_200,
    }
    assert llm_run_usage() == {
        "call_count": 1,
        "run_prompt_tokens": 32_000,
        "run_completion_tokens": 1_200,
        "peak_prompt_tokens": 32_000,
    }

    remember_llm_call(second, start=True)
    assert last_llm_usage() is None
    remember_llm_call(
        usage_source={"prompt_tokens": 24_000, "completion_tokens": 800}
    )
    assert llm_run_usage() == {
        "call_count": 2,
        "run_prompt_tokens": 56_000,
        "run_completion_tokens": 2_000,
        "peak_prompt_tokens": 32_000,
    }
    remember_llm_call(clear=True)


def test_remember_llm_call_merges_partial_usage_without_double_counting() -> None:
    remember_llm_call(clear=True)
    remember_llm_call(
        [{"role": "user", "content": "streamed"}],
        {"prompt_tokens": 32_000, "completion_tokens": 1_200},
        start=True,
    )
    remember_llm_call(usage_source={"completion_tokens": 1_300})
    remember_llm_call(
        usage_source={"prompt_tokens": 32_000, "completion_tokens": 1_300}
    )

    assert last_llm_usage() == {
        "prompt_tokens": 32_000,
        "completion_tokens": 1_300,
    }
    assert llm_run_usage() == {
        "call_count": 1,
        "run_prompt_tokens": 32_000,
        "run_completion_tokens": 1_300,
        "peak_prompt_tokens": 32_000,
    }
    remember_llm_call(clear=True)


def test_remember_llm_call_keeps_a_complete_record_for_every_call() -> None:
    remember_llm_call(clear=True)
    for index in range(1, 4):
        remember_llm_call(
            [{"role": "user", "content": f"call {index}"}],
            start=True,
        )
        remember_llm_call(
            usage_source={
                "prompt_tokens": index * 100,
                "completion_tokens": index * 10,
            }
        )

    assert llm_call_records() == [
        {"call_count": 1, "tokens_in": 100, "tokens_out": 10},
        {"call_count": 2, "tokens_in": 200, "tokens_out": 20},
        {"call_count": 3, "tokens_in": 300, "tokens_out": 30},
    ]
    remember_llm_call(clear=True)


def test_remember_llm_call_records_calls_even_when_usage_is_missing_or_partial() -> None:
    remember_llm_call(clear=True)
    remember_llm_call([{"role": "user", "content": "no usage"}], start=True)
    remember_llm_call([{"role": "user", "content": "partial usage"}], start=True)
    remember_llm_call(usage_source={"completion_tokens": 12})

    assert llm_call_records() == [
        {"call_count": 1},
        {"call_count": 2, "tokens_out": 12},
    ]
    remember_llm_call(clear=True)


def test_mix_from_llm_messages_is_payload_not_post_body() -> None:
    compact = '{"t":"","i":[]}'
    messages = [
        {"role": "system", "content": f"You are TinkerBoard.\nBoard: {compact}"},
        {"role": "system", "content": "Board context: empty."},
        {"role": "system", "content": "Prior thought: User greeted."},
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "Hi there."},
        {"role": "tool", "content": "added ALB · 0,0"},
    ]
    mix = mix_from_llm_messages(messages)
    assert mix["history"] == estimate_tokens("hello") + estimate_tokens("Hi there.")
    assert mix["thought"] == estimate_tokens("Prior thought: User greeted.")
    assert mix["diagram"] > 0
    assert mix["system"] == estimate_tokens("You are TinkerBoard.")
    post = estimate_tokens(
        {
            "messages": messages,
            "diagram": {"items": [{"id": "1", "name": "ALB", "description": "x" * 4000}]},
        }
    )
    assert sum(mix.values()) < post


def test_redact_strips_key(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    assert "sk-live-secret" not in _redact("status body sk-live-secret leftover")


def test_read_usage_fail_closed() -> None:
    unknown = {"prompt_tokens": "unknown", "completion_tokens": "unknown"}
    assert read_usage(None) == unknown
    assert read_usage("nope") == unknown
    assert read_usage(SimpleNamespace()) == unknown
    assert read_usage(
        SimpleNamespace(usage_metadata={"input_tokens": 11, "output_tokens": 4})
    ) == {"prompt_tokens": 11, "completion_tokens": 4}
    assert read_usage(
        SimpleNamespace(
            usage_metadata=None,
            response_metadata={"token_usage": {"prompt_tokens": 8, "completion_tokens": 2}},
        )
    ) == {"prompt_tokens": 8, "completion_tokens": 2}


def test_prompt_bytes_counts_outbound_messages_not_key(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    size = prompt_bytes([{"role": "user", "content": "hello"}])
    assert size == len('[{"role": "user", "content": "hello"}]'.encode("utf-8"))
    assert size > 0


def test_estimate_tokens_is_ceil_chars_over_four(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    blob = '{"role": "user", "content": "hello"}'
    assert estimate_tokens({"role": "user", "content": "hello"}) == (len(blob) + 3) // 4
    assert estimate_tokens(None) == 0
    assert "sk-live-secret" not in str(estimate_tokens({"x": "sk-live-secret"}))


def test_payload_bytes_sizes_slices_not_key(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: "sk-live-secret")
    diagram = {"items": [{"id": "1", "name": "ALB"}]}
    size = payload_bytes(diagram)
    assert size == len(
        '{"items": [{"id": "1", "name": "ALB"}]}'.encode("utf-8")
    )
    assert payload_bytes(None) == 0
    assert "sk-live-secret" not in str(size)


def test_env_example_lists_server_knobs_not_caps() -> None:
    body = (REPO_ROOT / ".env.example").read_text()
    for name in (
        "OPENCODE_KEY",
        "OPENCODE_MODEL",
        "OPENCODE_BASE_URL",
        "OPENCODE_TIMEOUT_S",
        "OPENCODE_JUDGE_MODEL",
    ):
        assert name in body
    for cap in ("MAX_CYCLES", "MAX_TODOS", "MAX_TOOL_CALLS_PER_WAVE", "RECURSION_LIMIT", "CORS"):
        assert cap not in body
