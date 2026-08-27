"""DeepEval goldens from live-break dumps — not PROMPT_BANK clones."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.evals.live_break_goldens import conversation_rows, single_turn_rows

EVALS_DIR = Path(__file__).resolve().parent
SINGLE_TURN_PATH = EVALS_DIR / ".dataset.json"
CONVERSATION_PATH = EVALS_DIR / ".dataset.conversation.json"


def _meta(row: dict[str, Any]) -> dict[str, Any]:
    skip = {"prompt", "turns", "scenario", "expected_outcome"}
    return {key: value for key, value in row.items() if key not in skip}


def _context(row: dict[str, Any]) -> list[str]:
    parts = [
        f"slice={row.get('slice')}",
        f"gate={row.get('gate') or ''}",
        f"mutated={row.get('mutated')}",
        f"placement={row.get('placement') or ''}",
        f"scale={row.get('scale') or ''}",
        f"min_rectangles={int(row.get('min_rectangles') or 0)}",
        f"expects_choices={row.get('expects_choices')}",
        f"dump={row.get('dump') or ''}",
    ]
    forbidden = row.get("forbidden_icon_prefixes") or []
    if forbidden:
        parts.append("forbidden_icon_prefixes=" + ",".join(forbidden))
    return parts


def single_turn_records() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in single_turn_rows():
        if str(row.get("slice")) == "conversation":
            continue
        record: dict[str, Any] = {
            "name": row["id"],
            "input": row["prompt"],
            "context": _context(row),
            "additional_metadata": _meta(row),
        }
        if row.get("expected_tools") is not None:
            record["expected_tools"] = [
                {"name": name} for name in (row.get("expected_tools") or [])
            ]
        records.append(record)
    return records


def conversation_records() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in conversation_rows():
        records.append(
            {
                "name": row["id"],
                "scenario": row.get("scenario") or row["prompt"],
                "expected_outcome": row.get("expected_outcome") or "",
                "context": _context(row),
                "turns": list(row.get("turns") or [{"role": "user", "content": row["prompt"]}]),
                "additional_metadata": _meta(row),
            }
        )
    return records


def write_datasets() -> tuple[Path, Path]:
    SINGLE_TURN_PATH.write_text(
        json.dumps(single_turn_records(), indent=2) + "\n", encoding="utf-8"
    )
    CONVERSATION_PATH.write_text(
        json.dumps(conversation_records(), indent=2) + "\n", encoding="utf-8"
    )
    return SINGLE_TURN_PATH, CONVERSATION_PATH


if __name__ == "__main__":
    single, conversation = write_datasets()
    print(f"wrote {single}")
    print(f"wrote {conversation}")
