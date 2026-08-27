from langchain.messages import AIMessage

from app.diagram import add_item, connect, empty_model
from app.graph import after_observe
from app.nodes.observe import observe_node, observe_todos, progress_todos, validate_diagram
from app.state import MAX_CYCLES, BoardState, Todo


def _tile(model: dict, name: str) -> tuple[float, float]:
    item_id = next(item["id"] for item in model["items"] if item["name"] == name)
    view_item = next(row for row in model["views"][0]["items"] if row["id"] == item_id)
    return float(view_item["tile"]["x"]), float(view_item["tile"]["y"])


def _set_tile(model: dict, name: str, x: float, y: float) -> None:
    item_id = next(item["id"] for item in model["items"] if item["name"] == name)
    view_item = next(row for row in model["views"][0]["items"] if row["id"] == item_id)
    view_item["tile"] = {"x": x, "y": y}


def _todo(title: str, status: str = "pending") -> Todo:
    return {"id": "1", "title": title, "status": status}


def test_broken_connector() -> None:
    model = empty_model()
    model, _ = add_item(model, "A", "server", "", 0, 0)
    model, _ = add_item(model, "B", "server", "", 4, 0)
    model, _ = connect(model, "A", "B")
    model["views"][0]["connectors"][0]["anchors"][0]["ref"]["item"] = "missing"
    issues = validate_diagram(model, [], "connect them")
    assert any("broken connector" in issue for issue in issues)


def test_duplicate_name() -> None:
    model = empty_model()
    model, _ = add_item(model, "A", "server", "", 0, 0)
    original = model["items"][0]
    model["items"].append({**original, "id": "dup-id", "name": "A"})
    issues = validate_diagram(model, [], "")
    assert any("duplicate name" in issue for issue in issues)


def test_missing_icon() -> None:
    model = empty_model()
    model, _ = add_item(model, "A", "server", "", 0, 0)
    model["items"][0]["icon"] = "not-a-real-icon"
    issues = validate_diagram(model, [], "")
    assert any("missing icon" in issue for issue in issues)


def test_unconnected_generate() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 4, 0)
    todos = [_todo("Connect Web to API", "done")]
    issues = validate_diagram(model, todos, "Add a web app and API, connected.")
    assert any("connection" in issue for issue in issues)


def test_unknown_item_named_in_todo() -> None:
    model = empty_model()
    todos = [_todo("Add Redis at 6,0", "done")]
    issues = validate_diagram(model, todos, "Add Redis")
    assert any("redis" in issue.lower() for issue in issues)


def test_observe_marks_missing_add_failed() -> None:
    model = empty_model()
    todos, observation = observe_todos(
        model,
        [_todo("Add Redis at 6,0", "done")],
        "Add Redis",
    )
    assert todos[0]["status"] == "failed"
    assert "redis" in observation.lower()


def test_observe_fuzzy_connect_web_app_to_alb() -> None:
    model = empty_model()
    model, _ = add_item(model, "CloudFront CDN", "cloud", "", -4, 4)
    model, _ = add_item(model, "ALB", "loadbalancer", "", 0, 0)
    model, _ = connect(model, "CloudFront CDN", "ALB")
    todos, _ = observe_todos(
        model,
        [_todo("Connect CloudFront CDN to Web App", "in_progress")],
        "Add a CDN in front of the web app.",
    )
    assert todos[0]["status"] == "done"


def test_observe_marks_add_done_when_item_exists() -> None:
    model = empty_model()
    model, _ = add_item(model, "Redis", "server", "", 6, 0)
    todos, observation = observe_todos(
        model,
        [_todo("Add Redis at 6,0", "in_progress")],
        "Add Redis",
    )
    assert todos[0]["status"] == "done"
    assert observation == ""


def test_add_todo_stays_open_until_item_reaches_planned_position() -> None:
    model = empty_model()
    model, _ = add_item(model, "Redis", "server", "", 5, 2)
    todos = [_todo("Add Redis at 6,0", "in_progress")]

    progressed = progress_todos(todos, model)
    observed, observation = observe_todos(model, todos, "Add Redis at 6,0")

    assert progressed[0]["status"] == "in_progress"
    assert observed[0]["status"] == "pending"
    assert "wrong position Redis" in observation
    assert "expected 6,0" in observation
    assert "got 5,2" in observation


def test_validate_diagram_flags_done_add_at_wrong_position() -> None:
    model = empty_model()
    model, _ = add_item(model, "API Gateway", "server", "", -1, 2)

    issues = validate_diagram(
        model,
        [_todo("Add API Gateway at -2,2", "done")],
        "Add API Gateway at -2,2",
    )

    assert "wrong position API Gateway: expected -2,2; got -1,2" in issues


def test_after_observe_replans_on_open_todos() -> None:
    state: BoardState = {
        "messages": [],
        "diagram": {},
        "todos": [_todo("Add Redis")],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "replan"


def test_after_observe_replans_when_cycle_1_and_open_todos() -> None:
    state: BoardState = {
        "messages": [],
        "diagram": {},
        "todos": [_todo("Add Redis")],
        "observation": "leftover",
        "qa": {"ok": True, "issues": []},
        "cycle": 1,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "replan"


def test_after_observe_qa_when_cycle_at_max() -> None:
    state: BoardState = {
        "messages": [],
        "diagram": {},
        "todos": [_todo("Add Redis")],
        "observation": "leftover",
        "qa": {"ok": True, "issues": []},
        "cycle": MAX_CYCLES,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "qa"


def test_progress_todos_marks_add_done_one_in_progress() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "server", "", -4, 0)
    todos = [
        {"id": "1", "title": "Add Web App at -4,0", "status": "pending"},
        {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
        {"id": "4", "title": "Connect API to Postgres", "status": "pending"},
    ]
    out = progress_todos(todos, model)
    assert [todo["status"] for todo in out] == [
        "done",
        "in_progress",
        "pending",
        "pending",
    ]
    assert sum(1 for todo in out if todo["status"] == "in_progress") == 1


def test_progress_todos_connect_done_no_in_progress() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "server", "", -4, 0)
    model, _ = add_item(model, "API", "server", "", 0, 0)
    model, _ = connect(model, "Web App", "API")
    todos = [
        {"id": "1", "title": "Add Web App at -4,0", "status": "done"},
        {"id": "2", "title": "Add API at 0,0", "status": "done"},
        {"id": "3", "title": "Connect Web App to API", "status": "pending"},
    ]
    out = progress_todos(todos, model)
    assert [todo["status"] for todo in out] == ["done", "done", "done"]
    assert all(todo["status"] != "in_progress" for todo in out)


def test_progress_todos_move_stays_open_until_tile_changes() -> None:
    model = empty_model()
    model, _ = add_item(model, "Route 53", "server", "", -10, 8)
    todos = [{"id": "1", "title": "Move Route 53 to -12,10", "status": "pending"}]
    out = progress_todos(todos, model)
    assert out[0]["status"] == "in_progress"
    assert _tile(model, "Route 53") == (-10.0, 8.0)


def test_progress_todos_move_done_when_already_at_target() -> None:
    model = empty_model()
    model, _ = add_item(model, "Route 53", "server", "", -12, 10)
    todos = [{"id": "1", "title": "Move Route 53 to -12,10", "status": "pending"}]
    out = progress_todos(todos, model)
    assert out[0]["status"] == "done"


def test_observe_does_not_treat_existing_name_as_moved() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "server", "", -4, 0)
    todos, _ = observe_todos(
        model,
        [{"id": "1", "title": "Move Web App to -8,4", "status": "in_progress"}],
        "spread the boxes out, they overlap",
    )
    assert todos[0]["status"] != "done"


def test_after_observe_qa_when_clean() -> None:
    state: BoardState = {
        "messages": [],
        "diagram": {},
        "todos": [_todo("Add Redis", "done")],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "qa"


def test_after_observe_missing_name_does_not_replan() -> None:
    from app.graph import after_qa
    from app.diagram import empty_model, add_item

    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "Redis", "server", "cache", 2, -4)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [
            {
                "id": "1",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "in_progress",
            }
        ],
        "observation": "no item named Postgres For The Cellar-hand Cache, Keep",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "qa"
    qa_state: BoardState = {
        **state,
        "qa": {
            "ok": False,
            "issues": ["no item named Postgres For The Cellar-hand Cache, Keep"],
        },
    }
    assert after_qa(qa_state) == "finish"


def test_observe_todos_marks_impossible_connect_done() -> None:
    from app.diagram import empty_model, add_item

    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "Redis", "server", "cache", 2, -4)
    todos, observation = observe_todos(
        model,
        [
            {"id": "1", "title": "Connect HAProxy to Redis", "status": "done"},
            {
                "id": "2",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "in_progress",
            },
        ],
        "looks good",
    )
    by_title = {todo["title"]: todo["status"] for todo in todos}
    assert by_title["Connect Redis to Postgres For The Cellar-hand Cache, Keep"] == "done"
    assert "no item named" not in (observation or "").lower()


def test_after_observe_does_not_replan_failed_missing_connect() -> None:
    from app.diagram import empty_model, add_item

    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "Redis", "server", "cache", 2, -4)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [
            {
                "id": "1",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "failed",
            }
        ],
        "observation": "no item named Postgres For The Cellar-hand Cache, Keep",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    assert after_observe(state) == "qa"


def test_progress_todos_drops_impossible_connect() -> None:
    from app.diagram import empty_model, add_item

    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "Redis", "server", "cache", 2, -4)
    out = progress_todos(
        [
            {"id": "1", "title": "Connect HAProxy to Redis", "status": "pending"},
            {
                "id": "2",
                "title": "Connect Redis to Postgres For The Cellar-hand Cache, Keep",
                "status": "in_progress",
            },
        ],
        model,
    )
    by_title = {todo["title"]: todo["status"] for todo in out}
    assert by_title["Connect Redis to Postgres For The Cellar-hand Cache, Keep"] == "done"
    assert by_title["Connect HAProxy to Redis"] in ("pending", "in_progress", "done")


def test_validate_stacked_tiles_gap_0() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 10, 0)
    _set_tile(model, "API", 0, 0)
    issues = validate_diagram(model, [], "")
    assert any("stacked tiles" in issue.lower() for issue in issues)


def test_validate_stacked_tiles_gap_2() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 10, 0)
    _set_tile(model, "API", 2, 0)
    issues = validate_diagram(model, [], "")
    assert any("stacked tiles" in issue.lower() for issue in issues)


def test_validate_gap_3_is_not_stacked() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 10, 0)
    _set_tile(model, "API", 3, 0)
    issues = validate_diagram(model, [], "")
    assert not any("stacked tiles" in issue.lower() for issue in issues)


def test_validate_four_items_one_connector_missing_edges() -> None:
    model = empty_model()
    for index, name in enumerate(["Web", "API", "RDS", "Redis"]):
        model, _ = add_item(model, name, "server", "", index * 6, 0)
    model, _ = connect(model, "Web", "API")
    issues = validate_diagram(model, [], "photo-sharing AWS 50k")
    blob = " ".join(issues).lower()
    assert "missing connectors" in blob
    assert "almost no edges" in blob


def test_validate_four_items_three_connectors_ok() -> None:
    model = empty_model()
    for index, name in enumerate(["Web", "API", "RDS", "Redis"]):
        model, _ = add_item(model, name, "server", "", index * 6, 0)
    model, _ = connect(model, "Web", "API")
    model, _ = connect(model, "API", "RDS")
    model, _ = connect(model, "API", "Redis")
    issues = validate_diagram(model, [], "")
    blob = " ".join(issues).lower()
    assert "missing connectors" not in blob
    assert "almost no edges" not in blob
    assert "stacked tiles" not in blob


def test_progress_todos_keeps_done_lookups() -> None:
    model = empty_model()
    model, _ = add_item(model, "ALB", "loadbalancer", "", 0, 0)
    todos = [
        {"id": "1", "title": "Search icons for alb", "status": "done"},
        {"id": "2", "title": "Add ALB at 0,0", "status": "pending"},
        {"id": "3", "title": "Connect ALB to ECS", "status": "pending"},
    ]
    out = progress_todos(todos, model)
    assert out[0]["title"] == "Search icons for alb"
    assert out[0]["status"] == "done"
    assert out[1]["status"] == "done"
    assert out[2]["status"] == "done"


def test_observe_lookup_todos_are_not_stacked_issues() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web", "server", "", 0, 0)
    model, _ = add_item(model, "API", "server", "", 6, 0)
    todos = [
        {"id": "1", "title": "Search icons for alb", "status": "done"},
        {"id": "2", "title": "Search the web for current AWS CDN guidance", "status": "pending"},
        {"id": "3", "title": "Add Web at 0,0", "status": "done"},
        {"id": "4", "title": "Add API at 6,0", "status": "done"},
    ]
    issues = validate_diagram(model, todos, "add web and api")
    blob = " ".join(issues).lower()
    assert "stacked tiles" not in blob
    next_todos, _ = observe_todos(model, todos, "add web and api")
    assert next_todos[0]["status"] == "done"
    assert next_todos[0]["title"] == "Search icons for alb"
    assert next_todos[1]["title"].startswith("Search the web")
    assert next_todos[1]["status"] != "failed"


def test_observe_inserts_lookup_todo_when_tool_ran() -> None:
    model = empty_model()
    model, _ = add_item(model, "ALB", "loadbalancer", "", 0, 0)
    state: BoardState = {
        "messages": [
            {"role": "user", "content": "Add ALB"},
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "search_icons", "id": "s1", "args": {"query": "alb"}},
                ],
            ),
        ],
        "diagram": model,
        "todos": [{"id": "1", "title": "Add ALB at 0,0", "status": "done"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = observe_node(state)
    titles = [todo["title"] for todo in result["todos"]]
    assert any(title.lower() == "search icons for alb" for title in titles)
    lookup = next(todo for todo in result["todos"] if "search icons" in todo["title"].lower())
    assert lookup["status"] == "done"


def test_progress_todos_completes_zone_name_move_when_item_exists() -> None:
    model = empty_model()
    model, _ = add_item(model, "CloudFront CDN", "server", "", -8, 8)
    out = progress_todos(
        [
            {"id": "1", "title": "Add CloudFront CDN at -8,8", "status": "done"},
            {
                "id": "2",
                "title": "Move CloudFront CDN to Public Zone",
                "status": "in_progress",
            },
        ],
        model,
    )
    move = next(todo for todo in out if todo["title"].startswith("Move "))
    assert move["status"] == "done"


def test_replan_drops_zone_name_moves(monkeypatch) -> None:
    import asyncio
    import json

    from langchain.messages import AIMessage

    from app.nodes.replan import replan_node

    model = empty_model()
    model, _ = add_item(model, "CloudFront CDN", "server", "", -8, 8)

    class Fake:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=json.dumps(
                    {
                        "todos": [
                            {"id": "1", "title": "Move CloudFront CDN to Public Zone"},
                            {"id": "2", "title": "Move CloudFront CDN to Application Zone"},
                        ]
                    }
                )
            )

    monkeypatch.setattr("app.nodes.replan.make_chat_model", lambda: Fake())
    monkeypatch.setattr("app.nodes.replan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.replan.emit_todos", lambda *_a, **_k: None)
    result = asyncio.run(
        replan_node(
            {
                "messages": [{"role": "user", "content": "Add a CDN"}],
                "diagram": model,
                "todos": [
                    {"id": "1", "title": "Add CloudFront CDN at -8,8", "status": "done"},
                    {
                        "id": "2",
                        "title": "Move CloudFront CDN to Public Zone",
                        "status": "pending",
                    },
                ],
                "observation": "stacked tiles",
                "qa": {"ok": False, "issues": ["stacked tiles"]},
                "cycle": 0,
                "tool_calls_this_wave": 0,
            }
        )
    )
    titles = [todo["title"] for todo in result["todos"] if todo["status"] != "done"]
    assert all("public zone" not in title.lower() for title in titles)
    assert all(
        not title.lower().startswith("move ") or "," in title for title in titles
    )
