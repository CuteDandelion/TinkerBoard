"""LangGraph board state. Plan todos are first-class, not hidden in a prompt."""

from __future__ import annotations

from typing import Annotated, Any, Literal, NotRequired, TypedDict

from langgraph.graph.message import add_messages

MAX_CYCLES = 3
MAX_TOOL_CALLS_PER_WAVE = 12
MAX_LOOKUPS_PER_TURN = 2
MAX_TODOS = 20
RECURSION_LIMIT = 40
# Each action or lookup-only round uses execute_model -> tools -> tally. Keep
# enough headroom for every permitted lookup plus the worst case where the
# model emits one mutation at a time; the mutation cap remains unchanged.
INNER_RECURSION_LIMIT = (MAX_TOOL_CALLS_PER_WAVE + MAX_LOOKUPS_PER_TURN) * 3 + 2

TodoStatus = Literal["pending", "in_progress", "done", "failed"]


def last_write(existing: Any, incoming: Any) -> Any:
    """Parallel ToolNode Commands all write diagram; keep the last snapshot."""
    return incoming if incoming is not None else existing


class Todo(TypedDict):
    id: str
    title: str
    status: TodoStatus


class ChoiceOption(TypedDict):
    id: str
    key: int
    title: str
    summary: str
    tradeoffs: list[str]
    zones: list[str]
    todos: list[Todo]


class ArchitectureBrief(TypedDict):
    title: str
    summary: str
    placement: str
    scale: str
    tradeoffs: list[str]
    zones: list[str]


class BoardState(TypedDict):
    messages: Annotated[list, add_messages]
    diagram: Annotated[dict[str, Any], last_write]
    todos: list[Todo]
    observation: str
    qa: dict[str, Any]
    cycle: int
    tool_calls_this_wave: int
    choice: int | None
    options: list[ChoiceOption]
    clarify: NotRequired[str]
    replace_approved: NotRequired[bool]
    plan_approved: NotRequired[bool]
    intent: NotRequired[str]
    brief: NotRequired[Annotated[ArchitectureBrief | None, last_write]]
    previous_brief: NotRequired[Annotated[ArchitectureBrief | None, last_write]]
    thoughts: NotRequired[list[str]]
