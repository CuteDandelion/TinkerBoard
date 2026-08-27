import re

from langgraph.prebuilt.tool_node import ToolRuntime
from langgraph.types import Command

from app.agent import (
    BoardSession,
    add_item,
    add_rectangle,
    connect,
    replace_diagram,
    search_icons,
    search_web,
)
from app.diagram import empty_model
from app.nodes.common import has_capacity_clause, replace_approval_options


def test_add_item_tool_mutates_request_scoped_board() -> None:
    session = BoardSession(model=empty_model())
    runtime = ToolRuntime(
        state={"messages": [], "diagram": session.model},
        tool_call_id="call-1",
        config={"configurable": {"board": session}},
        context=None,
        store=None,
        stream_writer=lambda _payload: None,
        tools=[],
    )
    result = add_item.func(
        name="Probe",
        icon="server",
        x=0,
        y=0,
        description="Probe node for tests",
        runtime=runtime,
    )
    assert isinstance(result, Command)
    names = [item["name"] for item in session.model["items"]]
    assert names == ["Probe"]
    assert result.update["diagram"]["items"][0]["name"] == "Probe"


def _runtime(session: BoardSession, writer=None, *, state: dict | None = None) -> ToolRuntime:
    payload = {"messages": [], "diagram": session.model}
    if state:
        payload.update(state)
    return ToolRuntime(
        state=payload,
        tool_call_id="call-1",
        config={"configurable": {"board": session}},
        context=None,
        store=None,
        stream_writer=writer or (lambda _payload: None),
        tools=[],
    )


def _zone_compact() -> dict:
    return {
        "t": "Flat",
        "i": [["Web App", "web", ""], ["API", "api", ""]],
        "v": [[[0, -6, 0], [1, 0, 0]], [[0, 1]]],
        "r": [[-8, -2, 0, 4, "color1"], [0, -6, 8, 0, "color4"]],
        "b": [[-8, 4, "Public edge"], [0, -6, "Data"]],
    }


def test_replace_diagram_accepts_flattened_compact() -> None:
    session = BoardSession(model=empty_model())
    result = replace_diagram.func(
        diagram=_zone_compact(),
        runtime=_runtime(session),
    )
    assert isinstance(result, Command)
    assert [item["name"] for item in session.model["items"]] == ["Web App", "API"]
    assert len(session.model["views"][0]["connectors"]) == 1
    assert len(session.model["views"][0]["rectangles"]) >= 2


def test_add_rectangle_tool_has_no_title() -> None:
    session = BoardSession(model=empty_model())
    result = add_rectangle.func(
        from_x=-8,
        from_y=-2,
        to_x=0,
        to_y=6,
        color="color1",
        label="Public edge",
        runtime=_runtime(session),
    )
    assert isinstance(result, Command)
    rect = session.model["views"][0]["rectangles"][0]
    assert "title" not in rect
    assert rect["from"] == {"x": -8, "y": -2}
    assert session.model["views"][0]["textBoxes"][0]["content"] == "Public edge"


def test_replace_diagram_fail_is_user_facing() -> None:
    session = BoardSession(model=empty_model())
    events: list[dict] = []
    result = replace_diagram.func(
        diagram={"t": "x", "i": [0, 1], "v": [], "_": {"f": "compact"}},
        runtime=_runtime(session, events.append),
    )
    assert isinstance(result, Command)
    content = result.update["messages"][0].content
    assert "int" not in content
    assert "subscriptable" not in content
    assert content == "could not apply that diagram"
    summaries = [event.get("summary") for event in events if event.get("event") == "tool"]
    assert summaries == ["could not apply that diagram"]


def test_mutating_tools_emit_diagram_after_each_change() -> None:
    session = BoardSession(model=empty_model())
    events: list[dict] = []
    runtime = _runtime(session, events.append)
    add_item.func(
        name="Web App",
        icon="server",
        x=-4,
        y=0,
        description="Serves the UI",
        runtime=runtime,
    )
    add_item.func(
        name="API",
        icon="server",
        x=0,
        y=0,
        description="Application API",
        runtime=_runtime(session, events.append),
    )
    connect.func(from_name="Web App", to_name="API", runtime=_runtime(session, events.append))
    diagrams = [event["diagram"] for event in events if event.get("event") == "diagram"]
    assert len(diagrams) >= 2
    counts = [
        (
            len(diagram.get("items") or []),
            len((diagram.get("views") or [{}])[0].get("connectors") or []),
        )
        for diagram in diagrams
    ]
    growing = [
        1
        for prev, nxt in zip(counts, counts[1:])
        if nxt[0] > prev[0] or nxt[1] > prev[1]
    ]
    assert len(growing) >= 2
    assert counts[-1][0] == 2
    assert counts[-1][1] >= 1


def test_replace_diagram_refuses_existing_architecture() -> None:
    session = BoardSession(model=empty_model())
    add_item.func(
        name="Web App",
        icon="server",
        x=0,
        y=0,
        description="Serves the UI",
        runtime=_runtime(session),
    )
    events: list[dict] = []
    result = replace_diagram.func(diagram=_zone_compact(), runtime=_runtime(session, events.append))
    assert isinstance(result, Command)
    assert [item["name"] for item in session.model["items"]] == ["Web App"]
    content = result.update["messages"][0].content
    assert "kept existing board" in content
    assert not any(event.get("event") == "diagram" for event in events)


def test_add_item_empty_description_fails_closed() -> None:
    session = BoardSession(model=empty_model())
    events: list[dict] = []
    result = add_item.func(
        name="API",
        icon="server",
        x=0,
        y=0,
        description="  ",
        runtime=_runtime(session, events.append),
    )
    assert isinstance(result, Command)
    assert session.model["items"] == []
    assert result.update["messages"][0].content == "description is required"
    assert not any(event.get("event") == "diagram" for event in events)


def test_add_item_empty_description_fails_even_with_scale() -> None:
    session = BoardSession(model=empty_model())
    result = add_item.func(
        name="API",
        icon="server",
        x=0,
        y=0,
        description="  ",
        runtime=_runtime(
            session,
            state={
                "brief": {
                    "title": "Containers on ECS",
                    "scale": "50k users",
                    "summary": "ALB + ECS + RDS",
                    "placement": "aws",
                    "tradeoffs": [],
                    "zones": [],
                }
            },
        ),
    )
    assert isinstance(result, Command)
    assert session.model["items"] == []
    assert result.update["messages"][0].content == "description is required"


def test_add_item_appends_capacity_when_brief_has_scale() -> None:
    session = BoardSession(model=empty_model())
    result = add_item.func(
        name="API",
        icon="server",
        x=0,
        y=0,
        description="Public JSON API",
        runtime=_runtime(
            session,
            state={
                "brief": {
                    "title": "Containers on ECS",
                    "scale": "50k users",
                    "summary": "ALB + ECS + RDS",
                    "placement": "aws",
                    "tradeoffs": [],
                    "zones": [],
                }
            },
        ),
    )
    assert isinstance(result, Command)
    desc = session.model["items"][0]["description"]
    assert "Public JSON API" in desc
    assert re.search(r"\d", desc)
    assert has_capacity_clause(desc)
    assert "500" in desc or "50k" in desc


def test_add_item_keeps_existing_capacity_clause() -> None:
    session = BoardSession(model=empty_model())
    original = "Public JSON API. Autoscale 100–2000 RPS behind the ALB."
    add_item.func(
        name="API",
        icon="server",
        x=0,
        y=0,
        description=original,
        runtime=_runtime(
            session,
            state={
                "brief": {
                    "title": "Containers on ECS",
                    "scale": "50k users",
                    "summary": "ALB + ECS + RDS",
                    "placement": "aws",
                    "tradeoffs": [],
                    "zones": [],
                }
            },
        ),
    )
    assert session.model["items"][0]["description"] == original


def test_add_item_docstring_mentions_capacity() -> None:
    doc = (getattr(add_item, "description", None) or add_item.__doc__ or "").lower()
    assert "description" in doc
    assert "capacity" in doc or "rps" in doc


def test_replace_diagram_refuses_from_scratch_until_approved() -> None:
    session = BoardSession(model=empty_model())
    add_item.func(
        name="Web App",
        icon="server",
        x=0,
        y=0,
        description="Serves the UI",
        runtime=_runtime(session),
    )
    events: list[dict] = []
    runtime = _runtime(
        session,
        events.append,
        state={
            "messages": [{"role": "user", "content": "redraw the whole board from scratch"}],
            "choice": None,
        },
    )
    result = replace_diagram.func(diagram=_zone_compact(), runtime=runtime)
    assert isinstance(result, Command)
    assert [item["name"] for item in session.model["items"]] == ["Web App"]
    assert "kept existing board" in result.update["messages"][0].content
    assert not any(event.get("event") == "diagram" for event in events)
    choice_events = [event for event in events if event.get("event") == "choices"]
    assert choice_events
    titles = [option["title"] for option in choice_events[0]["options"]]
    assert titles == [option["title"] for option in replace_approval_options()]


def test_replace_diagram_applies_after_replace_choice() -> None:
    session = BoardSession(model=empty_model())
    add_item.func(
        name="Web App",
        icon="server",
        x=0,
        y=0,
        description="Serves the UI",
        runtime=_runtime(session),
    )
    runtime = _runtime(
        session,
        state={
            "messages": [{"role": "user", "content": "redraw the whole board from scratch"}],
            "choice": 2,
        },
    )
    result = replace_diagram.func(diagram=_zone_compact(), runtime=runtime)
    assert isinstance(result, Command)
    assert [item["name"] for item in session.model["items"]] == ["Web App", "API"]


def test_replace_diagram_refuses_after_design_choice() -> None:
    session = BoardSession(model=empty_model())
    runtime = _runtime(
        session,
        state={
            "messages": [{"role": "user", "content": "What's the best architecture on AWS?"}],
            "choice": 2,
        },
    )
    result = replace_diagram.func(diagram=_zone_compact(), runtime=runtime)
    assert isinstance(result, Command)
    assert session.model["items"] == []
    assert "add_item" in result.update["messages"][0].content


def test_replace_diagram_refuses_empty_without_zones() -> None:
    session = BoardSession(model=empty_model())
    result = replace_diagram.func(
        diagram={
            "t": "Flat",
            "i": [["Web App", "web", ""], ["API", "api", ""]],
            "v": [[[0, -6, 0], [1, 0, 0]], [[0, 1]]],
        },
        runtime=_runtime(session),
    )
    assert isinstance(result, Command)
    assert session.model["items"] == []
    assert "add_item" in result.update["messages"][0].content


def test_search_web_lookup_returns_short_text_without_secrets(monkeypatch) -> None:
    import json

    from app.tools import MAX_SEARCH_CHARS, search_web_lookup

    payload = {
        "Heading": "Amazon ECS",
        "AbstractText": "Amazon ECS runs containers. " * 40,
        "AbstractURL": "https://aws.amazon.com/ecs/",
        "Answer": "",
        "RelatedTopics": [
            {"Text": "Fargate is serverless compute for containers."},
            {"Text": "OPENCODE_KEY=sk-or-this-must-not-leak-12345678"},
        ],
    }
    raw = json.dumps(payload).encode()

    class FakeResp:
        def read(self, _n: int | None = None) -> bytes:
            return raw

        def __enter__(self):
            return self

        def __exit__(self, *_a) -> bool:
            return False

    def fake_urlopen(req, timeout: float = 0):
        url = getattr(req, "full_url", str(req))
        assert "duckduckgo.com" in url
        assert "OPENCODE" not in url
        assert "sk-" not in url
        assert timeout > 0
        return FakeResp()

    monkeypatch.setattr("app.tools.urllib.request.urlopen", fake_urlopen)
    text = search_web_lookup("Amazon ECS Fargate")
    assert "Amazon ECS" in text
    assert "runs containers" in text
    assert len(text) <= MAX_SEARCH_CHARS
    assert "sk-or-this-must-not-leak" not in text
    assert "OPENCODE_KEY=sk-" not in text


def test_search_web_tool_does_not_mutate_board(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.tools.search_web_lookup",
        lambda _query: "Amazon ECS runs containers on Fargate.",
    )
    session = BoardSession(model=empty_model())
    add_item.func(
        name="Web App",
        icon="server",
        x=0,
        y=0,
        description="Serves the UI",
        runtime=_runtime(session),
    )
    events: list[dict] = []
    result = search_web.func(
        query="ECS Fargate",
        runtime=_runtime(session, events.append),
    )
    assert isinstance(result, Command)
    assert [item["name"] for item in session.model["items"]] == ["Web App"]
    assert result.update["messages"][0].content == "Amazon ECS runs containers on Fargate."
    assert "diagram" not in (result.update or {})
    assert not any(event.get("event") == "diagram" for event in events)


def test_search_icons_summary_includes_query_not_json() -> None:
    session = BoardSession(model=empty_model())
    events: list[dict] = []
    result = search_icons.func(query="alb", runtime=_runtime(session, events.append))
    assert isinstance(result, Command)
    tool = next(event for event in events if event.get("event") == "tool")
    summary = str(tool.get("summary") or "")
    assert tool["name"] == "search_icons"
    assert tool.get("query") == "alb"
    assert "alb" in summary.lower()
    assert summary.lower().startswith("searching icons for")
    assert not summary.lstrip().startswith("{")
    assert not summary.lstrip().startswith("[")
    content = result.update["messages"][0].content
    assert "tool_call_id" not in summary
    assert content != summary


def test_search_web_summary_includes_query_not_json(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.tools.search_web_lookup",
        lambda _query: "Amazon ECS runs containers on Fargate.",
    )
    session = BoardSession(model=empty_model())
    events: list[dict] = []
    result = search_web.func(
        query="ECS Fargate",
        runtime=_runtime(session, events.append),
    )
    assert isinstance(result, Command)
    tool = next(event for event in events if event.get("event") == "tool")
    summary = str(tool.get("summary") or "")
    assert tool["name"] == "search_web"
    assert tool.get("query") == "ECS Fargate"
    assert "ECS Fargate" in summary
    assert summary.lower().startswith("searching the web for")
    assert not summary.lstrip().startswith("{")
    assert not summary.lstrip().startswith("[")


def test_search_web_empty_query_is_fail_closed(monkeypatch) -> None:
    def boom(*_a, **_k):
        raise AssertionError("empty query must not HTTP GET")

    monkeypatch.setattr("app.tools.urllib.request.urlopen", boom)
    from app.tools import search_web_lookup

    assert search_web_lookup("   ") == "no search results"
