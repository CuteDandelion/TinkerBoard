"""DeepEval dataset shape — no live LLM, no deepeval extra required."""

from __future__ import annotations

import json

from tests.evals.dataset import conversation_records, single_turn_records, write_datasets


BANNED_HEADLINES = (
    "photo-sharing app for about 50k users",
    "Add a CDN in front of the web app",
    "design a payments API",
    "hello",
    "what's the weather",
    "Add a web app, an API, and Postgres",
)


def test_single_turn_dataset_is_live_break_constraints_not_arch_stack() -> None:
    records = single_turn_records()
    by_name = {str(item.get("name")): item for item in records}
    blob = json.dumps(records)
    for banned in BANNED_HEADLINES:
        assert banned.lower() not in blob.lower(), banned
    assert "arch-aws-photo" not in by_name
    assert "surg-web-api-postgres" not in by_name
    helsinki = by_name["arch-helsinki-vet"]
    meta = helsinki["additional_metadata"]
    assert meta.get("gate")
    assert meta.get("mutated") is False
    assert int(meta.get("min_rectangles") or 0) >= 2
    assert not meta.get("expected_items")
    assert "CloudFront" not in (helsinki.get("input") or "")
    assert "Töölö" in (helsinki.get("input") or "")
    azure = by_name["arch-azure-clinica"]
    assert {"aws-", "gcp-"} <= set(azure["additional_metadata"].get("forbidden_icon_prefixes") or [])
    surgical = by_name["surg-upload-jobs"]
    assert surgical["additional_metadata"].get("named_box") == "Upload jobs"
    assert surgical["additional_metadata"].get("keep_prior_ids") is True
    tools = {row["name"] for row in (surgical.get("expected_tools") or [])}
    assert "search_icons" in tools
    cycling = by_name["arch-cycling-federation"]
    assert cycling["additional_metadata"].get("gate") == "three-design"
    assert "arch-reykjavik-greenhouse" in by_name
    assert "arch-patagonia-glacier" in by_name
    assert "arch-lagos-danfo" in by_name
    assert "arch-nuuk-ice-pilot" in by_name
    assert "arch-chiang-mai-market" in by_name
    assert "arch-tallinn-choir" in by_name
    assert not by_name["arch-reykjavik-greenhouse"]["additional_metadata"].get("expected_items")
    wipe = by_name["wipe-helsinki"]
    assert wipe["additional_metadata"].get("gate") == "confirm-wipe"
    assert "wipe" in (wipe["additional_metadata"].get("marks") or [])


def test_replay_trace_includes_tools_and_phases() -> None:
    from tests.evals.metrics import replay_trace

    trace = replay_trace(
        prompt="Add a web app, an API, and Postgres, connected.",
        spoken="Added Web App, API, and Postgres.",
        tools=["search_icons", "add_item", "connect"],
        phases=[{"phase": "execute", "summary": "Looking up icons"}],
    )
    assert trace["input"].startswith("Add a web app")
    assert trace["output"].startswith("Added")
    assert trace["tools_called"] == ["add_item", "connect"]
    blob = str(trace["children"])
    assert "add_item" in blob
    assert "connect" in blob
    assert "Looking up icons" not in blob
    hello = replay_trace(
        prompt="hello",
        spoken="Hello! How can I help you today?",
        tools=[],
        phases=[{"phase": "finish", "summary": "Writing a reply"}],
    )
    assert hello["children"][0]["name"] == "Writing a reply"


def test_flow_asserts_wipe_and_chitchat_cards() -> None:
    from tests.evals.flow_asserts import assert_dump_flow

    wipe = {
        "choices": [
            {"title": "Confirm wipe"},
            {"title": "No"},
        ]
    }
    assert_dump_flow({"marks": ["wipe"], "gate": "confirm-wipe"}, wipe)
    assert_dump_flow({"marks": ["wipe-confirm"], "gate": "confirm-wipe"}, wipe)
    dislike = {
        "choices": [
            {"title": "Update this board"},
            {"title": "Replace with a new design"},
        ]
    }
    assert_dump_flow({"marks": ["update-vs-replace"], "gate": "update-vs-replace"}, dislike)
    try:
        assert_dump_flow({"marks": ["wipe"], "gate": "confirm-wipe"}, dislike)
    except AssertionError:
        pass
    else:
        raise AssertionError("wipe dump must not accept Update vs Replace cards")
    assert_dump_flow({"marks": ["chitchat"]}, {"choices": []})
    try:
        assert_dump_flow({"marks": ["chitchat"]}, dislike)
    except AssertionError:
        pass
    else:
        raise AssertionError("chitchat dump must reject replace cards")


def test_spoken_subset_harness_passes_board_names() -> None:
    from pathlib import Path

    evals = Path(__file__).resolve().parent / "evals"
    metrics = (evals / "metrics.py").read_text(encoding="utf-8")
    agent = (evals / "test_tinkerboard_agent.py").read_text(encoding="utf-8")
    assert "RETRIEVAL_CONTEXT" in metrics or "retrieval_context" in metrics.lower()
    assert "retrieval_context" in agent
    assert "invoke_graph_for_eval" in agent
    assert "TaskCompletionMetric" in agent
    assert "replay_trace" in agent
    assert "Do not run TaskCompletionMetric" in agent or "Do not run TaskCompletionMetric" in metrics


def test_conversation_dataset_is_live_break_walks() -> None:
    records = conversation_records()
    assert 18 <= len(records) <= 30
    blob = json.dumps(records).lower()
    for banned in BANNED_HEADLINES:
        assert banned.lower() not in blob, banned
    names = {str(item.get("name")) for item in records}
    assert "conv-helsinki-long" in names
    assert "conv-vet-platform-constraint-revision" in names
    assert "conv-wipe-then-replace" in names
    assert "conv-lagos-wipe" in names
    assert "conv-lagos-update-vs-replace" not in names
    assert "conv-c2-photo" not in names
    marks = {
        mark
        for item in records
        for mark in ((item.get("additional_metadata") or {}).get("marks") or [])
    }
    assert {
        "clarify",
        "none-of-these",
        "type",
        "you-pick",
        "update-vs-replace",
        "wipe",
        "chitchat",
        "declutter",
        "queued-send",
        "constraint-carryover",
        "option-identity",
        "approval-gate",
        "memory",
        "suggest-more",
    } <= marks
    wipe_rows = [
        item
        for item in records
        if str(item.get("name")) in {"conv-wipe-then-replace", "conv-lagos-wipe"}
    ]
    assert wipe_rows
    for item in wipe_rows:
        outcome = str(item.get("expected_outcome") or "").lower()
        assert "confirm wipe" in outcome
        assert "update this board" in outcome and "never" in outcome
    for item in records:
        assert item.get("scenario")
        assert item.get("expected_outcome")
        turns = item.get("turns") or []
        assert turns
        assert turns[0]["role"] == "user"
        assert "ConversationSimulator" not in json.dumps(item)
        outcome = str(item.get("expected_outcome") or "").lower()
        assert "cloudfront+rds" not in outcome.replace(" ", "")


def test_write_datasets_round_trip(tmp_path, monkeypatch) -> None:
    from tests.evals import dataset as dataset_mod

    monkeypatch.setattr(dataset_mod, "SINGLE_TURN_PATH", tmp_path / ".dataset.json")
    monkeypatch.setattr(dataset_mod, "CONVERSATION_PATH", tmp_path / ".dataset.conversation.json")
    single, conversation = write_datasets()
    assert json.loads(single.read_text())
    assert json.loads(conversation.read_text())
