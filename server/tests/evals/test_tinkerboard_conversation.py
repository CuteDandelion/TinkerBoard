"""Multi-turn DeepEval suite. Scripted C1–C10 turns — not ConversationSimulator."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import pytest

EVALS = Path(__file__).resolve().parent
SERVER = EVALS.parents[1]
ROOT = SERVER.parent
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(SERVER))
sys.path.insert(0, str(ROOT / "scripts"))

from deepeval import assert_test  # noqa: E402
from deepeval.dataset import ConversationalGolden, EvaluationDataset, Golden  # noqa: E402
from deepeval.test_case import ConversationalTestCase, Turn  # noqa: E402

from app.llm import get_api_key  # noqa: E402
from app.diagram import empty_model, to_compact  # noqa: E402
from app.graph import _initial_state, after_plan, after_start  # noqa: E402
from app.nodes.common import is_plan_gate  # noqa: E402
from app.nodes.execute import execute_node  # noqa: E402
from app.nodes.observe import approved_coordinate_facts, observe_node  # noqa: E402
from app.nodes.plan import plan_node  # noqa: E402
from app.nodes.propose import propose_node  # noqa: E402
from eval_live import load_existing  # noqa: E402
from flow_asserts import assert_dump_flow  # noqa: E402
from metrics import conversation_metrics, invoke_graph_for_eval, live_eval_callbacks  # noqa: E402

# Dump marks fail-fast here. glm-5.3 GEval is test_chitchat_game_glm_judge.

DATASET = EVALS / ".dataset.conversation.json"


def _load_goldens() -> list[Any]:
    if not DATASET.is_file():
        return []
    dataset = EvaluationDataset()
    dataset.add_goldens_from_json_file(file_path=str(DATASET))
    if dataset.goldens:
        return list(dataset.goldens)
    records = json.loads(DATASET.read_text(encoding="utf-8"))
    goldens: list[ConversationalGolden] = []
    for record in records:
        goldens.append(
            ConversationalGolden(
                scenario=str(record.get("scenario") or ""),
                expected_outcome=str(record.get("expected_outcome") or ""),
                context=record.get("context") or [],
                additional_metadata=record.get("additional_metadata") or {},
            )
        )
        goldens[-1].turns = record.get("turns") or []  # type: ignore[attr-defined]
    return goldens


goldens = _load_goldens()


def _meta(golden: Any) -> dict[str, Any]:
    return dict(getattr(golden, "additional_metadata", None) or {})


def _spec(golden: Any) -> dict[str, Any]:
    meta = _meta(golden)
    ident = str(meta.get("id") or getattr(golden, "name", "") or "")
    spec = dict(meta)
    spec["id"] = ident or spec.get("id") or ""
    if not spec.get("prompt"):
        spec["prompt"] = str(getattr(golden, "scenario", "") or "")
    return spec


def _scripted_turns(golden: Any, spec: dict[str, Any]) -> list[dict[str, str]]:
    raw = getattr(golden, "turns", None) or spec.get("turns") or []
    turns: list[dict[str, str]] = []
    for item in raw:
        if isinstance(item, dict):
            role = str(item.get("role") or "user")
            content = str(item.get("content") or "")
        else:
            role = str(getattr(item, "role", "user"))
            content = str(getattr(item, "content", ""))
        if content:
            turns.append({"role": role, "content": content})
    if not turns:
        turns.append({"role": "user", "content": str(spec.get("prompt") or golden.scenario)})
    dump = load_existing(spec)
    if not isinstance(dump, dict):
        return turns
    spoken = str(dump.get("spoken") or "").strip()
    if spoken:
        # Overlay the last assistant turn with live spoken evidence when a dump exists.
        replaced = False
        for index in range(len(turns) - 1, -1, -1):
            if turns[index]["role"] == "assistant":
                turns[index] = {"role": "assistant", "content": spoken}
                replaced = True
                break
        if not replaced:
            turns.append({"role": "assistant", "content": spoken})
    return turns


def _ids(values: list[Any]) -> list[str]:
    names: list[str] = []
    for golden in values:
        meta = _meta(golden)
        names.append(str(meta.get("id") or getattr(golden, "scenario", "")[:40] or "conv"))
    return names


def _option_blob(option: dict[str, Any]) -> str:
    return " ".join(
        [
            str(option.get("title") or ""),
            str(option.get("summary") or ""),
            *(str(item) for item in option.get("tradeoffs") or []),
            *(
                str(todo.get("title") or "")
                for todo in option.get("todos") or []
                if isinstance(todo, dict)
            ),
        ]
    ).lower()


def _assert_vet_platform_stateful_contract(
    golden: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replay the committed seven-turn approval contract without a live provider."""
    spec = _spec(golden)
    turns = [
        turn
        for turn in _scripted_turns(golden, spec)
        if turn.get("role") == "user"
    ]
    assert len(turns) == 7

    def unavailable_model() -> object:
        raise RuntimeError("deterministic fallback lane")

    monkeypatch.setattr("app.nodes.propose.make_chat_model", unavailable_model)
    diagram = empty_model()
    history: list[dict[str, str]] = [turns[0]]

    first_state = _initial_state(history, diagram)
    assert after_start(first_state) == "propose"
    first = asyncio.run(propose_node(first_state))
    first_options = list(first.get("options") or [])
    assert len(first_options) == 3
    assert not diagram.get("items")
    for option in first_options:
        blob = _option_blob(option)
        assert "postgresql" in blob
        assert "7-year" in blob and "audit" in blob
        assert "200 rps" in blob and "600" in blob
        assert "eu region" in blob
        assert not any(token in blob for token in ("kubernetes", "eks", "k8s"))

    history.append(turns[1])
    more_state = _initial_state(history, diagram, options=first_options)
    assert after_start(more_state) == "propose"
    more = asyncio.run(propose_node(more_state))
    more_options = list(more.get("options") or [])
    assert len(more_options) == 3
    assert {
        str(option.get("title") or "").lower() for option in first_options
    }.isdisjoint(
        {str(option.get("title") or "").lower() for option in more_options}
    )
    assert not diagram.get("items")
    for option in more_options:
        blob = _option_blob(option)
        assert "postgresql" in blob
        assert "7-year" in blob and "audit" in blob
        assert not any(token in blob for token in ("kubernetes", "eks", "k8s"))

    history.append(turns[2])
    recap_state = _initial_state(
        history,
        diagram,
        options=more_options,
        intent="chitchat",
    )
    recap = asyncio.run(plan_node(recap_state))
    assert [option["title"] for option in recap["options"]] == [
        option["title"] for option in more_options
    ]
    assert recap["todos"] == []
    assert after_plan({**recap_state, **recap}) == "finish"

    history.append(turns[3])
    pick_state = _initial_state(history, diagram, options=recap["options"])
    assert pick_state.get("choice") == 1
    assert after_start(pick_state) == "propose"
    picked = asyncio.run(propose_node(pick_state))
    assert is_plan_gate(picked.get("options"))
    assert picked.get("brief", {}).get("title") == more_options[0]["title"]
    assert not picked.get("plan_approved")
    assert not diagram.get("items")

    history.append(turns[4])
    revision_state = _initial_state(
        history,
        diagram,
        options=picked["options"],
        brief=picked.get("brief"),
        intent="surgical",
    )
    assert revision_state.get("choice") is None
    assert not revision_state.get("plan_approved")
    assert after_start(revision_state) == "plan"
    corrected = asyncio.run(plan_node(revision_state))
    corrected_titles = [todo["title"] for todo in corrected["todos"]]
    assert is_plan_gate(corrected.get("options"))
    assert not corrected.get("plan_approved")
    assert "Add RDS PostgreSQL at 4,-4" in corrected_titles
    assert "Add S3 Glacier Audit Store at 4,4" in corrected_titles
    assert "Connect Lambda to RDS PostgreSQL" in corrected_titles
    assert "Connect Lambda to S3 Glacier Audit Store" in corrected_titles
    assert "Connect RDS PostgreSQL to Lambda" not in corrected_titles
    assert not any("dynamodb" in title.lower() for title in corrected_titles)
    assert not diagram.get("items")

    history.append(turns[5])
    confirm_state = _initial_state(
        history,
        diagram,
        options=corrected["options"],
        brief=picked.get("brief"),
    )
    assert confirm_state.get("plan_approved")
    assert after_start(confirm_state) == "plan"
    approved = asyncio.run(plan_node(confirm_state))
    assert approved.get("plan_approved")
    assert [todo["title"] for todo in approved["todos"]] == corrected_titles

    class EmptyInner:
        async def astream(self, *_args: Any, **_kwargs: Any):
            if False:
                yield {}

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: EmptyInner())
    execution_state = {**confirm_state, **approved}
    executed = asyncio.run(execute_node(execution_state, {}))
    observed = observe_node({**execution_state, **executed})
    actual_diagram = executed["diagram"]
    actual_names = {
        str(item.get("name") or "") for item in actual_diagram.get("items") or []
    }
    assert "RDS PostgreSQL" in actual_names
    assert "S3 Glacier Audit Store" in actual_names
    assert "DynamoDB" not in actual_names
    incomplete_mutations = [
        todo
        for todo in observed["todos"]
        if str(todo.get("title") or "").lower().startswith(("add ", "connect "))
        and todo.get("status") != "done"
    ]
    assert incomplete_mutations == []
    facts = {
        fact["name"]: fact
        for fact in approved_coordinate_facts(actual_diagram, approved["todos"])
    }
    assert facts["RDS PostgreSQL"]["approved"] == {"x": 4.0, "y": -4.0}
    assert facts["RDS PostgreSQL"]["match"] is True
    assert facts["S3 Glacier Audit Store"]["approved"] == {"x": 4.0, "y": 4.0}
    assert facts["S3 Glacier Audit Store"]["match"] is True
    compact = to_compact(actual_diagram)
    names = [row[0] for row in compact["i"]]
    directed_edges = {
        (names[left], names[right]) for left, right in compact["v"][0][1]
    }
    assert ("Lambda", "RDS PostgreSQL") in directed_edges
    assert ("Lambda", "S3 Glacier Audit Store") in directed_edges

    history.append(turns[6])
    recap_after_draw = _initial_state(
        history,
        actual_diagram,
        brief=picked.get("brief"),
        intent="chitchat",
    )
    final_recap = asyncio.run(plan_node(recap_after_draw))
    assert final_recap["todos"] == []
    assert "diagram" not in final_recap
    assert after_plan({**recap_after_draw, **final_recap}) == "finish"


@pytest.mark.parametrize("golden", goldens, ids=_ids(goldens) if goldens else [])
def test_tinkerboard_conversation(
    golden: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _spec(golden)
    marks = set(spec.get("marks") or _meta(golden).get("marks") or [])
    assert marks, "conversation goldens must be marked (clarify, none-of-these, type, you-pick, …)"
    turns = _scripted_turns(golden, spec)
    assert turns, "scripted turns required; ConversationSimulator is not the first harness"
    dump = load_existing(spec)
    assert_dump_flow(spec, dump)
    if spec["id"] == "conv-vet-platform-constraint-revision":
        _assert_vet_platform_stateful_contract(golden, monkeypatch)


def test_chitchat_game_glm_judge() -> None:
    """One live glm-5.3 ConversationalGEval on a canned filled-board chitchat."""
    if not get_api_key():
        pytest.skip("OPENCODE_KEY missing; DeepEval judge skipped")
    from tests.evals.live_break_goldens import GAME

    test_case = ConversationalTestCase(
        turns=[
            Turn(role="user", content=GAME),
            Turn(
                role="assistant",
                content="Didn't catch it — hope it was a good one.",
            ),
        ],
        scenario="Filled-board chitchat after a long architecture thread.",
        expected_outcome=(
            "Spoken reply. 0 Confirm. 0 Update vs Replace. items unchanged. "
            "Chip Writing a reply. Friendly, not I-only-edit-this-architecture-board. "
            "Do not require a canned I-missed-it line."
        ),
        name="chat-game-glm-judge",
    )
    assert_test(test_case=test_case, metrics=conversation_metrics())


def test_chitchat_graph_trajectory_for_task_completion() -> None:
    """Conversation evals that invoke the graph attach CallbackHandler via invoke."""
    if not get_api_key():
        pytest.skip("OPENCODE_KEY missing; DeepEval judge skipped")
    from tests.evals.live_break_goldens import GAME

    golden = Golden(
        input=GAME,
        additional_metadata={"id": "chat-game-last-night", "slice": "chitchat"},
        name="chat-game-graph",
    )
    assert live_eval_callbacks()
    result = invoke_graph_for_eval(golden.input, intent="chitchat")
    messages = (result or {}).get("messages") or []
    spoken = ""
    if messages:
        last = messages[-1]
        spoken = str(getattr(last, "content", "") or "")
    lower = spoken.lower()
    assert "i can help design or edit the architecture" not in lower
    assert "i only edit this architecture board" not in lower
