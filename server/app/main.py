from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app import llm
from app.graph import stream_chat

# Process environment wins (load_dotenv does not override). Repo root .env,
# then server/.env, fill OPENCODE_KEY / OPENCODE_API_KEY if missing.
_APP_FILE = Path(__file__).resolve()
_SERVER_DIR = _APP_FILE.parents[1]
_REPO_ROOT = _APP_FILE.parents[2]
load_dotenv(_REPO_ROOT / ".env")
load_dotenv(_SERVER_DIR / ".env")

app = FastAPI(title="TinkerBoard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    messages: list[dict[str, Any]]
    diagram: dict[str, Any] = Field(default_factory=dict)
    choice: Any = None
    options: list[dict[str, Any]] | None = None
    brief: dict[str, Any] | None = None
    thoughts: list[str] | None = None


def _sse(event: str, data: Any) -> str:
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ok": True}


def _parse_choice(value: Any) -> int | None:
    if type(value) is int and value in (1, 2, 3):
        return value
    return None


@app.post("/api/chat/stream")
async def chat_stream(body: ChatRequest, request: Request):
    if not body.messages:
        return JSONResponse({"error": "messages is required."}, status_code=400)
    choice: int | None = None
    if "choice" in body.model_fields_set:
        choice = _parse_choice(body.choice)
        if choice is None:
            return JSONResponse({"error": "choice must be 1, 2, or 3."}, status_code=400)
    if not llm.get_api_key():
        return JSONResponse({"error": llm.MISSING_KEY_ERROR}, status_code=503)

    async def events() -> AsyncIterator[str]:
        sent_done = False
        done_payload: dict[str, Any] = {}
        debug_call_count: int | None = None
        try:
            async for event, data in stream_chat(
                body.messages,
                body.diagram,
                choice,
                body.options,
                body.brief,
                body.thoughts,
            ):
                if await request.is_disconnected():
                    return
                if event == "choices":
                    done_payload = {**done_payload, "await": "choice"}
                if event == "brief" and isinstance(data, dict) and data.get("brief"):
                    done_payload = {**done_payload, "brief": data["brief"]}
                if event == "debug" and isinstance(data, dict):
                    call_count = data.get("call_count")
                    if isinstance(call_count, int) and call_count != debug_call_count:
                        debug_call_count = call_count
                        done_payload.pop("tokens_in", None)
                        done_payload.pop("tokens_out", None)
                    tokens_in = data.get("tokens_in")
                    tokens_out = data.get("tokens_out")
                    if isinstance(tokens_in, int):
                        done_payload["tokens_in"] = tokens_in
                    if isinstance(tokens_out, int):
                        done_payload["tokens_out"] = tokens_out
                yield _sse(event, data)
            yield _sse("done", done_payload)
            sent_done = True
        except Exception as exc:
            if not sent_done:
                yield _sse("error", {"message": llm.public_error(exc)})
                yield _sse("done", {})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
