import asyncio
from pathlib import Path

from app.diagram import (
    add_item,
    add_rectangle,
    connect,
    empty_model,
    ensure_trust_zones,
)
from app.graph import after_qa
from app.nodes.common import constraint_ban
from app.nodes.qa import qa_node
from app.nodes.observe import approved_coordinate_facts, validate_architecture_contract
from app.nodes.replan import replan_node
from app.state import MAX_CYCLES, BoardState, Todo

APP_ROOT = Path(__file__).resolve().parents[1] / "app"


def _todo(title: str, status: str = "pending") -> Todo:
    return {"id": "1", "title": title, "status": status}


def _state(**extra: object) -> BoardState:
    state: BoardState = {
        "messages": [{"role": "user", "content": "photo-sharing AWS 50k"}],
        "diagram": empty_model(),
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    state.update(extra)  # type: ignore[typeddict-item]
    return state


def _stacked_model() -> dict:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 10, 0)
    item_id = next(item["id"] for item in model["items"] if item["name"] == "API")
    view_item = next(row for row in model["views"][0]["items"] if row["id"] == item_id)
    view_item["tile"] = {"x": 1, "y": 0}
    return model


def test_after_qa_replans_repairable_issues_under_cap() -> None:
    state = _state(
        qa={"ok": False, "issues": ["stacked tiles", "missing connectors"]},
        cycle=1,
    )
    assert after_qa(state) == "replan"


def test_after_qa_finishes_when_ok() -> None:
    state = _state(qa={"ok": True, "issues": []}, cycle=0)
    assert after_qa(state) == "finish"


def test_after_qa_finishes_at_max_cycles() -> None:
    state = _state(
        qa={"ok": False, "issues": ["stacked tiles"]},
        cycle=MAX_CYCLES,
    )
    assert after_qa(state) == "finish"


def test_qa_and_replan_wrap_ainvoke_in_wait_for() -> None:
    qa_src = (APP_ROOT / "nodes" / "qa.py").read_text()
    replan_src = (APP_ROOT / "nodes" / "replan.py").read_text()
    assert "asyncio.wait_for" in qa_src
    assert "timeout_s()" in qa_src
    assert "asyncio.wait_for" in replan_src
    assert "timeout_s()" in replan_src


def test_qa_wait_for_uses_timeout_s(monkeypatch) -> None:
    seen: dict[str, float] = {}

    async def fake_wait(aw: object, timeout: float) -> None:
        seen["timeout"] = timeout
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.qa.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.qa.timeout_s", lambda: 12.0)
    monkeypatch.setattr("app.nodes.qa.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    result = asyncio.run(qa_node(_state(diagram=_stacked_model())))
    assert seen["timeout"] == 12.0
    issues = result["qa"]["issues"]
    assert result["qa"]["ok"] is False
    assert any("stacked tiles" in issue.lower() for issue in issues)


def test_qa_timeout_keeps_heuristic_issues(monkeypatch) -> None:
    async def cancel(aw: object, timeout: float) -> None:
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.qa.asyncio.wait_for", cancel)
    monkeypatch.setattr("app.nodes.qa.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    result = asyncio.run(qa_node(_state(diagram=_stacked_model())))
    assert any("stacked tiles" in issue.lower() for issue in result["qa"]["issues"])


def test_qa_emits_coordinate_mismatch_as_warning(monkeypatch) -> None:
    events: list[dict] = []
    model = empty_model()
    model, _ = add_item(model, "API Gateway", "server", "", -1, 2)

    monkeypatch.setattr("app.nodes.qa.emit", events.append)
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.qa.make_chat_model",
        lambda: (_ for _ in ()).throw(RuntimeError("offline")),
    )
    result = asyncio.run(
        qa_node(
            _state(
                diagram=model,
                todos=[_todo("Add API Gateway at -2,2", "done")],
            )
        )
    )

    assert result["qa"]["ok"] is False
    assert {
        "event": "diagnostic",
        "level": "warn",
        "source": "qa",
        "message": "wrong position API Gateway: expected -2,2; got -1,2",
    } in events


def _sound_architecture() -> dict:
    model = empty_model()
    for index, name in enumerate(["CloudFront", "ALB", "ECS Fargate", "RDS"]):
        model, _ = add_item(model, name, "server", "", index * 6, 0)
    model, _ = connect(model, "CloudFront", "ALB")
    model, _ = connect(model, "ALB", "ECS Fargate")
    model, _ = connect(model, "ECS Fargate", "RDS")
    return model


def test_architecture_contract_checks_planned_edges_and_trust_zones() -> None:
    model = empty_model()
    model, _ = add_item(model, "API", "server", "request handler", 0, 0)
    model, _ = add_item(model, "Lambda", "server", "worker", 4, 0)
    todos = [
        _todo("Add API at 0,0", "done"),
        {"id": "2", "title": "Add Lambda at 4,0", "status": "done"},
        {"id": "3", "title": "Connect API to Lambda", "status": "done"},
    ]

    issues = validate_architecture_contract(
        model,
        todos,
        brief={"zones": ["Public", "Application"]},
    )

    assert "planned connection API to Lambda is missing" in issues
    assert "architecture needs at least 2 trust zones; board has 0" in issues


def test_architecture_contract_checks_region_and_explicit_exclusions() -> None:
    model = empty_model()
    model, _ = add_item(model, "EKS", "server", "cluster", 0, 0)
    model["views"][0]["textBoxes"].append(
        {"id": "region", "tile": {"x": -2, "y": 2}, "content": "VPC eu-west-1"}
    )

    issues = validate_architecture_contract(
        model,
        [_todo("Add EKS at 0,0", "done")],
        brief={"summary": "Run in eu-central-1", "zones": []},
        banned=constraint_ban("Design it without Kubernetes or EKS"),
    )

    assert "region conflict: plan requires eu-central-1 but board shows eu-west-1" in issues
    assert "excluded technology present: eks" in issues


def test_architecture_contract_accepts_a_reconciled_plan() -> None:
    model = _sound_architecture()
    model = ensure_trust_zones(model, ["Public edge", "Application", "Data"])
    model["views"][0]["textBoxes"].append(
        {"id": "region", "tile": {"x": -2, "y": 2}, "content": "eu-central-1"}
    )
    todos = [
        {"id": str(index), "title": f"Add {name} at {index * 6},0", "status": "done"}
        for index, name in enumerate(["CloudFront", "ALB", "ECS Fargate", "RDS"])
    ] + [
        {"id": "5", "title": "Connect CloudFront to ALB", "status": "done"},
        {"id": "6", "title": "Connect ALB to ECS Fargate", "status": "done"},
        {"id": "7", "title": "Connect ECS Fargate to RDS", "status": "done"},
    ]

    assert validate_architecture_contract(
        model,
        todos,
        brief={
            "summary": "Regional service in eu-central-1",
            "zones": ["Public edge", "Application", "Data"],
        },
    ) == []


def test_architecture_contract_rejects_overlapping_trust_zone_geometry() -> None:
    model = _sound_architecture()
    model, _ = add_rectangle(model, -8, -4, 8, 4, label="Public edge")
    model, _ = add_rectangle(model, -8, -4, 8, 4, label="Application")
    todos = [
        {"id": str(index), "title": f"Add {name} at {index * 6},0", "status": "done"}
        for index, name in enumerate(["CloudFront", "ALB", "ECS Fargate", "RDS"])
    ]

    issues = validate_architecture_contract(
        model,
        todos,
        brief={"zones": ["Public edge", "Application"]},
    )

    assert "trust zone rectangles overlap" in issues
    assert "trust zone labels overlap" in issues


def test_architecture_contract_accepts_custom_zone_labels() -> None:
    model = ensure_trust_zones(_sound_architecture(), ["Ingress", "Operations"])
    todos = [
        {"id": str(index), "title": f"Add {name} at {index * 6},0", "status": "done"}
        for index, name in enumerate(["CloudFront", "ALB", "ECS Fargate", "RDS"])
    ]

    assert validate_architecture_contract(
        model, todos, brief={"zones": ["Ingress", "Operations"]}
    ) == []


def test_authoritative_coordinate_facts_only_call_exact_coordinates_a_match() -> None:
    model = empty_model()
    model, _ = add_item(model, "Lambda", "server", "worker", 3.4, 0)
    model["views"][0]["items"][0]["tile"]["x"] = 3.4

    facts = approved_coordinate_facts(
        model, [{"id": "1", "title": "Add Lambda at 3,0", "status": "done"}]
    )

    assert facts == [
        {
            "name": "Lambda",
            "approved": {"x": 3.0, "y": 0.0},
            "actual": {"x": 3.4, "y": 0.0},
            "match": False,
        }
    ]


def test_authoritative_coordinate_facts_reject_ambiguous_partial_names() -> None:
    model = empty_model()
    model, _ = add_item(model, "Lambda Worker", "server", "worker", 0, 0)
    model, _ = add_item(model, "Lambda Proxy", "server", "proxy", 6, 0)

    facts = approved_coordinate_facts(
        model, [{"id": "1", "title": "Add Lambda at 3,0", "status": "done"}]
    )

    assert facts == [
        {
            "name": "Lambda",
            "approved": {"x": 3.0, "y": 0.0},
            "actual": None,
            "match": False,
        }
    ]


def test_qa_keeps_deterministic_contract_issues_when_model_says_ok(monkeypatch) -> None:
    events: list[dict] = []

    class FakeModel:
        async def ainvoke(self, _messages: object) -> object:
            return type("Response", (), {"content": '{"ok": true, "issues": []}'})()

    model = empty_model()
    model, _ = add_item(model, "API", "server", "request handler", 0, 0)
    model["views"][0]["textBoxes"].append(
        {"id": "region", "tile": {"x": -2, "y": 2}, "content": "eu-west-1"}
    )
    monkeypatch.setattr("app.nodes.qa.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.qa.emit", events.append)

    result = asyncio.run(
        qa_node(
            _state(
                diagram=model,
                todos=[_todo("Add API at 0,0", "done")],
                brief={"summary": "Run in eu-central-1", "zones": []},
                plan_approved=True,
            )
        )
    )

    issue = "region conflict: plan requires eu-central-1 but board shows eu-west-1"
    assert result["qa"] == {"ok": False, "issues": [issue]}
    assert {
        "event": "diagnostic",
        "level": "warn",
        "source": "qa",
        "message": issue,
    } in events


def test_qa_prompt_uses_the_preflighted_plan_instead_of_earlier_coordinates(
    monkeypatch,
) -> None:
    captured: dict[str, str] = {}
    events: list[dict] = []

    class FakeModel:
        async def ainvoke(self, messages: object) -> object:
            captured["system"] = messages[0]["content"]  # type: ignore[index]
            return type("Response", (), {"content": '{"ok": true, "issues": []}'})()

    model = empty_model()
    model, _ = add_item(model, "Lambda", "server", "worker", 3, 0)
    monkeypatch.setattr("app.nodes.qa.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.qa.emit", events.append)

    result = asyncio.run(
        qa_node(
            _state(
                messages=[
                    {"role": "user", "content": "Add Lambda at 2,0."},
                    {"role": "user", "content": "Use option 1: Confirm"},
                ],
                diagram=model,
                todos=[_todo("Add Lambda at 3,0", "done")],
                plan_approved=True,
            )
        )
    )

    assert result["qa"] == {"ok": True, "issues": []}
    assert "Approved plan is canonical" in captured["system"]
    assert "Add Lambda at 3,0" in captured["system"]
    assert "Do not flag earlier coordinate wording" in captured["system"]
    assert "Lambda: approved 3,0; actual 3,0; exact match" in captured["system"]
    assert {
        "event": "facts",
        "source": "validation",
        "title": "Authoritative coordinates",
        "coordinates": [
            {
                "name": "Lambda",
                "approved": {"x": 3.0, "y": 0.0},
                "actual": {"x": 3.0, "y": 0.0},
                "match": True,
            }
        ],
    } in events


def test_qa_drops_optional_extras_when_heuristic_is_clean(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages: object) -> object:
            class Response:
                content = '{"ok": false, "issues": ["missing AWS WAF", "add CloudWatch", "include IAM roles"]}'

            return Response()

    monkeypatch.setattr("app.nodes.qa.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.qa.emit_phase", lambda *_a, **_k: None)
    result = asyncio.run(qa_node(_state(diagram=_sound_architecture())))
    blob = " ".join(result["qa"]["issues"]).lower()
    assert result["qa"]["ok"] is True
    assert "waf" not in blob
    assert "cloudwatch" not in blob
    assert "iam" not in blob


def test_replan_wait_for_uses_timeout_s(monkeypatch) -> None:
    seen: dict[str, float] = {}

    async def fake_wait(aw: object, timeout: float) -> None:
        seen["timeout"] = timeout
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.replan.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.replan.timeout_s", lambda: 12.0)
    monkeypatch.setattr("app.nodes.replan.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.replan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.replan.emit_todos", lambda *_a, **_k: None)
    leftovers = [
        {"id": "1", "title": "Add Redis", "status": "done"},
        {"id": "2", "title": "Connect API to Redis", "status": "pending"},
    ]
    model = empty_model()
    model, _ = add_item(model, "API", "server", "app", 0, 0)
    model, _ = add_item(model, "Redis", "server", "cache", 4, 0)
    result = asyncio.run(
        replan_node(_state(diagram=model, todos=leftovers, observation="stacked tiles"))
    )
    assert seen["timeout"] == 12.0
    titles = [todo["title"] for todo in result["todos"]]
    assert "Connect API to Redis" in titles
    assert result["cycle"] == 1


def test_replan_drops_connect_to_missing_name(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return type(
                "Msg",
                (),
                {
                    "content": (
                        '{"todos":[{"title":"Connect Redis to Postgres For The '
                        'Cellar-hand Cache, Keep"}]}'
                    )
                },
            )()

    monkeypatch.setattr("app.nodes.replan.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.replan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.replan.emit_todos", lambda *_a, **_k: None)
    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "Redis", "server", "cache", 2, -4)
    leftovers = [
        {"id": "1", "title": "Add Redis at 2,-4", "status": "done"},
        {
            "id": "2",
            "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
            "status": "pending",
        },
    ]
    result = asyncio.run(
        replan_node(
            _state(
                diagram=model,
                todos=leftovers,
                observation="no item named Postgres For The Cellar-hand Cache, Keep",
            )
        )
    )
    open_titles = [
        todo["title"]
        for todo in result["todos"]
        if todo.get("status") in ("pending", "in_progress", "failed")
    ]
    assert all("Cellar-hand" not in title for title in open_titles)


def test_replan_does_not_add_extra_components(monkeypatch) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return type(
                "Msg",
                (),
                {
                    "content": (
                        '{"todos":[{"title":"Add API Gateway at 0,0"},'
                        '{"title":"Connect API to Redis"},'
                        '{"title":"Move Redis to 4,0"}]}'
                    )
                },
            )()

    monkeypatch.setattr("app.nodes.replan.make_chat_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.replan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.replan.emit_todos", lambda *_a, **_k: None)
    leftovers = [
        {"id": "1", "title": "Add Redis at 0,0", "status": "done"},
        {"id": "2", "title": "Connect API to Redis", "status": "pending"},
    ]
    model = empty_model()
    model, _ = add_item(model, "API", "server", "app", 0, 0)
    model, _ = add_item(model, "Redis", "server", "cache", 4, 0)
    result = asyncio.run(
        replan_node(_state(diagram=model, todos=leftovers, observation="stacked tiles"))
    )
    titles = [todo["title"] for todo in result["todos"]]
    blob = " ".join(titles).lower()
    assert "api gateway" not in blob
    assert any("connect api to redis" in title.lower() for title in titles)
