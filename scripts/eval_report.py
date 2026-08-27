"""Score checked-in gold traces and write docs/qa-reports/evals.md."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server"
FIXTURE_DIR = ROOT / "docs" / "qa-reports" / "evals"
REPORT = ROOT / "docs" / "qa-reports" / "evals.md"
SLICE_ORDER = ("hello", "surgical", "architecture", "edge", "multi-turn", "conversation")
sys.path.insert(0, str(SERVER))

from app.eval_scorer import (  # noqa: E402
    _mean,
    bind_live_dump,
    gate_k_failures,
    is_gold_fixture,
    is_live_dump,
    live_rows,
    score_fixture,
)


def _iter_payloads() -> list[tuple[Path, dict, str]]:
    found: list[tuple[Path, dict, str]] = []
    if not FIXTURE_DIR.is_dir():
        return found
    for path in sorted(FIXTURE_DIR.glob("*.json")):
        payload = json.loads(path.read_text())
        if isinstance(payload, list):
            for index, item in enumerate(payload):
                if isinstance(item, dict):
                    found.append((path, item, f"{path.stem}-{index}"))
        elif isinstance(payload, dict):
            found.append((path, payload, path.stem))
    return found


def load_fixtures() -> list[dict]:
    golds: list[dict] = []
    lives: list[tuple[dict, str]] = []
    for _path, payload, stem in _iter_payloads():
        if is_gold_fixture(payload):
            if "id" not in payload:
                payload = {**payload, "id": stem}
            golds.append(payload)
        elif is_live_dump(payload):
            lives.append((payload, stem))
    fixtures = list(golds)
    for dump, stem in lives:
        bound = bind_live_dump(dump, golds, dump_id=stem)
        if bound is None:
            print(f"skip live dump {stem}: no matching gold fixture")
            continue
        fixtures.append(bound)
    return fixtures


def _fmt(value: float) -> str:
    return f"{value:.2f}"


def _join(values: list[str]) -> str:
    return ", ".join(values) or "—"


def _row_line(row: dict) -> str:
    extras = _join(row.get("tool_extras") or [])
    missing = _join(row.get("tool_missing") or [])
    source = str(row.get("source") or "gold")
    return (
        "| {id} | {source} | {item_precision} | {item_recall} | {item_f1} | {connector_f1} | "
        "{rectangle_hit} | {extras} | {missing} | {chip_coverage} | {spoken_faithfulness} | "
        "{description_coverage} | {icon_non_default} |"
    ).format(
        id=row.get("id") or "—",
        source=source,
        item_precision=_fmt(row["item_precision"]),
        item_recall=_fmt(row["item_recall"]),
        item_f1=_fmt(row["item_f1"]),
        connector_f1=_fmt(row["connector_f1"]),
        rectangle_hit=_fmt(row["rectangle_hit"]),
        extras=extras,
        missing=missing,
        chip_coverage=_fmt(row["chip_coverage"]),
        spoken_faithfulness=_fmt(row["spoken_faithfulness"]),
        description_coverage=_fmt(float(row.get("description_coverage") or 0)),
        icon_non_default=_fmt(float(row.get("icon_non_default") or 0)),
    )


def _quality_line(row: dict) -> str:
    return (
        "| {id} | {label_visible} | {zone_color_distinct} | {zone_labeled} | {spacing_ok} | "
        "{surgical_preserved} | {one_at_a_time} | {replace_gated} | {forbidden_icon_hit} | "
        "{placement_hit} |"
    ).format(
        id=row.get("id") or "—",
        label_visible=_fmt(float(row.get("label_visible") or 0)),
        zone_color_distinct=_fmt(float(row.get("zone_color_distinct") or 0)),
        zone_labeled=_fmt(float(row.get("zone_labeled") or 0)),
        spacing_ok=_fmt(float(row.get("spacing_ok") or 0)),
        surgical_preserved=_fmt(float(row.get("surgical_preserved") or 0)),
        one_at_a_time=_fmt(float(row.get("one_at_a_time") or 0)),
        replace_gated=_fmt(float(row.get("replace_gated") or 0)),
        forbidden_icon_hit=_fmt(float(row.get("forbidden_icon_hit") or 0)),
        placement_hit=_fmt(float(row.get("placement_hit") or 0)),
    )


def _mean_line(label: str, rows: list[dict], key: str) -> str | None:
    value = _mean(rows, key)
    if value is None:
        return None
    return f"{label}: **{value:.2f}** (n={len(rows)})."


def write_report(rows: list[dict], *, live: bool = False, n: int | None = None) -> None:
    if live:
        intro = [
            "# Evals",
            "",
            f"Live OpenCode Go runs (n={n or len(live_rows(rows))}) plus checked-in gold fixtures.",
            "Raw dumps: `docs/qa-reports/evals/live/`. Slices are reported separately; "
            "there is no single accuracy headline.",
            "",
            "`make eval` still scores gold only. `make eval-live N=20` hits POST `/api/chat/stream`.",
            "",
        ]
    else:
        intro = [
            "# Evals",
            "",
            "Local gold JSON scored without a hosted eval platform (no RAGAS) and without a live LLM.",
            "Slices are reported separately; there is no single accuracy headline.",
            "",
        ]
    lines = list(intro)
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(str(row.get("slice") or "other"), []).append(row)
    # greeting → hello, mixed-cloud → edge
    if "greeting" in grouped:
        grouped.setdefault("hello", []).extend(grouped.pop("greeting"))
    if "mixed-cloud" in grouped:
        grouped.setdefault("edge", []).extend(grouped.pop("mixed-cloud"))
    seen: set[str] = set()
    for slice_name in [*SLICE_ORDER, *sorted(grouped)]:
        if slice_name in seen or slice_name not in grouped:
            continue
        seen.add(slice_name)
        slice_group = grouped[slice_name]
        lines.extend(
            [
                f"## {slice_name}",
                "",
                "| id | source | item P | item R | item F1 | connector F1 | rectangles | extras | missing | chip | spoken | desc | icon |",
                "|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|",
            ]
        )
        for row in slice_group:
            lines.append(_row_line(row))
        lines.append("")
        live_slice = [row for row in slice_group if str(row.get("source") or "") == "live"]
        if live_slice:
            item_mean = _mean_line("Live mean item F1", live_slice, "item_f1")
            conn_mean = _mean_line("Live mean connector F1", live_slice, "connector_f1")
            desc_mean = _mean_line("Live mean description coverage", live_slice, "description_coverage")
            if item_mean:
                lines.append(item_mean)
            if conn_mean:
                lines.append(conn_mean)
            if desc_mean:
                lines.append(desc_mean)
            if slice_name == "architecture":
                lines.append(
                    "Architecture live connector F1 is reported even when below 0.8 "
                    "(Gate B residual). It is not a Gate K fail."
                )
            if slice_name == "surgical":
                lines.append(
                    "Gate K: surgical live mean item F1 and connector F1 must each be ≥ 0.8 "
                    "(n≥3 surgical prompts)."
                )
            lines.append("")
            lines.extend(
                [
                    "| id | label | zone color | zone labels | spacing | surgical | one-at-a-time | replace gated | cloud mix | placement |",
                    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for row in live_slice:
                lines.append(_quality_line(row))
            lines.append("")
    lines.extend(
        [
            "Architecture fixture `architecture-missing-edges` is a negative connector case: "
            "11 items / 1 edge vs gold ≥3 edges must fail connector F1.",
            "",
            "Architecture live rows are scored on constraints (placement, zones, forbidden "
            "cloud, spoken ⊆ board), not item F1 against a frozen CloudFront+RDS list.",
            "",
            "DeepEval task/conversation metrics: `make eval-deepeval` and "
            "`docs/qa-reports/deepeval.md`. They do not replace this geometry table.",
            "",
        ]
    )
    if live:
        surgical_live = [row for row in live_rows(rows) if row.get("slice") == "surgical"]
        item_mean = _mean(surgical_live, "item_f1")
        conn_mean = _mean(surgical_live, "connector_f1")
        lines.extend(
            [
                "## Residuals",
                "",
                f"Surgical live mean item F1: {item_mean:.2f}."
                if item_mean is not None
                else "Surgical live mean item F1: n/a.",
                f"Surgical live mean connector F1: {conn_mean:.2f}."
                if conn_mean is not None
                else "Surgical live mean connector F1: n/a.",
                "",
                "Missing `OPENCODE_KEY` is a pause (exit 2), not a fake pass.",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "Live OpenCode scoring is `make eval-live N=20`. It exits 2 if `OPENCODE_KEY` is missing "
                "and does not stub live rows.",
                "",
            ]
        )
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run live OpenCode evals (same as make eval-live)",
    )
    parser.add_argument("--n", type=int, default=20, choices=(10, 20, 50))
    args = parser.parse_args(argv)
    if args.live:
        from eval_live import main as live_main

        return live_main(["--n", str(args.n)])
    fixtures = load_fixtures()
    if not fixtures:
        print("no eval fixtures under docs/qa-reports/evals/")
        return 1
    rows = [score_fixture(fixture) for fixture in fixtures]
    write_report(rows, live=False)
    print(f"wrote {REPORT}")
    for row in rows:
        print(
            f"{row['slice']}\t{row['id']}\titemF1={row['item_f1']:.2f}\t"
            f"connF1={row['connector_f1']:.2f}\tchip={row['chip_coverage']:.0f}"
        )
    failures = gate_k_failures(rows, live=False)
    if failures:
        for item in failures:
            print("fail:", item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
