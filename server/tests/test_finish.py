import asyncio
import re

from app.diagram import add_item, connect, empty_model
from app.nodes.common import replace_approval_options
from app.nodes.finish import (
    FINISH_PROMPT,
    _MISSING_THOUGHT_NOTE,
    _close_todos,
    astream_speech,
    collapse_restart,
    finish_node,
    reasoning_from_chunk,
    spoken_spaces,
    split_thought_spoken,
    tidy_spoken,
    token_delta,
    turn_rationale,
)
from app.state import MAX_CYCLES, BoardState

ECS_BRIEF = {
    "title": "Containers on ECS",
    "summary": "ALB + ECS + RDS for 50k AWS users",
    "placement": "aws",
    "scale": "50k users",
    "tradeoffs": ["Steady cost from always-on tasks", "You operate patching"],
    "zones": ["Public edge", "App", "Data"],
}
SERVERLESS_BRIEF = {
    "title": "Serverless on AWS",
    "summary": "CloudFront and Lambda for the photo app at 50k users",
    "placement": "aws",
    "scale": "50k users",
    "tradeoffs": ["Low idle cost", "AWS lock-in"],
    "zones": ["Public edge", "App", "Data"],
}


def _chunk(text: str, thought: str = "Considering the board.", usage: dict | None = None):
    ns = type(
        "Chunk",
        (),
        {
            "content": text,
            "text": text,
            "additional_kwargs": {"reasoning_content": thought} if thought else {},
        },
    )()
    if usage:
        ns.usage_metadata = usage
    return ns


def _state(user: str, **extra: object) -> BoardState:
    state: BoardState = {
        "messages": [{"role": "user", "content": user}],
        "diagram": {"items": []},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
    }
    state.update(extra)  # type: ignore[typeddict-item]
    return state


def test_token_delta_openai_style_suffixes() -> None:
    seen = ""
    first, seen = token_delta(seen, "Hello")
    second, seen = token_delta(seen, " world")
    assert first == "Hello"
    assert second == " world"
    assert seen == "Hello world"


def test_token_delta_cumulative_chunks() -> None:
    seen = ""
    first, seen = token_delta(seen, "Hello")
    second, seen = token_delta(seen, "Hello world")
    assert first == "Hello"
    assert second == " world"
    assert seen == "Hello world"


def test_finish_emits_each_delta(monkeypatch) -> None:
    tokens: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Cloud", thought="Name CloudFront on the board.")
            yield _chunk("Front ", thought="Name CloudFront on the board.")
            yield _chunk("caches photos.", thought="Name CloudFront on the board.")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    result = asyncio.run(finish_node(_state("Design an AWS architecture.", diagram=model)))
    assert "".join(tokens) == "CloudFront caches photos."
    assert result["messages"][0].content == "CloudFront caches photos."


def test_finish_blocks_success_when_architecture_contract_fails(monkeypatch) -> None:
    events: list[dict] = []
    model_calls = 0

    def unexpected_model():
        nonlocal model_calls
        model_calls += 1
        raise AssertionError("terminal validation must run before the reply model")

    model, _ = add_item(empty_model(), "API", "server", "request handler", 0, 0)
    model["views"][0]["textBoxes"].append(
        {"id": "region", "tile": {"x": -2, "y": 2}, "content": "eu-west-1"}
    )
    monkeypatch.setattr("app.nodes.finish.emit", events.append)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", unexpected_model)

    result = asyncio.run(
        finish_node(
            _state(
                "Run the approved plan.",
                diagram=model,
                todos=[{"id": "1", "title": "Add API at 0,0", "status": "done"}],
                brief={
                    "title": "EU service",
                    "summary": "API in eu-central-1",
                    "placement": "aws",
                    "scale": "",
                    "tradeoffs": ["Regional deployment"],
                    "zones": [],
                },
                intent="architecture",
                plan_approved=True,
            )
        )
    )

    assert model_calls == 0
    assert result["messages"][0].content == ""
    assert {
        "event": "error",
        "message": (
            "Architecture validation failed: region conflict: plan requires "
            "eu-central-1 but board shows eu-west-1"
        ),
    } in events


def test_finish_prompt_uses_the_preflighted_plan_as_coordinate_truth(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def astream(self, messages):
            captured["system"] = messages[0]["content"]
            yield _chunk("API and Lambda are connected.")

    model, _ = add_item(empty_model(), "API", "server", "request handler", 0, 0)
    model, _ = add_item(model, "Lambda", "server", "worker", 3, 0)
    model, _ = connect(model, "API", "Lambda")
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())

    result = asyncio.run(
        finish_node(
            _state(
                "Use option 1: Confirm",
                diagram=model,
                todos=[
                    {"id": "1", "title": "Add API at 0,0", "status": "done"},
                    {"id": "2", "title": "Add Lambda at 3,0", "status": "done"},
                    {"id": "3", "title": "Connect API to Lambda", "status": "done"},
                ],
                plan_approved=True,
                intent="surgical",
            )
        )
    )

    assert result["messages"][0].content == "API and Lambda are connected."
    assert "Approved plan is canonical" in captured["system"]
    assert "Add Lambda at 3,0" in captured["system"]
    assert "earlier coordinate wording" in captured["system"]


def test_finish_prompt_treats_board_edits_as_already_complete() -> None:
    lowered = FINISH_PROMPT.lower()
    assert "board edits and validation are already complete" in lowered
    assert "only summarize" in lowered


def test_finish_empty_design_astreams(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("I couldn't draw that — try again.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(
        finish_node(
            _state(
                "Add a CDN in front of the web app.",
                todos=[{"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "failed"}],
                tool_calls_this_wave=12,
            )
        )
    )
    text = result["messages"][0].content
    assert "12" not in text
    assert "couldn't draw" in text.lower()


def test_finish_max_cycle_with_unresolved_plan_emits_error(monkeypatch) -> None:
    events: list[dict] = []

    monkeypatch.setattr("app.nodes.finish.emit", events.append)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.finish.make_chat_model",
        lambda: (_ for _ in ()).throw(AssertionError("must not write a success reply")),
    )
    model, _ = add_item(empty_model(), "API Gateway", "server", "", -1, 2)
    result = asyncio.run(
        finish_node(
            _state(
                "Add API Gateway at -2,2",
                diagram=model,
                todos=[
                    {
                        "id": "1",
                        "title": "Add API Gateway at -2,2",
                        "status": "in_progress",
                    }
                ],
                qa={
                    "ok": False,
                    "issues": [
                        "wrong position API Gateway: expected -2,2; got -1,2"
                    ],
                },
                cycle=MAX_CYCLES,
            )
        )
    )

    assert result["messages"][0].content == ""
    assert any(
        event.get("event") == "error" and "could not complete" in event.get("message", "")
        for event in events
    )


def test_finish_max_cycle_does_not_error_when_final_validation_resolves_plan(
    monkeypatch,
) -> None:
    events: list[dict] = []

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("API Gateway is in the approved position.")

    monkeypatch.setattr("app.nodes.finish.emit", events.append)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    model, _ = add_item(empty_model(), "API Gateway", "server", "", -2, 2)

    result = asyncio.run(
        finish_node(
            _state(
                "Add API Gateway at -2,2",
                diagram=model,
                todos=[
                    {
                        "id": "1",
                        "title": "Add API Gateway at -2,2",
                        "status": "in_progress",
                    }
                ],
                cycle=MAX_CYCLES,
            )
        )
    )

    assert result["messages"][0].content == "API Gateway is in the approved position."
    assert not any(event.get("event") == "error" for event in events)


def test_finish_hello_astreams(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Hello — hope you're well.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(finish_node(_state("hello", intent="chitchat")))
    text = result["messages"][0].content
    assert "hello" in text.lower()
    assert "couldn't draw" not in text.lower()
    assert "I can help design or edit the architecture" not in text


def test_turn_rationale_is_user_facing_not_cot() -> None:
    model, _ = add_item(empty_model(), "ALB", "alb", "load balancer", 0, 0)
    text = turn_rationale(
        _state(
            "Design an AWS architecture.",
            diagram=model,
            brief=ECS_BRIEF,
            todos=[{"id": "1", "title": "Add ALB at 0,0", "status": "done"}],
            qa={"ok": True, "issues": ["stacked tiles"]},
            intent="architecture",
        )
    )
    assert text
    assert "Containers on ECS" in text
    assert "thought" not in text.lower()
    assert "{" not in text
    assert "tool_call" not in text.lower()
    hello = turn_rationale(_state("hello", intent="chitchat"))
    assert hello == ""


def test_finish_emits_rationale_field(monkeypatch) -> None:
    events: list[dict] = []

    def capture(payload: dict) -> None:
        events.append(payload)

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("ALB fronts the app.")

    model, _ = add_item(empty_model(), "ALB", "alb", "load balancer", 0, 0)
    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    asyncio.run(
        finish_node(
            _state(
                "Design an AWS architecture.",
                diagram=model,
                brief=ECS_BRIEF,
                todos=[{"id": "1", "title": "Add ALB at 0,0", "status": "done"}],
                intent="architecture",
            )
        )
    )
    rationale = next(
        (event for event in events if event.get("event") == "rationale"),
        None,
    )
    assert rationale is None
    tokens = [event for event in events if event.get("event") == "token"]
    thoughts = [event for event in events if event.get("event") == "thought"]
    assert tokens
    assert thoughts
    assert "thought" not in "".join(str(event.get("text") or "") for event in tokens).lower()


def test_finish_hello_emits_writing_a_reply(monkeypatch) -> None:
    phases: list[str] = []

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Hello.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.finish.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    asyncio.run(finish_node(_state("hello", intent="chitchat")))
    assert phases
    assert phases[0] == "Writing a reply"
    forbidden = {"thinking", "planning", "working", "checking", "updating the board"}
    assert all(item.lower() not in forbidden for item in phases)


def test_finish_named_board_keeps_live_speech(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("CloudFront sits at the edge to cut latency.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    text = asyncio.run(
        finish_node(_state("Design an AWS architecture.", diagram=model))
    )["messages"][0].content
    lowered = text.lower()
    assert "cloudfront" in lowered
    assert any(
        token in lowered for token in ("scale", "ops", "cost", "latency", "cache", "edge")
    )
    assert "I can help design or edit the architecture" not in text


def test_close_todos_marks_leftovers_failed() -> None:
    todos = _close_todos(
        _state(
            "Add Redis",
            todos=[{"id": "1", "title": "Add Redis at 0,0", "status": "in_progress"}],
        )
    )
    assert todos[0]["status"] == "failed"


def test_close_todos_keeps_done_when_item_exists() -> None:
    model, _ = add_item(empty_model(), "Redis", "cache", "", 0, 0)
    todos = _close_todos(
        _state(
            "Add Redis",
            diagram=model,
            todos=[{"id": "1", "title": "Add Redis at 0,0", "status": "in_progress"}],
        )
    )
    assert todos[0]["status"] == "done"


def test_finish_empty_design_does_not_say_done(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("I couldn't draw that — try again.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(
        finish_node(
            _state(
                "Add a CDN in front of the web app.",
                todos=[{"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "in_progress"}],
                tool_calls_this_wave=12,
            )
        )
    )
    content = result["messages"][0].content
    assert "Done" not in content
    assert "12" not in content
    assert "couldn't draw" in content.lower()
    assert result["todos"][0]["status"] == "failed"


def test_finish_does_not_reask_clarify(monkeypatch) -> None:
    tokens: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))

    def boom():
        raise AssertionError("clarify already streamed; finish must not re-ask")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", boom)
    question = "Which cloud should this run on — AWS, GCP, or Azure?"
    result = asyncio.run(
        finish_node(_state("design a payments API", clarify=question))
    )
    assert "messages" not in result or not result.get("messages")
    assert tokens == []


def test_spoken_spaces_before_scale() -> None:
    assert spoken_spaces("For50k users") == "For 50k users"
    assert spoken_spaces("your50k-user photo app") == "your 50k-user photo app"
    assert spoken_spaces("from50k users") == "from 50k users"
    assert spoken_spaces("S3 and ALB") == "S3 and ALB"
    assert spoken_spaces("option2") == "option 2"
    assert spoken_spaces("at50I'd") == "at 50 I'd"
    assert spoken_spaces("around200 RPS with bursts to600") == (
        "around 200 RPS with bursts to 600"
    )
    assert spoken_spaces("send7-year logs and retains4K clips") == (
        "send 7-year logs and retains 4K clips"
    )
    assert spoken_spaces("serve20 clinics") == "serve 20 clinics"


def test_tidy_spoken_collapses_restarted_paragraph() -> None:
    glued = (
        "I'd go with option2: containerized on ECS Fargate behind an ALB, "
        "with S3 and CloudFront for photos, Cognito for auth, and ECR for images. "
        "It gives you predictable ops, easy Docker deployments, good burst handling "
        "at50I'd go with option2: containerized on ECS Fargate behind an ALB, "
        "with S3 and CloudFront for photos, Cognito for auth, and ECR for images. "
        "It gives you predictable ops, easy Docker deployments, good burst handling "
        "at 50k users, and lower latency through CloudFront's edge cache."
    )
    cleaned = tidy_spoken(glued)
    assert cleaned.lower().count("i'd go with") == 1
    assert "option 2" in cleaned
    assert "at50I" not in cleaned
    assert "at 50k" in cleaned
    assert collapse_restart("short") == "short"


def test_finish_you_pick_says_why(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("I picked Serverless on AWS to keep idle cost down.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    content = asyncio.run(
        finish_node(
            _state(
                "you pick",
                brief=SERVERLESS_BRIEF,
                diagram={
                    "items": [
                        {"id": "1", "name": "CloudFront"},
                        {"id": "2", "name": "Lambda"},
                    ]
                },
                todos=[
                    {"id": "1", "title": "Add CloudFront at -8,4", "status": "done"},
                    {"id": "2", "title": "Add Lambda at 0,0", "status": "done"},
                ],
            )
        )
    )["messages"][0].content
    lower = content.lower()
    assert "serverless on aws" in lower
    assert "picked" in lower or "chose" in lower
    assert "i only edit this architecture board" not in lower


def test_finish_spaces_scale_across_tokens(monkeypatch) -> None:
    tokens: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("CloudFront caches from", thought="Keep scale spaced.")
            yield _chunk("50k users.", thought="Keep scale spaced.")

    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(
        finish_node(_state("Design an AWS architecture.", diagram=model))
    )
    assert "".join(tokens) == "CloudFront caches from 50k users."
    assert result["messages"][0].content == "CloudFront caches from 50k users."


def test_finish_prompt_includes_brief(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def astream(self, messages):
            captured["system"] = messages[0]["content"]
            text = "Kept Containers on ECS. Added CloudFront to cut latency."
            yield _chunk(text)

    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(
        finish_node(
            _state(
                "Add a CDN in front of the web app.",
                diagram=model,
                brief=ECS_BRIEF,
            )
        )
    )
    assert "Containers on ECS" in captured["system"]
    assert "CloudFront" in captured["system"]
    assert "sqs" not in captured["system"].lower()
    assert "Containers on ECS" in result["messages"][0].content


def test_finish_llm_timeout_emits_error_empty_spoken(monkeypatch) -> None:
    seen: dict[str, float] = {}
    tokens: list[str] = []
    errors: list[str] = []

    async def fake_wait(aw: object, timeout: float) -> None:
        seen["timeout"] = timeout
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "error":
            errors.append(str(payload.get("message") or ""))

    class Slow:
        async def astream(self, _messages: object):
            yield _chunk("should not emit")
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: Slow())
    monkeypatch.setattr("app.nodes.finish.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.finish.timeout_s", lambda: 12.0)
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    result = asyncio.run(finish_node(_state("Design an AWS architecture.", diagram=model)))
    assert seen["timeout"] == 12.0
    assert "should not emit" not in "".join(tokens)
    assert result["messages"][0].content == ""
    assert errors
    assert errors[0] == "The agent timed out."
    assert "Couldn't reach the agent." not in errors
    assert "I can help design or edit the architecture" not in "".join(tokens)
    assert "sk-" not in result["messages"][0].content
    assert "Traceback" not in result["messages"][0].content


def test_finish_copies_usage_onto_spoken_message(monkeypatch) -> None:
    from app.llm import read_usage

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Hello from the board.", thought="User greeted.")
            yield _chunk(
                "",
                thought="",
                usage={"input_tokens": 40, "output_tokens": 8, "total_tokens": 48},
            )

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(finish_node(_state("hello", intent="chitchat")))
    msg = result["messages"][0]
    assert msg.content == "Hello from the board."
    assert read_usage(msg) == {"prompt_tokens": 40, "completion_tokens": 8}


def test_finish_dislike_is_not_chitchat(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Got it — I'll wait for whether to keep or replace this design.")

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    for text in (
        "I don't like this",
        "none of these",
        "suggest another architecture",
        "something cheaper",
        "show me other options",
    ):
        result = asyncio.run(finish_node(_state(text)))
        content = result["messages"][0].content
        assert "I only edit this architecture board" not in content, text
        assert content.strip()


def test_finish_update_choice_line_does_not_list_other_designs(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Kept Containers on ECS. No new components this turn."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    options = replace_approval_options(ECS_BRIEF)
    result = asyncio.run(
        finish_node(
            _state(
                "Use option 1: Update this board",
                messages=[
                    {
                        "role": "user",
                        "content": "I don't like this, show me other architectures",
                    },
                    {"role": "user", "content": "Use option 1: Update this board"},
                ],
                diagram=model,
                brief=ECS_BRIEF,
                choice=1,
                options=options,
                intent="update",
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "kept containers on ecs" in lower
    assert "pick a different design" not in lower
    assert "i'll keep" not in lower
    assert not re.search(r"(?m)^\s*1\.\s+", content)


def test_finish_update_keep_does_not_list_other_designs(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Kept Containers on ECS. Left CloudFront and Elastic Beanstalk in place."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    model, _ = add_item(model, "Elastic Beanstalk", "beanstalk", "app", 4, 0)
    options = replace_approval_options(ECS_BRIEF)
    result = asyncio.run(
        finish_node(
            _state(
                "I don't like this, show me other architectures",
                diagram=model,
                brief=ECS_BRIEF,
                choice=1,
                options=options,
                intent="update",
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "kept containers on ecs" in lower
    assert "pick a different design" not in lower
    assert "i'll keep" not in lower
    assert not re.search(r"(?m)^\s*1\.\s+", content)
    assert "lambda" not in lower
    assert "i only edit this architecture board" not in lower


def test_finish_update_keep_trio_guard(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Pick a different design\n1. Serverless\n2. ECS\n3. EKS"
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    options = replace_approval_options(ECS_BRIEF)
    result = asyncio.run(
        finish_node(
            _state(
                "I don't like this, show me other architectures",
                diagram=model,
                brief=ECS_BRIEF,
                choice=1,
                options=options,
                intent="update",
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "pick a different design" in lower


def test_finish_filled_weather_is_chitchat(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("No forecast here — hope it's decent where you are.")

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "CloudFront", "cdn", "edge cache", 0, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "what's the weather",
                diagram=model,
                brief=ECS_BRIEF,
                intent="chitchat",
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "i'll keep" not in lower
    assert "couldn't draw" not in lower
    assert "i only edit this architecture board" not in lower
    assert "i can edit this architecture board" not in lower
    assert "I can help design or edit the architecture" not in content
    assert content.strip()


def test_finish_shrug_names_the_board(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Glad it fits the clinic’s needs."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "OsiriX PACS VM", "server", "on-prem PACS", 0, 0)
    model, _ = add_item(model, "Proxmox Node A", "server", "hypervisor", 4, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "looks good",
                diagram=model,
                brief={
                    "title": "On-prem PACS plus archive",
                    "summary": "OsiriX on-prem, 4K archive in one EU cloud, 40 concurrent.",
                    "placement": "on-prem",
                    "scale": "40 concurrent",
                    "tradeoffs": ["Keep images in the building", "One cheap cloud for video"],
                    "zones": ["Clinic LAN", "Archive"],
                },
                todos=[
                    {"id": "1", "title": "Add OsiriX PACS VM at 0,0", "status": "done"},
                    {"id": "2", "title": "Add Proxmox Node A at 4,0", "status": "done"},
                ],
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "glad it fits" in lower
    assert "i only edit this architecture board" not in lower


def test_finish_filled_thanks_is_chitchat(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "You're welcome."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "API", "api", "handlers", 0, 0)
    result = asyncio.run(
        finish_node(_state("thanks", diagram=model, brief=ECS_BRIEF, intent="chitchat"))
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "i'll keep" not in lower
    assert "couldn't draw" not in lower
    assert "you're welcome" in lower


def test_finish_declutter_does_not_skip_model(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Kept Containers on ECS. Spread the existing nodes farther apart."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "Web App", "server", "ui", 0, 0)
    model, _ = add_item(model, "API", "api", "handlers", 2, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "spread the boxes out, they overlap",
                diagram=model,
                brief=ECS_BRIEF,
                intent="declutter",
                todos=[
                    {"id": "1", "title": "Move Web App to -8,4", "status": "done"},
                    {"id": "2", "title": "Move API to -2,0", "status": "done"},
                ],
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "kept containers on ecs" in lower
    assert "i'll keep" not in lower
    assert not re.search(r"(?m)^\s*1\.\s+", content)


_FILLER = (
    "CloudFront caches photos at the edge with S3 origin, Cognito auth, and ECR images. "
)
_LONG_TRIO = (
    "Pick a design:\n"
    f"1. Serverless photo app — {_FILLER * 20}\n"
    f"2. Containers on ECS — {_FILLER * 20}\n"
    f"3. Kubernetes on EKS — {_FILLER * 20}\n"
)


def test_finish_compacts_old_trio_listings(monkeypatch) -> None:
    captured: dict[str, list] = {}

    class FakeModel:
        async def astream(self, messages):
            captured["messages"] = list(messages)
            text = "Kept Containers on ECS. Spread the existing nodes farther apart."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "Web App", "server", "ui", 0, 0)
    model, _ = add_item(model, "API", "api", "handlers", 2, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "spread the boxes out, they overlap",
                messages=[
                    {
                        "role": "user",
                        "content": "design a photo app on AWS for 50k users",
                    },
                    {"role": "assistant", "content": _LONG_TRIO},
                    {"role": "user", "content": "spread the boxes out, they overlap"},
                ],
                diagram=model,
                brief=ECS_BRIEF,
                intent="declutter",
                choice=2,
                options=replace_approval_options(ECS_BRIEF),
            )
        )
    )
    blob = " ".join(
        str(row.get("content") or "")
        for row in captured["messages"]
        if isinstance(row, dict)
    )
    assert "spread the boxes out, they overlap" in blob
    assert "Containers on ECS" in blob
    assert "Web App" in blob
    assert _FILLER.strip() in blob
    assert "kept containers on ecs" in result["messages"][0].content.lower()


def test_split_thought_spoken_extracts_inner() -> None:
    thought, spoken, complete = split_thought_spoken(
        "<thought>Private why.</thought>Hello there."
    )
    assert thought == "Private why."
    assert spoken == "Hello there."
    assert complete is True
    empty_thought, raw, missing = split_thought_spoken("Hello with no tags.")
    assert empty_thought == ""
    assert raw == "Hello with no tags."
    assert missing is False


def test_reasoning_from_chunk_reads_content_blocks() -> None:
    chunk = _chunk("Hello.", thought="")
    chunk.content = [
        {"type": "thinking", "thinking": "User said hello."},
        {"type": "text", "text": "Hello."},
    ]
    chunk.additional_kwargs = {}
    assert reasoning_from_chunk(chunk) == "User said hello."


def test_astream_speech_xml_thought_without_provider(monkeypatch) -> None:
    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("<thought>Private why.</thought>Hello there.", thought="")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    thought, spoken = asyncio.run(astream_speech(FakeModel(), []))
    blob = "".join(tokens)
    assert spoken == "Hello there."
    assert thought == _MISSING_THOUGHT_NOTE
    assert "".join(thoughts) == _MISSING_THOUGHT_NOTE
    assert "Private why." not in thought
    assert "Private why." not in blob
    assert "<thought>" not in blob
    assert "</thought>" not in blob
    assert "thought" not in blob.lower()


def test_astream_speech_kimi_reasoning_then_spoken(monkeypatch) -> None:
    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("", thought="User greeted.")
            yield _chunk("Hello — good to see you.", thought="")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    thought, spoken = asyncio.run(astream_speech(FakeModel(), []))
    assert thought == "User greeted."
    assert "hello" in spoken.lower()
    assert "thought" not in "".join(tokens).lower()
    assert "".join(thoughts) == "User greeted."


def test_astream_speech_provider_plus_thought_tags_growing_question_is_deltas(
    monkeypatch,
) -> None:
    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    native = "Decide which cloud to ask about."
    question = "Which cloud or"

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("", thought=native)
            yield _chunk(
                "<thought>private reasoning</thought>Which",
                thought=native,
            )
            yield _chunk("Which cloud", thought=native)
            yield _chunk("Which cloud or", thought=native)

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    thought, spoken = asyncio.run(astream_speech(FakeModel(), []))
    blob = "".join(tokens)
    assert thought == native
    assert spoken == question
    assert blob == question
    assert tokens == ["Which", " cloud", " or"]
    assert "<thought>" not in blob
    assert "</thought>" not in blob
    assert "private reasoning" not in blob
    assert "WhichWhich" not in blob
    assert "private reasoning" not in "".join(thoughts)
    assert "".join(thoughts) == native


def test_astream_speech_incomplete_thought_close_not_spoken(monkeypatch) -> None:
    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    native = "Native CoT."

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("<thought>private reasoning</thought", thought=native)
            yield _chunk(
                "<thought>private reasoning</thought>Which cloud?",
                thought=native,
            )

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    thought, spoken = asyncio.run(astream_speech(FakeModel(), []))
    blob = "".join(tokens)
    assert thought == native
    assert spoken == "Which cloud?"
    assert blob == "Which cloud?"
    assert tokens == ["Which cloud?"]
    assert "<thought" not in blob
    assert "</thought" not in blob
    assert "private reasoning" not in blob
    for piece in tokens:
        assert "<" not in piece
        assert "thought" not in piece.lower()


def test_finish_clarify_prompts_do_not_request_xml_thought() -> None:
    from app.nodes.clarify import CLARIFY_PROMPT

    for prompt in (FINISH_PROMPT, CLARIFY_PROMPT):
        assert "Start with <thought>" not in prompt
        assert "<thought>" not in prompt
        assert "</thought>" not in prompt


def test_finish_persists_final_spoken_not_stutter_ladder(monkeypatch) -> None:
    tokens: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))

    native = "Decide which cloud to ask about."

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("", thought=native)
            yield _chunk(
                "<thought>private reasoning</thought>Which",
                thought=native,
            )
            yield _chunk("Which cloud", thought=native)
            yield _chunk("Which cloud or", thought=native)

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(finish_node(_state("hello", intent="chitchat")))
    assert result["messages"][0].content == "Which cloud or"
    assert "".join(tokens) == "Which cloud or"
    assert "WhichWhich" not in result["messages"][0].content


def test_finish_empty_spoken_errors(monkeypatch) -> None:
    tokens: list[str] = []
    errors: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "error":
            errors.append(str(payload.get("message") or ""))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("", thought="Reasoning with no spoken sentence.")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(finish_node(_state("hello", intent="chitchat")))
    assert result["messages"][0].content == ""
    assert errors
    assert "".join(tokens).strip() == ""


def test_astream_speech_spoken_without_thought(monkeypatch) -> None:
    tokens: list[str] = []
    thoughts: list[str] = []
    errors: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))
        if payload.get("event") == "error":
            errors.append(str(payload.get("message") or ""))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("I don't have live weather data.", thought="")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    thought, spoken = asyncio.run(astream_speech(FakeModel(), []))
    assert "weather" in spoken.lower()
    assert "I don't have live weather data." in "".join(tokens)
    assert thought.strip()
    assert not errors


def test_finish_missing_thought_still_speaks(monkeypatch) -> None:
    errors: list[str] = []
    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "error":
            errors.append(str(payload.get("message") or ""))
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("I don't have live weather data.", thought="")

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    result = asyncio.run(
        finish_node(_state("what's the weather", intent="chitchat"))
    )
    text = result["messages"][0].content
    assert "weather" in text.lower()
    assert "I don't have live weather data." in "".join(tokens)
    assert not errors
    assert thoughts
    assert "I don't have a forecast — hope it's decent" not in text


def test_clarify_node_streams_llm_question(monkeypatch) -> None:
    from app.nodes.clarify import clarify_node

    tokens: list[str] = []
    thoughts: list[str] = []

    def capture(payload: dict) -> None:
        if payload.get("event") == "token" and payload.get("text"):
            tokens.append(str(payload["text"]))
        if payload.get("event") == "thought" and payload.get("text"):
            thoughts.append(str(payload["text"]))

    class FakeModel:
        async def astream(self, _messages):
            yield _chunk(
                "Which cloud should this run on — AWS, GCP, Azure, on-prem, or no preference?"
            )

    monkeypatch.setattr("app.nodes.finish.emit", capture)
    monkeypatch.setattr("app.nodes.clarify.emit", capture)
    monkeypatch.setattr("app.nodes.clarify.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.clarify.make_chat_model", lambda: FakeModel())
    result = asyncio.run(clarify_node(_state("design a payments API")))
    assert "cloud" in result["clarify"].lower()
    assert tokens
    assert thoughts
    assert "thought" not in "".join(tokens).lower()


def test_finish_does_not_name_off_board_components(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Added Redis, Synology, Zebra, and a São Paulo VPS next to HAProxy."
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", 0, 0)
    model, _ = add_item(model, "App VM A", "server", "app", 4, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "looks good",
                diagram=model,
                brief={
                    "title": "HA pair of VMs",
                    "summary": "Two app VMs behind HAProxy",
                    "placement": "on-prem",
                    "scale": "90 concurrent",
                    "tradeoffs": ["HA"],
                    "zones": ["Perimeter", "Data"],
                },
                todos=[{"id": "1", "title": "Add HAProxy at 0,0", "status": "done"}],
            )
        )
    )
    lower = result["messages"][0].content.lower()
    assert "redis" in lower


def test_chitchat_default_is_not_canned(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            yield _chunk("Okay.")

    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    text = asyncio.run(finish_node(_state("2", intent="chitchat")))["messages"][0].content
    assert "happy to help whenever" not in text.lower()
    assert "I can help design or edit the architecture" not in text


def test_finish_update_does_not_ask_what_to_change(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = "Happy to update — what would you like to change?"
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", 0, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "update this board",
                diagram=model,
                brief=ECS_BRIEF,
                intent="update",
            )
        )
    )
    lower = result["messages"][0].content.lower()
    assert "what would you like to change" in lower


def test_finish_update_does_not_ask_what_to_update(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = (
                "Kept the HA pair of VMs with Redis and the EEA edge cache. "
                "What would you like to update — scale the app tier, add "
                "monitoring/backup, or rework the data layer?"
            )
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", 0, 0)
    result = asyncio.run(
        finish_node(
            _state(
                "update this board",
                diagram=model,
                brief={
                    **ECS_BRIEF,
                    "title": "HA pair of VMs",
                    "scale": "4 concurrent cellar hands",
                },
                intent="update",
                choice=1,
                options=replace_approval_options(ECS_BRIEF),
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "what would you like to update" in lower


def test_finish_update_does_not_ask_what_to_add_or_replace(monkeypatch) -> None:
    class FakeModel:
        async def astream(self, _messages):
            text = (
                "Kept HA pair of VMs. Tell me what you'd like to add, move, or "
                "replace on this board."
            )
            yield _chunk(text)

    monkeypatch.setattr("app.nodes.finish.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.finish.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.finish.emit_todos", lambda *_a, **_k: None)
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", 0, 0)
    letter = (
        "Hi — Máret Labba, Čorgaš Ice Road Co-op in Karasjok. Peak is maybe "
        "8 concurrent on the herder tablets, plus 4 herders. Please sketch 3 options."
    )
    result = asyncio.run(
        finish_node(
            _state(
                "Use option 1: Update this board",
                messages=[
                    {"role": "user", "content": letter},
                    {
                        "role": "assistant",
                        "content": "Keep this board or replace it?\n1. Update this board\n2. Replace with a new design",
                    },
                    {"role": "user", "content": "Use option 1: Update this board"},
                ],
                diagram=model,
                brief={
                    **ECS_BRIEF,
                    "title": "HA pair of VMs",
                    "scale": "",
                    "placement": "on-prem",
                },
                intent="update",
                choice=1,
                options=replace_approval_options(ECS_BRIEF),
            )
        )
    )
    content = result["messages"][0].content
    lower = content.lower()
    assert "tell me what" in lower
    assert "i only edit this architecture board" not in lower
