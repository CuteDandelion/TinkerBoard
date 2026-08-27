from fastapi.testclient import TestClient

from app.llm import MISSING_KEY_ERROR
from app.main import app


def test_health_ok() -> None:
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_chat_stream_requires_key(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: None)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "Add a server"}], "diagram": {}},
    )
    assert response.status_code == 503
    assert response.json() == {"error": MISSING_KEY_ERROR}
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"ok": True}


def test_chat_stream_requires_messages() -> None:
    client = TestClient(app)
    response = client.post("/api/chat/stream", json={"messages": [], "diagram": {}})
    if response.status_code == 503:
        return
    assert response.status_code == 400
    assert "messages" in response.json()["error"]


def _choice_payload(choice: object) -> dict:
    return {
        "messages": [
            {
                "role": "user",
                "content": "What's the best architecture for a photo-sharing app on AWS?",
            }
        ],
        "diagram": {},
        "choice": choice,
    }


def test_choice_invalid_400() -> None:
    client = TestClient(app)
    for bad in (0, 4, -1, 9, "2", True, False, ""):
        response = client.post("/api/chat/stream", json=_choice_payload(bad))
        assert response.status_code == 400, bad
        error = response.json()["error"]
        assert "choice" in error.lower()
        assert "\n" not in error
        assert error.endswith(".")


def test_choice_missing_on_waiting_turn_400() -> None:
    client = TestClient(app)
    response = client.post("/api/chat/stream", json=_choice_payload(None))
    assert response.status_code == 400
    error = response.json()["error"]
    assert "choice" in error.lower()
    assert error.endswith(".")


def test_chat_stream_options_are_optional(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: None)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={
            "messages": [{"role": "user", "content": "hello"}],
            "diagram": {},
            "options": [
                {
                    "id": "serverless",
                    "key": 1,
                    "title": "Serverless on AWS",
                    "summary": "Lambda",
                    "tradeoffs": ["cost", "ops"],
                    "zones": ["Public edge", "Data"],
                    "todos": [{"id": "1", "title": "Add Lambda at 0,0"}],
                }
            ],
        },
    )
    assert response.status_code == 503


def test_chat_stream_accepts_brief(monkeypatch) -> None:
    monkeypatch.setattr("app.llm.get_api_key", lambda: None)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={
            "messages": [{"role": "user", "content": "I don't like this"}],
            "diagram": {"items": [{"id": "1", "name": "Web App"}]},
            "brief": {
                "title": "Containers on ECS",
                "summary": "ALB + ECS + RDS for 50k AWS users",
                "placement": "aws",
                "scale": "50k users",
                "tradeoffs": ["Steady cost", "You patch tasks"],
                "zones": ["Public edge", "App", "Data"],
            },
        },
    )
    assert response.status_code == 503


def test_done_payload_includes_brief(monkeypatch) -> None:
    async def fake_stream(*_args, **_kwargs):
        yield "brief", {
            "brief": {
                "title": "Containers on ECS",
                "summary": "ALB + ECS + RDS for 50k AWS users",
                "placement": "aws",
                "scale": "50k users",
                "tradeoffs": ["Steady cost"],
                "zones": ["Public edge", "App", "Data"],
            }
        }

    monkeypatch.setattr("app.llm.get_api_key", lambda: "x")
    monkeypatch.setattr("app.main.stream_chat", fake_stream)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "hello"}], "diagram": {}},
    )
    assert response.status_code == 200
    body = response.text
    assert "event: brief" in body
    assert "Containers on ECS" in body
    assert "OPENCODE_KEY" not in body


def test_done_payload_omits_unknown_token_strings(monkeypatch) -> None:
    async def fake_stream(*_args, **_kwargs):
        yield "debug", {"tokens_in": "unknown", "tokens_out": "unknown"}
        yield "debug", {"tokens_in": 12, "tokens_out": 3}

    monkeypatch.setattr("app.llm.get_api_key", lambda: "x")
    monkeypatch.setattr("app.main.stream_chat", fake_stream)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "hello"}], "diagram": {}},
    )
    assert response.status_code == 200
    body = response.text
    done = [chunk for chunk in body.split("event: ") if chunk.startswith("done")]
    assert done
    assert "unknown" not in done[0].lower()
    assert "OPENCODE_KEY" not in body


def test_done_payload_clears_previous_usage_when_model_call_changes(monkeypatch) -> None:
    async def fake_stream(*_args, **_kwargs):
        yield "debug", {"call_count": 1, "tokens_in": 12, "tokens_out": 3}
        yield "debug", {"call_count": 2}

    monkeypatch.setattr("app.llm.get_api_key", lambda: "x")
    monkeypatch.setattr("app.main.stream_chat", fake_stream)
    client = TestClient(app)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "hello"}], "diagram": {}},
    )
    assert response.status_code == 200
    done = [chunk for chunk in response.text.split("event: ") if chunk.startswith("done")]
    assert done
    assert "tokens_in" not in done[0]
    assert "tokens_out" not in done[0]
