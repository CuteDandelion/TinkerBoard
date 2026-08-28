import asyncio
import re

import pytest
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.diagram import MIN_GAP, add_item, add_rectangle, connect, empty_model
from app.nodes.common import (
    capacity_clause,
    compact_go_messages,
    execute_phase_summary,
    fallback_options,
    go_messages,
    has_capacity_clause,
    is_generic_description,
    is_placing_two_adds,
    role_description,
    specific_item_description,
    tool_result_notes,
    trust_zone_labels_for_plan,
    split_role_and_config,
    with_capacity_clause,
)
from app.nodes.execute import (
    EXECUTE_PROMPT,
    SequentialToolNode,
    apply_plan_todos,
    start_diagram_for_execute,
    _filter_tool_calls,
    _on_live_tool,
    _with_trust_zones,
    execute_model,
    execute_node,
    tally,
)
from app.state import BoardState
from app.tools import TOOLS, BoardSession, reset_board, set_board


def test_go_messages_drops_tool_calls() -> None:
    messages = [
        HumanMessage(content="Add a web app, an API, and Postgres, connected."),
        AIMessage(
            content="",
            tool_calls=[{"name": "add_item", "id": "1", "args": {"name": "Web App"}}],
        ),
        ToolMessage(content="added Web App · -4,0", tool_call_id="1", name="add_item"),
        {"role": "assistant", "content": ""},
    ]
    out = go_messages(messages)
    assert out == [
        {"role": "user", "content": "Add a web app, an API, and Postgres, connected."},
        {"role": "assistant", "content": " "},
    ]
    assert all("tool_calls" not in row for row in out)


def test_apply_plan_todos_keeps_data_s3_distinct_from_audit_store() -> None:
    diagram, _ = add_item(empty_model(), "S3", "aws-s3", "data", 0, 0)

    result = apply_plan_todos(
        diagram,
        [
            {
                "id": "1",
                "title": "Add S3 Glacier Audit Store at 4,4",
                "status": "pending",
            }
        ],
    )

    assert {item["name"] for item in result["items"]} == {
        "S3",
        "S3 Glacier Audit Store",
    }


_FILLER = (
    "CloudFront caches photos at the edge with S3 origin, Cognito auth, and ECR images. "
)
LONG_TRIO = (
    "Pick a design:\n"
    f"1. Serverless photo app — {_FILLER * 20}\n"
    f"2. Containers on ECS — {_FILLER * 20}\n"
    f"3. Kubernetes on EKS — {_FILLER * 20}\n"
)
_COMPACT_BRIEF = {
    "title": "Containers on ECS",
    "summary": "ALB + ECS + RDS for 50k AWS users",
    "placement": "aws",
    "scale": "50k users",
    "tradeoffs": ["Steady cost from always-on tasks"],
    "zones": ["Public edge", "App", "Data"],
}


def test_compact_go_messages_keeps_full_spoken_thread() -> None:
    latest = "spread the boxes out, they overlap"
    messages = [
        {
            "role": "user",
            "content": (
                "I'd like to build a photo-sharing app for about 50k users. "
                "What's the best architecture, and how should I set it up and deploy on AWS?"
            ),
        },
        {"role": "assistant", "content": LONG_TRIO},
        {"role": "user", "content": "option 2"},
        {"role": "assistant", "content": "Drawing Containers on ECS"},
        {"role": "user", "content": latest},
    ]
    compact = compact_go_messages(
        messages,
        brief=_COMPACT_BRIEF,
        diagram={"items": [{"id": "1", "name": "ALB"}, {"id": "2", "name": "ECS API"}]},
        choice=2,
        options=fallback_options(),
    )
    blob = " ".join(row["content"] for row in compact)
    assert latest in blob
    assert "Containers on ECS" in blob
    assert "ALB" in blob
    assert "ECS API" in blob
    assert "last pick=2" in blob
    assert _FILLER.strip() in blob
    assert "design a photo-sharing app" in blob.lower() or "50k users" in blob
    assert all("tool_calls" not in row for row in compact)
    with_thoughts = compact_go_messages(
        messages,
        brief=_COMPACT_BRIEF,
        diagram={"items": [{"id": "1", "name": "ALB"}, {"id": "2", "name": "ECS API"}]},
        choice=2,
        options=fallback_options(),
        thoughts=["first prior", "second prior", "third prior"],
    )
    thought_blob = " ".join(row["content"] for row in with_thoughts)
    assert "Prior thought: first prior" in thought_blob
    assert "Prior thought: second prior" in thought_blob
    assert "Prior thought: third prior" in thought_blob
    assert latest in thought_blob
    assert _FILLER.strip() in thought_blob
    assert thought_blob.count("Prior thought:") == 3


def test_execute_model_uses_compact_transcript(monkeypatch) -> None:
    captured: dict[str, list] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["messages"] = list(messages)
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "move_item",
                        "id": "m1",
                        "args": {"name": "ALB", "x": -8, "y": 4},
                    }
                ],
            )

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    state: BoardState = {
        "messages": [
            HumanMessage(content="design a photo app on AWS for 50k users"),
            AIMessage(content=LONG_TRIO),
            HumanMessage(content="spread the boxes out, they overlap"),
        ],
        "diagram": {
            "items": [{"id": "1", "name": "ALB"}, {"id": "2", "name": "ECS API"}]
        },
        "todos": [{"id": "1", "title": "Move ALB to -8,4", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 2,
        "options": fallback_options(),
        "brief": _COMPACT_BRIEF,
    }
    result = asyncio.run(execute_model(state))
    assert result["messages"][0].tool_calls[0]["name"] == "move_item"
    blob = " ".join(
        str(row.get("content") or "")
        for row in captured["messages"]
        if isinstance(row, dict)
    )
    assert "spread the boxes out, they overlap" in blob
    assert "Containers on ECS" in blob
    assert _FILLER.strip() in blob


def test_tool_result_notes_are_text() -> None:
    notes = tool_result_notes(
        [
            ToolMessage(content="added Web App · -4,0", tool_call_id="1", name="add_item"),
            ToolMessage(content="added API · 0,0", tool_call_id="2", name="add_item"),
        ]
    )
    assert "add_item: added Web App" in notes
    assert "added API" in notes


def test_execute_model_timeout_returns_empty(monkeypatch) -> None:
    seen: list[float] = []

    async def fake_wait(aw: object, timeout: float) -> None:
        seen.append(timeout)
        getattr(aw, "close", lambda: None)()
        raise TimeoutError()

    class FakeModel:
        async def ainvoke(self, _messages: object) -> None:
            raise AssertionError("should have been cancelled")

    monkeypatch.setattr("app.nodes.execute.asyncio.wait_for", fake_wait)
    monkeypatch.setattr("app.nodes.execute.timeout_s", lambda: 12.0)
    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Add Redis"}],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add Redis", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = asyncio.run(execute_model(state))
    assert result == {}
    assert seen
    assert all(timeout == 12.0 for timeout in seen)


def test_execute_node_contains_inner_failure(monkeypatch) -> None:
    captured = {
        "messages": [{"role": "user", "content": "Add Redis"}],
        "diagram": {"items": [{"id": "1", "name": "Web App"}]},
        "todos": [{"id": "1", "title": "Add Redis", "status": "in_progress"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 3,
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {"type": "values", "data": captured}
            raise RuntimeError("Error code: 400 - empty content with tool_calls")

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Add Redis"}],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add Redis", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = asyncio.run(execute_node(state, {}))
    assert result["diagram"]["items"][0]["name"] == "Web App"
    assert result["tool_calls_this_wave"] == 3
    assert result["todos"][0]["status"] == "done"


def test_execute_node_propagates_inner_recursion_failure(monkeypatch) -> None:
    class FakeInner:
        async def astream(self, _init, **_kwargs):
            if False:
                yield None
            raise GraphRecursionError("inner execution exhausted its step limit")

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Add Redis"}],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add Redis", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }

    with pytest.raises(GraphRecursionError):
        asyncio.run(execute_node(state, {}))


def test_execute_node_allows_the_full_bounded_tool_budget(monkeypatch) -> None:
    todos = [
        {
            "id": str(index),
            "title": f"Add Component {index} at {(index - 6) * 4},0",
            "status": "pending",
        }
        for index in range(12)
    ]

    class FakeModel:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, _messages):
            index = self.calls
            self.calls += 1
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "add_item",
                        "id": f"add-{index}",
                        "args": {
                            "name": f"Component {index}",
                            "icon": "server",
                            "x": (index - 6) * 4,
                            "y": 0,
                            "description": f"Handles architecture role {index}.",
                        },
                    }
                ],
            )

    fake = FakeModel()
    session = BoardSession(model=empty_model())
    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: fake)
    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    state: BoardState = {
        "messages": [{"role": "user", "content": "Draw the approved architecture."}],
        "diagram": session.model,
        "todos": todos,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }

    token = set_board(session)
    try:
        result = asyncio.run(
            execute_node(state, {"configurable": {"board": session}})
        )
    finally:
        reset_board(token)

    assert fake.calls == 12
    assert len(result["diagram"]["items"]) == 12
    assert result["tool_calls_this_wave"] == 12
    assert all(todo["status"] == "done" for todo in result["todos"])


def test_execute_node_allows_lookup_rounds_before_a_bounded_architecture(monkeypatch) -> None:
    names = ["CloudFront", "API Gateway", "Lambda", "VPC", "RDS"]
    coords = [(-8, 4), (-4, 4), (0, 4), (0, 0), (4, 0)]
    pairs = list(zip(names[:-1], names[1:], strict=True))
    todos = [
        {
            "id": f"add-{index}",
            "title": f"Add {name} at {x},{y}",
            "status": "pending",
        }
        for index, (name, (x, y)) in enumerate(zip(names, coords, strict=True))
    ] + [
        {
            "id": f"connect-{index}",
            "title": f"Connect {left} to {right}",
            "status": "pending",
        }
        for index, (left, right) in enumerate(pairs)
    ]
    calls = [
        {"name": "search_icons", "id": "lookup-1", "args": {"query": "aws"}},
        {"name": "search_icons", "id": "lookup-2", "args": {"query": "database"}},
        {
            "name": "add_rectangle",
            "id": "zone-public",
            "args": {
                "from_x": -10,
                "from_y": 2,
                "to_x": -2,
                "to_y": 6,
                "label": "Public edge",
                "color": "blue",
            },
        },
        {
            "name": "add_rectangle",
            "id": "zone-data",
            "args": {
                "from_x": -2,
                "from_y": -2,
                "to_x": 6,
                "to_y": 2,
                "label": "Data",
                "color": "green",
            },
        },
        *[
            {
                "name": "add_item",
                "id": f"tool-add-{index}",
                "args": {
                    "name": name,
                    "icon": "server",
                    "x": x,
                    "y": y,
                    "description": f"Handles the {name} architecture role.",
                },
            }
            for index, (name, (x, y)) in enumerate(zip(names, coords, strict=True))
        ],
        *[
            {
                "name": "connect",
                "id": f"tool-connect-{index}",
                "args": {"from_name": left, "to_name": right},
            }
            for index, (left, right) in enumerate(pairs)
        ],
    ]

    class FakeModel:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, _messages):
            call = calls[self.calls]
            self.calls += 1
            return AIMessage(content=" ", tool_calls=[call])

    fake = FakeModel()
    session = BoardSession(model=empty_model())
    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: fake)
    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    state: BoardState = {
        "messages": [{"role": "user", "content": "Draw the approved architecture."}],
        "diagram": session.model,
        "todos": todos,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }

    token = set_board(session)
    try:
        result = asyncio.run(
            execute_node(state, {"configurable": {"board": session}})
        )
    finally:
        reset_board(token)

    assert fake.calls == len(calls)
    assert len(result["diagram"]["items"]) == 5
    view = result["diagram"]["views"][0]
    assert len(view["connectors"]) == 4
    assert len(view["rectangles"]) >= 2
    labels = [box["content"] for box in view["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels
    assert result["tool_calls_this_wave"] == 11
    assert all(todo["status"] == "done" for todo in result["todos"])


def test_diagram_channel_allows_parallel_writes() -> None:
    def left(_state: BoardState) -> dict:
        return {"diagram": {"items": [{"name": "A"}]}}

    def right(_state: BoardState) -> dict:
        return {"diagram": {"items": [{"name": "B"}]}}

    graph = StateGraph(BoardState)
    graph.add_node("left", left)
    graph.add_node("right", right)
    graph.add_edge(START, "left")
    graph.add_edge(START, "right")
    graph.add_edge("left", END)
    graph.add_edge("right", END)
    result = graph.compile().invoke(
        {
            "messages": [],
            "diagram": {},
            "todos": [],
            "observation": "",
            "qa": {"ok": True, "issues": []},
            "cycle": 0,
            "tool_calls_this_wave": 0,
        }
    )
    names = [item.get("name") for item in (result.get("diagram") or {}).get("items") or []]
    assert names in (["A"], ["B"])


def test_execute_model_retries_when_only_lookups(monkeypatch) -> None:
    class FakeModel:
        def __init__(self) -> None:
            self.calls = 0

        async def ainvoke(self, _messages):
            self.calls += 1
            if self.calls == 1:
                return AIMessage(
                    content=" ",
                    tool_calls=[{"name": "search_icons", "id": "s1", "args": {"query": "alb"}}],
                )
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "add_item",
                        "id": "a1",
                        "args": {
                            "name": "ALB",
                            "icon": "server",
                            "x": 0,
                            "y": 0,
                            "description": "Public load balancer",
                        },
                    }
                ],
            )

    fake = FakeModel()
    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: fake)
    state: BoardState = {
        "messages": [
            HumanMessage(content="Add an ALB"),
            ToolMessage(content="found 3 icons", tool_call_id="s0", name="search_icons"),
            ToolMessage(content="found 2 icons", tool_call_id="s1", name="search_icons"),
        ],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add ALB", "status": "in_progress"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = asyncio.run(execute_model(state))
    assert fake.calls == 2
    calls = result["messages"][0].tool_calls
    assert calls[0]["name"] == "add_item"


def test_apply_plan_todos_adds_and_connects() -> None:
    todos = [
        {"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "pending"},
        {"id": "2", "title": "Add Web App at 0,0", "status": "pending"},
        {"id": "3", "title": "Connect CloudFront CDN to Web App", "status": "pending"},
    ]
    model = apply_plan_todos({"items": []}, todos)
    names = [item["name"] for item in model["items"]]
    assert "CloudFront CDN" in names
    assert "Web App" in names
    assert len(model["views"][0]["connectors"]) >= 1
    by_name = {item["name"]: item for item in model["items"]}
    assert by_name["Web App"]["description"].strip()
    assert "in this architecture" not in by_name["Web App"]["description"]
    assert by_name["CloudFront CDN"]["icon"] != "server"
    assert by_name["Web App"]["icon"] == "desktop"


def test_apply_plan_todos_logs_every_fallback_mutation_with_actual_results(
    monkeypatch,
) -> None:
    events: list[dict] = []
    todos = [
        {"id": "1", "title": "Add API at 0,0", "status": "pending"},
        {"id": "2", "title": "Add Lambda at 2,0", "status": "pending"},
        {"id": "3", "title": "Connect API to Lambda", "status": "pending"},
    ]
    monkeypatch.setattr("app.nodes.execute.emit", events.append)

    model = apply_plan_todos(empty_model(), todos)

    assert len(model["views"][0]["connectors"]) == 1
    tool_events = [event for event in events if event.get("event") == "tool"]
    assert tool_events == [
        {"event": "tool", "name": "add_item", "summary": "added API · 0,0"},
        {"event": "tool", "name": "add_item", "summary": "added Lambda · 3,0"},
        {
            "event": "tool",
            "name": "connect",
            "summary": "connected API to Lambda",
        },
    ]


def test_apply_plan_todos_logs_description_and_trust_zone_reconciliation(
    monkeypatch,
) -> None:
    events: list[dict] = []
    model = empty_model()
    for index, name in enumerate(["Edge", "API", "Worker", "Database"]):
        model, _ = add_item(model, name, "server", "server", index * 4, 0)
    monkeypatch.setattr("app.nodes.execute.emit", events.append)

    brief = {
        "title": "EU service",
        "summary": "A regional service",
        "placement": "aws",
        "scale": "10k users",
        "tradeoffs": ["Managed services"],
        "zones": ["Public edge", "Application", "Data"],
    }
    result = apply_plan_todos(
        model,
        [],
        brief=brief,
    )
    result = _with_trust_zones(
        {"messages": [], "diagram": result, "todos": [], "brief": brief},
        result,
    )

    tool_events = [event for event in events if event.get("event") == "tool"]
    updates = [event for event in tool_events if event.get("name") == "update_item"]
    rectangles = [event for event in tool_events if event.get("name") == "add_rectangle"]
    assert {event["summary"] for event in updates} == {
        "updated Edge description",
        "updated API description",
        "updated Worker description",
        "updated Database description",
    }
    assert len(rectangles) == len(result["views"][0]["rectangles"])
    assert {event["summary"] for event in rectangles} == {
        "added rectangle Public edge",
        "added rectangle Application",
        "added rectangle Data",
    }


def test_apply_plan_todos_emits_increasing_diagrams(monkeypatch) -> None:
    emitted: list[tuple[int, int]] = []

    def capture(payload: dict) -> None:
        if payload.get("event") != "diagram":
            return
        diagram = payload.get("diagram") or {}
        view = (diagram.get("views") or [{}])[0]
        emitted.append(
            (len(diagram.get("items") or []), len(view.get("connectors") or []))
        )

    monkeypatch.setattr("app.nodes.execute.emit", capture)
    todos = [
        {"id": "1", "title": "Add Web App at -4,0", "status": "pending"},
        {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        {"id": "3", "title": "Connect Web App to API", "status": "pending"},
    ]
    apply_plan_todos({"items": []}, todos)
    assert len(emitted) >= 2
    growing = [
        1 for prev, nxt in zip(emitted, emitted[1:]) if nxt[0] > prev[0] or nxt[1] > prev[1]
    ]
    assert len(growing) >= 2


def test_execute_node_lands_todos_when_wave_draws_nothing(monkeypatch) -> None:
    captured = {
        "messages": [{"role": "user", "content": "Add a CDN in front of the web app."}],
        "diagram": {"items": []},
        "todos": [
            {"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "in_progress"},
            {"id": "2", "title": "Add Web App at 0,0", "status": "in_progress"},
            {"id": "3", "title": "Connect CloudFront CDN to Web App", "status": "in_progress"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 12,
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {"type": "values", "data": captured}

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Add a CDN in front of the web app."}],
        "diagram": {},
        "todos": [
            {"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "pending"},
            {"id": "2", "title": "Add Web App at 0,0", "status": "pending"},
            {"id": "3", "title": "Connect CloudFront CDN to Web App", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = asyncio.run(execute_node(state, {}))
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "CloudFront CDN" in names
    assert "Web App" in names
    assert len(result["diagram"]["views"][0]["connectors"]) >= 1
    assert result["tool_calls_this_wave"] == 12
    assert [todo["status"] for todo in result["todos"]] == ["done", "done", "done"]


def _tile(model: dict, name: str) -> tuple[float, float]:
    item_id = next(item["id"] for item in model["items"] if item["name"] == name)
    view_item = next(row for row in model["views"][0]["items"] if row["id"] == item_id)
    return float(view_item["tile"]["x"]), float(view_item["tile"]["y"])


def test_apply_plan_todos_double_connect_does_not_duplicate() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "desktop", "Serves the frontend.", -4, 0)
    model, _ = add_item(model, "API", "server", "Handles requests.", 0, 0)
    model, _ = connect(model, "Web App", "API")
    todos = [
        {"id": "1", "title": "Connect Web App to API", "status": "pending"},
        {"id": "2", "title": "Connect API to Web App", "status": "pending"},
    ]
    out = apply_plan_todos(model, todos)
    assert len(out["views"][0]["connectors"]) == 1


def test_apply_plan_todos_nudged_adds_publish_one_diagram_each(monkeypatch) -> None:
    emitted: list[int] = []

    def capture(payload: dict) -> None:
        if payload.get("event") != "diagram":
            return
        diagram = payload.get("diagram") or {}
        emitted.append(len(diagram.get("items") or []))

    monkeypatch.setattr("app.nodes.execute.emit", capture)
    todos = [
        {"id": "1", "title": "Add Web App at 0,0", "status": "pending"},
        {"id": "2", "title": "Add API at 1,0", "status": "pending"},
    ]
    model = apply_plan_todos({"items": []}, todos)
    assert len(model["items"]) == 2
    assert emitted == [1, 2]
    gap = max(
        abs(_tile(model, "Web App")[0] - _tile(model, "API")[0]),
        abs(_tile(model, "Web App")[1] - _tile(model, "API")[1]),
    )
    assert gap >= MIN_GAP


def test_apply_plan_todos_moves_keep_ids() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "desktop", "Serves the frontend.", -4, 0)
    model, _ = add_item(model, "API", "server", "Handles requests.", 0, 0)
    model, _ = connect(model, "Web App", "API")
    web_id = next(item["id"] for item in model["items"] if item["name"] == "Web App")
    api_id = next(item["id"] for item in model["items"] if item["name"] == "API")
    todos = [
        {"id": "1", "title": "Move Web App to -8,4", "status": "pending"},
        {"id": "2", "title": "Move API to -2,0", "status": "pending"},
        {"id": "3", "title": "Connect Web App to API", "status": "pending"},
    ]
    out = apply_plan_todos(model, todos)
    ids = [item["id"] for item in out["items"]]
    assert ids == [web_id, api_id]
    assert _tile(out, "Web App") == (-8.0, 4.0)
    assert _tile(out, "API") == (-2.0, 0.0)
    assert len(out["views"][0]["connectors"]) >= 1


def test_execute_node_lands_move_todos_when_wave_draws_nothing(monkeypatch) -> None:
    model = empty_model()
    model, _ = add_item(model, "Route 53", "server", "Routes DNS.", -10, 8)
    model, _ = add_item(model, "CloudFront", "cloud", "Caches at the edge.", -8, 8)
    route_id = next(item["id"] for item in model["items"] if item["name"] == "Route 53")
    cf_id = next(item["id"] for item in model["items"] if item["name"] == "CloudFront")
    todos = [
        {"id": "1", "title": "Move Route 53 to -12,10", "status": "pending"},
        {"id": "2", "title": "Move CloudFront to -4,10", "status": "pending"},
    ]
    captured = {
        "messages": [{"role": "user", "content": "spread the boxes out, they overlap"}],
        "diagram": model,
        "todos": [
            {**todos[0], "status": "in_progress"},
            {**todos[1], "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 12,
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {"type": "values", "data": captured}

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "spread the boxes out, they overlap"}],
        "diagram": model,
        "todos": todos,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "intent": "declutter",
    }
    result = asyncio.run(execute_node(state, {}))
    ids = [item["id"] for item in result["diagram"]["items"]]
    assert ids == [route_id, cf_id]
    assert _tile(result["diagram"], "Route 53") == (-12.0, 10.0)
    assert _tile(result["diagram"], "CloudFront") == (-4.0, 10.0)
    assert [todo["status"] for todo in result["todos"]] == ["done", "done"]


def test_execute_node_does_not_skip_moves_when_names_already_exist(monkeypatch) -> None:
    model = empty_model()
    model, _ = add_item(model, "ALB", "server", "Public load balancer.", -6, 6)

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {
                "type": "values",
                "data": {
                    "messages": [{"role": "user", "content": "they overlap"}],
                    "diagram": model,
                    "todos": [{"id": "1", "title": "Move ALB to 6,-4", "status": "in_progress"}],
                    "observation": "",
                    "qa": {"ok": True, "issues": []},
                    "cycle": 0,
                    "tool_calls_this_wave": 0,
                },
            }

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "they overlap"}],
        "diagram": model,
        "todos": [{"id": "1", "title": "Move ALB to 6,-4", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "intent": "declutter",
    }
    result = asyncio.run(execute_node(state, {}))
    assert _tile(result["diagram"], "ALB") == (6.0, -4.0)
    assert result["todos"][0]["status"] == "done"


def test_execute_model_empty_todos_short_circuit(monkeypatch) -> None:
    def boom():
        raise AssertionError("execute_model should not call the LLM without todos")

    monkeypatch.setattr("app.nodes.execute._bound_model", boom)
    state: BoardState = {
        "messages": [{"role": "user", "content": "hello"}],
        "diagram": {},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    assert asyncio.run(execute_model(state)) == {}


def test_tally_ignores_lookup_tools() -> None:
    session = BoardSession(model=empty_model())
    state: BoardState = {
        "messages": [
            AIMessage(content=" ", tool_calls=[{"name": "search_icons", "id": "s1", "args": {}}]),
            ToolMessage(content="found 3 icons", tool_call_id="s1", name="search_icons"),
            ToolMessage(content="read diagram · 0 items", tool_call_id="g1", name="get_diagram"),
            ToolMessage(content="ECS runs containers.", tool_call_id="w1", name="search_web"),
        ],
        "diagram": session.model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    update = tally(state, {"configurable": {"board": session}})
    assert update["tool_calls_this_wave"] == 0


def test_tally_closes_lookup_todos_after_the_lookup_tool_returns() -> None:
    session = BoardSession(model=empty_model())
    state: BoardState = {
        "messages": [
            AIMessage(
                content=" ",
                tool_calls=[
                    {"name": "search_icons", "id": "s1", "args": {"query": "lambda"}}
                ],
            ),
            ToolMessage(
                content="found aws-lambda",
                tool_call_id="s1",
                name="search_icons",
            ),
        ],
        "diagram": session.model,
        "todos": [
            {
                "id": "1",
                "title": "Search icons for lambda",
                "status": "in_progress",
            }
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }

    update = tally(state, {"configurable": {"board": session}})

    assert update["todos"] == [
        {"id": "1", "title": "Search icons for lambda", "status": "done"}
    ]


def test_execute_prompt_requires_zones_after_approval() -> None:
    lowered = EXECUTE_PROMPT.lower()
    assert "add_rectangle" in EXECUTE_PROMPT
    assert "inside" in lowered
    assert "do not skip rectangles" in lowered
    assert "textBoxes" in EXECUTE_PROMPT or "text boxes" in lowered
    assert "named" in lowered
    assert "never replace_diagram an existing architecture" in lowered
    assert "batch pending mutating tools" in lowered
    assert "short role description" in lowered
    assert "capacity" in lowered
    assert "autoscale" in lowered
    assert "exact todo order" in lowered
    assert "distinct colors" in lowered


def test_execute_model_marks_preflighted_approved_todos_as_canonical(
    monkeypatch,
) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            return AIMessage(content="No tools needed.")

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    result = asyncio.run(
        execute_model(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Add Lambda at 2,0, then run the confirmed plan.",
                    }
                ],
                "diagram": empty_model(),
                "todos": [
                    {
                        "id": "1",
                        "title": "Add Lambda at 3,0",
                        "status": "in_progress",
                    }
                ],
                "observation": "",
                "qa": {"ok": True, "issues": []},
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "plan_approved": True,
            }
        )
    )

    assert result == {}
    assert "Add Lambda at 3,0" in captured["system"]
    assert "approved pending todos are canonical" in captured["system"].lower()
    assert "must not override their coordinates" in captured["system"].lower()


def test_execute_model_discards_implicit_zone_tools_after_plan_approval(
    monkeypatch,
) -> None:
    class FakeModel:
        async def ainvoke(self, _messages):
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "add_rectangle",
                        "id": "zone-1",
                        "args": {
                            "from_x": -4,
                            "from_y": -2,
                            "to_x": 4,
                            "to_y": 2,
                            "label": "Public Zone",
                        },
                    },
                    {
                        "name": "add_item",
                        "id": "api-1",
                        "args": {
                            "name": "API",
                            "icon": "server",
                            "description": "Receives requests.",
                            "x": 0,
                            "y": 0,
                        },
                    },
                ],
            )

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    result = asyncio.run(
        execute_model(
            {
                "messages": [{"role": "user", "content": "Add an API."}],
                "diagram": empty_model(),
                "todos": [
                    {"id": "1", "title": "Add API at 0,0", "status": "in_progress"}
                ],
                "observation": "",
                "qa": {"ok": True, "issues": []},
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "plan_approved": True,
            }
        )
    )

    assert [call["name"] for call in result["messages"][0].tool_calls] == ["add_item"]


def test_execute_node_propagates_the_approved_plan_to_the_model(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            return AIMessage(content="No tools needed.")

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    result = asyncio.run(
        execute_node(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Add Lambda at 2,0, then run the confirmed plan.",
                    }
                ],
                "diagram": empty_model(),
                "todos": [
                    {
                        "id": "1",
                        "title": "Add Lambda at 3,0",
                        "status": "pending",
                    }
                ],
                "observation": "",
                "qa": {"ok": True, "issues": []},
                "cycle": 0,
                "tool_calls_this_wave": 0,
                "choice": 1,
                "options": [{"key": 1, "zones": ["Public", "Data"]}],
                "plan_approved": True,
            },
            {},
        )
    )

    assert result["todos"][0]["status"] == "done"
    assert "Add Lambda at 3,0" in captured["system"]
    assert "approved pending todos are canonical" in captured["system"].lower()


def test_filter_tool_calls_keeps_bounded_mutating_calls_and_lookups() -> None:
    response = AIMessage(
        content=" ",
        tool_calls=[
            {"name": "search_icons", "id": "s1", "args": {"query": "web"}},
            {
                "name": "add_item",
                "id": "a1",
                "args": {
                    "name": "Web App",
                    "icon": "server",
                    "x": 0,
                    "y": 0,
                    "description": "Serves the UI",
                },
            },
            {
                "name": "add_item",
                "id": "a2",
                "args": {
                    "name": "API",
                    "icon": "server",
                    "x": 4,
                    "y": 0,
                    "description": "Application API",
                },
            },
            {
                "name": "connect",
                "id": "c1",
                "args": {"from_name": "Web App", "to_name": "API"},
            },
        ],
    )
    out = _filter_tool_calls(response, remaining=12, lookups_left=2)
    assert out is not None
    names = [call["name"] for call in out.tool_calls]
    assert names == ["add_item", "add_item", "connect", "search_icons"]
    assert out.tool_calls[0]["id"] == "a1"
    assert _filter_tool_calls(response, remaining=0, lookups_left=2) is None
    lookups_capped = _filter_tool_calls(response, remaining=12, lookups_left=0)
    assert lookups_capped is not None
    assert [call["name"] for call in lookups_capped.tool_calls] == [
        "add_item",
        "add_item",
        "connect",
    ]
    searches = AIMessage(
        content=" ",
        tool_calls=[
            {"name": "search_web", "id": "w1", "args": {"query": "ECS Fargate"}},
            {"name": "search_web", "id": "w2", "args": {"query": "EKS pricing"}},
            {
                "name": "add_item",
                "id": "a1",
                "args": {
                    "name": "Web App",
                    "icon": "server",
                    "x": 0,
                    "y": 0,
                    "description": "Serves the UI",
                },
            },
        ],
    )
    one_search = _filter_tool_calls(
        searches, remaining=12, lookups_left=2, searches_left=1
    )
    assert one_search is not None
    assert [call["name"] for call in one_search.tool_calls] == ["add_item", "search_web"]
    assert one_search.tool_calls[1]["id"] == "w1"
    no_search = _filter_tool_calls(
        searches, remaining=12, lookups_left=2, searches_left=0
    )
    assert no_search is not None
    assert [call["name"] for call in no_search.tool_calls] == ["add_item"]
    batched = AIMessage(
        content=" ",
        tool_calls=[
            {
                "name": "add_item",
                "id": "a1",
                "args": {
                    "name": "Web App",
                    "icon": "server",
                    "x": 0,
                    "y": 0,
                    "description": "Serves the UI",
                },
            },
            {
                "name": "add_item",
                "id": "a2",
                "args": {
                    "name": "API",
                    "icon": "server",
                    "x": 4,
                    "y": 0,
                    "description": "Application API",
                },
            },
            {
                "name": "add_item",
                "id": "a3",
                "args": {
                    "name": "Postgres",
                    "icon": "storage",
                    "x": 8,
                    "y": 0,
                    "description": "Stores app data",
                },
            },
        ],
    )
    bounded = _filter_tool_calls(batched, remaining=2, lookups_left=2)
    assert bounded is not None
    assert [call["name"] for call in bounded.tool_calls] == ["add_item", "add_item"]
    assert [call["id"] for call in bounded.tool_calls] == ["a1", "a2"]
    mixed = AIMessage(
        content=" ",
        tool_calls=[
            {
                "name": "replace_diagram",
                "id": "r1",
                "args": {"diagram": {}},
            },
            {
                "name": "add_item",
                "id": "a1",
                "args": {
                    "name": "Web App",
                    "icon": "server",
                    "x": 0,
                    "y": 0,
                    "description": "Serves the UI",
                },
            },
        ],
    )
    preferred = _filter_tool_calls(mixed, remaining=12, lookups_left=2)
    assert preferred is not None
    assert [call["name"] for call in preferred.tool_calls] == ["add_item"]


def test_with_trust_zones_after_choice() -> None:
    model, _ = add_item(empty_model(), "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [{"key": 1, "zones": ["Public edge", "Data"]}],
    }
    next_model = _with_trust_zones(state, model)
    assert len(next_model["views"][0]["rectangles"]) >= 2
    assert all("title" not in rect for rect in next_model["views"][0]["rectangles"])
    labels = [box["content"] for box in next_model["views"][0]["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels


def test_small_approved_plan_does_not_add_implicit_trust_zones() -> None:
    model, _ = add_item(empty_model(), "API", "server", "", 0, 0)
    model, _ = add_item(model, "Lambda", "server", "", 3, 0)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [
            {"id": "1", "title": "Add API at 0,0", "status": "done"},
            {"id": "2", "title": "Add Lambda at 3,0", "status": "done"},
            {"id": "3", "title": "Connect API to Lambda", "status": "done"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "plan_approved": True,
    }

    next_model = _with_trust_zones(state, model)

    assert next_model["views"][0]["rectangles"] == []
    assert next_model["views"][0]["textBoxes"] == []


def test_trust_zone_policy_falls_back_to_valid_brief_zones() -> None:
    assert trust_zone_labels_for_plan(
        [{"id": "1", "title": "Add API at 0,0", "status": "done"}],
        brief={"zones": ["Public Zone", "Compute Zone"]},
        option_zones=["Public Zone"],
    ) == ["Public edge", "Application"]


def test_with_trust_zones_logs_each_fallback_zone_mutation(monkeypatch) -> None:
    events: list[dict] = []
    model, _ = add_item(empty_model(), "API", "server", "", 0, 0)
    model, _ = add_item(model, "Database", "storage", "", 6, -4)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [{"key": 1, "zones": ["Public edge", "Data"]}],
    }
    monkeypatch.setattr("app.nodes.execute.emit", events.append)

    next_model = _with_trust_zones(state, model)

    tool_events = [event for event in events if event.get("event") == "tool"]
    assert tool_events == [
        {
            "event": "tool",
            "name": "add_rectangle",
            "summary": "added rectangle Public edge",
        },
        {
            "event": "tool",
            "name": "add_rectangle",
            "summary": "added rectangle Data",
        },
    ]
    assert len(next_model["views"][0]["rectangles"]) == 2


def test_with_trust_zones_publishes_same_count_label_reconciliation(monkeypatch) -> None:
    events: list[dict] = []
    model, _ = add_item(empty_model(), "API", "server", "", 0, 0)
    model, _ = add_item(model, "Worker", "server", "", 6, 0)
    model, _ = add_rectangle(model, -6, 0, 0, 4, label="Public Zone")
    model, _ = add_rectangle(model, 0, -4, 6, 0, label="Compute Zone")
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [{"key": 1, "zones": ["Public edge", "Application"]}],
    }
    monkeypatch.setattr("app.nodes.execute.emit", events.append)

    next_model = _with_trust_zones(state, model)

    assert [box["content"] for box in next_model["views"][0]["textBoxes"]] == [
        "Public edge",
        "Application",
    ]
    assert any(event.get("event") == "diagram" for event in events)
    assert {
        "event": "tool",
        "name": "reconcile_trust_zones",
        "summary": "reconciled trust zones · 0 added · 2 updated · 0 removed",
    } in events

    events.clear()
    assert _with_trust_zones(state, next_model) == next_model
    assert not any(event.get("event") == "diagram" for event in events)


def test_execute_model_includes_zones_in_prompt(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "add_rectangle",
                        "id": "r1",
                        "args": {
                            "from_x": -8,
                            "from_y": 0,
                            "to_x": 8,
                            "to_y": 8,
                            "label": "Public edge",
                        },
                    }
                ],
            )

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    state: BoardState = {
        "messages": [HumanMessage(content="What's the best architecture on AWS?")],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add CloudFront at -8,4", "status": "in_progress"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [{"key": 1, "title": "Serverless on AWS", "zones": ["Public edge", "Data"]}],
    }
    result = asyncio.run(execute_model(state))
    system = captured["system"]
    assert "Public edge" in system
    assert "Data" in system
    assert "inside" in system.lower()
    assert "do not skip rectangles" in system.lower()
    assert result["messages"][0].tool_calls[0]["name"] == "add_rectangle"


def test_execute_node_backfills_zones_on_choice(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    captured = {
        "messages": [{"role": "user", "content": "architecture"}],
        "diagram": model,
        "todos": [{"id": "1", "title": "Add CloudFront at -8,4", "status": "in_progress"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 2,
        "choice": 2,
        "options": [{"key": 2, "zones": ["Public edge", "App", "Data"]}],
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {"type": "values", "data": captured}

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "architecture"}],
        "diagram": model,
        "todos": [{"id": "1", "title": "Add CloudFront at -8,4", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 2,
        "options": [{"key": 2, "zones": ["Public edge", "App", "Data"]}],
    }
    result = asyncio.run(execute_node(state, {}))
    rectangles = result["diagram"]["views"][0]["rectangles"]
    assert len(rectangles) >= 2
    assert all("title" not in rect for rect in rectangles)


def test_parallel_add_item_commands_keep_board() -> None:
    session = BoardSession(model=empty_model())
    token = set_board(session)
    try:
        graph = StateGraph(BoardState)
        graph.add_node("tools", ToolNode(TOOLS))
        graph.add_node("tally", tally)
        graph.add_edge(START, "tools")
        graph.add_edge("tools", "tally")
        graph.add_edge("tally", END)
        compiled = graph.compile()
        message = AIMessage(
            content=" ",
            tool_calls=[
                {
                    "name": "add_item",
                    "id": "c1",
                    "args": {
                        "name": "Web App",
                        "icon": "server",
                        "x": -4,
                        "y": 0,
                        "description": "Serves the UI",
                    },
                },
                {
                    "name": "add_item",
                    "id": "c2",
                    "args": {
                        "name": "API",
                        "icon": "server",
                        "x": 0,
                        "y": 0,
                        "description": "Application API",
                    },
                },
            ],
        )
        result = compiled.invoke(
            {
                "messages": [message],
                "diagram": session.model,
                "todos": [],
                "observation": "",
                "qa": {"ok": True, "issues": []},
                "cycle": 0,
                "tool_calls_this_wave": 0,
            },
            config={"configurable": {"board": session}},
        )
        names = [item["name"] for item in session.model["items"]]
        diagram_names = [
            item.get("name") for item in (result.get("diagram") or {}).get("items") or []
        ]
        assert "Web App" in names
        assert "API" in names
        assert set(diagram_names) == set(names)
    finally:
        reset_board(token)


def test_sequential_add_then_connect_in_one_wave() -> None:
    session = BoardSession(model=empty_model())
    token = set_board(session)
    try:
        graph = StateGraph(BoardState)
        graph.add_node("tools", SequentialToolNode(TOOLS))
        graph.add_node("tally", tally)
        graph.add_edge(START, "tools")
        graph.add_edge("tools", "tally")
        graph.add_edge("tally", END)
        compiled = graph.compile()
        message = AIMessage(
            content=" ",
            tool_calls=[
                {
                    "name": "add_item",
                    "id": "c1",
                    "args": {
                        "name": "Web App",
                        "icon": "server",
                        "x": -4,
                        "y": 0,
                        "description": "Serves the UI",
                    },
                },
                {
                    "name": "add_item",
                    "id": "c2",
                    "args": {
                        "name": "API",
                        "icon": "server",
                        "x": 0,
                        "y": 0,
                        "description": "Application API",
                    },
                },
                {
                    "name": "connect",
                    "id": "c3",
                    "args": {"from_name": "Web App", "to_name": "API"},
                },
            ],
        )
        result = compiled.invoke(
            {
                "messages": [message],
                "diagram": session.model,
                "todos": [],
                "observation": "",
                "qa": {"ok": True, "issues": []},
                "cycle": 0,
                "tool_calls_this_wave": 0,
            },
            config={"configurable": {"board": session}},
        )
        names = [item["name"] for item in session.model["items"]]
        assert "Web App" in names
        assert "API" in names
        assert len(session.model["views"][0]["connectors"]) >= 1
        diagram_names = [
            item.get("name") for item in (result.get("diagram") or {}).get("items") or []
        ]
        assert set(diagram_names) == set(names)
    finally:
        reset_board(token)


def test_execute_phase_summary_not_first_two_adds() -> None:
    todos = [
        {"id": "1", "title": "Add Web App at -4,0", "status": "in_progress"},
        {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
    ]
    summary = execute_phase_summary(todos)
    assert summary == "Adding Web App"
    assert not is_placing_two_adds(summary)
    assert is_placing_two_adds("Placing Web App and API")


def test_execute_phase_summary_lookup_titles() -> None:
    assert (
        execute_phase_summary(
            [
                {"id": "1", "title": "Search icons for alb", "status": "in_progress"},
                {"id": "2", "title": "Add ALB at 0,0", "status": "pending"},
            ]
        )
        == "Searching icons for alb"
    )
    assert (
        execute_phase_summary(
            [
                {
                    "id": "1",
                    "title": "Search the web for current AWS CDN guidance",
                    "status": "in_progress",
                }
            ]
        )
        == "Searching the web for current AWS CDN guidance"
    )


def test_execute_node_progresses_todos_and_chip(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "Web App", "server", "", -4, 0)
    session = BoardSession(model=model)
    todos_log: list[list[dict]] = []
    phases: list[str] = []

    def capture_todos(todos) -> None:
        todos_log.append([{**todo} for todo in todos])

    def capture_phase(_phase: str, summary: str | None = None) -> None:
        phases.append(summary or "")

    captured = {
        "messages": [
            {"role": "user", "content": "Add a web app, an API, and Postgres, connected."}
        ],
        "diagram": model,
        "todos": [
            {"id": "1", "title": "Add Web App at -4,0", "status": "in_progress"},
            {"id": "2", "title": "Add API at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 1,
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {
                "type": "custom",
                "data": {"event": "tool", "name": "search_icons", "summary": "found 3 icons"},
            }
            yield {
                "type": "custom",
                "data": {
                    "event": "tool",
                    "name": "add_item",
                    "summary": "added Web App · -4,0",
                },
            }
            yield {
                "type": "custom",
                "data": {"event": "tool", "name": "search_icons", "summary": "found 2 icons"},
            }
            yield {"type": "custom", "data": {"event": "diagram", "diagram": model}}
            yield {"type": "values", "data": captured}

    monkeypatch.setattr("app.nodes.execute.emit_todos", capture_todos)
    monkeypatch.setattr("app.nodes.execute.emit_phase", capture_phase)
    monkeypatch.setattr("app.nodes.execute.emit", lambda _payload: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [
            {"role": "user", "content": "Add a web app, an API, and Postgres, connected."}
        ],
        "diagram": {},
        "todos": [
            {"id": "1", "title": "Add Web App at -4,0", "status": "pending"},
            {"id": "2", "title": "Add API at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
    }
    result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    assert [todo["status"] for todo in todos_log[0]] == ["in_progress", "pending", "pending"]
    after_add = next(
        snapshot for snapshot in todos_log if snapshot[0]["status"] == "done"
    )
    assert after_add[1]["status"] == "in_progress"
    assert after_add[2]["status"] == "pending"
    assert sum(1 for todo in after_add if todo["status"] == "in_progress") == 1
    assert "Adding Web App" in phases
    assert "Looking up icons" not in phases
    assert "Reading the board" not in phases
    assert "added Web App · -4,0" in phases
    assert "Adding API" in phases
    assert all(not is_placing_two_adds(summary) for summary in phases)
    added_at = phases.index("added Web App · -4,0")
    next_at = phases.index("Adding API")
    assert phases.index("Adding Web App") < added_at < next_at
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "Web App" in names


def test_on_live_tool_marks_one_todo_and_skips_lookup_chip(monkeypatch) -> None:
    phases: list[str] = []
    todos_log: list[list[dict]] = []
    model, _ = add_item(empty_model(), "Web App", "server", "", -4, 0)
    todos = [
        {"id": "1", "title": "Add Web App at -4,0", "status": "in_progress"},
        {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
    ]
    monkeypatch.setattr(
        "app.nodes.execute.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr(
        "app.nodes.execute.emit_todos",
        lambda next_todos: todos_log.append([{**todo} for todo in next_todos]),
    )
    mutated = [False]
    after_lookup = _on_live_tool(
        todos,
        name="search_icons",
        summary="found 3 icons",
        diagram=model,
        mutated=mutated,
    )
    assert after_lookup[0]["status"] == "in_progress"
    assert phases == []
    assert mutated == [False]
    mutated = [False]
    after_add = _on_live_tool(
        todos,
        name="add_item",
        summary="added Web App · -4.0,0.0",
        diagram=model,
        mutated=mutated,
    )
    assert after_add[0]["status"] == "done"
    assert after_add[1]["status"] == "in_progress"
    assert after_add[2]["status"] == "pending"
    assert sum(1 for todo in after_add if todo["status"] == "in_progress") == 1
    assert "added Web App · -4,0" in phases
    assert "Adding API" in phases
    assert all(not is_placing_two_adds(summary) for summary in phases)


def test_on_live_tool_upserts_search_icons_todo(monkeypatch) -> None:
    phases: list[str] = []
    todos_log: list[list[dict]] = []
    model = empty_model()
    todos = [
        {"id": "1", "title": "Add ALB at 0,0", "status": "in_progress"},
        {"id": "2", "title": "Connect ALB to ECS", "status": "pending"},
    ]
    monkeypatch.setattr(
        "app.nodes.execute.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr(
        "app.nodes.execute.emit_todos",
        lambda next_todos: todos_log.append([{**todo} for todo in next_todos]),
    )
    mutated = [False]
    after = _on_live_tool(
        todos,
        name="search_icons",
        summary="Searching icons for alb",
        query="alb",
        diagram=model,
        mutated=mutated,
    )
    assert mutated == [False]
    titles = [todo["title"] for todo in after]
    assert "Search icons for alb" in titles
    lookup = next(todo for todo in after if todo["title"] == "Search icons for alb")
    assert lookup["status"] == "done"
    add = next(todo for todo in after if todo["title"].lower().startswith("add alb"))
    assert add["status"] == "in_progress"
    assert "Searching icons for alb" in phases
    assert "Adding ALB" in phases
    assert phases.index("Searching icons for alb") < phases.index("Adding ALB")
    assert any(
        any(todo["title"] == "Search icons for alb" and todo["status"] == "in_progress" for todo in snap)
        for snap in todos_log
    )


def test_on_live_tool_upserts_search_web_todo(monkeypatch) -> None:
    phases: list[str] = []
    todos_log: list[list[dict]] = []
    monkeypatch.setattr(
        "app.nodes.execute.emit_phase",
        lambda _phase, summary=None: phases.append(summary or ""),
    )
    monkeypatch.setattr(
        "app.nodes.execute.emit_todos",
        lambda next_todos: todos_log.append([{**todo} for todo in next_todos]),
    )
    after = _on_live_tool(
        [{"id": "1", "title": "Add ALB at 0,0", "status": "pending"}],
        name="search_web",
        summary="Searching the web for current AWS CDN guidance",
        query="current AWS CDN guidance",
        diagram=empty_model(),
        mutated=[False],
    )
    titles = [todo["title"] for todo in after]
    assert "Search the web for current AWS CDN guidance" in titles
    lookup = next(todo for todo in after if todo["title"].startswith("Search the web"))
    assert lookup["status"] == "done"
    assert "Searching the web for current AWS CDN guidance" in phases


def test_execute_wipes_when_replace_approved(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "Web App", "server", "Serves the UI", 0, 0)
    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "I don't like this"}],
        "diagram": model,
        "todos": [{"id": "1", "title": "Add API at 4,0", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": fallback_options(),
        "replace_approved": True,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "Web App" not in names
    assert "API" in names
    live_names = [item["name"] for item in session.model["items"]]
    assert "Web App" not in live_names
    assert "API" in live_names


def test_execute_keeps_items_without_replace_approved(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "Web App", "server", "Serves the UI", 0, 0)
    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Add an API"}],
        "diagram": model,
        "todos": [{"id": "1", "title": "Add API at 4,0", "status": "pending"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "Web App" in names
    assert "API" in names


_ARCH_BRIEF = {
    "title": "Containers on ECS",
    "summary": "ALB + ECS + RDS for 50k AWS users",
    "placement": "aws",
    "scale": "50k users",
    "tradeoffs": ["Steady cost from always-on tasks"],
    "zones": ["Public edge", "App", "Data"],
}
_NUMERIC_RANGE = re.compile(
    r"\d[\d,]*(?:\s*k)?(?:\s*[-–]\s*\d[\d,]*(?:\s*k)?)?", re.IGNORECASE
)


def _architecture_draw(brief: dict | None = None) -> dict:
    todos = [
        {"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "pending"},
        {"id": "2", "title": "Add API at 0,0", "status": "pending"},
        {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
        {"id": "4", "title": "Connect CloudFront CDN to API", "status": "pending"},
        {"id": "5", "title": "Connect API to Postgres", "status": "pending"},
    ]
    model = apply_plan_todos({"items": []}, todos, brief=brief)
    return _with_trust_zones(
        {"messages": [], "diagram": model, "todos": todos, "brief": brief},
        model,
    )


def test_apply_plan_todos_omits_capacity_without_scale() -> None:
    model = _architecture_draw()
    by_name = {item["name"]: item for item in model["items"]}
    assert by_name["API"]["description"].strip()
    assert not has_capacity_clause(by_name["API"]["description"])
    assert "rps" not in by_name["API"]["description"].lower()


_BANNED_WHOLE = frozenset(
    {"server", "a cloud service", "component", "", "service", "a service"}
)


def _assert_specific_descriptions(model: dict, *, require_capacity: bool) -> None:
    items = [item for item in model.get("items") or [] if item.get("name")]
    assert items
    descriptions = []
    for item in items:
        name = str(item.get("name") or "")
        desc = (item.get("description") or "").strip()
        assert desc, name
        lowered = desc.lower().rstrip(".")
        assert lowered not in _BANNED_WHOLE, desc
        assert "in this architecture" not in lowered, desc
        assert "plant-specific" not in lowered, desc
        assert "runs the site application on a dedicated vm" not in lowered, desc
        assert not is_generic_description(desc, name), desc
        if require_capacity:
            assert _NUMERIC_RANGE.search(desc), desc
            assert has_capacity_clause(desc), desc
            role, config = split_role_and_config(desc)
            assert role, desc
            assert len(re.findall(r"[A-Za-z0-9]+", role)) >= 3, desc
            assert config or has_capacity_clause(desc)
            assert not re.match(r"(?i)^(app|edge|store|gw|cache)\.?$", role.strip()), desc
        descriptions.append(desc)
    assert len(set(descriptions)) == len(descriptions)


def test_architecture_draw_descriptions_include_capacity() -> None:
    model = _architecture_draw(_ARCH_BRIEF)
    _assert_specific_descriptions(model, require_capacity=True)


def test_replace_approved_helper_draw_descriptions_distinct() -> None:
    model = apply_plan_todos(
        {"items": []},
        [
            {"id": "1", "title": "Add CloudFront CDN at -4,4", "status": "pending"},
            {"id": "2", "title": "Add API at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,0", "status": "pending"},
            {"id": "4", "title": "Add RDS at 6,-4", "status": "pending"},
            {"id": "5", "title": "Connect CloudFront CDN to API", "status": "pending"},
            {"id": "6", "title": "Connect API to Postgres", "status": "pending"},
        ],
        brief=_ARCH_BRIEF,
    )
    _assert_specific_descriptions(model, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in model["items"]}
    assert by_name["Postgres"] != by_name["RDS"]
    assert "managed" in by_name["RDS"].lower()
    assert "self-hosted" in by_name["Postgres"].lower()


def test_apply_plan_todos_rewrites_generic_descriptions_on_update() -> None:
    model = empty_model()
    model, _ = add_item(model, "Web App", "desktop", "server", -4, 0)
    model, _ = add_item(model, "API", "server", "A cloud service", 0, 0)
    model, _ = add_item(model, "Postgres", "database", "Component", 6, 0)
    ids = [item["id"] for item in model["items"]]
    next_model = apply_plan_todos(model, [], brief=_ARCH_BRIEF)
    assert [item["id"] for item in next_model["items"]] == ids
    _assert_specific_descriptions(next_model, require_capacity=True)


def test_role_description_is_not_in_this_architecture() -> None:
    for name in ("Web App", "API", "WidgetX", "RDS", "Postgres"):
        role = role_description(name)
        assert role.strip()
        assert "in this architecture" not in role.lower()
        assert "handles this architecture" not in role.lower()
        assert not is_generic_description(role, name)
        spec = specific_item_description(name, "50k users")
        assert spec != role or has_capacity_clause(spec)
        assert _NUMERIC_RANGE.search(spec)


def test_lazy_architecture_workload_is_generic_and_rewritten() -> None:
    from app.nodes.common import infer_scale, parse_scale, rewrite_generic_item_descriptions

    lazy = "CUPS Print Server VM handles this architecture's cups print server vm workload. Sized for 4k users."
    assert is_generic_description(lazy, "CUPS Print Server VM")
    model = {
        "items": [
            {"id": "1", "name": "CUPS Print Server VM", "description": lazy},
            {"id": "2", "name": "Brother HL-L2375DW", "description": "server"},
            {"id": "3", "name": "RDS", "description": "Stores application data."},
        ]
    }
    next_model, changed = rewrite_generic_item_descriptions(model, "40 concurrent")
    assert changed
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    for desc in by_name.values():
        assert "handles this architecture" not in desc.lower()
        assert desc.lower().rstrip(".") not in {"server", "stores application data"}
        assert "4k users" not in desc.lower()
    assert len(set(by_name.values())) == 3
    parsed = parse_scale("40 concurrent / 4K surgery video 7 years")
    assert parsed["users"] == 40
    got = infer_scale("Peak is maybe 40 concurrent staff+clients")
    assert "40 concurrent" in got.lower()
    sized = "CUPS Print Server VM. Sized for 4k users."
    assert is_generic_description(sized, "CUPS Print Server VM")


def test_dedicated_node_template_is_generic_and_rewritten() -> None:
    from app.nodes.common import rewrite_generic_item_descriptions

    dedicated = "HAProxy is a dedicated HAProxy node in this design."
    assert is_generic_description(dedicated, "HAProxy")
    role = role_description("HAProxy")
    assert "dedicated HAProxy node in this design" not in role.lower()
    model = {
        "items": [
            {"id": "1", "name": "HAProxy", "description": dedicated},
            {
                "id": "2",
                "name": "App VM A",
                "description": "App VM A is a dedicated App VM A node in this design.",
            },
            {
                "id": "3",
                "name": "S3",
                "description": "Object storage for application assets.",
            },
            {
                "id": "4",
                "name": "Lambda",
                "description": "Runs application handlers without managing servers.",
            },
            {
                "id": "5",
                "name": "Azure AD",
                "description": "Identity for tens of thousands of users.",
            },
        ]
    }
    next_model, changed = rewrite_generic_item_descriptions(model, "90 concurrent")
    assert changed
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    for name, desc in by_name.items():
        assert "dedicated" not in desc.lower() or "node in this design" not in desc.lower(), desc
        assert "tens of thousands" not in desc.lower(), desc
        assert has_capacity_clause(desc), desc
        assert "90" in desc
        assert not is_generic_description(desc, name)
    assert len(set(by_name.values())) == len(by_name)


def test_architecture_draw_adds_trust_zones() -> None:
    model = _architecture_draw(_ARCH_BRIEF)
    view = (model.get("views") or [{}])[0]
    rects = list(view.get("rectangles") or [])
    assert len(rects) >= 2
    colors = {str(rect.get("color") or "") for rect in rects}
    assert len(colors) >= 2


def test_with_trust_zones_without_choice_uses_brief() -> None:
    model, _ = add_item(empty_model(), "HAProxy", "server", "", -6, 4)
    model, _ = add_item(model, "Postgres", "storage", "", 6, -4)
    model, _ = add_item(model, "App VM A", "server", "", 0, 0)
    model, _ = add_item(model, "App VM B", "server", "", 4, 0)
    state: BoardState = {
        "messages": [],
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "plan_approved": True,
        "brief": {
            "title": "HA pair of VMs",
            "summary": "Two app VMs behind HAProxy",
            "placement": "on-prem",
            "scale": "90 concurrent",
            "tradeoffs": ["HA"],
            "zones": ["Perimeter", "Data"],
        },
        "options": [],
    }
    next_model = _with_trust_zones(state, model)
    assert len(next_model["views"][0]["rectangles"]) >= 2
    labels = [box["content"] for box in next_model["views"][0]["textBoxes"]]
    assert "Perimeter" in labels
    assert "Data" in labels


def test_execute_wipes_when_plan_is_new_architecture(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "App VM A", "server", "app", -4, 0)
    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "looks good"}],
        "diagram": model,
        "todos": [
            {"id": "1", "title": "Add S3 at -4,4", "status": "pending"},
            {"id": "2", "title": "Add API Gateway at -4,0", "status": "pending"},
            {"id": "3", "title": "Add Lambda at 0,0", "status": "pending"},
            {"id": "4", "title": "Add DynamoDB at 6,-4", "status": "pending"},
            {"id": "5", "title": "Connect S3 to API Gateway", "status": "pending"},
            {"id": "6", "title": "Connect API Gateway to Lambda", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
        "plan_approved": True,
        "brief": _ARCH_BRIEF,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "HAProxy" not in names
    assert "S3" in names
    assert "Lambda" in names


def test_execute_surgical_cdn_does_not_wipe(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "App VM A", "server", "app", -4, 0)
    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "Put a CDN in front of the mill site"}],
        "diagram": model,
        "todos": [
            {"id": "1", "title": "Add CloudFront CDN at -8,8", "status": "pending"},
            {"id": "2", "title": "Connect CloudFront CDN to HAProxy", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
        "plan_approved": True,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "HAProxy" in names
    assert "CloudFront CDN" in names


def test_named_queue_surgical_keeps_the_name() -> None:
    from app.nodes.common import fallback_todos

    brother = (
        "Please add a named print queue — call it Brother LAN queue — so the two Brother "
        "printers still get discharge sheets through an 8-minute Starlink outage. Keep every "
        "other box. Don't redraw the board."
    )
    titles = [todo["title"] for todo in fallback_todos(brother)]
    assert any("Brother LAN queue" in title for title in titles)
    assert all("Add Service" not in title for title in titles)
    upload = (
        "Please add a named queue — call it Upload jobs — in front of ECS Fargate only so "
        "4K bursts don't stampede RDS. Keep every other box. Target about 400 RPS."
    )
    titles = [todo["title"] for todo in fallback_todos(upload)]
    assert any("Upload jobs" in title for title in titles)
    assert all("Add Service" not in title for title in titles)


def test_sanitize_todos_rewrites_generic_service_to_named_queue() -> None:
    from app.nodes.common import sanitize_todos

    brother = (
        "Please add a named print queue — call it Brother LAN queue — so the two Brother "
        "printers still get discharge sheets through an 8-minute Starlink outage. Keep every "
        "other box. Don't redraw the board."
    )
    todos = sanitize_todos(
        [
            {"id": "1", "title": "Add Service at 0,0", "status": "pending"},
            {"id": "2", "title": "Add Component at 4,0", "status": "pending"},
        ],
        brother,
    )
    titles = [todo["title"] for todo in todos]
    assert any("Brother LAN queue" in title for title in titles)
    assert all("Add Service" not in title for title in titles)
    assert all("Add Component" not in title for title in titles)


def test_capacity_clause_numbers_match_brief_scale() -> None:
    fifty = capacity_clause("API", "50k users")
    assert "500" in fifty
    assert "2" in fifty and "4" in fifty
    hundred = capacity_clause("API", "100k users")
    assert "1000" in hundred or "1,000" in hundred
    assert "500" not in hundred
    rds = capacity_clause("RDS", "50k users")
    assert "50k" in rds
    assert "fixed" in rds.lower() or "not autoscaled" in rds.lower()
    cdn = capacity_clause("CloudFront", "50k users")
    assert "50k" in cdn
    assert "burst" in cdn.lower()


def test_covers_the_role_is_generic_and_rewritten() -> None:
    from app.nodes.common import rewrite_generic_item_descriptions

    nginx = "Nginx covers the Nginx role for this site."
    app = "App Server covers the App Server role for this site."
    assert is_generic_description(nginx, "Nginx")
    assert is_generic_description(app, "App Server")
    assert "covers the" not in role_description("Nginx").lower()
    assert "covers the" not in role_description("App Server").lower()
    model = {
        "items": [
            {"id": "1", "name": "Nginx", "description": nginx},
            {"id": "2", "name": "App Server", "description": app},
            {
                "id": "3",
                "name": "Postgres",
                "description": "Self-hosted relational store for application records.",
            },
        ]
    }
    next_model, changed = rewrite_generic_item_descriptions(model, "4 concurrent")
    assert changed
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    for name, desc in by_name.items():
        assert "covers the" not in desc.lower(), desc
        assert has_capacity_clause(desc), desc
        assert "4" in desc
        assert not is_generic_description(desc, name)
    assert len(set(by_name.values())) == 3


def test_update_rewrites_every_item_when_scale_is_known() -> None:
    model = empty_model()
    model, _ = add_item(
        model, "HAProxy", "server", "Load-balances incoming sessions onto the app pair.", -8, 4
    )
    model, _ = add_item(
        model, "App VM A", "server", "Runs the site application on a dedicated VM.", -4, 0
    )
    model, _ = add_item(
        model, "Postgres", "database", "Self-hosted relational store for application records.", 6, -4
    )
    model, _ = add_item(
        model, "Redis", "server", "In-memory cache in front of the primary store.", 2, -4
    )
    ids = [item["id"] for item in model["items"]]
    next_model = apply_plan_todos(
        model,
        [],
        brief={
            "title": "HA pair of VMs",
            "summary": "Two app VMs behind HAProxy",
            "placement": "on-prem",
            "scale": "4 concurrent",
            "tradeoffs": ["HA"],
            "zones": ["Perimeter", "Data"],
        },
    )
    assert [item["id"] for item in next_model["items"]] == ids
    _assert_specific_descriptions(next_model, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    assert "4" in by_name["Postgres"]
    assert "4" in by_name["Redis"]
    assert "4" in by_name["HAProxy"]


def test_execute_wipes_on_single_vm_replace_plan(monkeypatch) -> None:
    from app.graph import _initial_state
    from app.nodes.common import fallback_options, plan_approval_options, plan_replaces_board

    model, _ = add_item(empty_model(), "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "App VM A", "server", "app", -4, 0)
    model, _ = add_item(model, "Postgres Primary", "database", "store", 6, -4)
    model, _ = add_item(model, "CloudFront CDN", "server", "cdn", -8, 8)
    single = next(
        option
        for option in fallback_options(placement="on-prem")
        if "single vm" in option["title"].lower()
    )
    todos = list(single["todos"])
    assert plan_replaces_board(todos, model) is True
    gate = plan_approval_options(todos)
    state = _initial_state(
        [{"role": "user", "content": "looks good"}],
        model,
        choice=1,
        options=gate,
        brief={
            "title": single["title"],
            "summary": single["summary"],
            "placement": "on-prem",
            "scale": "4 concurrent",
            "tradeoffs": list(single["tradeoffs"]),
            "zones": list(single["zones"]),
        },
    )
    assert state["plan_approved"] is True
    assert state["replace_approved"] is True

    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    names = [item["name"] for item in result["diagram"]["items"]]
    assert "HAProxy" not in names
    assert "CloudFront CDN" not in names
    assert "Nginx" in names
    assert "App Server" in names
    by_name = {item["name"]: item["description"] for item in result["diagram"]["items"]}
    for name, desc in by_name.items():
        assert "covers the" not in desc.lower(), desc
        assert not is_generic_description(desc, name)
        assert has_capacity_clause(desc)
    assert len(set(by_name.values())) == len(by_name)


def test_execute_skips_llm_for_zone_name_move(monkeypatch) -> None:
    model, _ = add_item(empty_model(), "CloudFront CDN", "server", "edge cdn", -8, 8)
    session = BoardSession(model=model)
    called = {"inner": False}

    class FakeInner:
        async def astream(self, init, **_kwargs):
            called["inner"] = True
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "go ahead"}],
        "diagram": model,
        "todos": [
            {"id": "1", "title": "Add CloudFront CDN at -8,8", "status": "done"},
            {
                "id": "2",
                "title": "Move CloudFront CDN to Public Zone",
                "status": "in_progress",
            },
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 1,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
        "plan_approved": True,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    assert called["inner"] is False
    assert [item["name"] for item in result["diagram"]["items"]] == ["CloudFront CDN"]
    move = next(todo for todo in result["todos"] if todo["title"].startswith("Move "))
    assert move["status"] == "done"


def test_with_capacity_clause_skips_when_already_present() -> None:
    role = "Public JSON API. Autoscale 100–2000 RPS behind the ALB."
    assert with_capacity_clause(role, "API", "50k users") == role
    assert with_capacity_clause("Public JSON API", "API", "") == "Public JSON API"


def test_split_role_and_config_capacity_clause() -> None:
    role, config = split_role_and_config("Public JSON API. Autoscale 2–4 tasks, ~500 rps.")
    assert "JSON API" in role
    assert "autoscale" in config.lower()
    assert "500" in config
    role, config = split_role_and_config("UI sized for 50k users.")
    assert "UI" in role
    assert "sized for" in config.lower()
    assert "50k" in config.lower()
    role, config = split_role_and_config("Serves the photo UI")
    assert "photo" in role.lower()
    assert config == ""
    role, config = split_role_and_config("Managed Postgres. Self-hosted replica, burst 50k users.")
    assert "postgres" in role.lower()
    assert "burst" in config.lower() or "self-hosted" in config.lower()
    role, config = split_role_and_config(
        "Global CDN that caches photos and API responses at edge locations, autoscales to 50k users."
    )
    assert "cdn" in role.lower() or "caches" in role.lower()
    assert "autoscale" in config.lower()
    assert "50k" in config.lower()
    assert "autoscales" not in role.lower()


def test_capacity_clause_managed_vs_self_hosted() -> None:
    rds = capacity_clause("RDS", "50k users")
    assert "managed" in rds.lower()
    pg = capacity_clause("Postgres", "50k users")
    assert "self-hosted" in pg.lower()


def test_execute_model_includes_scale_capacity_in_prompt(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeModel:
        async def ainvoke(self, messages):
            captured["system"] = messages[0]["content"]
            return AIMessage(
                content=" ",
                tool_calls=[
                    {
                        "name": "add_item",
                        "id": "a1",
                        "args": {
                            "name": "API",
                            "icon": "server",
                            "x": 0,
                            "y": 0,
                            "description": "Handles application requests from clients. Autoscale 2–4 tasks, ~500 rps.",
                        },
                    }
                ],
            )

    monkeypatch.setattr("app.nodes.execute._bound_model", lambda: FakeModel())
    state: BoardState = {
        "messages": [HumanMessage(content="What's the best architecture on AWS?")],
        "diagram": {},
        "todos": [{"id": "1", "title": "Add API at 0,0", "status": "in_progress"}],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 2,
        "options": [{"key": 2, "title": "Containers on ECS", "zones": ["Public edge", "Data"]}],
        "brief": _ARCH_BRIEF,
    }
    asyncio.run(execute_model(state))
    system = captured["system"].lower()
    assert "50k users" in system
    assert "capacity" in system


def test_execute_node_lands_capacity_from_brief(monkeypatch) -> None:
    captured = {
        "messages": [{"role": "user", "content": "architecture"}],
        "diagram": {"items": []},
        "todos": [
            {"id": "1", "title": "Add API at 0,0", "status": "in_progress"},
            {"id": "2", "title": "Add Postgres at 6,0", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 12,
    }

    class FakeInner:
        async def astream(self, _init, **_kwargs):
            yield {"type": "values", "data": captured}

    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    state: BoardState = {
        "messages": [{"role": "user", "content": "architecture"}],
        "diagram": {},
        "todos": [
            {"id": "1", "title": "Add API at 0,0", "status": "pending"},
            {"id": "2", "title": "Add Postgres at 6,0", "status": "pending"},
        ],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "brief": _ARCH_BRIEF,
    }
    result = asyncio.run(execute_node(state, {}))
    assert result["diagram"]["items"]
    for item in result["diagram"]["items"]:
        desc = (item.get("description") or "").strip()
        assert desc
        assert _NUMERIC_RANGE.search(desc)
        assert has_capacity_clause(desc)


_LETTER_BRIEF = {
    "title": "Single fortified VM stack",
    "summary": "One VM behind pfSense on Starlink for the cellar",
    "placement": "on-prem",
    "scale": "4 concurrent cellar hands, 60 samples/min, 42000 bottles",
    "tradeoffs": ["Single host is the failure domain"],
    "zones": ["Perimeter", "App", "Data"],
}
_REPLACE_THREAD = [
    {"role": "user", "content": "please suggest another architecture"},
    {
        "role": "assistant",
        "content": "1. Update this board\n2. Replace with a new design",
    },
    {"role": "user", "content": "Use option 2: Replace with a new design"},
    {
        "role": "assistant",
        "content": "Pick a design:\n1. Single fortified VM stack\n2. Three-tier\n3. Proxmox",
    },
    {"role": "user", "content": "Use option 1: Single fortified VM stack"},
    {
        "role": "assistant",
        "content": "Here is what I would change — send another message to adjust, or confirm to draw.",
    },
    {"role": "user", "content": "looks good"},
]
_FORTIFIED_TODOS = [
    {"id": "1", "title": "Add Starlink modem at -10,6", "status": "pending"},
    {"id": "2", "title": "Add pfSense firewall VM at -8,4", "status": "pending"},
    {"id": "3", "title": "Add nginx reverse proxy at -6,4", "status": "pending"},
    {"id": "4", "title": "Add App VM single-node at -4,2", "status": "pending"},
    {"id": "5", "title": "Add Redis cache at -2,3", "status": "pending"},
    {"id": "6", "title": "Add Postgres primary at 2,-2", "status": "pending"},
    {"id": "7", "title": "Connect Starlink to pfSense", "status": "pending"},
]
_THREE_ADD_ONE_CONNECT = [
    {"id": "1", "title": "Add Nginx at -8,4", "status": "pending"},
    {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
    {"id": "3", "title": "Add App VM single-node at -4,2", "status": "pending"},
    {"id": "4", "title": "Connect Nginx to App Server", "status": "pending"},
]
_SURGICAL_TWO = [
    {"id": "1", "title": "Add Raspberry Pi Vineyard Gateway at 8,4", "status": "pending"},
    {"id": "2", "title": "Add Mosquitto MQTT Broker at 8,0", "status": "pending"},
]


def _filled_ha() -> dict:
    model = empty_model()
    model, _ = add_item(model, "HAProxy", "server", "edge", -8, 4)
    model, _ = add_item(model, "App VM A", "server", "app", -4, 0)
    model, _ = add_item(model, "App VM B", "server", "app", 0, 0)
    model, _ = add_item(model, "Postgres Primary", "database", "store", 6, -4)
    model, _ = add_item(model, "Redis", "server", "In-memory cache in front of the primary store.", 2, -4)
    model, _ = add_item(model, "Raspberry Pi Vineyard Gateway", "server", "gw", 8, 4)
    return model


def test_initial_state_plan_gate_after_replace_sets_replace_approved() -> None:
    from app.graph import _initial_state
    from app.nodes.common import plan_approval_options, plan_replaces_board

    model = _filled_ha()
    gate = plan_approval_options(_FORTIFIED_TODOS)
    assert plan_replaces_board(_FORTIFIED_TODOS, model) is False
    state = _initial_state(_REPLACE_THREAD, model, choice=1, options=gate, brief=_LETTER_BRIEF)
    assert state["plan_approved"] is True
    assert state["replace_approved"] is True


def test_start_diagram_wipes_when_replace_pending_in_thread() -> None:
    model = _filled_ha()
    prior = {item["id"] for item in model["items"]}
    state: BoardState = {
        "messages": _REPLACE_THREAD,
        "diagram": model,
        "todos": _FORTIFIED_TODOS,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
        "plan_approved": True,
        "brief": _LETTER_BRIEF,
    }
    start, wiped = start_diagram_for_execute(state)
    assert wiped is True
    assert not (start.get("items") or [])
    assert prior


def test_replace_approved_execute_helper_ids_disjoint() -> None:
    model = _filled_ha()
    prior = {item["id"] for item in model["items"]}
    prior_names = {item["name"] for item in model["items"]}
    state: BoardState = {
        "messages": _REPLACE_THREAD,
        "diagram": model,
        "todos": _FORTIFIED_TODOS,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": True,
        "plan_approved": True,
        "brief": _LETTER_BRIEF,
    }
    start, wiped = start_diagram_for_execute(state)
    assert wiped is True
    assert not (start.get("items") or [])
    drawn = apply_plan_todos(start, _FORTIFIED_TODOS, brief=_LETTER_BRIEF)
    after_ids = {item["id"] for item in drawn["items"]}
    after_names = {item["name"] for item in drawn["items"]}
    assert prior.isdisjoint(after_ids)
    assert "HAProxy" not in after_names
    assert "App VM A" not in after_names
    assert "Raspberry Pi Vineyard Gateway" not in after_names
    assert "Starlink modem" in after_names
    assert "pfSense firewall VM" in after_names
    assert after_names <= prior_names | after_names
    _assert_specific_descriptions(drawn, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in drawn["items"]}
    assert len(set(by_name.values())) == len(by_name)
    starlink_role, starlink_cfg = split_role_and_config(by_name["Starlink modem"])
    pfsense_role, pfsense_cfg = split_role_and_config(by_name["pfSense firewall VM"])
    assert starlink_role
    assert pfsense_role
    assert starlink_cfg
    assert pfsense_cfg
    assert starlink_cfg != pfsense_cfg
    for name, desc in by_name.items():
        assert "plant-specific" not in desc.lower(), desc
        assert "in-memory cache in front of the primary store" not in desc.lower(), desc
        assert not re.match(r"(?i)^dedicated .+ capacity", desc.strip()), desc
        assert "4k users" not in desc.lower(), desc
        role, config = split_role_and_config(desc)
        assert role
        assert config
        assert "cellar" in desc.lower() or "sample" in desc.lower() or "bottle" in desc.lower()
        assert name.lower() not in {"haproxy"}


def test_three_add_single_vm_replace_wipes_despite_overlap(monkeypatch) -> None:
    from app.graph import _initial_state
    from app.nodes.common import plan_approval_options, plan_replaces_board

    model = _filled_ha()
    prior = {item["id"] for item in model["items"]}
    assert plan_replaces_board(_THREE_ADD_ONE_CONNECT, model) is False
    gate = plan_approval_options(_THREE_ADD_ONE_CONNECT)
    state = _initial_state(_REPLACE_THREAD, model, choice=1, options=gate, brief=_LETTER_BRIEF)
    assert state["replace_approved"] is True
    start, wiped = start_diagram_for_execute(state)
    assert wiped is True
    drawn = apply_plan_todos(start, _THREE_ADD_ONE_CONNECT, brief=_LETTER_BRIEF)
    assert prior.isdisjoint({item["id"] for item in drawn["items"]})
    names = {item["name"] for item in drawn["items"]}
    assert "HAProxy" not in names
    assert "Nginx" in names
    assert "App Server" in names

    session = BoardSession(model=model)

    class FakeInner:
        async def astream(self, init, **_kwargs):
            yield {"type": "values", "data": init}

    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.inner_graph", lambda: FakeInner())
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    assert prior.isdisjoint({item["id"] for item in result["diagram"]["items"]})
    assert "HAProxy" not in [item["name"] for item in result["diagram"]["items"]]


def test_surgical_two_add_keeps_prior_ids() -> None:
    model = _filled_ha()
    prior = {item["id"] for item in model["items"]}
    state: BoardState = {
        "messages": [
            {"role": "user", "content": "the electrician finally installed a raspberry pi"}
        ],
        "diagram": model,
        "todos": _SURGICAL_TWO,
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "replace_approved": False,
        "plan_approved": True,
        "brief": _LETTER_BRIEF,
    }
    start, wiped = start_diagram_for_execute(state)
    assert wiped is False
    drawn = apply_plan_todos(start, _SURGICAL_TWO, brief=_LETTER_BRIEF)
    after = {item["id"] for item in drawn["items"]}
    assert prior <= after
    names = {item["name"] for item in drawn["items"]}
    assert "HAProxy" in names
    assert "Raspberry Pi Vineyard Gateway" in names
    assert "Mosquitto MQTT Broker" in names


def test_generic_ban_list_is_whole_description() -> None:
    assert is_generic_description(
        "Starlink modem carries plant-specific Starlink modem work operators actually run.",
        "Starlink modem",
    )
    assert is_generic_description(
        "Dedicated App VM A capacity for 4 concurrent.",
        "App VM A",
    )
    assert is_generic_description(
        "In-memory cache in front of the primary store.",
        "Redis",
    )
    assert is_generic_description("Runs the site application on a dedicated VM.", "App VM A")
    assert is_generic_description("app", "App VM A")
    assert is_generic_description("edge", "HAProxy")
    assert is_generic_description("app. Sized for 4 concurrent.", "App VM A")
    assert is_generic_description("", "API")
    assert is_generic_description("A cloud service", "API")
    assert is_generic_description("server", "API")
    redis_role = role_description("Redis")
    assert "in-memory cache in front of the primary store" not in redis_role.lower()
    assert not is_generic_description(redis_role, "Redis")
    plant = role_description("Starlink modem")
    assert "plant-specific" not in plant.lower()
    assert not is_generic_description(plant, "Starlink modem")
    pfsense = role_description("pfSense firewall VM")
    assert plant != pfsense
    assert "plant-specific" not in pfsense.lower()


def test_update_rewrites_letter_scale_and_banned_copy() -> None:
    model = _filled_ha()
    ids = [item["id"] for item in model["items"]]
    next_model = apply_plan_todos(model, [], brief=_LETTER_BRIEF)
    assert [item["id"] for item in next_model["items"]] == ids
    _assert_specific_descriptions(next_model, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    assert len(set(by_name.values())) == len(by_name)
    for name, desc in by_name.items():
        assert "plant-specific" not in desc.lower(), desc
        assert "in-memory cache in front of the primary store" not in desc.lower(), desc
        assert "runs the site application on a dedicated vm" not in desc.lower(), desc
        assert not re.match(r"(?i)^dedicated .+ capacity for", desc.strip()), desc
        assert "4k users" not in desc.lower(), desc
        assert "cellar" in desc.lower() or "sample" in desc.lower() or "bottle" in desc.lower()
        role, config = split_role_and_config(desc)
        assert role
        assert config
        assert len(re.findall(r"[A-Za-z0-9]+", role)) >= 3, desc
        assert not re.match(r"(?i)^(app|edge|store|gw|cache)\.?$", role.strip()), desc


def test_execute_update_empty_todos_rewrites_letter_descriptions(monkeypatch) -> None:
    model = _filled_ha()
    prior = [item["id"] for item in model["items"]]
    session = BoardSession(model=model)
    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    state: BoardState = {
        "messages": [
            {"role": "user", "content": "please suggest another architecture"},
            {
                "role": "assistant",
                "content": "1. Update this board\n2. Replace with a new design",
            },
            {"role": "user", "content": "Use option 1: Update this board"},
        ],
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [
            {"id": "keep-surgical", "key": 1, "title": "Update this board"},
            {"id": "replace-board", "key": 2, "title": "Replace with a new design"},
        ],
        "replace_approved": False,
        "plan_approved": False,
        "intent": "update",
        "brief": _LETTER_BRIEF,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    assert [item["id"] for item in result["diagram"]["items"]] == prior
    _assert_specific_descriptions(result["diagram"], require_capacity=True)
    by_name = {item["name"]: item["description"] for item in result["diagram"]["items"]}
    assert "HAProxy" in by_name
    assert "in-memory cache in front of the primary store" not in by_name["Redis"].lower()


def test_with_capacity_clause_uses_letter_units_not_dedicated_only() -> None:
    role = "Load-balances incoming sessions onto the app pair."
    out = with_capacity_clause(role, "HAProxy", "4 concurrent cellar hands")
    assert out.startswith(role.rstrip("."))
    assert "dedicated haproxy capacity" not in out.lower()
    assert "4 concurrent cellar hands" in out.lower()
    dedicated = with_capacity_clause(
        "Runs the site application on a dedicated VM.",
        "App VM A",
        "4 concurrent cellar hands",
    )
    assert "dedicated app vm a capacity for 4 concurrent" not in dedicated.lower()
    assert "runs the site application on a dedicated vm" not in dedicated.lower()
    assert "4 concurrent" in dedicated.lower()
    assert not is_generic_description(dedicated, "App VM A")
    redis = with_capacity_clause(
        "In-memory cache in front of the primary store.",
        "Redis",
        "4 concurrent cellar hands",
    )
    assert "in-memory cache in front of the primary store" not in redis.lower()
    assert not is_generic_description(redis, "Redis")
    assert "4 concurrent" in redis.lower()


_KARASJOK_LETTER = (
    "Hi — this is Máret Labba from Čorgaš Ice Road Co-op in Karasjok. We run the "
    "winter crossing for about 1,200 reindeer across two corrals, and we have to keep "
    "ear-tag IDs plus veterinary PDFs for 6 years because Mattilsynet will actually "
    "show up with a clipboard. Last January the RFID guns dropped in a -32 C snap and "
    "we lost 90 minutes of tags; 47 animals had to be re-scanned by hand. Peak is maybe "
    "8 concurrent on the herder tablets when a buyer from Tana is placing a carcass "
    "order, plus 4 herders on the floor. Nothing like a consumer app.\n\n"
    "The corral LAN is a MikroTik that dies whenever Starlink blips (4–7 min over the "
    "fell). We already have a Synology DS220+ in the cabin and a Zebra GT800 for tags. "
    "Raspberry Pi MQTT should talk to 12 chute-gates. GDPR, Postgers, no kubernetess. "
    "Please sketch 3 options."
)
_KARASJOK_UPDATE_THREAD = [
    {"role": "user", "content": "hello"},
    {"role": "assistant", "content": "Hello. I can help design or edit the architecture on this board."},
    {"role": "user", "content": _KARASJOK_LETTER},
    {
        "role": "assistant",
        "content": "Pick a design:\n1. Single VM in the datacenter\n2. HA pair of VMs\n3. Bare-metal app plus Postgres",
    },
    {"role": "user", "content": "Use option 2: HA pair of VMs"},
    {
        "role": "assistant",
        "content": "Here is what I would change — send another message to adjust, or confirm to draw.",
    },
    {"role": "user", "content": "looks good"},
    {"role": "assistant", "content": "Kept HA pair of VMs."},
    {
        "role": "user",
        "content": (
            "the electrician finally installed a raspberry pi vineyard gateway and a "
            "mosquitto MQTT broker on the corral LAN so the 12 chute-gate sensors still "
            "report through a Starlink blip. please add them. keep every other box. don't wipe."
        ),
    },
    {"role": "user", "content": "go ahead"},
    {"role": "assistant", "content": "Kept HA pair of VMs."},
    {"role": "user", "content": "please suggest another architecture"},
    {
        "role": "assistant",
        "content": "Keep this board or replace it?\n1. Update this board\n2. Replace with a new design",
    },
    {"role": "user", "content": "Use option 1: Update this board"},
]
_KARASJOK_REPLACE_THREAD = _KARASJOK_UPDATE_THREAD[:-1] + [
    {"role": "user", "content": "redraw the whole board from scratch"},
    {
        "role": "assistant",
        "content": "Keep this board or replace it?\n1. Update this board\n2. Replace with a new design",
    },
    {"role": "user", "content": "Use option 2: Replace with a new design"},
    {
        "role": "assistant",
        "content": "Pick a design:\n1. Single VM in the datacenter\n2. HA pair of VMs\n3. Bare-metal",
    },
    {"role": "user", "content": "Use option 1: Single VM in the datacenter"},
    {
        "role": "assistant",
        "content": "Here is what I would change — send another message to adjust, or confirm to draw.",
    },
    {"role": "user", "content": "looks good"},
]
_TITLE_ONLY_BRIEF = {
    "title": "HA pair of VMs",
    "summary": "Two app VMs behind HAProxy",
    "placement": "on-prem",
    "scale": "",
    "tradeoffs": ["HA"],
    "zones": ["Perimeter", "App", "Data"],
}


def _live_fixed_size_board() -> dict:
    model = empty_model()
    model, _ = add_item(
        model,
        "HAProxy",
        "server",
        "TCP/HTTP load balancer distributing traffic across the two application VMs, fixed size.",
        -8,
        4,
    )
    model, _ = add_item(
        model,
        "App VM A",
        "server",
        "Application VM A handling user requests behind HAProxy, part of the HA pair.",
        -4,
        0,
    )
    model, _ = add_item(
        model,
        "App VM B",
        "server",
        "Application VM B handling user requests behind HAProxy, part of the HA pair, fixed size.",
        0,
        0,
    )
    model, _ = add_item(
        model,
        "Postgres Primary",
        "database",
        "Primary PostgreSQL database serving reads and writes for the application, fixed size.",
        6,
        -4,
    )
    model, _ = add_item(
        model,
        "Raspberry Pi Vineyard Gateway",
        "server",
        "Edge gateway on the corral LAN that aggregates telemetry from the 12 chute-gate sensors and forwards it upstream, fixed size.",
        8,
        4,
    )
    return model


def _letter_numbers_in(text: str) -> None:
    blob = (text or "").lower()
    assert "8" in blob and "concurrent" in blob, text
    assert "fixed size" not in blob, text
    assert "4k users" not in blob, text


def test_infer_scale_from_letter_numbers() -> None:
    from app.nodes.common import infer_scale, infer_scale_from_thread

    scale = infer_scale(_KARASJOK_LETTER).lower()
    assert "8" in scale
    assert "concurrent" in scale
    assert "90 minutes" not in scale
    thread = infer_scale_from_thread(_KARASJOK_REPLACE_THREAD).lower()
    assert "8" in thread
    assert "concurrent" in thread


def test_fixed_size_without_letter_number_is_missing_capacity() -> None:
    haproxy = (
        "TCP/HTTP load balancer distributing traffic across the two application VMs, "
        "fixed size."
    )
    pi = (
        "Edge gateway on the corral LAN that aggregates telemetry from the 12 "
        "chute-gate sensors and forwards it upstream, fixed size."
    )
    assert has_capacity_clause(haproxy) is False
    assert is_generic_description(haproxy, "HAProxy") is False
    from app.nodes.common import covers_letter_scale

    assert covers_letter_scale(haproxy, "8 concurrent") is False
    assert covers_letter_scale(pi, "8 concurrent") is False
    assert covers_letter_scale(pi + " Sized for 8 concurrent.", "8 concurrent") is True


def test_update_rewrites_fixed_size_copy_from_letter_in_thread() -> None:
    model = _live_fixed_size_board()
    ids = [item["id"] for item in model["items"]]
    next_model = apply_plan_todos(
        model,
        [],
        brief=_TITLE_ONLY_BRIEF,
        messages=_KARASJOK_UPDATE_THREAD,
    )
    assert [item["id"] for item in next_model["items"]] == ids
    _assert_specific_descriptions(next_model, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    assert len(set(by_name.values())) == len(by_name)
    for name, desc in by_name.items():
        _letter_numbers_in(desc)
        assert "plant-specific" not in desc.lower(), name
        role, config = split_role_and_config(desc)
        assert role, desc
        assert config, desc


def test_execute_update_empty_brief_scale_rewrites_from_letter(monkeypatch) -> None:
    model = _live_fixed_size_board()
    prior = [item["id"] for item in model["items"]]
    session = BoardSession(model=model)
    monkeypatch.setattr("app.nodes.execute.emit", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.execute.emit_todos", lambda *_a, **_k: None)
    state: BoardState = {
        "messages": _KARASJOK_UPDATE_THREAD,
        "diagram": model,
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": 1,
        "options": [
            {"id": "keep-surgical", "key": 1, "title": "Update this board"},
            {"id": "replace-board", "key": 2, "title": "Replace with a new design"},
        ],
        "replace_approved": False,
        "plan_approved": False,
        "intent": "update",
        "brief": _TITLE_ONLY_BRIEF,
    }
    token = set_board(session)
    try:
        result = asyncio.run(execute_node(state, {"configurable": {"board": session}}))
    finally:
        reset_board(token)
    assert [item["id"] for item in result["diagram"]["items"]] == prior
    by_name = {item["name"]: item["description"] for item in result["diagram"]["items"]}
    for desc in by_name.values():
        _letter_numbers_in(desc)
    brief = result.get("brief") or {}
    assert "8" in str(brief.get("scale") or "")
    assert "concurrent" in str(brief.get("scale") or "").lower()


def test_replace_draw_uses_letter_capacity_after_redraw() -> None:
    from app.nodes.execute import _brief_for_rewrite

    filled = _brief_for_rewrite(
        {
            "title": "Single VM in the datacenter",
            "summary": "One VM runs nginx, the app, and Postgres",
            "placement": "on-prem",
            "scale": "",
            "tradeoffs": [],
            "zones": ["Public", "App", "Data"],
        },
        _KARASJOK_REPLACE_THREAD,
    )
    assert filled is not None
    assert "8" in str(filled.get("scale") or "")
    assert "concurrent" in str(filled.get("scale") or "").lower()
    wiped = empty_model()
    drawn = apply_plan_todos(
        wiped,
        [
            {"id": "1", "title": "Add Nginx at -8,4", "status": "pending"},
            {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,-4", "status": "pending"},
            {"id": "4", "title": "Connect Nginx to App Server", "status": "pending"},
            {"id": "5", "title": "Connect App Server to Postgres", "status": "pending"},
        ],
        brief={
            "title": "Single VM in the datacenter",
            "summary": "One VM runs nginx, the app, and Postgres",
            "placement": "on-prem",
            "scale": "",
            "tradeoffs": [],
            "zones": ["Public", "App", "Data"],
        },
        messages=_KARASJOK_REPLACE_THREAD,
    )
    names = {item["name"] for item in drawn["items"]}
    assert names == {"Nginx", "App Server", "Postgres"}
    by_name = {item["name"]: item["description"] for item in drawn["items"]}
    assert len(set(by_name.values())) == 3
    for name, desc in by_name.items():
        _letter_numbers_in(desc)
        assert "plant-specific" not in desc.lower(), name
        assert not is_generic_description(desc, name)
        role, config = split_role_and_config(desc)
        assert role, desc
        assert config, desc


def test_brief_for_rewrite_prefers_letter_over_fixed_size_scale() -> None:
    from app.nodes.execute import _brief_for_rewrite

    filled = _brief_for_rewrite(
        {**_TITLE_ONLY_BRIEF, "scale": "fixed size"},
        _KARASJOK_UPDATE_THREAD,
    )
    assert filled is not None
    scale = str(filled.get("scale") or "").lower()
    assert "8" in scale
    assert "concurrent" in scale
    assert scale != "fixed size"


_GJIROKASTER_LETTER = (
    "Hi — I'm Liridona Berisha from the Ura e Gurit olive mill in Gjirokastër. "
    "We press about 18,000 litres of oil in five weeks and keep lot sheets plus "
    "temperature PDFs for 7 years because AKU inspectors actually show up with a "
    "clipboard. Last October the mill-floor logger dropped for 11 hours during a "
    "9-minute Starlink blip and we lost a 1,400 L Koronëiki tank. Peak is maybe "
    "6 concurrent mill hands on the floor plus 3 clerks on the office tablets, "
    "and the probes run about 28 samples/min. Nothing like a consumer app.\n\n"
    "The mill LAN is a MikroTik that dies whenever Starlink blips (4–7 min over "
    "the Mali i Gjerë). We already have a Synology DS220+ in the stone cellar and "
    "a Zebra ZD420 for lot labels. Raspberry Pi MQTT should talk to 11 tank probes. "
    "GDPR, Postgers, no kubernetess. Please sketch 3 options."
)
_GJIROKASTER_UPDATE_THREAD = [
    {"role": "user", "content": "hello"},
    {
        "role": "assistant",
        "content": "Hello. I can help design or edit the architecture on this board.",
    },
    {"role": "user", "content": _GJIROKASTER_LETTER},
    {
        "role": "assistant",
        "content": "Pick a design:\n1. Single VM in the datacenter\n2. HA pair of VMs\n3. Bare-metal app plus Postgres",
    },
    {"role": "user", "content": "Use option 2: HA pair of VMs"},
    {
        "role": "assistant",
        "content": "Here is what I would change — send another message to adjust, or confirm to draw.",
    },
    {"role": "user", "content": "looks good"},
    {"role": "assistant", "content": "Kept HA pair of VMs."},
    {
        "role": "user",
        "content": (
            "the electrician finally installed a raspberry pi vineyard gateway and a "
            "mosquitto MQTT broker on the mill LAN so the 11 tank probes still "
            "report through a Starlink blip. please add them. keep every other box. don't wipe."
        ),
    },
    {"role": "user", "content": "go ahead"},
    {"role": "assistant", "content": "Kept HA pair of VMs."},
    {"role": "user", "content": "please suggest another architecture"},
    {
        "role": "assistant",
        "content": "Keep this board or replace it?\n1. Update this board\n2. Replace with a new design",
    },
    {"role": "user", "content": "Use option 1: Update this board"},
]
_GJIROKASTER_REPLACE_THREAD = _GJIROKASTER_UPDATE_THREAD[:-1] + [
    {"role": "user", "content": "redraw the whole board from scratch"},
    {
        "role": "assistant",
        "content": "Keep this board or replace it?\n1. Update this board\n2. Replace with a new design",
    },
    {"role": "user", "content": "Use option 2: Replace with a new design"},
    {
        "role": "assistant",
        "content": "Pick a design:\n1. Single VM in the datacenter\n2. HA pair of VMs\n3. Bare-metal",
    },
    {"role": "user", "content": "Use option 1: Single VM in the datacenter"},
    {
        "role": "assistant",
        "content": "Here is what I would change — send another message to adjust, or confirm to draw.",
    },
    {"role": "user", "content": "looks good"},
]


def _gjirokaster_numbers_in(text: str) -> None:
    blob = (text or "").lower()
    letter = ("6" in blob and "concurrent" in blob) or (
        "28" in blob and "sample" in blob
    )
    assert letter, text
    assert "fixed size" not in blob, text
    assert "4k users" not in blob, text
    assert "plant-specific" not in blob, text


def test_infer_scale_from_gjirokaster_letter() -> None:
    from app.nodes.common import infer_scale, infer_scale_from_thread

    scale = infer_scale(_GJIROKASTER_LETTER).lower()
    assert "6" in scale
    assert "concurrent" in scale
    assert "mill hand" in scale
    assert "11 hours" not in scale
    thread = infer_scale_from_thread(_GJIROKASTER_REPLACE_THREAD).lower()
    assert "6" in thread
    assert "concurrent" in thread


def test_update_rewrites_gjirokaster_letter_scale() -> None:
    model = _live_fixed_size_board()
    ids = [item["id"] for item in model["items"]]
    next_model = apply_plan_todos(
        model,
        [],
        brief=_TITLE_ONLY_BRIEF,
        messages=_GJIROKASTER_UPDATE_THREAD,
    )
    assert [item["id"] for item in next_model["items"]] == ids
    _assert_specific_descriptions(next_model, require_capacity=True)
    by_name = {item["name"]: item["description"] for item in next_model["items"]}
    assert len(set(by_name.values())) == len(by_name)
    for desc in by_name.values():
        _gjirokaster_numbers_in(desc)
        role, config = split_role_and_config(desc)
        assert role, desc
        assert config, desc


def test_replace_draw_uses_gjirokaster_letter_capacity() -> None:
    from app.nodes.execute import _brief_for_rewrite

    filled = _brief_for_rewrite(
        {
            "title": "Single VM in the datacenter",
            "summary": "One VM runs nginx, the app, and Postgres",
            "placement": "on-prem",
            "scale": "",
            "tradeoffs": [],
            "zones": ["Public", "App", "Data"],
        },
        _GJIROKASTER_REPLACE_THREAD,
    )
    assert filled is not None
    assert "6" in str(filled.get("scale") or "")
    assert "concurrent" in str(filled.get("scale") or "").lower()
    wiped = empty_model()
    drawn = apply_plan_todos(
        wiped,
        [
            {"id": "1", "title": "Add Nginx at -8,4", "status": "pending"},
            {"id": "2", "title": "Add App Server at 0,0", "status": "pending"},
            {"id": "3", "title": "Add Postgres at 6,-4", "status": "pending"},
            {"id": "4", "title": "Connect Nginx to App Server", "status": "pending"},
            {"id": "5", "title": "Connect App Server to Postgres", "status": "pending"},
        ],
        brief={
            "title": "Single VM in the datacenter",
            "summary": "One VM runs nginx, the app, and Postgres",
            "placement": "on-prem",
            "scale": "",
            "tradeoffs": [],
            "zones": ["Public", "App", "Data"],
        },
        messages=_GJIROKASTER_REPLACE_THREAD,
    )
    names = {item["name"] for item in drawn["items"]}
    assert names == {"Nginx", "App Server", "Postgres"}
    by_name = {item["name"]: item["description"] for item in drawn["items"]}
    assert len(set(by_name.values())) == 3
    for name, desc in by_name.items():
        _gjirokaster_numbers_in(desc)
        assert not is_generic_description(desc, name)
        role, config = split_role_and_config(desc)
        assert role, desc
        assert config, desc
