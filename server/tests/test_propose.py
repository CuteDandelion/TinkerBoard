import asyncio

import pytest

from app.diagram import empty_model
from app.graph import after_plan, after_propose, after_start
from app.nodes.common import (
    PLAN_CONFIRM_TITLE,
    fallback_options,
    fallback_todos,
    is_plan_gate,
    needs_architecture_choices,
    needs_replace_approval,
    parse_options,
    plan_todos_from_options,
)
from app.nodes.propose import propose_node
from app.state import BoardState, Todo

PHOTO = (
    "I'd like to build a photo-sharing app for about 50k users. "
    "What's the best architecture, and how should I set it up and deploy on AWS?"
)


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


def test_hello_skips_choices() -> None:
    assert needs_architecture_choices("hello", {"items": []}) is False
    assert after_start(_state("hello")) == "plan"
    assert after_plan(_state("hello")) == "finish"


def test_surgical_skips_choices() -> None:
    assert needs_architecture_choices("Add a CDN in front of the web app.", {"items": []}) is False
    assert after_start(_state("Add a CDN in front of the web app.")) == "plan"


def test_architecture_empty_board_goes_to_propose() -> None:
    assert needs_architecture_choices(PHOTO, {"items": []}) is True
    assert after_start(_state(PHOTO)) == "propose"


def test_existing_board_skips_propose() -> None:
    state = _state(PHOTO)
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    assert needs_architecture_choices(PHOTO, state["diagram"]) is False
    assert after_start(state) == "plan"


def test_redraw_from_scratch_skips_three_designs() -> None:
    state = _state("redraw the whole board from scratch")
    state["diagram"] = {"items": [{"id": "1", "name": "Web App"}]}
    assert needs_architecture_choices("redraw the whole board from scratch", state["diagram"]) is False
    from app.nodes.common import needs_wipe_approval

    assert needs_wipe_approval("redraw the whole board from scratch", state["diagram"]) is True
    assert needs_replace_approval("redraw the whole board from scratch", state["diagram"]) is False
    assert after_start(state) == "plan"


def test_after_propose_without_choice_awaits() -> None:
    options = fallback_options()
    state = _state(PHOTO, options=options, todos=[])
    assert after_propose(state) == "await_choice"
    assert after_plan(state) == "await_choice"


def test_after_propose_with_choice_awaits_plan_gate() -> None:
    options = fallback_options()
    todos: list[Todo] = list(options[1]["todos"])
    state = _state(PHOTO, options=options, todos=todos, choice=2)
    assert after_propose(state) == "await_choice"
    state["plan_approved"] = True
    assert after_propose(state) == "execute"
    assert len(options) == 3


def test_parse_three_options() -> None:
    raw = {
        "options": [
            {
                "id": "a",
                "key": 1,
                "title": "Serverless",
                "summary": "Lambda and DynamoDB for the photo app.",
                "tradeoffs": ["Low idle cost", "AWS lock-in"],
                "zones": ["Public edge", "Data"],
                "todos": [
                    {"id": "1", "title": "Add CloudFront at -8,4"},
                    {"id": "2", "title": "Connect CloudFront to S3"},
                ],
            },
            {
                "title": "Containers",
                "summary": "ECS behind an ALB.",
                "tradeoffs": ["Steady cost", "You patch tasks"],
                "zones": ["Public edge", "App", "Data"],
                "todos": ["Add ALB at -8,4", "Add ECS API at 0,0", "Connect ALB to ECS API"],
            },
            {
                "title": "Kubernetes",
                "summary": "EKS with RDS.",
                "tradeoffs": ["Highest ops", "Portable workloads"],
                "zones": ["Public edge", "Data"],
                "todos": ["Add EKS at 0,0", "Add RDS at 6,-4", "Connect EKS to RDS"],
            },
        ]
    }
    options = parse_options(raw, user_text=PHOTO)
    assert len(options) == 3
    assert [option["key"] for option in options] == [1, 2, 3]
    for option in options:
        assert option["title"]
        assert option["summary"]
        assert len(option["tradeoffs"]) >= 2
        assert len(option["zones"]) >= 2
        titles = [todo["title"] for todo in option["todos"]]
        assert titles
        assert all(
            title.lower().startswith("add ") or title.lower().startswith("connect ")
            for title in titles
        )
        assert PHOTO[:80] not in titles


def test_parse_options_pads_to_three() -> None:
    options = parse_options({"options": [{"title": "Only one"}]}, user_text=PHOTO)
    assert len(options) == 3


def test_parse_options_repairs_compacted_numbers_and_clips_on_words() -> None:
    long_summary = (
        "CloudFront sends7-year audit logs while serving around200 RPS with bursts "
        "to600. "
        + "reliable managed capacity " * 20
    )
    options = parse_options(
        {
            "options": [
                {
                    "title": "Managed API",
                    "summary": long_summary,
                    "tradeoffs": [
                        "Handles sustained200 RPS",
                        "Retains4K audit clips",
                    ],
                    "zones": ["Public edge", "Data"],
                    "todos": [
                        {"title": "Add API Gateway at 0,0"},
                        {"title": "Add RDS PostgreSQL at4,0"},
                        {
                            "title": (
                                "Connect API Gateway at0,0 to "
                                "RDS PostgreSQL at4,0"
                            )
                        },
                    ],
                }
            ]
        },
        user_text=PHOTO,
    )

    first = options[0]
    assert "sends 7-year" in first["summary"]
    assert "around 200 RPS" in first["summary"]
    assert "to 600" in first["summary"]
    assert first["summary"].endswith("…")
    assert not first["summary"].endswith("reliab…")
    assert first["tradeoffs"] == [
        "Handles sustained 200 RPS",
        "Retains 4K audit clips",
    ]
    assert [todo["title"] for todo in first["todos"]] == [
        "Add API Gateway at 0,0",
        "Add RDS PostgreSQL at 4,0",
        "Connect API Gateway to RDS PostgreSQL",
    ]
    assert [option["key"] for option in options] == [1, 2, 3]


def test_fallback_todos_never_dumps_architecture_prompt() -> None:
    assert fallback_todos(PHOTO) == []
    assert fallback_todos("hello") == []


def test_propose_without_choice_emits_options(monkeypatch) -> None:
    def boom():
        raise AssertionError("propose should not need the model when canned options exist")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    result = asyncio.run(propose_node(_state(PHOTO)))
    assert result["todos"] == []
    assert result["choice"] is None
    assert len(result["options"]) == 3
    merged: BoardState = {**_state(PHOTO), **result}
    assert after_propose(merged) == "await_choice"


def test_propose_choice_persists_brief(monkeypatch) -> None:
    events: list[dict] = []

    def boom():
        raise AssertionError("propose should use canned option todos without the model")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.common.emit",
        lambda payload: events.append(payload),
    )
    result = asyncio.run(propose_node(_state(PHOTO, choice=2)))
    brief = result.get("brief") or {}
    assert brief["title"] == "Containers on ECS"
    assert brief["placement"] == "aws"
    assert "50k" in (brief.get("scale") or "")
    assert brief["tradeoffs"]
    assert brief["zones"]
    assert not result.get("previous_brief")
    assert any(event.get("event") == "brief" and event.get("brief", {}).get("title") == "Containers on ECS" for event in events)


def test_propose_replace_pick_sets_previous_brief(monkeypatch) -> None:
    def boom():
        raise AssertionError("echoed options plus choice must skip the model")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_brief", lambda *_a, **_k: None)
    options = fallback_options()
    old = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost", "You patch tasks"],
        "zones": ["Public edge", "App", "Data"],
    }
    result = asyncio.run(
        propose_node(
            _state(
                PHOTO,
                choice=1,
                options=options,
                brief=old,
                replace_approved=True,
                diagram={"items": [{"id": "1", "name": "ECS API"}]},
            )
        )
    )
    assert result["brief"]["title"] == options[0]["title"]
    assert result["previous_brief"]["title"] == "Containers on ECS"
    assert result["options"][0]["id"] == "do-it-replace"
    assert result.get("replace_approved") is True


def test_propose_replace_prompt_contrasts_old_brief(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class Recorder:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")

        async def astream(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Recorder())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    old = {
        "title": "Containers on ECS",
        "summary": "ALB + ECS + RDS for 50k AWS users",
        "placement": "aws",
        "scale": "50k users",
        "tradeoffs": ["Steady cost", "You patch tasks"],
        "zones": ["Public edge", "App", "Data"],
    }
    result = asyncio.run(
        propose_node(
            _state(
                "actually this should be on Azure",
                brief=old,
                replace_approved=True,
                diagram={"items": [{"id": "1", "name": "ECS API"}]},
            )
        )
    )
    system = captured["system"]
    assert "Containers on ECS" in system
    assert "ALB + ECS + RDS" in system
    assert "empty board" not in system.lower() or "replaces" in system.lower() or "contrasting" in system.lower()
    assert len(result["options"]) == 3


def test_propose_choice_uses_option_todos(monkeypatch) -> None:
    def boom():
        raise AssertionError("propose should use canned option todos without the model")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    result = asyncio.run(propose_node(_state(PHOTO, choice=2)))
    titles = [todo["title"] for todo in result["todos"]]
    assert titles
    assert all(
        title.lower().startswith("add ") or title.lower().startswith("connect ")
        for title in titles
    )
    assert PHOTO[:80] not in titles
    assert "ECS" in " ".join(titles) or "ALB" in " ".join(titles)
    merged: dict = {**_state(PHOTO, choice=2), **result}
    assert is_plan_gate(result["options"])
    assert [option["title"] for option in result["options"]] == [PLAN_CONFIRM_TITLE]
    assert not any(option["id"] == "change-plan" for option in result["options"])
    assert after_propose(merged) == "await_choice"  # type: ignore[arg-type]


def test_propose_choice_preflights_layout_before_showing_the_plan(monkeypatch) -> None:
    def boom():
        raise AssertionError("a selected option should not need another model call")

    options = [
        {
            "id": "a",
            "key": 1,
            "title": "Selected",
            "summary": "API and Lambda",
            "tradeoffs": ["Simple", "AWS specific"],
            "zones": ["Public", "Application"],
            "todos": [
                {"id": "1", "title": "Add API at 0,0", "status": "pending"},
                {"id": "2", "title": "Add Lambda at 2,0", "status": "pending"},
                {"id": "3", "title": "Connect API to Lambda", "status": "pending"},
            ],
        },
        {
            "id": "b",
            "key": 2,
            "title": "Alternative",
            "summary": "A different shape",
            "tradeoffs": ["Different", "More work"],
            "zones": ["Public", "Data"],
            "todos": [
                {"id": "1", "title": "Add ALB at 0,0", "status": "pending"},
                {"id": "2", "title": "Add ECS at 4,0", "status": "pending"},
            ],
        },
    ]
    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_brief", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)

    result = asyncio.run(
        propose_node(
            _state(PHOTO, diagram=empty_model(), choice=1, options=options)
        )
    )

    assert [todo["title"] for todo in result["todos"]] == [
        "Add API at 0,0",
        "Add Lambda at 3,0",
        "Connect API to Lambda",
    ]
    assert plan_todos_from_options(result["options"]) == result["todos"]


def test_propose_choice_with_echoed_options_skips_llm_and_draws(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("echoed options plus choice must skip the model")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.propose.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    options = fallback_options()
    result = asyncio.run(propose_node(_state(PHOTO, choice=2, options=options)))
    assert result["choice"] == 2
    assert result["todos"] == options[1]["todos"]
    assert phases
    assert phases[0] == f"Drawing {options[1]['title']}"
    assert all("Drafting" not in (item or "") for item in phases)
    assert is_plan_gate(result["options"])
    merged: BoardState = {**_state(PHOTO, choice=2, options=options), **result}
    assert after_propose(merged) == "await_choice"


def test_propose_without_choice_ends_pick_a_design(monkeypatch) -> None:
    phases: list[str] = []
    choice_payloads: list[list] = []

    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.propose.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr(
        "app.nodes.propose.emit_choices",
        lambda options: choice_payloads.append(options),
    )
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    result = asyncio.run(propose_node(_state(PHOTO)))
    assert result["choice"] is None
    assert result["todos"] == []
    assert len(result["options"]) == 3
    assert phases[-1] == "Pick a design"
    assert choice_payloads
    for option in choice_payloads[0]:
        assert len(option.get("todos") or []) >= 2


def test_propose_reject_does_not_reuse_incoming(monkeypatch) -> None:
    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    incoming = fallback_options()
    incoming[0]["title"] = "Rejected design"
    result = asyncio.run(
        propose_node(_state("none of these", options=incoming))
    )
    titles = [option["title"] for option in result["options"]]
    assert "Rejected design" not in titles
    assert result["choice"] is None
    assert len(result["options"]) == 3


def test_propose_llm_timeout_errors_not_fallback(monkeypatch) -> None:
    class Slow:
        async def ainvoke(self, _messages):
            await asyncio.sleep(5)
            raise AssertionError("should have been cancelled")

        async def astream(self, _messages):
            await asyncio.sleep(5)
            raise AssertionError("should have been cancelled")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Slow())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.propose.emit_choices",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("choices")),
    )
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.propose.fallback_options",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("fallback_options")),
    )
    async def cancel(_aw: object, timeout: float) -> None:
        getattr(_aw, "close", lambda: None)()
        raise TimeoutError()

    monkeypatch.setattr("app.nodes.propose.asyncio.wait_for", cancel)
    with pytest.raises(TimeoutError):
        asyncio.run(propose_node(_state(PHOTO)))


def test_propose_wait_for_uses_timeout_s(monkeypatch) -> None:
    seen: dict[str, float] = {}

    async def fake_wait(aw: object, timeout: float) -> None:
        seen["timeout"] = timeout
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

        async def astream(self, _messages: object):
            raise AssertionError("should have been cancelled")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.propose.timeout_s", lambda: 12.0)
    with pytest.raises(TimeoutError):
        asyncio.run(propose_node(_state(PHOTO)))
    assert seen["timeout"] == 12.0


def test_propose_reject_uses_alternate_fallback(monkeypatch) -> None:
    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    incoming = fallback_options()
    prior = [option["title"] for option in incoming]
    result = asyncio.run(propose_node(_state("none of these", options=incoming)))
    titles = [option["title"] for option in result["options"]]
    assert titles != prior
    assert not set(titles) & set(prior)
    assert len(titles) == 3


def test_propose_gcp_timeout_does_not_emit_ecs_eks(monkeypatch) -> None:
    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    user = "design a video platform on GCP for 100k viewers"
    result = asyncio.run(propose_node(_state(user)))
    titles = [option["title"] for option in result["options"]]
    blob = " ".join(titles).lower()
    assert len(titles) == 3
    assert "ecs" not in blob
    assert "eks" not in blob
    assert result["choice"] is None


def test_propose_on_prem_timeout_is_vm_ha_k8s(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.propose.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    result = asyncio.run(propose_node(_state("design a payments API on-prem")))
    titles = [option["title"] for option in result["options"]]
    blob = " ".join(titles).lower()
    assert len(titles) == 3
    assert "ecs" not in blob
    assert "eks" not in blob
    assert "cloudfront" not in blob
    assert any("vm" in title.lower() or "single" in title.lower() for title in titles)
    assert any("ha" in title.lower() or "pair" in title.lower() for title in titles)
    assert any("kubernetes" in title.lower() or "k8s" in title.lower() for title in titles)
    assert any("on-prem" in (item or "").lower() for item in phases)


def test_propose_you_pick_draws_one_of_current_three(monkeypatch) -> None:
    phases: list[str] = []

    def boom():
        raise AssertionError("you pick must use the current trio, not the model")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr(
        "app.nodes.propose.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_brief", lambda *_a, **_k: None)
    options = fallback_options()
    result = asyncio.run(propose_node(_state("you pick", options=options)))
    assert result["choice"] in (1, 2, 3)
    picked = next(option for option in options if option["key"] == result["choice"])
    assert result["todos"] == picked["todos"]
    assert result["brief"]["title"] == picked["title"]
    assert is_plan_gate(result["options"])
    assert len(result["options"]) == 1
    assert result["options"][0]["title"] == PLAN_CONFIRM_TITLE
    assert phases
    assert phases[0] == f"Drawing {picked['title']}"
    assert all("Drafting" not in (item or "") for item in phases)
    merged: BoardState = {**_state("you pick", options=options), **result}
    assert after_propose(merged) == "await_choice"


def test_propose_just_recommend_one_skips_wait(monkeypatch) -> None:
    def boom():
        raise AssertionError("just recommend one must skip a new trio")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_brief", lambda *_a, **_k: None)
    options = fallback_options(placement="on-prem")
    result = asyncio.run(propose_node(_state("just recommend one", options=options)))
    assert result["choice"] in (1, 2, 3)
    assert result["todos"]
    picked = next(option for option in options if option["key"] == result["choice"])
    assert result["todos"] == picked["todos"]
    assert is_plan_gate(result["options"])
    assert [option["title"] for option in result["options"]] == [PLAN_CONFIRM_TITLE]


def test_propose_replace_after_surgical_still_bans_kubernetess(monkeypatch) -> None:
    letter = (
        "Elin Jónsdóttir, Akureyri municipal district heating. 3 geothermal wells, "
        "14 km of 80°C pipe, 18,200 dwellings, 4 concurrent dispatchers, ~900 freeze "
        "calls in 3 hours. Windows 2012 Excel, Azure AD + on-prem Oracle 11g. "
        "Please sketch 3 options. No kubernetess."
    )
    monkeypatch.setattr(
        "app.nodes.propose.make_chat_model",
        lambda: (_ for _ in ()).throw(RuntimeError("no live model in unit test")),
    )
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    messages = [
        {"role": "user", "content": letter},
        {"role": "assistant", "content": "Pick a design"},
        {
            "role": "user",
            "content": "Add a CDN in front of HAProxy for the Husavik outage page.",
        },
        {"role": "user", "content": "Use option 2: Replace with a new design"},
    ]
    result = asyncio.run(
        propose_node(
            _state(
                "Use option 2: Replace with a new design",
                messages=messages,
                diagram={"items": [{"id": "1", "name": "HAProxy"}]},
                replace_approved=True,
                brief={
                    "title": "HA pair of VMs",
                    "summary": "Two app VMs behind HAProxy",
                    "placement": "on-prem",
                    "scale": "4 concurrent",
                    "tradeoffs": ["HA"],
                    "zones": ["Perimeter", "Data"],
                },
            )
        )
    )
    blob = " ".join(
        f"{option['title']} {option['summary']}" for option in result["options"]
    ).lower()
    assert len(result["options"]) == 3
    assert "kubernetes" not in blob
    assert "k8s" not in blob
    assert "eks" not in blob


def test_propose_no_kubernetes_fallback_skips_eks(monkeypatch) -> None:
    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    incoming = fallback_options()
    for option in incoming:
        option["title"] = f"Photo {option['title']} at 50k"
    prior = [option["title"] for option in incoming]
    result = asyncio.run(
        propose_node(_state("cheaper, no Kubernetes", options=incoming))
    )
    assert result["choice"] is None
    assert len(result["options"]) == 3
    titles = [option["title"] for option in result["options"]]
    assert titles != prior
    blob = " ".join(
        f"{option['title']} {option['summary']}" for option in result["options"]
    ).lower()
    assert "kubernetes" not in blob
    assert "eks" not in blob
    merged: BoardState = {
        **_state("cheaper, no Kubernetes", options=incoming),
        **result,
    }
    assert after_propose(merged) == "await_choice"


def test_propose_typed_constraints_reenter_same_class(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class Recorder:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")

        async def astream(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Recorder())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    incoming = fallback_options()
    prior = [option["title"] for option in incoming]
    result = asyncio.run(
        propose_node(_state("cheaper, stay on AWS", options=incoming))
    )
    assert result["choice"] is None
    assert len(result["options"]) == 3
    titles = [option["title"] for option in result["options"]]
    assert titles != prior
    system = captured.get("system") or ""
    assert "cheaper" in system.lower() or "AWS" in system or "aws" in system.lower()
    merged: BoardState = {**_state("cheaper, stay on AWS", options=incoming), **result}
    assert after_propose(merged) == "await_choice"


def test_propose_reject_on_prem_stays_in_class(monkeypatch) -> None:
    def boom():
        raise RuntimeError("no live model in unit test")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", boom)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    incoming = fallback_options(placement="on-prem")
    prior = [option["title"] for option in incoming]
    messages = [
        {"role": "user", "content": "design a payments API on-prem"},
        {
            "role": "assistant",
            "content": f"Pick a design:\n1. {prior[0]}\n2. {prior[1]}\n3. {prior[2]}",
        },
        {"role": "user", "content": "none of these"},
    ]
    result = asyncio.run(
        propose_node(_state("none of these", messages=messages, options=incoming))
    )
    titles = [option["title"] for option in result["options"]]
    blob = " ".join(titles).lower()
    assert len(titles) == 3
    assert titles != prior
    assert not set(titles) & set(prior)
    assert "ecs" not in blob
    assert "eks" not in blob


def test_propose_prompt_binds_placement_class(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class Recorder:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")

        async def astream(self, messages):
            captured["system"] = messages[0]["content"]
            raise RuntimeError("no live model in unit test")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Recorder())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    asyncio.run(propose_node(_state("design a wiki on GCP for 10k users")))
    system = captured["system"]
    assert "GCP" in system or "gcp" in system.lower()
    assert "in that class" in system.lower() or "placement" in system.lower()


def _stream_chunk(text: str, thought: str = ""):
    return type(
        "Chunk",
        (),
        {
            "content": text,
            "text": text,
            "additional_kwargs": {"reasoning_content": thought} if thought else {},
        },
    )()


_STREAM_OPTIONS = {
    "options": [
        {
            "id": "serverless",
            "key": 1,
            "title": "Serverless photos",
            "summary": "Lambda and DynamoDB for the photo app.",
            "tradeoffs": ["Low idle cost", "AWS lock-in"],
            "zones": ["Public edge", "Data"],
            "todos": [
                {"id": "1", "title": "Add CloudFront at -8,4"},
                {"id": "2", "title": "Connect CloudFront to S3"},
            ],
        },
        {
            "title": "Containers on ECS",
            "summary": "ECS behind an ALB.",
            "tradeoffs": ["Steady cost", "You patch tasks"],
            "zones": ["Public edge", "App", "Data"],
            "todos": ["Add ALB at -8,4", "Add ECS API at 0,0", "Connect ALB to ECS API"],
        },
        {
            "title": "Kubernetes on EKS",
            "summary": "EKS with RDS.",
            "tradeoffs": ["Highest ops", "Portable workloads"],
            "zones": ["Public edge", "Data"],
            "todos": ["Add EKS at 0,0", "Add RDS at 6,-4", "Connect EKS to RDS"],
        },
    ]
}


def test_propose_astream_emits_reasoning_deltas_not_json_tokens(monkeypatch) -> None:
    import json

    events: list[dict] = []

    def capture(payload: dict) -> None:
        events.append(dict(payload))

    full = json.dumps(_STREAM_OPTIONS)

    class Streamer:
        async def astream(self, _messages):
            yield _stream_chunk("", thought="Considering")
            yield _stream_chunk("", thought="Considering three AWS shapes.")
            yield _stream_chunk('{"options":', thought="Considering three AWS shapes.")
            yield _stream_chunk(full, thought="Considering three AWS shapes.")

        async def ainvoke(self, _messages):
            raise AssertionError("propose must astream, not ainvoke")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Streamer())
    monkeypatch.setattr("app.nodes.common.emit", capture)
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.propose.emit_choices",
        lambda options: events.append({"event": "choices", "options": options}),
    )
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    result = asyncio.run(propose_node(_state(PHOTO)))
    thoughts = [event for event in events if event.get("event") == "thought"]
    tokens = [event for event in events if event.get("event") == "token"]
    assert thoughts, "reasoning_content must stream as thought SSE while drafting"
    assert "".join(str(event.get("text") or "") for event in thoughts) == (
        "Considering three AWS shapes."
    )
    assert not tokens, "JSON options must never be token-SSE"
    blob = "".join(str(event.get("text") or "") for event in thoughts)
    assert '{"options"' not in blob
    assert "Serverless photos" not in blob
    thought_at = next(i for i, event in enumerate(events) if event.get("event") == "thought")
    choice_at = next(i for i, event in enumerate(events) if event.get("event") == "choices")
    assert thought_at < choice_at
    assert len(result["options"]) == 3
    assert result["options"][0]["title"] == "Serverless photos"


def test_propose_injects_posted_prior_thoughts(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class Recorder:
        async def astream(self, messages):
            captured["messages"] = list(messages)
            raise RuntimeError("no live model in unit test")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Recorder())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_choices", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.propose.emit_todos", lambda *_a, **_k: None)
    asyncio.run(
        propose_node(_state(PHOTO, thoughts=["secret cot about zones"]))
    )
    blob = " ".join(
        str(row.get("content") or "")
        for row in (captured.get("messages") or [])
        if isinstance(row, dict)
    )
    assert "Prior thought: secret cot about zones" in blob
