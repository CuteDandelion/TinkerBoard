"""Compatibility re-exports. The harness lives in graph.py."""

from app.graph import compile_graph, get_graph, stream_chat
from app.tools import (
    TOOLS,
    BoardSession,
    add_item,
    add_rectangle,
    add_text,
    connect,
    disconnect,
    get_diagram,
    move_item,
    remove_item,
    replace_diagram,
    search_icons,
    search_web,
    update_item,
)

__all__ = [
    "TOOLS",
    "BoardSession",
    "add_item",
    "add_rectangle",
    "add_text",
    "compile_graph",
    "connect",
    "disconnect",
    "get_diagram",
    "get_graph",
    "move_item",
    "remove_item",
    "replace_diagram",
    "search_icons",
    "search_web",
    "stream_chat",
    "update_item",
]
