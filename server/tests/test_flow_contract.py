"""Fail-fast conversation-flow contract. No LLM. Graph routing + execute helpers."""

from __future__ import annotations

import ast
import asyncio
from pathlib import Path

import pytest

from app.diagram import add_item, empty_model
from app.graph import GRAPH_NODES, _initial_state, after_plan, after_propose, after_start
from app.intent import fail_closed_intent, resolve_turn_intent
from app.nodes.common import (
    fallback_options,
    is_architecture_letter,
    is_architecture_options,
    is_plan_agreement,
    is_plan_gate,
    is_replace_gate,
    is_surgical_request,
    needs_architecture_choices,
    needs_clarify,
    plan_approval_options,
    replace_approval_options,
    sanitize_todos,
    wipe_approval_options,
)
from app.nodes.execute import apply_plan_todos, start_diagram_for_execute
from app.state import BoardState

FILLED = {
    "items": [
        {"id": "keep-1", "name": "HAProxy"},
        {"id": "keep-2", "name": "App VM A"},
    ]
}
EMPTY = {"items": []}
HELSINKI = (
    "Hi — Maija here, practice manager at Eläinklinikka Töölö in Helsinki. We run "
    "about 14 soft-tissue surgeries a week. GDPR says we keep 4K recordings 7 years. "
    "Twelve staff. We will not run Kubernetes. Peak is maybe 40 concurrent staff. "
    "Please sketch something we could actually run. Keep the PACS on-prem."
)
NAMED_PI = (
    "the electrician finally installed a raspberry pi vineyard gateway and a "
    "mosquitto MQTT broker for the tank probes. add those two boxes."
)
PHOTO = (
    "I'd like to build a photo-sharing app for about 50k users. "
    "What's the best architecture, and how should I set it up and deploy on AWS?"
)
YOU_PICK_SPECIFIED = (
    "you pick — mixed on-prem PACS plus one cheap EU cloud, no k8s, ~40 concurrent"
)
VET_PLATFORM = (
    "We need a production-ready EU-hosted appointment platform for 20 veterinary "
    "clinics. It serves about 200 requests per second with bursts to 600, stores "
    "customer and appointment data in PostgreSQL, keeps audit logs for 7 years, "
    "uses AWS in one EU region, and must not use Kubernetes. Before drawing, "
    "propose three architectures and remember every constraint."
)
VET_PLATFORM_REVISION = (
    "This plan still violates the PostgreSQL requirement and omits the 7-year "
    "audit path. Revise option 1 to use API Gateway and Lambda with RDS "
    "PostgreSQL, plus a durable audit-log store with 7-year retention. Keep AWS "
    "in one EU region, no Kubernetes, and preserve the 200 RPS / 600 burst "
    "requirement. Show the corrected plan before drawing."
)
_TODOS = [{"id": "1", "title": "Add HAProxy at -4,0", "status": "pending"}]
APP_ROOT = Path(__file__).resolve().parents[1] / "app"
BANNED_AGENT_NAMES = {"create_agent", "create_react_agent"}


def test_flow_contract_bans_create_agent() -> None:
    from app.graph import compile_graph

    nodes = set(compile_graph().nodes)
    assert set(GRAPH_NODES) <= nodes
    for path in APP_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    assert (
                        alias.name not in BANNED_AGENT_NAMES
                    ), f"{path} imports {alias.name}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert (
                        alias.name not in BANNED_AGENT_NAMES
                    ), f"{path} imports {alias.name}"
            elif isinstance(node, ast.Call):
                func = node.func
                name = getattr(func, "id", None) or getattr(func, "attr", None)
                assert name not in BANNED_AGENT_NAMES, f"{path} calls {name}"


def _gate(kind: str):
    if kind == "arch":
        return fallback_options()
    if kind == "plan":
        return plan_approval_options(_TODOS)
    if kind == "replace":
        return replace_approval_options()
    if kind == "wipe":
        return wipe_approval_options()
    return []


def _option_shape(options) -> str:
    from app.nodes.common import is_wipe_gate

    if is_plan_gate(options):
        return "plan"
    if is_wipe_gate(options):
        return "wipe"
    if is_replace_gate(options):
        return "replace"
    if is_architecture_options(options):
        return "arch"
    return "none"


def _resolve_without_llm(
    monkeypatch: pytest.MonkeyPatch,
    user: str,
    diagram: dict,
    *,
    choice: int | None = None,
    options: list | None = None,
) -> str:
    async def closed(user_text, diagram, messages=None, brief=None, options=None):
        return fail_closed_intent(user_text, diagram, messages)

    monkeypatch.setattr("app.intent.classify_intent", closed)
    return asyncio.run(
        resolve_turn_intent(
            user,
            diagram,
            [{"role": "user", "content": user}],
            choice,
            options,
        )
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
        "clarify": "",
        "replace_approved": False,
        "plan_approved": False,
        "intent": "",
        "brief": None,
    }
    state.update(extra)  # type: ignore[typeddict-item]
    return state


def test_hello_empty_plans_then_finishes() -> None:
    state = _state("hello", intent="chitchat")
    assert after_start(state) == "plan"
    assert after_plan(state) == "finish"


def test_weather_filled_does_not_execute_or_replace() -> None:
    state = _state("what's the weather", intent="chitchat", diagram=FILLED)
    assert after_start(state) == "plan"
    assert after_plan(state) == "finish"
    assert not is_replace_gate(list(state.get("options") or []))


def test_underspecified_empty_clarifies() -> None:
    user = "we need some kind of board for the co-op, not sure which cloud or how busy it gets"
    assert needs_clarify(user, [{"role": "user", "content": user}], EMPTY) is True
    assert after_start(_state(user, intent="clarify")) == "clarify"


def test_specified_letter_proposes_three() -> None:
    assert is_architecture_letter(HELSINKI) is True
    assert needs_architecture_choices(HELSINKI, EMPTY) is True
    assert after_start(_state(HELSINKI, intent="replace")) == "propose"


def test_architecture_pick_then_preview_not_execute() -> None:
    options = fallback_options()
    assert after_start(_state(HELSINKI, options=options, choice=2)) == "propose"
    todos = [{"id": "1", "title": "Add HAProxy at -4,0", "status": "pending"}]
    state = _state(HELSINKI, todos=todos, choice=2, options=[], plan_approved=False)
    assert after_propose(state) == "await_choice"
    assert after_plan(state) == "await_choice"


def test_looks_good_on_plan_gate_executes() -> None:
    todos = [{"id": "1", "title": "Add HAProxy at -4,0", "status": "pending"}]
    gate = plan_approval_options(todos)
    assert is_plan_gate(gate) is True
    assert is_plan_agreement("looks good") is True
    state = _state("looks good", options=gate, todos=todos, intent="surgical")
    assert after_start(state) == "plan"
    approved = {**state, "plan_approved": True}
    assert after_plan(approved) == "execute"


def test_typed_revise_at_preview_does_not_execute() -> None:
    todos = [{"id": "1", "title": "Add Redis at 4,0", "status": "pending"}]
    gate = plan_approval_options(todos)
    state = _state(
        "also put Redis in front of Postgres",
        options=gate,
        todos=todos,
        diagram=EMPTY,
        intent="surgical",
        plan_approved=False,
    )
    assert after_start(state) == "plan"
    assert after_plan(state) == "await_choice"


@pytest.mark.parametrize(
    "revision",
    [
        VET_PLATFORM_REVISION,
        "Option 1 needs revision: use RDS PostgreSQL and show the plan first.",
        "Change option 1 to use RDS PostgreSQL and show the plan first.",
        "Make option 1 use RDS PostgreSQL and show the plan first.",
        "For option 1, use PostgreSQL instead.",
        "Option 1 has to use PostgreSQL.",
        "Option 1 — replace DynamoDB with PostgreSQL.",
        "I need option 1 revised to use PostgreSQL.",
        "Use option 1: replace DynamoDB with PostgreSQL.",
    ],
)
def test_plan_revision_mentioning_option_one_does_not_approve_stale_plan(
    revision: str,
) -> None:
    """A design reference inside revision prose is not a confirmation click."""
    todos = [
        {"id": "1", "title": "Add API Gateway at -4,0", "status": "pending"},
        {"id": "2", "title": "Add Lambda at 0,0", "status": "pending"},
        {"id": "3", "title": "Add DynamoDB at 6,-4", "status": "pending"},
    ]
    history = [
        {"role": "user", "content": VET_PLATFORM},
        {"role": "assistant", "content": "Pick a design"},
        {"role": "user", "content": "Use option 1."},
        {
            "role": "assistant",
            "content": "Here is what I would change — confirm to draw.",
        },
        {"role": "user", "content": revision},
    ]
    state = _initial_state(
        history,
        EMPTY,
        options=plan_approval_options(todos),
        intent="surgical",
    )

    assert state["choice"] is None
    assert state["plan_approved"] is False
    assert state["diagram"] == EMPTY
    assert after_start(state) == "plan"
    assert after_plan(state) == "await_choice"


def test_filled_suggest_another_goes_to_plan() -> None:
    user = "please suggest another architecture"
    state = _state(user, diagram=FILLED, intent="replace")
    assert after_start(state) == "plan"


def test_update_keep_finishes_without_new_trio() -> None:
    gate = replace_approval_options({"title": "HA pair", "summary": "two VMs"})
    assert is_replace_gate(gate) is True
    state = _state(
        "Use option 1: Update this board",
        diagram=FILLED,
        options=gate,
        choice=1,
        intent="update",
    )
    assert after_start(state) == "plan"
    assert after_plan(state) == "finish"


def test_replace_choice_two_proposes() -> None:
    gate = replace_approval_options()
    state = _state(
        "Use option 2: Replace with a new design",
        diagram=FILLED,
        options=gate,
        choice=2,
        replace_approved=True,
    )
    assert after_start(state) == "propose"


def test_wipe_is_wipe_gate_not_three_designs() -> None:
    user = "redraw the whole board from scratch"
    filled = _state(user, diagram=FILLED, intent="replace")
    assert after_start(filled) == "plan"
    empty = _state(user, diagram=EMPTY, intent="replace")
    assert after_start(empty) == "propose"
    from app.nodes.common import is_wipe_gate

    gate = wipe_approval_options()
    assert is_wipe_gate(gate) is True
    assert is_replace_gate(gate) is False
    state = _state(
        "Use option 1: Confirm wipe",
        diagram=FILLED,
        options=gate,
        choice=1,
    )
    assert after_start(state) == "plan"
    no_state = _state(
        "Use option 2: No",
        diagram=FILLED,
        options=gate,
        choice=2,
    )
    assert after_start(no_state) == "plan"


def test_named_component_is_surgical_on_filled() -> None:
    assert is_surgical_request(NAMED_PI) is True
    assert after_start(_state(NAMED_PI, diagram=FILLED, intent="surgical")) == "plan"
    todos = [
        {"id": "1", "title": "Add Raspberry Pi Vineyard Gateway at 6,0", "status": "pending"}
    ]
    state = _state(NAMED_PI, diagram=FILLED, todos=todos, intent="surgical")
    assert after_plan(state) == "await_choice"
    state["plan_approved"] = True
    assert after_plan(state) == "execute"


def test_impossible_connect_is_dropped() -> None:
    diagram = {"items": [{"id": "1", "name": "HAProxy"}, {"id": "2", "name": "Redis"}]}
    out = sanitize_todos(
        [
            {
                "id": "1",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "pending",
            }
        ],
        "looks good",
        diagram,
    )
    assert all("Cellar-hand" not in (todo.get("title") or "") for todo in out)


def test_lookup_todos_are_legal() -> None:
    out = sanitize_todos(
        [
            {"id": "1", "title": "Search icons for alb", "status": "pending"},
            {"id": "2", "title": "Add ALB at 0,0", "status": "pending"},
        ],
        "Add an ALB",
    )
    titles = [todo["title"] for todo in out]
    assert "Search icons for alb" in titles
    assert any(title.lower().startswith("add alb") for title in titles)


def test_replace_approved_start_wipes_then_new_ids() -> None:
    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "Edge proxy for 6 concurrent mill hands", -4, 0)
    model, _ = add_item(model, "App VM A", "server", "App for 6 concurrent mill hands", 0, 0)
    prior = {item["id"] for item in model["items"]}
    todos = [
        {"id": "1", "title": "Add Nginx at -4,0", "status": "pending"},
        {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
    ]
    state = _state(
        "looks good",
        diagram=model,
        todos=todos,
        replace_approved=True,
        plan_approved=True,
        brief={"title": "Single VM", "scale": "6 concurrent mill hands", "summary": "one box"},
    )
    start, wiped = start_diagram_for_execute(state)
    assert wiped is True
    assert not (start.get("items") or [])
    drawn = apply_plan_todos(start, todos, brief=state.get("brief"))
    after = {item["id"] for item in drawn["items"]}
    assert prior.isdisjoint(after)
    names = {item["name"] for item in drawn["items"]}
    assert "HAProxy" not in names
    assert "Nginx" in names or "App Server" in names


def test_dump_flow_chitchat_rejects_replace_cards() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["chitchat"]},
        {"choices": [], "names": ["HAProxy"], "ids": ["1"]},
    )


def test_dump_flow_update_keep_ids() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["update-vs-replace"], "gate": "update", "mutated": False},
        {"prior_ids": ["a"], "ids": ["a", "b"]},
    )


def test_dump_flow_ignores_three_design_snapshot_on_replace_mark() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["update-vs-replace"], "gate": "update-vs-replace"},
        {
            "choices": [
                {"key": 1, "title": "Single Proxmox"},
                {"key": 2, "title": "HA pair"},
                {"key": 3, "title": "NUC appliance"},
            ]
        },
    )


def test_initial_state_plan_gate_looks_good_approves() -> None:
    todos = [{"id": "1", "title": "Add HAProxy at -4,0", "status": "pending"}]
    gate = plan_approval_options(todos)
    state = _initial_state(
        [{"role": "user", "content": "looks good"}],
        EMPTY,
        choice=1,
        options=gate,
    )
    assert state["plan_approved"] is True
    assert after_plan({**state, "todos": todos}) == "execute"


def test_initial_state_keeps_posted_thoughts() -> None:
    long = "z" * 500
    state = _initial_state(
        [{"role": "user", "content": "hello"}],
        EMPTY,
        thoughts=["oldest dropped", "keep-a", long, "keep-c"],
    )
    assert state["thoughts"] == ["keep-a", "z" * 400, "keep-c"]


# (user, filled, gate, choice, intent, start, shape)
# intent is the label resolve_turn_intent writes without Go (skip / keep-board / fail_closed).
_TURN_ROWS = [
    ("hello", False, "none", None, "chitchat", "plan", "none"),
    ("what's the weather", True, "none", None, "chitchat", "plan", "none"),
    ("never mind", False, "none", None, "chitchat", "plan", "none"),
    ("never mind", True, "none", None, "chitchat", "plan", "none"),
    ("never mind", False, "arch", None, "chitchat", "plan", "arch"),
    ("never mind", False, "plan", None, "chitchat", "plan", "plan"),
    ("never mind", True, "replace", None, "chitchat", "plan", "replace"),
    ("thanks", True, "none", None, "chitchat", "plan", "none"),
    ("what's for lunch", True, "none", None, "chitchat", "plan", "none"),
    ("design a payments API", False, "none", None, "clarify", "clarify", "none"),
    ("design a payments API", True, "none", None, "", "plan", "none"),
    ("small internal wiki", False, "none", None, "clarify", "clarify", "none"),
    (PHOTO, False, "none", None, "", "propose", "none"),
    (PHOTO, True, "none", None, "", "plan", "none"),
    (HELSINKI, False, "none", None, "", "propose", "none"),
    ("you pick", False, "none", None, "you_pick", "clarify", "none"),
    ("you pick", True, "none", None, "you_pick", "plan", "none"),
    ("you pick", False, "arch", None, "you_pick", "propose", "arch"),
    ("you pick", True, "arch", None, "you_pick", "propose", "arch"),
    (YOU_PICK_SPECIFIED, False, "none", None, "you_pick", "propose", "none"),
    ("surprise me", False, "arch", None, "you_pick", "propose", "arch"),
    ("just pick one", False, "arch", None, "you_pick", "propose", "arch"),
    ("I'll take whatever", False, "arch", None, "you_pick", "propose", "arch"),
    ("none of these", False, "none", None, "", "propose", "none"),
    ("none of these", True, "none", None, "", "plan", "none"),
    ("none of these", False, "arch", None, "", "propose", "arch"),
    ("none of these", False, "plan", None, "", "propose", "plan"),
    ("I don't like this", False, "none", None, "", "propose", "none"),
    ("I don't like this", True, "none", None, "", "plan", "none"),
    ("suggest another architecture", False, "none", None, "", "propose", "none"),
    ("suggest another architecture", True, "none", None, "", "plan", "none"),
    ("make it cheaper", False, "none", None, "", "propose", "none"),
    ("make it cheaper", True, "plan", None, "", "plan", "plan"),
    ("Add a CDN in front of the web app.", False, "none", None, "surgical", "plan", "none"),
    ("Add a CDN in front of the web app.", True, "none", None, "surgical", "plan", "none"),
    ("add postgers", True, "none", None, "surgical", "plan", "none"),
    ("spread the boxes out, they overlap", True, "none", None, "declutter", "plan", "none"),
    ("actually this should be on Azure", False, "none", None, "clarify", "clarify", "none"),
    ("actually this should be on Azure", True, "none", None, "", "plan", "none"),
    ("keep this board, do not wipe", True, "none", None, "update", "plan", "none"),
    ("looks good", False, "plan", None, "", "plan", "plan"),
    ("looks good", False, "none", None, "chitchat", "plan", "none"),
    ("Use option 1: Confirm", False, "plan", 1, "", "plan", "plan"),
    ("Use option 1: Update this board", True, "replace", 1, "", "plan", "replace"),
    ("Use option 2: Replace with a new design", True, "replace", 2, "", "propose", "none"),
    ("Use option 1: Confirm wipe", True, "wipe", 1, "", "plan", "wipe"),
    ("Use option 2: No", True, "wipe", 2, "", "plan", "wipe"),
    ("Use option 2: Containers on ECS", False, "arch", 2, "", "propose", "arch"),
    ("2", False, "arch", None, "", "propose", "arch"),
    ("2", True, "replace", None, "", "propose", "none"),
    ("option 1", False, "arch", None, "", "propose", "arch"),
    ("option 1", False, "plan", None, "", "plan", "plan"),
    ("redraw the whole board from scratch", False, "none", None, "", "propose", "none"),
    ("redraw the whole board from scratch", True, "none", None, "", "plan", "none"),
    ("update the existing architecture", False, "none", None, "clarify", "clarify", "none"),
    ("also put Redis in front of Postgres", False, "plan", None, "clarify", "plan", "plan"),
]


def _turn_id(row: tuple) -> str:
    user, filled, gate, choice, _intent, start, shape = row
    board = "filled" if filled else "empty"
    pick = f"-c{choice}" if choice is not None else ""
    short = user.split("\n", 1)[0][:40]
    return f"{short}-{board}-{gate}{pick}->{start}/{shape}"


@pytest.mark.parametrize("row", _TURN_ROWS, ids=[_turn_id(item) for item in _TURN_ROWS])
def test_classify_then_after_start(monkeypatch: pytest.MonkeyPatch, row: tuple) -> None:
    user, filled, gate, choice, intent, start, shape = row
    diagram = FILLED if filled else EMPTY
    options = _gate(gate)
    messages = [{"role": "user", "content": user}]
    resolved = _resolve_without_llm(
        monkeypatch, user, diagram, choice=choice, options=options
    )
    assert resolved == intent, (user, resolved)
    state = _initial_state(messages, diagram, choice, options, intent=resolved)
    assert after_start(state) == start, (user, gate, filled, resolved)
    assert _option_shape(state["options"]) == shape, (user, state.get("options"))
    if shape == "arch":
        assert len(state["options"]) == 3
    if shape == "replace":
        titles = " ".join(str(item.get("title") or "") for item in state["options"]).lower()
        assert "update this board" in titles
        assert "replace" in titles
    if shape == "wipe":
        titles = [str(item.get("title") or "") for item in state["options"]]
        assert titles == ["Confirm wipe", "No"]
    if shape == "plan":
        assert is_plan_gate(state["options"])


@pytest.mark.parametrize(
    "user,filled,gate,plan_approved,has_todos,intent,choice,replace_approved,cycle,dest",
    [
        ("looks good", False, "plan", True, True, "", 1, False, 0, "execute"),
        ("looks good", False, "plan", False, True, "", None, False, 0, "await_choice"),
        ("also put Redis in front of Postgres", False, "plan", False, True, "surgical", None, False, 0, "await_choice"),
        ("hello", False, "none", False, False, "chitchat", None, False, 0, "finish"),
        ("never mind", False, "none", False, False, "chitchat", None, False, 0, "finish"),
        ("what's the weather", True, "none", False, False, "chitchat", None, False, 0, "finish"),
        ("keep this board, do not wipe", True, "none", False, False, "update", None, False, 0, "finish"),
        ("Use option 1: Update this board", True, "replace", False, False, "update", 1, False, 0, "finish"),
        ("Use option 2: No", True, "wipe", False, False, "", 2, False, 0, "finish"),
        ("Use option 2: Replace with a new design", True, "none", False, False, "", None, True, 0, "propose"),
        ("Add a CDN", True, "none", True, True, "surgical", None, False, 0, "execute"),
        ("Add a CDN", True, "none", False, True, "surgical", None, False, 1, "execute"),
    ],
)
def test_after_plan_second_hop(
    user: str,
    filled: bool,
    gate: str,
    plan_approved: bool,
    has_todos: bool,
    intent: str,
    choice: int | None,
    replace_approved: bool,
    cycle: int,
    dest: str,
) -> None:
    state = _state(
        user,
        diagram=FILLED if filled else EMPTY,
        options=_gate(gate),
        todos=list(_TODOS) if has_todos else [],
        intent=intent,
        choice=choice,
        plan_approved=plan_approved,
        replace_approved=replace_approved,
        cycle=cycle,
    )
    assert after_plan(state) == dest


@pytest.mark.parametrize(
    "user,gate,plan_approved,has_todos,choice,dest",
    [
        ("you pick", "arch", False, False, None, "await_choice"),
        ("Use option 2: Containers on ECS", "arch", False, False, 2, "finish"),
        ("Use option 2: Containers on ECS", "arch", True, True, 2, "execute"),
        ("hello", "none", False, False, None, "finish"),
    ],
)
def test_after_propose_second_hop(
    user: str,
    gate: str,
    plan_approved: bool,
    has_todos: bool,
    choice: int | None,
    dest: str,
) -> None:
    state = _state(
        user,
        options=_gate(gate),
        todos=list(_TODOS) if has_todos else [],
        plan_approved=plan_approved,
        choice=choice,
    )
    assert after_propose(state) == dest


def test_dump_flow_never_mind_is_chitchat() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["never-mind", "chitchat"]},
        {"choices": [], "names": ["HAProxy"], "ids": ["1"]},
    )


def test_dump_flow_you_pick_is_not_a_fourth_card() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["you-pick"]},
        {
            "choices": [
                {"title": "On-prem PACS"},
                {"title": "Cheap EU cloud"},
                {"title": "Hybrid Synology"},
            ]
        },
    )


def test_dump_flow_none_of_these_leaves_board_empty() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    assert_dump_flow(
        {"marks": ["none-of-these"]},
        {
            "choices": [
                {"title": "Monolith on Beanstalk"},
                {"title": "Amplify full-stack"},
                {"title": "Fargate events"},
            ],
            "names": [],
        },
    )
