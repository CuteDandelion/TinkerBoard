"""Multi-turn DeepEval suite. Scripted C1–C10 turns — not ConversationSimulator."""

from __future__ import annotations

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


@pytest.mark.parametrize("golden", goldens, ids=_ids(goldens) if goldens else [])
def test_tinkerboard_conversation(golden: Any) -> None:
    spec = _spec(golden)
    marks = set(spec.get("marks") or _meta(golden).get("marks") or [])
    assert marks, "conversation goldens must be marked (clarify, none-of-these, type, you-pick, …)"
    turns = _scripted_turns(golden, spec)
    assert turns, "scripted turns required; ConversationSimulator is not the first harness"
    dump = load_existing(spec)
    assert_dump_flow(spec, dump)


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
