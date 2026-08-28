import ast
from pathlib import Path

from app.graph import after_qa, compile_graph
from app.state import MAX_CYCLES, BoardState

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
REQUIRED_NODES = {
    "plan",
    "propose",
    "clarify",
    "await_choice",
    "execute",
    "observe",
    "replan",
    "qa",
    "finish",
}
BANNED_NAMES = {"create_agent", "create_react_agent"}


def test_compiled_graph_node_names() -> None:
    nodes = set(compile_graph().nodes)
    assert nodes >= REQUIRED_NODES


def test_no_create_agent_in_harness() -> None:
    for path in APP_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    assert alias.name not in BANNED_NAMES, f"{path} imports {alias.name}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name not in BANNED_NAMES, f"{path} imports {alias.name}"
            elif isinstance(node, ast.Call):
                func = node.func
                name = getattr(func, "id", None) or getattr(func, "attr", None)
                assert name not in BANNED_NAMES, f"{path} calls {name}"


def test_only_execute_binds_tools() -> None:
    nodes = APP_ROOT / "nodes"
    for path in nodes.glob("*.py"):
        text = path.read_text()
        if path.name == "execute.py":
            assert "bind_tools" in text
        else:
            assert "bind_tools" not in text
            assert "ToolNode" not in text


def test_search_web_not_bound_on_propose_or_clarify() -> None:
    nodes = APP_ROOT / "nodes"
    for name in ("propose.py", "clarify.py"):
        text = (nodes / name).read_text()
        assert "bind_tools" not in text
        assert "search_web" not in text
        assert "ToolNode" not in text
        assert "TOOLS" not in text
    execute = (nodes / "execute.py").read_text()
    assert "search_web" in execute
    from app.tools import TOOLS

    names = [getattr(tool, "name", None) or getattr(tool, "__name__", "") for tool in TOOLS]
    assert "search_web" in names
    assert "search_icons" in names


def _qa_state(*, ok: bool, issues: list[str], cycle: int) -> BoardState:
    return {
        "messages": [],
        "diagram": {},
        "todos": [],
        "observation": "",
        "qa": {"ok": ok, "issues": issues},
        "cycle": cycle,
        "tool_calls_this_wave": 0,
    }


def test_after_qa_issues_under_cap_replan() -> None:
    assert after_qa(_qa_state(ok=False, issues=["stacked tiles"], cycle=0)) == "replan"
    assert after_qa(_qa_state(ok=False, issues=["missing connectors"], cycle=1)) == "replan"


def test_after_qa_ok_finishes() -> None:
    assert after_qa(_qa_state(ok=True, issues=[], cycle=0)) == "finish"


def test_after_qa_at_max_cycles_finishes() -> None:
    assert (
        after_qa(_qa_state(ok=False, issues=["stacked tiles"], cycle=MAX_CYCLES))
        == "finish"
    )


def test_qa_routes_conditionally_not_static_finish() -> None:
    text = (APP_ROOT / "graph.py").read_text()
    assert "after_qa" in text
    assert 'builder.add_edge("qa", "finish")' not in text


def test_custom_event_passes_tool_query() -> None:
    from app.graph import _custom_event

    event, data = _custom_event(
        {
            "event": "tool",
            "name": "search_icons",
            "summary": "Searching icons for alb",
            "query": "alb",
        }
    )
    assert event == "tool"
    assert data["name"] == "search_icons"
    assert data["query"] == "alb"
    assert data["summary"] == "Searching icons for alb"
    web_event, web_data = _custom_event(
        {
            "event": "tool",
            "name": "search_web",
            "summary": "Searching the web for ECS Fargate",
            "query": "ECS Fargate",
        }
    )
    assert web_event == "tool"
    assert web_data["query"] == "ECS Fargate"


def test_debug_payload_omits_unknown_and_sends_slices() -> None:
    from app.graph import _debug_payload

    payload = _debug_payload(
        history_tokens=4000,
        diagram_tokens=2000,
        brief_tokens=1000,
        options_tokens=None,
        thought_tokens=500,
        conversation_tokens=6400,
        usage=None,
        estimated=True,
    )
    blob = str(payload).lower()
    assert "unknown" not in blob
    assert "bytes" not in blob
    assert "nodes" not in payload
    assert "tools" not in payload
    assert "compact_soon" not in payload
    slices = payload["slices"]
    assert slices["history"]["tokens"] == 4000
    assert slices["diagram"]["tokens"] == 2000
    assert slices["brief"]["tokens"] == 1000
    assert slices["thought"]["tokens"] == 500
    assert slices["history"]["est"] is True
    assert "options" not in slices
    assert payload["conversation_tokens"] == 6400
    assert payload["conversation_window"] == 6400 / 128000
    percents = (
        slices["history"]["percent"]
        + slices["diagram"]["percent"]
        + slices["brief"]["percent"]
        + slices["thought"]["percent"]
    )
    assert percents == 100
    assert "tokens_in" not in payload
    assert "OPENCODE_KEY" not in str(payload)

    small = _debug_payload(
        system_tokens=80,
        history_tokens=100,
        diagram_tokens=900,
        usage={"prompt_tokens": 12, "completion_tokens": 3},
        estimated=False,
    )
    assert "compact_soon" not in small
    assert small["tokens_in"] == 12
    assert small["tokens_out"] == 3
    assert small["window"] == 12 / 128000
    assert small["slices"]["system"]["tokens"] == 80
    assert "est" not in small["slices"]["history"]
    assert "est" not in small["slices"]["system"]
    assert "unknown" not in str(small).lower()
    assert "bytes" not in str(small).lower()

    missing = _debug_payload(usage={"prompt_tokens": "unknown", "completion_tokens": "unknown"})
    assert missing == {}
    assert "unknown" not in str(missing)


def test_custom_event_passes_thought_and_trace() -> None:
    from app.graph import _custom_event

    event, data = _custom_event(
        {"event": "thought", "text": "Considering the board.", "call_count": 3}
    )
    assert event == "thought"
    assert data["text"] == "Considering the board."
    assert data["call_count"] == 3
    event, data = _custom_event(
        {
            "event": "trace",
            "name": "plan",
            "type": "chain",
            "parent": None,
            "status": "end",
            "started": 1,
            "ended": 2,
        }
    )
    assert event == "trace"
    assert data["name"] == "plan"
    assert data["type"] == "chain"
    assert "OPENCODE_KEY" not in str(data)
    event, data = _custom_event({"event": "error", "message": "Couldn't reach the agent."})
    assert event == "error"
    assert data["message"] == "Couldn't reach the agent."

    event, data = _custom_event(
        {
            "event": "diagnostic",
            "level": "warn",
            "source": "qa",
            "message": "wrong position API: expected 0,0; got 2,2",
        }
    )
    assert event == "diagnostic"
    assert data == {
        "level": "warn",
        "source": "qa",
        "message": "wrong position API: expected 0,0; got 2,2",
    }


def test_custom_event_passes_authoritative_coordinate_facts() -> None:
    from app.graph import _custom_event

    payload = {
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
    }

    assert _custom_event({"event": "facts", **payload}) == ("facts", payload)


def test_custom_event_validates_and_recomputes_coordinate_facts() -> None:
    from app.graph import _custom_event

    result = _custom_event(
        {
            "event": "facts",
            "title": "Authoritative coordinates",
            "coordinates": [
                {
                    "name": "invalid",
                    "approved": {"x": "3", "y": 0},
                    "actual": {"x": 3, "y": 0},
                    "match": True,
                },
                {
                    "name": "Lambda",
                    "approved": {"x": 3, "y": 0},
                    "actual": {"x": 3, "y": 0},
                    "match": False,
                },
            ],
        }
    )

    assert result == (
        "facts",
        {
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
        },
    )


def test_trace_handler_nests_llm_under_graph_node(monkeypatch) -> None:
    captured: list[dict] = []
    monkeypatch.setattr("app.nodes.common.emit", lambda payload: captured.append(payload))
    from app.graph import _trace_callbacks

    handlers = _trace_callbacks()
    board = [handler for handler in handlers if handler.__class__.__name__ == "BoardTraceHandler"]
    assert board
    handler = board[-1]
    handler.on_chain_start({}, {}, run_id="plan-run", name="plan")
    handler.on_chat_model_start({}, [], run_id="llm-run", parent_run_id="plan-run", name="llm")
    handler.on_llm_end({}, run_id="llm-run")
    handler.on_chain_end({}, run_id="plan-run")
    traces = [
        (item.get("name"), item.get("type"), item.get("parent"), item.get("status"))
        for item in captured
        if item.get("event") == "trace"
    ]
    assert ("llm", "llm", "plan", "end") in traces
    assert ("plan", "chain", None, "end") in traces
    assert "unknown" not in str(captured).lower()
    assert "OPENCODE_KEY" not in str(captured)
    assert "compact_soon" not in str(captured)


def test_stream_chat_attaches_callbacks_or_flat_trace(monkeypatch) -> None:
    import asyncio

    from app.graph import stream_chat

    captured: dict[str, object] = {}

    class FakeGraph:
        async def astream(self, _state, config=None, **_kwargs):
            captured["config"] = config
            yield "updates", {"plan": {"todos": []}}
            yield "custom", {
                "event": "trace",
                "name": "plan",
                "type": "chain",
                "parent": None,
                "status": "end",
                "started": 1,
                "ended": 2,
            }

    monkeypatch.setattr("app.graph.get_graph", lambda: FakeGraph())

    async def fake_intent(*_a, **_k):
        return "chitchat"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)

    async def collect():
        events = []
        async for item in stream_chat(
            [{"role": "user", "content": "hello"}],
            None,
        ):
            events.append(item)
        return events

    events = asyncio.run(collect())
    config = captured.get("config") or {}
    traces = [item for item in events if item[0] == "trace"]
    assert traces
    assert "unknown" not in str(events).lower()
    assert "OPENCODE_KEY" not in str(events)
    assert "compact_soon" not in str(events)
    if isinstance(config, dict):
        callbacks = config.get("callbacks")
        assert callbacks is None or isinstance(callbacks, list)


def test_stream_chat_does_not_run_eval_metrics() -> None:
    text = (APP_ROOT / "graph.py").read_text()
    assert "TaskCompletionMetric" not in text
    assert "evals_iterator" not in text
    assert "evaluate(" not in text
    assert "CallbackHandler(metrics=None)" in text


def test_stream_chat_debug_includes_usage_and_compact_mix(monkeypatch) -> None:
    import asyncio

    from langchain.messages import AIMessage

    from app.diagram import coerce_diagram, to_compact
    from app.graph import stream_chat
    from app.llm import estimate_tokens
    from app.nodes.common import go_messages

    class FakeGraph:
        async def astream(self, _state, config=None, **_kwargs):
            msg = AIMessage(
                content="Hello.",
                usage_metadata={
                    "input_tokens": 40,
                    "output_tokens": 8,
                    "total_tokens": 48,
                },
            )
            yield "updates", {"finish": {"messages": [msg]}}

    monkeypatch.setattr("app.graph.get_graph", lambda: FakeGraph())

    async def fake_intent(*_a, **_k):
        return "chitchat"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)
    diagram = {
        "t": "photo",
        "i": [["ALB", "network", "edge " * 800]],
        "v": [[[0, 0, 0]], []],
        "_": {"f": "compact", "v": "1.0"},
    }
    history = [
        {"role": "user", "content": "hello"},
        {"role": "tool", "content": "TOOLROW" * 200},
    ]

    async def collect():
        events = []
        async for item in stream_chat(history, diagram):
            events.append(item)
        return events

    events = asyncio.run(collect())
    debugs = [item[1] for item in events if item[0] == "debug"]
    assert debugs
    last = debugs[-1]
    assert last["tokens_in"] == 40
    assert last["tokens_out"] == 8
    assert last["window"] == 40 / 128000
    assert last["call_count"] == 1
    assert last["run_tokens_in"] == 40
    assert last["run_tokens_out"] == 8
    assert last["peak_tokens_in"] == 40
    assert last["slices"]["history"]["est"] is True
    model = coerce_diagram(diagram)
    compact_tokens = estimate_tokens(to_compact(model))
    assert last["slices"]["diagram"]["tokens"] == compact_tokens
    assert compact_tokens < estimate_tokens(model)
    transcript = go_messages(history)
    assert last["conversation_tokens"] == estimate_tokens(transcript)
    assert last["conversation_window"] == estimate_tokens(transcript) / 128000
    assert last["slices"]["history"]["tokens"] == estimate_tokens(transcript)
    assert last["slices"]["history"]["tokens"] < estimate_tokens(history)
    assert "unknown" not in str(last).lower()
    assert "OPENCODE_KEY" not in str(last)
    assert "compact_soon" not in last


def test_stream_chat_debug_clears_current_usage_when_next_call_is_pending(
    monkeypatch,
) -> None:
    import asyncio

    from langchain.messages import AIMessage

    from app.graph import stream_chat
    from app.llm import remember_llm_call

    class FakeGraph:
        async def astream(self, _state, config=None, **_kwargs):
            yield "updates", {
                "finish": {
                    "messages": [
                        AIMessage(
                            content="First.",
                            usage_metadata={
                                "input_tokens": 40,
                                "output_tokens": 8,
                                "total_tokens": 48,
                            },
                        )
                    ]
                }
            }
            remember_llm_call(
                [{"role": "system", "content": "Second call"}], start=True
            )
            yield "updates", {"qa": {}}

    monkeypatch.setattr("app.graph.get_graph", lambda: FakeGraph())

    async def fake_intent(*_a, **_k):
        return "chitchat"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)

    async def collect():
        return [item async for item in stream_chat([{"role": "user", "content": "hi"}], {})]

    debugs = [item[1] for item in asyncio.run(collect()) if item[0] == "debug"]
    assert debugs[-1]["call_count"] == 2
    assert debugs[-1]["run_tokens_in"] == 40
    assert "tokens_in" not in debugs[-1]
    assert "tokens_out" not in debugs[-1]
    assert "window" not in debugs[-1]


def test_stream_chat_emits_started_call_snapshot_before_recursion_error(
    monkeypatch,
) -> None:
    import asyncio

    from langgraph.errors import GraphRecursionError

    from app.graph import stream_chat
    from app.llm import remember_llm_call

    class FakeGraph:
        async def astream(self, _state, config=None, **_kwargs):
            remember_llm_call(
                [{"role": "system", "content": "Call without usage"}],
                start=True,
            )
            raise GraphRecursionError("execution exhausted its step limit")
            yield  # pragma: no cover

    monkeypatch.setattr("app.graph.get_graph", lambda: FakeGraph())

    async def fake_intent(*_a, **_k):
        return "architecture"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)

    async def collect():
        return [
            item
            async for item in stream_chat(
                [{"role": "user", "content": "draw it"}],
                {},
            )
        ]

    events = asyncio.run(collect())
    assert events[-2][0] == "debug"
    assert events[-2][1]["call_count"] == 1
    assert events[-2][1]["model_calls"] == [{"call_count": 1}]
    assert "tokens_in" not in events[-2][1]
    assert events[-1][0] == "error"


def test_stream_chat_preserves_intent_call_when_graph_construction_fails(
    monkeypatch,
) -> None:
    import asyncio

    from app.graph import stream_chat
    from app.llm import remember_llm_call

    async def fake_intent(*_a, **_k):
        remember_llm_call(
            [{"role": "system", "content": "Intent call without usage"}],
            start=True,
        )
        return "architecture"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)
    monkeypatch.setattr(
        "app.graph.get_graph",
        lambda: (_ for _ in ()).throw(RuntimeError("graph construction failed")),
    )

    async def collect():
        return [
            item
            async for item in stream_chat(
                [{"role": "user", "content": "draw it"}],
                {},
            )
        ]

    events = asyncio.run(collect())
    assert events[-2][0] == "debug"
    assert events[-2][1]["call_count"] == 1
    assert events[-2][1]["model_calls"] == [{"call_count": 1}]
    assert events[-1][0] == "error"


def test_stream_chat_context_length_is_specific_error(monkeypatch) -> None:
    import asyncio

    from app.graph import stream_chat

    class FakeGraph:
        async def astream(self, _state, config=None, **_kwargs):
            raise RuntimeError("This model's maximum context length is 128000 tokens")
            yield  # pragma: no cover

    monkeypatch.setattr("app.graph.get_graph", lambda: FakeGraph())

    async def fake_intent(*_a, **_k):
        return "chitchat"

    monkeypatch.setattr("app.graph.resolve_turn_intent", fake_intent)

    async def collect():
        events = []
        async for item in stream_chat(
            [{"role": "user", "content": "hello"}],
            None,
        ):
            events.append(item)
        return events

    events = asyncio.run(collect())
    errors = [item for item in events if item[0] == "error"]
    assert errors
    message = errors[0][1]["message"]
    assert message == "The request is too long for the model's context window."
    assert message != "Couldn't reach the agent."
    assert not [item for item in events if item[0] == "choices"]


def test_propose_context_length_does_not_fallback(monkeypatch) -> None:
    import asyncio

    import pytest

    from app.nodes.propose import propose_node

    class Boom:
        async def ainvoke(self, _messages):
            raise RuntimeError("maximum context length exceeded")

        async def astream(self, _messages):
            raise RuntimeError("maximum context length exceeded")
            yield  # pragma: no cover

    monkeypatch.setattr("app.nodes.propose.make_chat_model", lambda: Boom())
    monkeypatch.setattr("app.nodes.propose.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.propose.emit_choices",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("choices")),
    )
    monkeypatch.setattr("app.nodes.propose.fallback_options", lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("fallback_options")))
    photo = (
        "I'd like to build a photo-sharing app for about 50k users. "
        "What's the best architecture, and how should I set it up and deploy on AWS?"
    )
    state = {
        "messages": [{"role": "user", "content": photo}],
        "diagram": {"items": []},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
    }
    with pytest.raises(RuntimeError, match="context length"):
        asyncio.run(propose_node(state))


def test_plan_context_length_does_not_fallback(monkeypatch) -> None:
    import asyncio

    import pytest

    from app.nodes.plan import plan_node

    class Boom:
        async def ainvoke(self, _messages):
            raise RuntimeError("This model's maximum context length is 128000 tokens")

    monkeypatch.setattr("app.nodes.plan.make_chat_model", lambda: Boom())
    monkeypatch.setattr("app.nodes.plan.emit_phase", lambda *_a, **_k: None)
    monkeypatch.setattr("app.nodes.plan.emit_todos", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.nodes.plan.fallback_todos",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("fallback_todos")),
    )
    state = {
        "messages": [{"role": "user", "content": "Add a CDN in front of the web app."}],
        "diagram": {"items": []},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
    }
    with pytest.raises(RuntimeError, match="context length"):
        asyncio.run(plan_node(state))


def test_await_choice_node_has_no_llm_and_emits_no_thought() -> None:
    import inspect

    from app.graph import await_choice_node

    src = inspect.getsource(await_choice_node)
    assert "make_chat_model" not in src
    assert "astream" not in src
    assert "ainvoke" not in src
    assert "emit" not in src
    state: BoardState = {
        "messages": [{"role": "user", "content": "hello"}],
        "diagram": {"items": []},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
    }
    assert await_choice_node(state) == {}


def test_initial_state_keeps_posted_thoughts() -> None:
    from app.graph import _initial_state

    long = "alpha " * 80
    state = _initial_state(
        [{"role": "user", "content": "hello"}],
        {"items": []},
        thoughts=["drop me", long, "second", "third kept"],
    )
    kept = state["thoughts"]
    assert kept == [long[:400], "second", "third kept"]
    assert all(len(item) <= 400 for item in kept)
    assert "drop me" not in kept


def test_chat_request_thoughts_round_trip() -> None:
    from app.graph import _initial_state
    from app.main import ChatRequest

    raw = {
        "messages": [{"role": "user", "content": "thanks"}],
        "diagram": {},
        "thoughts": ["one", "two " + ("x" * 500), "three", "four"],
    }
    body = ChatRequest.model_validate(raw)
    encoded = body.model_dump()
    assert encoded["thoughts"]
    decoded = ChatRequest.model_validate(encoded)
    state = _initial_state(
        decoded.messages,
        decoded.diagram,
        thoughts=decoded.thoughts,
    )
    assert state["thoughts"] == ["two " + ("x" * 396), "three", "four"]
    assert all(len(item) <= 400 for item in state["thoughts"])
    sse = (APP_ROOT.parents[1] / "web" / "src" / "lib" / "sse.ts").read_text()
    assert "thoughts" in sse
    assert "clipThoughts" in sse or "400" in sse
    storage = (APP_ROOT.parents[1] / "web" / "src" / "lib" / "storage.ts").read_text()
    assert "thoughts" in storage
