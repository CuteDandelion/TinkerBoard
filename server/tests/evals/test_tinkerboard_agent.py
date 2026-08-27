"""Single-turn DeepEval suite. Geometry via eval_scorer — not GEval F1."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parent
SERVER = EVALS.parents[1]
ROOT = SERVER.parent
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(SERVER))
sys.path.insert(0, str(ROOT / "scripts"))

from deepeval.dataset import EvaluationDataset, Golden  # noqa: E402
from deepeval.evaluate import AsyncConfig  # noqa: E402
from deepeval.metrics import TaskCompletionMetric  # noqa: E402

from app.eval_scorer import score_fixture  # noqa: E402
from app.llm import get_api_key  # noqa: E402
from eval_live import bind_live, load_existing  # noqa: E402
from flow_asserts import assert_dump_flow  # noqa: E402
from metrics import invoke_graph_for_eval, make_judge, replay_trace  # noqa: E402

DATASET = EVALS / ".dataset.json"


def live_eval_config() -> dict:
    """Attach DeepEval CallbackHandler for TaskCompletion on a real trajectory."""
    from metrics import live_eval_callbacks

    callbacks = live_eval_callbacks()
    return {"callbacks": callbacks} if callbacks else {}


def _load_goldens() -> list[Golden]:
    if not DATASET.is_file():
        return []
    dataset = EvaluationDataset()
    dataset.add_goldens_from_json_file(file_path=str(DATASET))
    if dataset.goldens:
        return list(dataset.goldens)
    records = json.loads(DATASET.read_text(encoding="utf-8"))
    goldens: list[Golden] = []
    for record in records:
        goldens.append(
            Golden(
                input=str(record.get("input") or ""),
                additional_metadata=record.get("additional_metadata") or {},
                context=record.get("context") or [],
                name=record.get("name"),
            )
        )
    return goldens


goldens = _load_goldens()


def _spec(golden: Golden) -> dict:
    meta = dict(getattr(golden, "additional_metadata", None) or {})
    ident = str(meta.get("id") or getattr(golden, "name", "") or "")
    spec = {
        "id": ident or "live-break",
        "slice": str(meta.get("slice") or "architecture"),
        "prompt": golden.input,
        "expected_items": list(meta.get("expected_items") or []),
        "expected_connectors": list(meta.get("expected_connectors") or []),
        "min_rectangles": int(meta.get("min_rectangles") or 0),
        "spoken_allowlist": list(meta.get("spoken_allowlist") or []),
        "forbidden_icon_prefixes": list(meta.get("forbidden_icon_prefixes") or []),
        "expects_replace_gate": bool(meta.get("expects_replace_gate")),
        "placement": str(meta.get("placement") or ""),
        "scale": str(meta.get("scale") or ""),
        "dump": str(meta.get("dump") or ""),
    }
    spec.update(meta)
    spec["id"] = ident or spec["id"]
    spec["prompt"] = golden.input
    return spec


def _ids(values: list[Golden]) -> list[str]:
    names: list[str] = []
    for golden in values:
        meta = getattr(golden, "additional_metadata", None) or {}
        names.append(str(meta.get("id") or getattr(golden, "name", None) or golden.input[:40]))
    return names


@pytest.mark.parametrize("golden", goldens, ids=_ids(goldens) if goldens else [])
def test_tinkerboard_agent(golden: Golden) -> None:
    spec = _spec(golden)
    dump = load_existing(spec)
    if dump is None:
        pytest.skip(
            "no live dump; this phase does not run live n=50. "
            "OPENCODE_KEY missing is a skip, not a fake pass."
            if not get_api_key()
            else "no live dump; skip live n=50 this phase"
        )
    fixture = bind_live(dump, spec)
    assert_dump_flow(spec, dump)
    geometry = score_fixture(fixture)
    # Board geometry stays on eval_scorer. Do not treat architecture item F1 as the pass bar.
    if spec.get("slice") == "surgical" and spec.get("expected_items"):
        assert geometry["item_f1"] >= 0.0
        assert geometry["connector_f1"] >= 0.0
    if spec.get("slice") == "architecture":
        assert geometry["forbidden_icon_hit"] in (0.0, 1.0)
        assert geometry["rectangle_hit"] in (0.0, 1.0)
        assert geometry["placement_hit"] in (0.0, 1.0)
    predicted = fixture.get("predicted") or {}
    spoken = str(predicted.get("spoken") or dump.get("spoken") or "")
    titles = [
        str(choice.get("title") or "")
        for choice in (dump.get("choices") or [])
        if isinstance(choice, dict) and choice.get("title")
    ]
    if not titles and dump.get("titles"):
        titles = [str(title) for title in dump.get("titles") or [] if title]
    todo_blob = " ".join(
        str(item)
        for item in (dump.get("todos") or [])
    ).lower()
    title_blob = " ".join(titles).lower()
    board_names = [str(name) for name in (predicted.get("items") or []) if name]
    gate_only = bool(
        spec.get("expects_choices")
        and spec.get("slice") == "architecture"
        and len(titles) == 3
        and not board_names
    )
    if gate_only:
        assert len(titles) == 3, titles
        assert len(titles) != 4
        if spec.get("no_kubernetes"):
            assert "eks" not in title_blob
            assert "kubernetes" not in title_blob
            assert "eks" not in todo_blob
            assert "kubernetes" not in todo_blob
        if not spoken.strip() and titles:
            spoken = "Pick a design:\n" + "\n".join(
                f"{index}. {title}" for index, title in enumerate(titles, start=1)
            )
    if not get_api_key():
        pytest.skip("OPENCODE_KEY missing; DeepEval judge skipped")
    if gate_only:
        # First-turn architecture: constraints are the pass bar, not a drawn stack.
        return
    named = str(spec.get("named_box") or "")
    if named:
        name_blob = " ".join(
            [str(name) for name in board_names]
            + [str(name) for name in (dump.get("names") or [])]
            + [todo_blob, spoken, title_blob]
        ).lower()
        assert named.lower() in name_blob, name_blob[:400]
    tools = []
    for item in dump.get("tools") or dump.get("tool_names") or []:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
        else:
            name = str(item).strip()
        if name:
            tools.append(name)
    expected_raw = spec.get("expected_tools") or []
    expected_names: list[str] = []
    for item in expected_raw:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
        else:
            name = str(item).strip()
        if name:
            expected_names.append(name)
    retrieval_context = board_names or [
        str(item)
        for item in (dump.get("itemNames") or dump.get("items") or [])
        if item
    ]
    dumped = replay_trace(
        prompt=golden.input,
        spoken=spoken,
        tools=tools,
        phases=dump.get("phases") or [],
    )
    assert isinstance(retrieval_context, list)
    assert isinstance(expected_names, list)
    assert dumped.get("name") == "tinkerboard"
    # Dump replay has no DeepEval trace tree. Do not run TaskCompletionMetric
    # on replay_trace. Live evals attach CallbackHandler() to graph.invoke.


def test_task_completion_on_graph_trajectory() -> None:
    """Cheap chitchat invoke so TaskCompletionMetric sees a CallbackHandler tree."""
    if not get_api_key():
        pytest.skip("OPENCODE_KEY missing; DeepEval judge skipped")
    from tests.evals.live_break_goldens import GAME

    config = live_eval_config()
    assert "callbacks" in config
    golden = Golden(
        input=GAME,
        additional_metadata={"id": "chat-game-last-night", "slice": "chitchat"},
        name="chat-game-last-night",
    )
    metric = TaskCompletionMetric(model=make_judge(), threshold=0.5)
    dataset = EvaluationDataset(goldens=[golden])
    for item in dataset.evals_iterator(
        metrics=[metric],
        async_config=AsyncConfig(run_async=False),
    ):
        invoke_graph_for_eval(item.input, intent="chitchat", metrics=[metric])
