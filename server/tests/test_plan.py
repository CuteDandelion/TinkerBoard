import asyncio
import json

import pytest
from langchain.messages import AIMessage

from app.diagram import add_item, empty_model
from app.graph import after_plan, after_start, _initial_state
from app.nodes.common import (
    PLAN_CONFIRM_TITLE,
    PLAN_PREVIEW_HINT,
    fallback_options,
    fallback_todos,
    is_architecture_options,
    is_plan_agreement,
    is_plan_gate,
    merge_plan_todos,
    needs_replace_approval,
    plan_approval_options,
    plan_todos_from_options,
    preflight_plan_layout,
    reconcile_explicit_plan_facts,
    sanitize_todos,
)
from app.nodes.plan import plan_node
from app.state import BoardState

_FORBIDDEN_CHIPS = {
    "thinking",
    "planning",
    "working",
    "checking",
    "updating the board",
}


def _state(user: str) -> BoardState:
    return {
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


def test_fallback_todos_hello_and_weather_are_empty() -> None:
    assert fallback_todos("hello") == []
    assert fallback_todos("what's the weather") == []
    assert fallback_todos("hi") == []


def test_fallback_todos_rename() -> None:
    todos = fallback_todos("rename the API to BFF")
    assert len(todos) == 1
    assert todos[0]["title"] == "Rename API to BFF"


def test_fallback_todos_does_not_title_weather() -> None:
    todos = fallback_todos("what's the weather")
    assert all("weather" not in (todo.get("title") or "").lower() for todo in todos)


def test_fallback_todos_architecture_keeps_title() -> None:
    user = "Add a CDN in front of the web app."
    todos = fallback_todos(user)
    titles = [todo["title"] for todo in todos]
    assert todos
    assert user not in titles
    assert user[:80] not in titles
    assert any("CDN" in title or "CloudFront" in title for title in titles)
    assert all(
        title.lower().startswith("add ") or title.lower().startswith("connect ")
        for title in titles
    )


def test_sanitize_todos_drops_raw_user_sentence() -> None:
    user = "Add a CDN in front of the web app."
    todos = sanitize_todos([{"id": "1", "title": user, "status": "pending"}], user)
    titles = [todo["title"] for todo in todos]
    assert user not in titles
    assert any("CDN" in title or "CloudFront" in title for title in titles)


def test_sanitize_todos_keeps_lookup_titles() -> None:
    user = "Add an ALB in front of ECS and check current AWS CDN guidance."
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Search icons for alb", "status": "pending"},
            {
                "id": "2",
                "title": "Search the web for current AWS CDN guidance",
                "status": "pending",
            },
            {"id": "3", "title": "Add ALB at 0,0", "status": "pending"},
            {"id": "4", "title": "Connect ALB to ECS", "status": "pending"},
            {"id": "5", "title": user, "status": "pending"},
        ],
        user,
    )
    titles = [todo["title"] for todo in todos]
    assert "Search icons for alb" in titles
    assert "Search the web for current AWS CDN guidance" in titles
    assert any(title.lower().startswith("add alb") for title in titles)
    assert any("connect alb to ecs" in title.lower() for title in titles)
    assert user not in titles


def test_sanitize_todos_fits_lookups_and_mutations_at_max() -> None:
    from app.state import MAX_TODOS

    assert MAX_TODOS == 20
    planned = [
        {"id": "1", "title": "Search icons for alb", "status": "pending"},
        {
            "id": "2",
            "title": "Search the web for current AWS CDN guidance",
            "status": "pending",
        },
    ]
    planned.extend(
        {
            "id": str(index + 3),
            "title": f"Add Service{index} at 0,0",
            "status": "pending",
        }
        for index in range(MAX_TODOS - 2)
    )
    todos = sanitize_todos(planned, "design a mixed-cloud inventory API")
    titles = [todo["title"] for todo in todos]
    assert len(todos) == MAX_TODOS
    assert "Search icons for alb" in titles
    assert "Search the web for current AWS CDN guidance" in titles


def test_plan_preflights_colliding_add_coordinates_before_confirmation(
    monkeypatch,
) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=(
                    '{"todos":['
                    '{"id":"1","title":"Add API at 0,0"},'
                    '{"id":"2","title":"Add Lambda at 2,0"},'
                    '{"id":"3","title":"Connect API to Lambda"}'
                    "]}"
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    state = _state("Add an API and Lambda, connected.")
    state["diagram"] = empty_model()
    state["intent"] = "surgical"
    result = asyncio.run(plan_node(state))

    assert [todo["title"] for todo in result["todos"]] == [
        "Add API at 0,0",
        "Add Lambda at 3,0",
        "Connect API to Lambda",
    ]
    assert plan_todos_from_options(result["options"]) == result["todos"]


def test_preflight_normalizes_coordinate_less_and_punctuated_adds() -> None:
    coordinate_less = preflight_plan_layout(
        [{"id": "1", "title": "Add Redis", "status": "pending"}],
        empty_model(),
    )
    punctuated = preflight_plan_layout(
        [
            {"id": "1", "title": "Add API at 0,0.", "status": "pending"},
            {"id": "2", "title": "Add Lambda at 2,0.", "status": "pending"},
        ],
        empty_model(),
    )

    assert coordinate_less[0]["title"] == "Add Redis at -8,4"
    assert [todo["title"] for todo in punctuated] == [
        "Add API at 0,0",
        "Add Lambda at 3,0",
    ]


def test_approved_replacement_preflights_against_an_empty_board(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(content='{"todos":[{"id":"1","title":"Add Redis"}]}')

    existing, _ = add_item(empty_model(), "Redis", "server", "old cache", 0, 0)
    state = _state("Build the approved fresh Redis design.")
    state["diagram"] = existing
    state["intent"] = "architecture"
    state["replace_approved"] = True
    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)

    result = asyncio.run(plan_node(state))

    assert result["todos"] == [
        {"id": "1", "title": "Add Redis at -8,4", "status": "pending"}
    ]
    assert result["options"][0]["id"] == "do-it-replace"
    assert result["options"][0]["tradeoffs"] == ["Wipes existing nodes"]


def test_plan_rejects_raw_user_sentence(monkeypatch) -> None:
    user = "Add a CDN in front of the web app."

    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(content=json.dumps({"todos": [{"title": user}]}))

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    result = asyncio.run(plan_node(_state(user)))
    titles = [todo["title"] for todo in result["todos"]]
    assert user not in titles
    assert any("CDN" in title or "CloudFront" in title for title in titles)


def test_plan_keeps_lookup_todos_from_model(monkeypatch) -> None:
    user = "Make this architecture more reliable for 50k users"

    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=json.dumps(
                    {
                        "todos": [
                            {"title": "Search icons for alb"},
                            {
                                "title": "Search the web for current AWS CDN guidance",
                            },
                            {"title": "Add ALB at 0,0"},
                            {"title": "Connect ALB to ECS"},
                        ]
                    }
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state(user)
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 1
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert "Search icons for alb" in titles
    assert "Search the web for current AWS CDN guidance" in titles
    assert any(title.lower().startswith("add alb") for title in titles)
    assert user not in titles
    assert is_plan_gate(result.get("options"))


def test_after_plan_empty_goes_to_finish() -> None:
    assert after_plan(_state("hello")) == "finish"


def test_after_plan_constraint_recap_finishes_while_preserving_choices() -> None:
    state = _state("Summarize the hard constraints. Do not change the board.")
    state["intent"] = "chitchat"
    state["options"] = fallback_options(
        user_text="AWS in one EU region, PostgreSQL, 7-year audit, no Kubernetes"
    )

    assert after_plan(state) == "finish"


def test_after_plan_open_todos_awaits_plan_gate() -> None:
    state = _state("Add Redis")
    state["todos"] = [{"id": "1", "title": "Add Redis", "status": "pending"}]
    assert after_plan(state) == "await_choice"
    state["plan_approved"] = True
    assert after_plan(state) == "execute"


def test_after_plan_open_todos_execute_after_cycle() -> None:
    state = _state("Add Redis")
    state["todos"] = [{"id": "1", "title": "Add Redis", "status": "pending"}]
    state["cycle"] = 1
    assert after_plan(state) == "execute"


def test_emit_phase_fallback_is_working_on_your_question(monkeypatch) -> None:
    captured: list[dict] = []
    monkeypatch.setattr("app.nodes.common.emit", lambda payload: captured.append(payload))
    from app.nodes.common import emit_phase

    emit_phase("unknown")
    emit_phase("plan", "Updating the board")
    emit_phase("plan", "Thinking")
    emit_phase("execute", "Working")
    summaries = [item["summary"] for item in captured]
    assert summaries[0] == "Working on your question"
    assert all(str(item).lower() not in _FORBIDDEN_CHIPS for item in summaries)


def test_plan_architecture_letter_does_not_emit_confirm(monkeypatch) -> None:
    def boom():
        raise AssertionError("empty architecture letter must not plan todos")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    user = (
        "Hi — Maija at a Helsinki clinic. Please sketch something we could actually run. "
        "Keep the PACS on-prem. We will not run Kubernetes. Peak 40 concurrent. "
        "Please don't suggest EKS.\n\nSecond paragraph with a local print queue and Starlink."
    )
    for intent in ("surgical", "update", "declutter", "replace"):
        state = _state(user)
        state["intent"] = intent
        result = asyncio.run(plan_node(state))
        assert result["todos"] == []
        assert not is_plan_gate(result.get("options"))
        assert after_plan({**state, **result}) == "finish"


def test_plan_surgical_calls_llm_first(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=json.dumps(
                    {"todos": [{"id": "1", "title": "Add CloudFront CDN at -4,4"}]}
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    result = asyncio.run(plan_node(_state("Add a CDN in front of the web app.")))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert any("cdn" in title.lower() or "cloudfront" in title.lower() for title in titles)
    assert is_plan_gate(result.get("options"))
    assert result["options"][0]["id"] == "do-it"
    assert result["options"][0]["title"] == PLAN_CONFIRM_TITLE
    assert len(result["options"]) == 1
    assert not any(option["id"] == "change-plan" for option in result["options"])
    option_titles = [todo["title"] for todo in result["options"][0]["todos"]]
    for title in titles:
        assert title in option_titles
    assert not result.get("plan_approved")
    merged: BoardState = {**_state("Add a CDN in front of the web app."), **result}
    assert after_plan(merged) == "await_choice"


def test_plan_llm_timeout_errors_not_fallback(monkeypatch) -> None:
    async def cancel(aw: object, timeout: float) -> None:
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    monkeypatch.setattr("app.nodes.plan.asyncio.wait_for", cancel)
    monkeypatch.setattr(
        "app.nodes.plan.fallback_todos",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("fallback_todos")),
    )
    with pytest.raises(TimeoutError):
        asyncio.run(plan_node(_state("Add a CDN in front of the web app.")))


def test_plan_wait_for_uses_timeout_s(monkeypatch) -> None:
    seen: dict[str, float] = {}

    async def fake_wait(aw: object, timeout: float) -> None:
        seen["timeout"] = timeout
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.plan.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.plan.timeout_s", lambda: 12.0)
    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state("Make this architecture more reliable for 50k users")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 1
    with pytest.raises(TimeoutError):
        asyncio.run(plan_node(state))
    assert seen["timeout"] == 12.0


def test_plan_hello_skips_llm(monkeypatch) -> None:
    def boom():
        raise AssertionError("plan should not call the model for hello")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    result = asyncio.run(plan_node(_state("hello")))
    assert result["todos"] == []


def test_plan_thanks_after_lunch_skips_preview(monkeypatch) -> None:
    def boom():
        raise AssertionError("chitchat should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    user = (
        "thanks, I'll walk this to our VP after lunch. "
        "did you catch the game last night?"
    )
    for extra in ({}, {"intent": "chitchat"}):
        state = _state(user)
        state.update(extra)  # type: ignore[typeddict-item]
        state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
        result = asyncio.run(plan_node(state))
        assert result["todos"] == []
        assert not is_plan_gate(result.get("options"))
        assert not result.get("plan_approved")
        merged: BoardState = {**state, **result}
        assert after_plan(merged) == "finish"


def test_plan_hello_emits_writing_a_reply(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("plan should not call the model for hello")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.plan.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    for extra in ({}, {"intent": "chitchat"}):
        phases.clear()
        state = _state("hello")
        state.update(extra)  # type: ignore[typeddict-item]
        result = asyncio.run(plan_node(state))
        assert result["todos"] == []
        assert not is_plan_gate(result.get("options"))
        assert phases
        assert phases[0] == "Writing a reply"
        assert all(item.lower() not in _FORBIDDEN_CHIPS for item in phases)
        assert "Drafting board edits" not in phases


def test_plan_architecture_letter_does_not_flash_drafting_board_edits(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("empty architecture letter must not plan todos")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.plan.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    user = (
        "Hi — Maija at a Helsinki clinic. Please sketch something we could actually run. "
        "Keep the PACS on-prem. We will not run Kubernetes. Peak 40 concurrent.\n\n"
        "Second paragraph with a local print queue and Starlink."
    )
    state = _state(user)
    state["intent"] = "update"
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert "Drafting board edits" not in phases


def test_plan_redraw_from_scratch_emits_wipe_gate(monkeypatch) -> None:
    def boom():
        raise AssertionError("wipe gate should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    from app.nodes.common import is_wipe_gate, needs_wipe_approval

    state = _state("redraw the whole board from scratch")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    assert needs_wipe_approval("redraw the whole board from scratch", state["diagram"])
    assert not needs_replace_approval("redraw the whole board from scratch", state["diagram"])
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert result["choice"] is None
    titles = [option["title"] for option in result["options"]]
    assert titles == ["Confirm wipe", "No"]
    assert [option["id"] for option in result["options"]] == ["confirm-wipe", "keep-board"]
    assert is_wipe_gate(result["options"])
    assert "Update this board" not in titles
    assert "Clear the board" not in titles
    assert not is_plan_gate(result["options"])
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_plan_update_keep_does_not_emit_drafting_three(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("update keep should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.plan.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    from app.nodes.common import replace_approval_options

    brief = {
        "title": "HA pair of VMs",
        "summary": "Two app VMs behind HAProxy",
        "placement": "on-prem",
        "scale": "4 concurrent cellar hands",
        "tradeoffs": ["HA"],
        "zones": ["Perimeter", "Data"],
    }
    state = _state("Use option 1: Update this board")
    state["diagram"] = {
        "items": [
            {"id": "1", "name": "HAProxy"},
            {"id": "2", "name": "App VM A"},
        ]
    }
    state["brief"] = brief
    state["choice"] = 1
    state["intent"] = "update"
    state["options"] = replace_approval_options(brief)
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert after_plan({**state, **result}) == "finish"
    assert all("drafting three" not in (item or "").lower() for item in phases)


def test_plan_update_choice_line_skips_model(monkeypatch) -> None:
    def boom():
        raise AssertionError("update keep should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    from app.nodes.common import replace_approval_options

    brief = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost"],
        "zones": ["Public edge", "App", "Data"],
    }
    state = _state("Use option 1: Update this board")
    state["messages"] = [
        {"role": "user", "content": "I don't like this, show me other architectures"},
        {"role": "user", "content": "Use option 1: Update this board"},
    ]
    state["diagram"] = {
        "items": [
            {"id": "cf", "name": "CloudFront"},
            {"id": "eb", "name": "Elastic Beanstalk"},
        ]
    }
    state["brief"] = brief
    state["choice"] = 1
    state["options"] = replace_approval_options(brief)
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert result["choice"] == 1
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_wipe_no_keeps_board(monkeypatch) -> None:
    def boom():
        raise AssertionError("wipe No should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    from app.nodes.common import wipe_approval_options

    state = _state("Use option 2: No")
    state["messages"] = [
        {"role": "user", "content": "wipe the board"},
        {"role": "user", "content": "Use option 2: No"},
    ]
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 2
    state["options"] = wipe_approval_options()
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not result.get("replace_approved")
    assert (result.get("diagram") or state["diagram"]).get("items")
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_confirm_wipe_empties_board(monkeypatch) -> None:
    def boom():
        raise AssertionError("confirm wipe should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit", lambda *_a, **_k: None)
    from app.nodes.common import wipe_approval_options

    state = _state("Use option 1: Confirm wipe")
    state["messages"] = [
        {"role": "user", "content": "wipe the board"},
        {"role": "user", "content": "Use option 1: Confirm wipe"},
    ]
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 1
    state["options"] = wipe_approval_options()
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not (result.get("diagram") or {}).get("items")
    assert not result.get("replace_approved")
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_confirm_wipe_redesign_proposes(monkeypatch) -> None:
    def boom():
        raise AssertionError("confirm wipe should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit", lambda *_a, **_k: None)
    from app.nodes.common import wipe_approval_options

    state = _state("Use option 1: Confirm wipe")
    state["messages"] = [
        {"role": "user", "content": "redraw the whole board from scratch"},
        {"role": "user", "content": "Use option 1: Confirm wipe"},
    ]
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 1
    state["options"] = wipe_approval_options()
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not (result.get("diagram") or {}).get("items")
    assert result.get("replace_approved") is True
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "propose"


def test_plan_dislike_emits_replace_titles(monkeypatch) -> None:
    def boom():
        raise AssertionError("replace gate should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    state = _state("I don't like this")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    titles = [option["title"] for option in result["options"]]
    assert titles == ["Update this board", "Replace with a new design"]
    assert not is_plan_gate(result["options"])
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_plan_dislike_cards_mention_brief_title(monkeypatch) -> None:
    def boom():
        raise AssertionError("replace gate should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    state = _state("I don't like this")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["brief"] = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost", "You patch tasks"],
        "zones": ["Public edge", "App", "Data"],
    }
    result = asyncio.run(plan_node(state))
    assert len(result["options"]) == 2
    keep, replace = result["options"]
    assert keep["id"] == "keep-surgical"
    assert replace["id"] == "replace-board"
    assert "Containers on ECS" in keep["summary"]
    assert "Containers on ECS" in replace["summary"]
    assert "current nodes" not in keep["summary"].lower()
    assert "clear the board" not in replace["summary"].lower()


def test_plan_update_intent_does_not_add_service(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(content=json.dumps({"todos": []}))

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state("update this board")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]}
    state["intent"] = "update"
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert not any(title.lower().startswith("add service") for title in titles)
    assert result.get("options") in (None, [])
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_declutter_clears_echoed_replace_gate(monkeypatch) -> None:
    from app.nodes.common import replace_approval_options

    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=json.dumps(
                    {
                        "todos": [
                            {"id": "1", "title": "Move Web App to -8,4"},
                            {"id": "2", "title": "Connect Web App to API"},
                        ]
                    }
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state("spread the boxes out, they overlap")
    state["diagram"] = {
        "items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]
    }
    state["intent"] = "declutter"
    state["options"] = replace_approval_options()
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert all(
        title.lower().startswith("move ") or title.lower().startswith("connect ")
        for title in titles
    )
    assert is_plan_gate(result.get("options"))
    assert [option["title"] for option in result["options"]] == [PLAN_CONFIRM_TITLE]
    assert not any(option["id"] == "change-plan" for option in result["options"])
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_plan_chitchat_clears_echoed_options(monkeypatch) -> None:
    def boom():
        raise AssertionError("chitchat plan should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    from app.nodes.common import fallback_options

    state = _state("thanks")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["intent"] = "chitchat"
    state["options"] = fallback_options()
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert result.get("options") == []
    assert not is_plan_gate(result.get("options"))
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_chitchat_filled_empty_todos(monkeypatch) -> None:
    def boom():
        raise AssertionError("chitchat plan should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    state = _state("what's the weather")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]}
    state["intent"] = "chitchat"
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not result.get("options")
    assert not is_plan_gate(result.get("options"))
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_declutter_filled_move_connect(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=json.dumps(
                    {
                        "todos": [
                            {"id": "1", "title": "Add Kafka at 0,0"},
                            {"id": "2", "title": "Move Web App to -8,4"},
                            {"id": "3", "title": "Move API to -2,0"},
                            {"id": "4", "title": "Connect Web App to API"},
                        ]
                    }
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state("spread the boxes out, they overlap")
    state["diagram"] = {
        "items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]
    }
    state["intent"] = "declutter"
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert all(
        title.lower().startswith("move ") or title.lower().startswith("connect ")
        for title in titles
    )
    assert not any(title.lower().startswith("add ") for title in titles)
    assert any("Web App" in title for title in titles)
    assert any("API" in title for title in titles)
    assert is_plan_gate(result.get("options"))
    assert [option["title"] for option in result["options"]] == [PLAN_CONFIRM_TITLE]
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_plan_declutter_timeout_errors_not_fallback(monkeypatch) -> None:
    async def cancel(aw: object, timeout: float) -> None:
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    monkeypatch.setattr("app.nodes.plan.asyncio.wait_for", cancel)
    monkeypatch.setattr(
        "app.nodes.plan.fallback_declutter_todos",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("fallback_declutter_todos")),
    )
    state = _state("they overlap")
    state["diagram"] = {
        "items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]
    }
    state["intent"] = "declutter"
    with pytest.raises(TimeoutError):
        asyncio.run(plan_node(state))


def test_plan_replace_filled_without_choice_emits_gate(monkeypatch) -> None:
    def boom():
        raise AssertionError("replace gate should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    state = _state("actually this should be on Azure")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["intent"] = "replace"
    state["brief"] = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost"],
        "zones": ["Public edge", "App", "Data"],
    }
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    titles = [option["title"] for option in result["options"]]
    assert titles == ["Update this board", "Replace with a new design"]
    assert "Containers on ECS" in result["options"][0]["summary"]


def test_plan_replace_choice_two_goes_to_propose(monkeypatch) -> None:
    def boom():
        raise AssertionError("replace approval should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    state = _state("suggest another architecture")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["choice"] = 2
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert result["choice"] is None
    assert result["replace_approved"] is True
    assert result.get("options") == []
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "propose"


_FILLER = (
    "CloudFront caches photos at the edge with S3 origin, Cognito auth, and ECR images. "
)
_LONG_TRIO = (
    "Pick a design:\n"
    f"1. Serverless photo app — {_FILLER * 20}\n"
    f"2. Containers on ECS — {_FILLER * 20}\n"
    f"3. Kubernetes on EKS — {_FILLER * 20}\n"
)


def test_plan_compacts_old_trio_listings(monkeypatch) -> None:
    captured: dict[str, list] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["messages"] = list(messages)
            return AIMessage(
                content=json.dumps(
                    {
                        "todos": [
                            {"id": "1", "title": "Move Web App to -8,4"},
                            {"id": "2", "title": "Connect Web App to API"},
                        ]
                    }
                )
            )

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: FakeModel())
    state = _state("spread the boxes out, they overlap")
    state["messages"] = [
        {"role": "user", "content": "design a photo app on AWS for 50k users"},
        {"role": "assistant", "content": _LONG_TRIO},
        {"role": "user", "content": "spread the boxes out, they overlap"},
    ]
    state["diagram"] = {
        "items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]
    }
    state["intent"] = "declutter"
    state["choice"] = 2
    state["options"] = fallback_options()
    state["brief"] = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost"],
        "zones": ["Public edge", "App", "Data"],
    }
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert any(title.lower().startswith("move ") for title in titles)
    blob = " ".join(
        str(row.get("content") or "")
        for row in captured["messages"]
        if isinstance(row, dict)
    )
    assert "spread the boxes out, they overlap" in blob
    assert "Containers on ECS" in blob
    assert "Web App" in blob
    assert "last pick=2" in blob
    assert _FILLER.strip() in blob


def test_plan_approval_options_copy_todo_titles() -> None:
    todos = [
        {"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"},
        {"id": "2", "title": "Connect CloudFront CDN to Web App", "status": "pending"},
    ]
    options = plan_approval_options(todos)
    assert [option["id"] for option in options] == ["do-it"]
    assert [option["key"] for option in options] == [1]
    assert [option["title"] for option in options] == [PLAN_CONFIRM_TITLE]
    assert options[0]["summary"] == PLAN_PREVIEW_HINT
    assert [todo["title"] for todo in options[0]["todos"]] == [
        "Add CloudFront CDN at -8,4",
        "Connect CloudFront CDN to Web App",
    ]
    assert is_plan_gate(options)
    assert not is_architecture_options(options)
    leftover = options + [
        {
            "id": "change-plan",
            "key": 2,
            "title": "Change the plan",
            "summary": "old wizard",
            "tradeoffs": [],
            "zones": [],
            "todos": [],
        }
    ]
    assert is_plan_gate(leftover)
    assert not is_architecture_options(leftover)


def test_plan_do_it_short_circuits_and_executes(monkeypatch) -> None:
    def boom():
        raise AssertionError("do-it should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    todos = [
        {"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"},
    ]
    state = _state("Add a CDN in front of the web app.")
    state["options"] = plan_approval_options(todos)
    state["choice"] = 1
    state["todos"] = todos
    result = asyncio.run(plan_node(state))
    assert result["plan_approved"] is True
    assert [todo["title"] for todo in result["todos"]] == ["Add CloudFront CDN at -8,4"]
    assert result.get("options") == []
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "execute"


_HA_TODOS = [
    {"id": "1", "title": "Add HAProxy at -8,4", "status": "pending"},
    {"id": "2", "title": "Add App VM A at -4,0", "status": "pending"},
    {"id": "3", "title": "Add App VM B at 0,0", "status": "pending"},
    {"id": "4", "title": "Add Postgres Primary at 6,-4", "status": "pending"},
    {"id": "5", "title": "Add Postgres Replica at 2,-4", "status": "pending"},
    {"id": "6", "title": "Connect HAProxy to App VM A", "status": "pending"},
    {"id": "7", "title": "Connect HAProxy to App VM B", "status": "pending"},
    {"id": "8", "title": "Connect App VM A to Postgres Primary", "status": "pending"},
    {"id": "9", "title": "Connect Postgres Primary to Postgres Replica", "status": "pending"},
]


def test_plan_typed_revise_at_preview_does_not_mutate(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("typed revise at preview should not need the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.plan.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _state("add Redis")
    state["options"] = plan_approval_options(todos)
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert any("cloudfront" in title.lower() for title in titles)
    assert any("redis" in title.lower() for title in titles)
    assert not result.get("plan_approved")
    assert "What should change?" not in phases
    assert "Do it or change the plan?" not in phases
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_plan_typed_revise_keeps_ha_todos_and_adds_redis(monkeypatch) -> None:
    def boom():
        raise AssertionError("preview revise should merge without the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    for user in ("add Redis", "keep the HA pair and add Redis"):
        state = _state(user)
        state["options"] = plan_approval_options(_HA_TODOS)
        state["todos"] = list(_HA_TODOS)
        result = asyncio.run(plan_node(state))
        titles = [todo["title"] for todo in result["todos"]]
        blob = " ".join(titles).lower()
        assert "haproxy" in blob, user
        assert "app vm a" in blob, user
        assert "postgres" in blob, user
        assert "redis" in blob, user
        assert not result.get("plan_approved"), user
        assert is_plan_gate(result.get("options")), user
        assert after_start({**state, **result}) == "plan", user
        assert after_plan({**state, **result}) == "await_choice", user


def test_initial_state_plan_gate_choice_one_sets_plan_approved() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    options = plan_approval_options(todos)
    state = _initial_state(
        [{"role": "user", "content": "Use option 1: Do it"}],
        {"items": []},
        choice=1,
        options=options,
    )
    assert state["plan_approved"] is True
    assert [todo["title"] for todo in state["todos"]] == ["Add CloudFront CDN at -8,4"]
    assert is_plan_gate(state["options"])
    assert not is_architecture_options(state["options"])
    assert after_start(state) == "plan"


def test_posted_plan_gate_normalizes_compact_coordinates_and_connector_names() -> None:
    options = plan_approval_options(
        [
            {
                "id": "1",
                "title": "Add RDS PostgreSQL at4,-4",
                "status": "pending",
            },
            {
                "id": "2",
                "title": "Connect Lambda at0,0 to RDS PostgreSQL at4,-4",
                "status": "pending",
            },
        ]
    )

    assert [todo["title"] for todo in plan_todos_from_options(options)] == [
        "Add RDS PostgreSQL at 4,-4",
        "Connect Lambda to RDS PostgreSQL",
    ]


def test_after_start_plan_gate_typed_revision_goes_to_plan() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _state("add Redis instead of a CDN")
    state["options"] = plan_approval_options(todos)
    assert after_start(state) == "plan"
    assert not is_architecture_options(state["options"])


def test_plan_agreement_phrases() -> None:
    for text in (
        "yes",
        "Yes.",
        "go ahead",
        "looks good",
        "do it",
        "ok",
        "okay",
        "Use option 1: Confirm",
        "Use option 1: Do it",
    ):
        assert is_plan_agreement(text), text
    for text in (
        "never mind",
        "add Redis",
        "make it cheaper",
        "please suggest another architecture",
        "ok add Redis",
        "go ahead and add Redis",
        "Use option 1: replace DynamoDB with PostgreSQL",
    ):
        assert not is_plan_agreement(text), text


def test_plan_nl_agreement_short_circuits(monkeypatch) -> None:
    def boom():
        raise AssertionError("typed agreement should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    todos = [
        {"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"},
    ]
    for text in ("yes", "go ahead", "looks good", "do it", "ok"):
        state = _state(text)
        state["options"] = plan_approval_options(todos)
        state["todos"] = todos
        result = asyncio.run(plan_node(state))
        assert result["plan_approved"] is True, text
        assert [todo["title"] for todo in result["todos"]] == [
            "Add CloudFront CDN at -8,4"
        ]
        merged: BoardState = {**state, **result}
        assert after_plan(merged) == "execute", text


def test_plan_yes_without_preview_is_chitchat(monkeypatch) -> None:
    def boom():
        raise AssertionError("yes without a preview should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    result = asyncio.run(plan_node(_state("yes")))
    assert result["todos"] == []
    assert not result.get("plan_approved")
    assert not is_plan_gate(result.get("options"))
    merged: BoardState = {**_state("yes"), **result}
    assert after_plan(merged) == "finish"


def test_plan_never_mind_at_preview_cancels(monkeypatch) -> None:
    def boom():
        raise AssertionError("never mind should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _state("never mind")
    state["options"] = plan_approval_options(todos)
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not result.get("plan_approved")
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "finish"


def test_plan_preview_another_architecture_filled_asks_replace(monkeypatch) -> None:
    def boom():
        raise AssertionError("another architecture at preview should not draw")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _state("please suggest another architecture")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    state["options"] = plan_approval_options(todos)
    result = asyncio.run(plan_node(state))
    assert result["todos"] == []
    assert not result.get("plan_approved")
    titles = [option["title"] for option in result["options"]]
    assert titles == ["Update this board", "Replace with a new design"]
    merged: BoardState = {**state, **result}
    assert after_plan(merged) == "await_choice"


def test_initial_state_nl_agreement_sets_plan_approved() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    options = plan_approval_options(todos)
    state = _initial_state(
        [{"role": "user", "content": "go ahead"}],
        {"items": []},
        options=options,
    )
    assert state["plan_approved"] is True
    assert [todo["title"] for todo in state["todos"]] == ["Add CloudFront CDN at -8,4"]
    assert is_plan_gate(state["options"])
    assert after_start(state) == "plan"


def test_initial_state_preview_revise_is_new_turn() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _initial_state(
        [{"role": "user", "content": "add Redis"}],
        {"items": []},
        options=plan_approval_options(todos),
    )
    assert not state.get("plan_approved")
    assert is_plan_gate(state["options"])
    assert [todo["title"] for todo in plan_todos_from_options(state["options"])] == [
        "Add CloudFront CDN at -8,4"
    ]
    assert after_start(state) == "plan"


def test_initial_state_preview_another_architecture_empty_proposes() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _initial_state(
        [{"role": "user", "content": "please suggest another architecture"}],
        {"items": []},
        options=plan_approval_options(todos),
    )
    assert not state.get("plan_approved")
    assert after_start(state) == "propose"


def test_initial_state_preview_another_architecture_filled_plans() -> None:
    todos = [{"id": "1", "title": "Add CloudFront CDN at -8,4", "status": "pending"}]
    state = _initial_state(
        [{"role": "user", "content": "please suggest another architecture"}],
        {"items": [{"id": "1", "name": "Web App"}]},
        options=plan_approval_options(todos),
    )
    assert not state.get("plan_approved")
    assert after_start(state) == "plan"


def test_plan_surgical_preview_chip_is_gerund(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("surgical plan should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.plan.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    result = asyncio.run(plan_node(_state("Add a CDN in front of the web app.")))
    assert result["todos"]
    assert "Do it or change the plan?" not in phases
    assert "What should change?" not in phases
    assert any(str(item).startswith("Adding ") for item in phases)


def test_after_start_keep_ha_and_redis_does_not_reenter_designs() -> None:
    state = _state("keep the HA pair and add Redis")
    state["options"] = plan_approval_options(_HA_TODOS)
    assert after_start(state) == "plan"
    assert is_plan_gate(state["options"])


def test_plan_bare_two_at_preview_stays_on_confirm(monkeypatch) -> None:
    def boom():
        raise AssertionError("stray 2 at Confirm should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    state = _state("2")
    state["options"] = plan_approval_options(_HA_TODOS)
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert any("haproxy" in title.lower() for title in titles)
    assert not result.get("plan_approved")
    assert is_plan_gate(result.get("options"))
    assert after_plan({**state, **result}) == "await_choice"


_HA_BOARD = {
    "items": [
        {"id": "1", "name": "HAProxy"},
        {"id": "2", "name": "App VM A"},
        {"id": "3", "name": "App VM B"},
        {"id": "4", "name": "Postgres Primary"},
        {"id": "5", "name": "Redis"},
    ]
}
_ELECTRICIAN = (
    "the electrician finally installed a raspberry pi vineyard gateway and a "
    "mosquitto MQTT broker on the tank LAN"
)


def test_sanitize_todos_drops_connect_to_missing_name() -> None:
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Connect HAProxy to App VM A", "status": "pending"},
            {
                "id": "2",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "pending",
            },
            {"id": "3", "title": "Move CloudFront CDN to Public Zone", "status": "pending"},
        ],
        "looks good",
        diagram=_HA_BOARD,
    )
    titles = [todo["title"] for todo in todos]
    assert any("Connect HAProxy to App VM A" == title for title in titles)
    assert all("Cellar-hand" not in title for title in titles)
    assert all("CloudFront CDN" not in title for title in titles)


def test_sanitize_todos_drops_mangled_connect_on_empty_board_plan() -> None:
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Add HAProxy at -8,4", "status": "pending"},
            {"id": "2", "title": "Add Redis at -4,4", "status": "pending"},
            {"id": "3", "title": "Add Postgres Primary at 6,-4", "status": "pending"},
            {
                "id": "4",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "pending",
            },
            {"id": "5", "title": "Connect Redis to Postgres Primary", "status": "pending"},
        ],
        "add Redis",
        diagram={"items": []},
    )
    titles = [todo["title"] for todo in todos]
    assert any(title.startswith("Add Redis") for title in titles)
    assert any("Connect Redis to Postgres Primary" in title for title in titles)
    assert all("Cellar-hand" not in title for title in titles)


def test_sanitize_todos_keeps_connect_to_pending_add() -> None:
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Add Redis at -4,4", "status": "pending"},
            {"id": "2", "title": "Connect Redis to HAProxy", "status": "pending"},
        ],
        "add Redis",
        diagram={"items": [{"id": "1", "name": "HAProxy"}]},
    )
    titles = [todo["title"] for todo in todos]
    assert any(title.startswith("Add Redis") for title in titles)
    assert any("Connect Redis to HAProxy" in title for title in titles)


def test_sanitize_todos_reconciles_explicit_name_coordinate_and_direction() -> None:
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Add Lambda at 0,0", "status": "pending"},
            {"id": "2", "title": "Add RDS at 3,0", "status": "pending"},
            {"id": "3", "title": "Connect RDS to Lambda", "status": "pending"},
        ],
        (
            "Revise option 1. Keep Lambda, use RDS PostgreSQL at 4,-4, and "
            "connect Lambda to RDS PostgreSQL. Show the corrected plan before drawing."
        ),
        diagram={"items": []},
    )

    assert [todo["title"] for todo in todos] == [
        "Add Lambda at 0,0",
        "Add RDS PostgreSQL at 4,-4",
        "Connect Lambda to RDS PostgreSQL",
    ]


def test_preflight_protects_explicit_coordinate_from_model_collision() -> None:
    todos = preflight_plan_layout(
        [
            {"id": "1", "title": "Add Lambda at 4,-4", "status": "pending"},
            {"id": "2", "title": "Add RDS PostgreSQL at 4,-4", "status": "pending"},
        ],
        {"items": []},
        user_text="Use RDS PostgreSQL at 4,-4 and show the plan before drawing.",
    )

    titles = [todo["title"] for todo in todos]
    assert "Add RDS PostgreSQL at 4,-4" in titles
    assert "Add Lambda at 4,-4" not in titles


def test_sanitize_prefers_exact_name_over_api_alias() -> None:
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Add API at 0,0", "status": "pending"},
            {"id": "2", "title": "Add API Gateway at 4,0", "status": "pending"},
        ],
        "Keep API at 0,0 and put API Gateway at 8,0.",
        diagram={"items": []},
    )

    assert [todo["title"] for todo in todos] == [
        "Add API at 0,0",
        "Add API Gateway at 8,0",
    ]


def test_preflight_surfaces_nudge_for_two_explicit_colliding_coordinates() -> None:
    todos = preflight_plan_layout(
        [
            {"id": "1", "title": "Add API at 0,0", "status": "pending"},
            {"id": "2", "title": "Add Lambda at 0,0", "status": "pending"},
        ],
        empty_model(),
        user_text="Use API at 0,0 and Lambda at 0,0, then show the plan.",
    )

    titles = [todo["title"] for todo in todos]
    assert "Add API at 0,0" in titles
    assert "Add Lambda at 0,0" not in titles
    assert len(set(titles)) == 2


def test_plan_recap_preserves_pending_architecture_choices(monkeypatch) -> None:
    def boom():
        raise AssertionError("constraint recap should not call the planner")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    options = fallback_options(
        user_text=(
            "AWS in one EU region, PostgreSQL, 7-year audit logs, 200 RPS with "
            "600 bursts, and must not use Kubernetes"
        )
    )
    state = _state("Summarize the hard constraints. Do not change the board.")
    state["intent"] = "chitchat"
    state["options"] = options

    result = asyncio.run(plan_node(state))

    assert result["todos"] == []
    assert [option["title"] for option in result["options"]] == [
        option["title"] for option in options
    ]
    assert result["choice"] is None


def test_plan_revision_replaces_conflicting_database_before_confirmation(monkeypatch) -> None:
    def boom():
        raise AssertionError("plan-gate revision should reconcile without a model call")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add API Gateway at -4,0", "status": "pending"},
        {"id": "2", "title": "Add Lambda at 0,0", "status": "pending"},
        {"id": "3", "title": "Add DynamoDB at 6,-4", "status": "pending"},
        {"id": "4", "title": "Connect API Gateway to Lambda", "status": "pending"},
        {"id": "5", "title": "Connect Lambda to DynamoDB", "status": "pending"},
    ]
    revision = (
        "This plan still violates the PostgreSQL requirement and omits the 7-year "
        "audit path. Revise option 1 to use API Gateway and Lambda with RDS "
        "PostgreSQL at 4,-4, plus an S3 Glacier Audit Store at 4,4 with 7-year "
        "retention. Connect Lambda to RDS PostgreSQL and connect Lambda to S3 "
        "Glacier Audit Store. Show the corrected plan before drawing."
    )
    state = _state(revision)
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert not result.get("plan_approved")
    assert is_plan_gate(result.get("options"))
    assert "Add RDS PostgreSQL at 4,-4" in titles
    assert "Add S3 Glacier Audit Store at 4,4" in titles
    assert "Connect Lambda to RDS PostgreSQL" in titles
    assert "Connect Lambda to S3 Glacier Audit Store" in titles
    assert not any("dynamodb" in title.lower() for title in titles)
    assert "Connect RDS PostgreSQL to Lambda" not in titles


def test_plan_revision_replaces_stale_compute_with_explicit_use_clause(monkeypatch) -> None:
    def boom():
        raise AssertionError("explicit plan correction should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
        {"id": "2", "title": "Add App Runner at -2,2", "status": "pending"},
        {"id": "3", "title": "Connect CloudFront to App Runner", "status": "pending"},
    ]
    revision = (
        "This plan violates the requirements. Revise option 1 to use API Gateway "
        "and Lambda with RDS PostgreSQL at 4,-4. Connect Lambda to RDS PostgreSQL. "
        "Show the corrected plan before drawing."
    )
    state = _state(revision)
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert any(title.startswith("Add API Gateway at ") for title in titles)
    assert any(title.startswith("Add Lambda at ") for title in titles)
    assert "Connect API Gateway to Lambda" in titles
    assert "Connect Lambda to RDS PostgreSQL" in titles
    assert not any("app runner" in title.lower() for title in titles)
    assert not result.get("plan_approved")


def test_plan_revision_preserves_explicit_compute_order_for_implied_connector(
    monkeypatch,
) -> None:
    def boom():
        raise AssertionError("explicit plan correction should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add App Runner at -2,2", "status": "pending"},
    ]
    state = _state(
        "Revise option 1 to use Lambda and API Gateway with RDS PostgreSQL. "
        "Show the corrected plan before drawing."
    )
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert "Connect Lambda to API Gateway" in titles
    assert "Connect API Gateway to Lambda" not in titles


def test_plan_revision_keeps_compute_explicitly_marked_unchanged(monkeypatch) -> None:
    def boom():
        raise AssertionError("explicit plan correction should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
        {"id": "2", "title": "Add App Runner at -2,2", "status": "pending"},
        {"id": "3", "title": "Connect CloudFront to App Runner", "status": "pending"},
    ]
    state = _state(
        "Revise option 1 to use API Gateway and Lambda with the existing App "
        "Runner unchanged. Show the corrected plan before drawing."
    )
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert any(title.startswith("Add App Runner at ") for title in titles)
    assert "Connect CloudFront to App Runner" in titles
    assert "Connect API Gateway to Lambda" in titles


def test_plan_revision_does_not_treat_unrelated_keep_as_component_preservation(
    monkeypatch,
) -> None:
    def boom():
        raise AssertionError("explicit plan correction should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
        {"id": "2", "title": "Add App Runner at -2,2", "status": "pending"},
        {"id": "3", "title": "Connect CloudFront to App Runner", "status": "pending"},
    ]
    state = _state(
        "Keep costs low by replacing App Runner. Revise option 1 to use API "
        "Gateway and Lambda with RDS PostgreSQL. Show the corrected plan before "
        "drawing."
    )
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert not any("app runner" in title.lower() for title in titles)
    assert "Connect API Gateway to Lambda" in titles


@pytest.mark.parametrize(
    "prefix",
    [
        "Keep App Runner's logs, but replace App Runner.",
        "Keep App Runner unchanged? Actually replace App Runner.",
        "Keep App Runner unchanged? Actually replace the current App Runner.",
        "Keep App Runner unchanged? Actually remove our App Runner.",
        "Keep App Runner unchanged? Actually drop the old App Runner.",
    ],
)
def test_plan_revision_explicit_removal_overrides_earlier_keep(
    monkeypatch, prefix: str
) -> None:
    def boom():
        raise AssertionError("explicit plan correction should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    stale = [
        {"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"},
        {"id": "2", "title": "Add App Runner at -2,2", "status": "pending"},
        {"id": "3", "title": "Connect CloudFront to App Runner", "status": "pending"},
    ]
    state = _state(
        f"{prefix} Revise option 1 to use API Gateway and Lambda with RDS "
        "PostgreSQL. Show the corrected plan before drawing."
    )
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(stale)
    state["todos"] = stale

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert not any("app runner" in title.lower() for title in titles)
    assert "Connect API Gateway to Lambda" in titles


def test_plan_gate_canonicalizes_duplicate_add_coordinate_suffixes() -> None:
    options = plan_approval_options(
        [
            {
                "id": "1",
                "title": "Add CloudWatch Logs at 0,-2 at -4,-4",
                "status": "pending",
            }
        ]
    )

    assert plan_todos_from_options(options) == [
        {
            "id": "1",
            "title": "Add CloudWatch Logs at 0,-2",
            "status": "pending",
        }
    ]


def test_explicit_connector_only_replaces_when_both_endpoints_match() -> None:
    todos = [
        {"id": "1", "title": "Add API Gateway at -4,0", "status": "pending"},
        {"id": "2", "title": "Add Lambda at 0,0", "status": "pending"},
        {"id": "3", "title": "Add RDS PostgreSQL at 4,0", "status": "pending"},
        {"id": "4", "title": "Connect API Gateway to Lambda", "status": "pending"},
    ]

    result = reconcile_explicit_plan_facts(todos, "Connect Lambda to RDS PostgreSQL.")
    titles = [todo["title"] for todo in result]

    assert "Connect API Gateway to Lambda" in titles
    assert "Connect Lambda to RDS PostgreSQL" in titles


def test_additional_primary_store_does_not_remove_existing_store() -> None:
    existing = [
        {"id": "1", "title": "Add RDS PostgreSQL at 4,0", "status": "pending"},
        {"id": "2", "title": "Connect Lambda to RDS PostgreSQL", "status": "pending"},
    ]
    extra = [
        {"id": "3", "title": "Add DynamoDB at 4,4", "status": "pending"},
        {"id": "4", "title": "Connect Lambda to DynamoDB", "status": "pending"},
    ]

    titles = [todo["title"] for todo in merge_plan_todos(existing, extra)]

    assert "Add RDS PostgreSQL at 4,0" in titles
    assert "Connect Lambda to RDS PostgreSQL" in titles
    assert "Add DynamoDB at 4,4" in titles
    assert "Connect Lambda to DynamoDB" in titles


def test_plan_additive_store_revision_keeps_existing_primary_store(monkeypatch) -> None:
    def boom():
        raise AssertionError("plan-gate additive revision should not call the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    existing = [
        {"id": "1", "title": "Add Lambda at 0,0", "status": "pending"},
        {"id": "2", "title": "Add RDS PostgreSQL at 4,0", "status": "pending"},
        {"id": "3", "title": "Connect Lambda to RDS PostgreSQL", "status": "pending"},
    ]
    state = _state(
        "Could you revise option 1 by adding Postgres as a secondary store?"
    )
    state["intent"] = "surgical"
    state["options"] = plan_approval_options(existing)
    state["todos"] = existing

    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]

    assert "Add RDS PostgreSQL at 4,0" in titles
    assert "Connect Lambda to RDS PostgreSQL" in titles
    assert any(title.lower().startswith("add postgres") for title in titles)
    assert is_plan_gate(result.get("options"))
    assert not result.get("plan_approved")


def test_plan_named_component_prose_is_surgical_preview(monkeypatch) -> None:
    from app.nodes.common import fallback_todos, is_surgical_request, plan_replaces_board
    from app.intent import fail_closed_intent

    assert is_surgical_request(_ELECTRICIAN) is True
    assert fail_closed_intent(_ELECTRICIAN, _HA_BOARD) == "surgical"
    titles = [todo["title"] for todo in fallback_todos(_ELECTRICIAN)]
    assert any("raspberry" in title.lower() or "vineyard" in title.lower() for title in titles)
    assert any("mqtt" in title.lower() or "mosquitto" in title.lower() for title in titles)
    assert plan_replaces_board(fallback_todos(_ELECTRICIAN), _HA_BOARD) is False
    assert all("Add Service" not in title for title in titles)

    def boom():
        raise AssertionError("named surgical should use fallback todos, not the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    state = _state(_ELECTRICIAN)
    state["diagram"] = _HA_BOARD
    state["intent"] = "surgical"
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert any(title.lower().startswith("add ") and (
        "raspberry" in title.lower() or "mqtt" in title.lower() or "mosquitto" in title.lower()
        or "vineyard" in title.lower()
    ) for title in titles)
    assert not result.get("plan_approved")
    assert is_plan_gate(result.get("options"))
    assert after_plan({**state, **result}) == "await_choice"
    assert result.get("options") and result["options"][0]["id"] != "do-it-replace"


def test_plan_imperative_named_add_still_plans(monkeypatch) -> None:
    def boom():
        raise AssertionError("imperative named add should use fallback todos")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    user = "Add a node named Raspberry Pi Vineyard Gateway"
    state = _state(user)
    state["diagram"] = _HA_BOARD
    state["intent"] = "surgical"
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert any("Raspberry Pi Vineyard Gateway" in title for title in titles)
    assert is_plan_gate(result.get("options"))
    assert after_plan({**state, **result}) == "await_choice"


def test_plan_named_component_still_surgical_when_intent_is_update(monkeypatch) -> None:
    def boom():
        raise AssertionError("named surgical should use fallback todos, not the model")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_choices", lambda *_a, **_k: None)
    state = _state(_ELECTRICIAN)
    state["diagram"] = _HA_BOARD
    state["intent"] = "update"
    result = asyncio.run(plan_node(state))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert any(
        title.lower().startswith("add ")
        and (
            "raspberry" in title.lower()
            or "mqtt" in title.lower()
            or "mosquitto" in title.lower()
            or "vineyard" in title.lower()
        )
        for title in titles
    )
    assert is_plan_gate(result.get("options"))
    assert after_plan({**state, **result}) == "await_choice"
