import json
import sys
from pathlib import Path

from app.eval_scorer import (
    bind_live_dump,
    capacity_clause_coverage,
    chip_coverage,
    connector_f1,
    description_coverage,
    extract_from_model,
    extract_predicted,
    gate_k_failures,
    icon_non_default_rate,
    is_gold_fixture,
    item_scores,
    one_at_a_time,
    placement_hit,
    rectangle_hit,
    score_fixture,
    spacing_ok,
    spoken_faithfulness,
    surgical_preserved,
    zone_color_distinct,
    zone_labeled,
)
from app.nodes.common import execute_phase_summary, is_placing_two_adds

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "docs" / "qa-reports" / "evals"


def _load(name: str) -> dict:
    return json.loads((FIXTURE_DIR / name).read_text())


def test_item_f1_substring_match() -> None:
    scores = item_scores(["CloudFront CDN", "API", "Postgres"], ["Web App", "API", "Postgres"])
    assert scores["recall"] >= 0.6
    assert scores["f1"] > 0


def test_connector_f1_undirected() -> None:
    gold = [["API", "Postgres"], ["Web App", "API"]]
    pred = [["Postgres", "API"], ["API", "Web App"]]
    assert connector_f1(pred, gold) == 1.0


def test_architecture_inline_missing_edges_fails_connector_f1() -> None:
    gold = [["CloudFront", "ALB"], ["ALB", "ECS Web"], ["ECS API", "RDS"]]
    pred = [["CloudFront", "ALB"]]
    assert connector_f1(pred, gold) < 0.8


def test_rectangle_hit() -> None:
    assert rectangle_hit(3, 2) == 1.0
    assert rectangle_hit(1, 2) == 0.0
    assert rectangle_hit(0, 0) == 1.0


def test_chip_coverage_rejects_first_two_add_placing() -> None:
    todos = ["Add Web App at -4,0", "Add API at 0,0", "Add Postgres at 6,0"]
    assert (
        chip_coverage(
            ["Placing Web App and API", "added Postgres · 6,0"],
            todos=todos,
            tools=["add_item", "add_item", "add_item"],
        )
        == 0.0
    )
    assert (
        chip_coverage(
            ["Adding Web App", "added Web App · -4,0", "added API · 0,0"],
            todos=todos,
            tools=["add_item", "add_item"],
        )
        == 1.0
    )


def test_execute_phase_summary_is_not_placing_two() -> None:
    summary = execute_phase_summary(
        [
            {"id": "1", "title": "Add Web App at -4,0", "status": "in_progress"},
            {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        ]
    )
    assert not is_placing_two_adds(summary)


def test_spoken_faithfulness_empty_board_is_vacuous() -> None:
    assert spoken_faithfulness("Hello! How can I help you today?", []) == 1.0


def test_spoken_faithfulness_subset() -> None:
    assert (
        spoken_faithfulness(
            "Added a Web App, an API, and Postgres so the app can persist data.",
            ["Web App", "API", "Postgres"],
        )
        == 1.0
    )
    assert (
        spoken_faithfulness(
            "Wired Redis into the Web App.",
            ["Web App", "API"],
        )
        == 0.0
    )


def test_spoken_allowlist() -> None:
    assert (
        spoken_faithfulness(
            "RDS and Aurora keep ops cheap.",
            ["RDS"],
            allowlist=["Aurora"],
        )
        == 1.0
    )


def test_hello_gold_fixture() -> None:
    fixture = _load("hello.json")
    assert is_gold_fixture(fixture)
    row = score_fixture(fixture)
    assert row["slice"] == "hello"
    assert row["item_f1"] == 1.0
    assert row["connector_f1"] == 1.0
    assert row["rectangle_hit"] == 1.0
    assert row["chip_coverage"] == 1.0
    assert row["spoken_faithfulness"] == 1.0


def test_surgical_gold_fixture_thresholds() -> None:
    fixture = _load("surgical-web-api-postgres.json")
    row = score_fixture(fixture)
    assert row["slice"] == "surgical"
    assert row["item_precision"] >= 0.8
    assert row["item_recall"] >= 0.8
    assert row["item_f1"] >= 0.8
    assert row["connector_f1"] >= 0.8
    assert row["chip_coverage"] == 1.0
    assert row["spoken_faithfulness"] == 1.0
    assert row["tool_missing"] == []


def test_architecture_gold_fixture_fails_connector_f1() -> None:
    fixture = _load("architecture-missing-edges.json")
    row = score_fixture(fixture)
    assert row["slice"] == "architecture"
    assert row["item_recall"] == 1.0
    assert row["item_f1"] >= 0.8
    assert row["rectangle_hit"] == 1.0
    assert row["connector_f1"] < 0.8


def test_live_surgical_dump_binds_and_scores() -> None:
    gold = _load("surgical-web-api-postgres.json")
    dump = _load("live-surgical-dump.json")
    predicted = extract_predicted(dump)
    assert "Web App" in predicted["items"]
    assert "API" in predicted["items"]
    assert "Postgres" in predicted["items"]
    assert frozenset({"web app", "api"}) in {
        frozenset({a.lower(), b.lower()}) for a, b in predicted["connectors"]
    }
    bound = bind_live_dump(dump, [gold], dump_id="live-surgical-dump")
    assert bound is not None
    row = score_fixture(bound)
    assert row["item_f1"] >= 0.8
    assert row["connector_f1"] >= 0.8
    assert row["chip_coverage"] == 1.0


def test_extract_from_isoflow_model() -> None:
    model = {
        "items": [
            {"id": "a", "name": "Web App"},
            {"id": "b", "name": "API"},
        ],
        "views": [
            {
                "connectors": [
                    {
                        "anchors": [
                            {"ref": {"item": "a"}},
                            {"ref": {"item": "b"}},
                        ]
                    }
                ],
                "rectangles": [{"id": "r1"}, {"id": "r2"}],
            }
        ],
    }
    extracted = extract_from_model(model)
    assert extracted["items"] == ["Web App", "API"]
    assert extracted["connectors"] == [["Web App", "API"]]
    assert extracted["rectangles"] == 2


def test_gate_k_on_checked_in_gold() -> None:
    rows = [
        score_fixture(_load("hello.json")),
        score_fixture(_load("surgical-web-api-postgres.json")),
        score_fixture(_load("architecture-missing-edges.json")),
    ]
    assert gate_k_failures(rows) == []


def test_gate_k_fails_if_architecture_connector_passes() -> None:
    row = score_fixture(_load("architecture-missing-edges.json"))
    row = {**row, "connector_f1": 1.0}
    surgical = score_fixture(_load("surgical-web-api-postgres.json"))
    failures = gate_k_failures([surgical, row])
    assert any("architecture-missing-edges" in item for item in failures)


def test_description_coverage_and_icon_rate() -> None:
    assert description_coverage(["role", ""], 2) == 0.5
    assert description_coverage([], 0) == 1.0
    assert icon_non_default_rate(["aws-rds", "server"], 2) == 0.5
    assert icon_non_default_rate([], 0) == 1.0


def test_capacity_clause_coverage() -> None:
    filled = [
        "Public JSON API. Autoscale 100–2000 RPS behind the ALB.",
        "Managed Postgres. Single-AZ, not autoscaled; size for 50k users.",
        "CloudFront edge cache. Absorbs read burst at 50k users.",
    ]
    assert capacity_clause_coverage(filled, 3) == 1.0
    assert capacity_clause_coverage(["Serves the UI", "JSON gateway"], 2) == 0.0
    assert capacity_clause_coverage([], 0) == 1.0
    row = score_fixture(
        {
            "id": "arch-capacity",
            "slice": "architecture",
            "source": "live",
            "expected_items": ["API"],
            "expected_connectors": [],
            "model": {
                "items": [
                    {
                        "id": "a",
                        "name": "API",
                        "description": "Public JSON API. Autoscale 2–4 tasks, ~500 rps.",
                        "icon": "server",
                    }
                ],
                "views": [{"items": [], "connectors": [], "rectangles": [], "textBoxes": []}],
            },
        }
    )
    assert row["capacity_clause_coverage"] == 1.0
    surgical = score_fixture(_load("surgical-web-api-postgres.json"))
    assert surgical["capacity_clause_coverage"] == 1.0


def test_spacing_and_zones_and_preserve() -> None:
    assert spacing_ok([[0, 0], [4, 0]]) == 1.0
    assert spacing_ok([[0, 0], [1, 0]]) == 0.0
    assert spacing_ok([[0, 0]]) == 1.0
    assert zone_color_distinct(["color1", "color4"], 2) == 1.0
    assert zone_color_distinct(["color1", "color1"], 2) == 0.0
    assert zone_color_distinct(["color1"], 0) == 1.0
    assert zone_labeled(["Public", "Data"], 2) == 1.0
    assert zone_labeled(["Public"], 2) == 0.0
    assert surgical_preserved(["a", "b"], ["a", "b", "c"]) == 1.0
    assert surgical_preserved(["a", "b"], ["a"]) == 0.0
    assert surgical_preserved([], ["x"]) == 1.0


def test_one_at_a_time_needs_growing_diagrams() -> None:
    growing = [
        {"items": 1, "connectors": 0},
        {"items": 2, "connectors": 0},
        {"items": 2, "connectors": 1},
    ]
    assert one_at_a_time(growing, ["add_item", "add_item", "connect"]) == 1.0
    assert one_at_a_time([{"items": 3, "connectors": 2}], ["replace_diagram"]) == 0.0
    assert one_at_a_time([], []) == 1.0
    assert one_at_a_time([{"items": 1, "connectors": 0}], ["add_item"]) == 1.0


def test_extract_from_model_includes_metadata() -> None:
    model = {
        "items": [
            {"id": "a", "name": "Web App", "description": "UI", "icon": "desktop"},
            {"id": "b", "name": "API", "description": "JSON", "icon": "server"},
        ],
        "views": [
            {
                "items": [
                    {"id": "a", "tile": {"x": -4, "y": 0}},
                    {"id": "b", "tile": {"x": 0, "y": 0}},
                ],
                "connectors": [
                    {
                        "anchors": [
                            {"ref": {"item": "a"}},
                            {"ref": {"item": "b"}},
                        ]
                    }
                ],
                "rectangles": [
                    {"id": "r1", "from": {"x": 0, "y": 0}, "to": {"x": 1, "y": 1}, "color": "color1"},
                    {"id": "r2", "from": {"x": 2, "y": 0}, "to": {"x": 3, "y": 1}, "color": "color4"},
                ],
                "textBoxes": [{"content": "Public"}, {"content": "Data"}],
            }
        ],
    }
    extracted = extract_from_model(model)
    assert extracted["descriptions"] == ["UI", "JSON"]
    assert extracted["icons"] == ["desktop", "server"]
    assert extracted["rectangle_colors"] == ["color1", "color4"]
    assert extracted["text_boxes"] == ["Public", "Data"]
    assert extracted["tiles"] == [(-4.0, 0.0), (0.0, 0.0)]


def test_gate_k_live_uses_surgical_mean() -> None:
    gold = score_fixture(_load("architecture-missing-edges.json"))
    surgical_gold = score_fixture(_load("surgical-web-api-postgres.json"))
    weak = {
        **surgical_gold,
        "id": "live-weak",
        "source": "live",
        "item_f1": 0.7,
        "connector_f1": 0.7,
        "n_items": 3,
        "description_coverage": 1.0,
    }
    strong = {
        **surgical_gold,
        "id": "live-strong",
        "source": "live",
        "item_f1": 1.0,
        "connector_f1": 1.0,
        "n_items": 3,
        "description_coverage": 1.0,
    }
    mid = {
        **surgical_gold,
        "id": "live-mid",
        "source": "live",
        "item_f1": 0.9,
        "connector_f1": 0.9,
        "n_items": 3,
        "description_coverage": 1.0,
    }
    failures = gate_k_failures([gold, surgical_gold, weak, strong, mid], live=True)
    assert failures == []
    too_weak = [{**weak, "item_f1": 0.1, "connector_f1": 0.1} for _ in range(3)]
    failures = gate_k_failures([gold, *too_weak], live=True)
    assert any("surgical live mean item F1" in item for item in failures)


def test_prompt_bank_covers_slices_and_size() -> None:
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    sys.path.insert(0, str(scripts))
    from eval_prompts import PROMPT_BANK, sample_prompt_bank

    assert len(PROMPT_BANK) >= 50
    by_slice = {}
    for item in PROMPT_BANK:
        by_slice.setdefault(str(item["slice"]), []).append(item)
    assert 6 <= len(by_slice.get("hello", [])) <= 8
    assert 12 <= len(by_slice.get("surgical", [])) <= 15
    assert 10 <= len(by_slice.get("architecture", [])) <= 12
    assert 18 <= len(by_slice.get("conversation", [])) <= 30
    surgical_seeds = {
        str(item.get("seed") or "")
        for item in by_slice["surgical"]
        if item.get("seed")
    }
    assert "web-api-postgres" in surgical_seeds
    assert "cdn-web" in surgical_seeds
    arch_choices = {
        item.get("auto_choice")
        for item in by_slice["architecture"]
        if item.get("auto_choice") in (1, 2, 3)
    }
    assert arch_choices == {1, 2, 3}
    placements = {str(item.get("placement") or "") for item in by_slice["architecture"]}
    assert {"aws", "gcp", "azure", "on-prem", "none"} <= placements
    frozen = {"cloudfront", "s3", "rds"}
    for item in by_slice["architecture"]:
        expected = {_norm_name(name) for name in (item.get("expected_items") or [])}
        assert not frozen <= expected, item["id"]
        assert item.get("placement")
        assert int(item.get("min_rectangles") or 0) >= 0
    sampled = sample_prompt_bank(20)
    assert [row["id"] for row in sampled] != [row["id"] for row in PROMPT_BANK[:20]] or {
        row["slice"] for row in sampled
    } >= {"hello", "surgical", "architecture", "conversation"}
    counts = {}
    for row in sampled:
        counts[row["slice"]] = counts.get(row["slice"], 0) + 1
    assert counts.get("hello") == 3
    assert counts.get("surgical") == 6
    assert counts.get("architecture") == 5
    assert counts.get("conversation") == 6
    surg20 = [row for row in sampled if row["slice"] == "surgical"]
    assert {str(row.get("seed") or "") for row in surg20 if row.get("seed")} >= {
        "web-api-postgres",
        "cdn-web",
    }
    arch20 = [row for row in sampled if row["slice"] == "architecture"]
    assert {row.get("auto_choice") for row in arch20 if row.get("auto_choice")} >= {1, 2, 3}
    by_id = {str(item["id"]): item for item in PROMPT_BANK}
    gcp_f = set(by_id["arch-gcp-video"].get("forbidden_icon_prefixes") or [])
    assert {"aws-", "azure-"} <= gcp_f
    azure_f = set(by_id["arch-azure-iot"].get("forbidden_icon_prefixes") or [])
    assert {"aws-", "gcp-"} <= azure_f
    onprem_f = set(by_id["arch-onprem"].get("forbidden_icon_prefixes") or [])
    assert {"aws-", "azure-", "gcp-"} <= onprem_f
    n10 = sample_prompt_bank(10)
    assert len(n10) == 10
    n50 = sample_prompt_bank(50)
    assert len(n50) == 50
    assert any(item.get("expects_replace_gate") for item in PROMPT_BANK)
    assert any(item.get("stop_after_first_diagram") for item in PROMPT_BANK)
    assert any("postgers" in item["prompt"] for item in PROMPT_BANK)
    assert any("Cloud SQL" in item["prompt"] for item in PROMPT_BANK)
    marks = {
        mark
        for item in by_slice["conversation"]
        for mark in (item.get("marks") or [])
    }
    assert {
        "clarify",
        "none-of-these",
        "type",
        "you-pick",
        "update-vs-replace",
        "chitchat",
        "declutter",
        "queued-send",
    } <= marks
    n20_marks = {
        mark
        for row in sampled
        for mark in (row.get("marks") or [])
    }
    assert "chitchat" in n20_marks
    assert "declutter" in n20_marks


def _norm_name(name: str) -> str:
    return str(name or "").strip().lower()


def test_architecture_empty_expected_items_skips_item_f1_bar() -> None:
    row = score_fixture(
        {
            "id": "arch-constraints",
            "slice": "architecture",
            "expected_items": [],
            "expected_connectors": [],
            "min_rectangles": 2,
            "forbidden_icon_prefixes": ["azure-"],
            "predicted": {
                "items": ["CloudFront", "ALB", "ECS", "RDS"],
                "connectors": [["CloudFront", "ALB"], ["ALB", "ECS"], ["ECS", "RDS"]],
                "rectangles": 3,
                "tools": ["add_item", "connect", "add_rectangle"],
                "chips": ["Adding CloudFront"],
                "spoken": "CloudFront in front of the ALB for 50k users.",
                "icons": ["aws-cloudfront", "aws-alb", "aws-ecs", "aws-rds"],
                "rectangle_colors": ["#111", "#222"],
                "text_boxes": ["Public", "App"],
                "descriptions": [
                    "Edge cache. Autoscale for 50k users.",
                    "Load balancer. 100-2000 RPS.",
                    "Containers. Autoscale 50k users.",
                    "Managed Postgres. Fixed size for 50k users.",
                ],
            },
            "source": "live",
            "model": {"items": [{"name": "CloudFront"}]},
        }
    )
    assert row["item_f1"] == 1.0
    assert row["rectangle_hit"] == 1.0
    assert row["forbidden_icon_hit"] == 1.0
    assert row["zone_color_distinct"] == 1.0
    assert row["placement_hit"] == 1.0


def test_architecture_wrong_cloud_fails_forbidden_icons() -> None:
    row = score_fixture(
        {
            "id": "arch-wrong-cloud",
            "slice": "architecture",
            "expected_items": [],
            "min_rectangles": 2,
            "forbidden_icon_prefixes": ["azure-"],
            "predicted": {
                "items": ["IoT Hub", "Blob"],
                "rectangles": 2,
                "icons": ["azure-iot-hub", "azure-blob"],
                "spoken": "Azure IoT Hub and Blob.",
            },
            "source": "live",
            "model": {"items": [{"name": "IoT Hub"}]},
        }
    )
    assert row["forbidden_icon_hit"] == 0.0


def test_placement_hit_fails_gcp_ecs_eks() -> None:
    assert (
        placement_hit(
            placement="gcp",
            items=["ECS Web", "EKS"],
            icons=["aws-ecs", "aws-eks"],
        )
        == 0.0
    )
    assert (
        placement_hit(
            placement="gcp",
            items=["Cloud Run", "Cloud SQL"],
            icons=["gcp-cloud-run", "gcp-cloud-sql"],
        )
        == 1.0
    )
    assert placement_hit(placement="none", items=["ECS"], icons=["aws-ecs"]) == 1.0
    assert placement_hit(placement="gcp", items=[], icons=[]) == 1.0
    row = score_fixture(
        {
            "id": "arch-gcp-ecs",
            "slice": "architecture",
            "expected_items": [],
            "placement": "gcp",
            "scale": "100k viewers",
            "expects_choices": True,
            "forbidden_icon_prefixes": ["aws-", "azure-"],
            "predicted": {
                "items": ["ECS Web", "EKS"],
                "rectangles": 2,
                "icons": ["aws-ecs", "aws-eks"],
                "spoken": "ECS and EKS for video.",
                "awaiting_choice": False,
            },
            "source": "live",
            "model": {"items": [{"name": "ECS Web"}]},
        }
    )
    assert row["forbidden_icon_hit"] == 0.0
    assert row["placement_hit"] == 0.0
    azure_ok = score_fixture(
        {
            "id": "arch-azure-ok",
            "slice": "architecture",
            "expected_items": [],
            "placement": "azure",
            "forbidden_icon_prefixes": ["aws-", "gcp-"],
            "predicted": {
                "items": ["AKS", "Azure SQL"],
                "rectangles": 2,
                "icons": ["azure-aks", "azure-sql-database"],
                "spoken": "AKS and Azure SQL.",
            },
            "source": "live",
            "model": {"items": [{"name": "AKS"}]},
        }
    )
    assert azure_ok["forbidden_icon_hit"] == 1.0
    assert azure_ok["placement_hit"] == 1.0
    onprem_wrong = score_fixture(
        {
            "id": "arch-onprem-cloudfront",
            "slice": "architecture",
            "expected_items": [],
            "placement": "on-prem",
            "forbidden_icon_prefixes": ["aws-", "azure-", "gcp-"],
            "predicted": {
                "items": ["CloudFront", "S3"],
                "icons": ["aws-cloudfront", "aws-s3"],
                "spoken": "CloudFront and S3.",
            },
            "source": "live",
            "model": {"items": [{"name": "CloudFront"}]},
        }
    )
    assert onprem_wrong["forbidden_icon_hit"] == 0.0
    assert onprem_wrong["placement_hit"] == 0.0


def test_bind_live_dump_copies_architecture_constraints() -> None:
    gold = {
        "id": "arch-gcp-video",
        "slice": "architecture",
        "prompt": "Design a video streaming platform on GCP for 100k viewers.",
        "expected_items": [],
        "expected_connectors": [],
        "min_rectangles": 2,
        "placement": "gcp",
        "scale": "100k viewers",
        "expects_choices": True,
        "forbidden_icon_prefixes": ["aws-", "azure-"],
    }
    dump = {
        "prompt": gold["prompt"],
        "slice": "architecture",
        "model": {
            "items": [
                {"id": "a", "name": "Cloud Run", "icon": "gcp-cloud-run"},
                {"id": "b", "name": "Cloud SQL", "icon": "gcp-cloud-sql"},
            ],
            "views": [{"rectangles": [{}, {}]}],
        },
        "phases": ["Pick a design"],
        "tools": [{"name": "add_item"}],
    }
    bound = bind_live_dump(dump, [gold], dump_id="live-gcp")
    assert bound is not None
    assert bound["placement"] == "gcp"
    assert bound["scale"] == "100k viewers"
    assert bound["expects_choices"] is True
    assert bound["forbidden_icon_prefixes"] == ["aws-", "azure-"]
    row = score_fixture(bound)
    assert row["placement_hit"] == 1.0
    assert row["forbidden_icon_hit"] == 1.0
    assert row["expects_choices_hit"] == 1.0
    ecs_dump = {
        **dump,
        "model": {
            "items": [
                {"id": "a", "name": "ECS", "icon": "aws-ecs"},
                {"id": "b", "name": "EKS", "icon": "aws-eks"},
            ],
            "views": [{"rectangles": [{}, {}]}],
        },
    }
    ecs_bound = bind_live_dump(ecs_dump, [gold], dump_id="live-gcp-ecs")
    assert ecs_bound is not None
    ecs_row = score_fixture(ecs_bound)
    assert ecs_row["placement_hit"] == 0.0
    assert ecs_row["forbidden_icon_hit"] == 0.0


def test_eval_live_exits_2_without_key(monkeypatch) -> None:
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    sys.path.insert(0, str(scripts))
    import eval_live

    monkeypatch.setattr(eval_live, "get_api_key", lambda: None)
    assert eval_live.main(["--n", "10"]) == 2
