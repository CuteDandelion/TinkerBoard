"""Hard conversation-flow asserts on a live or break dump. No LLM."""

from __future__ import annotations

from typing import Any


def _titles(dump: dict[str, Any]) -> list[str]:
    choices = dump.get("choices") or []
    if choices and isinstance(choices[-1], list):
        last = choices[-1]
    elif choices and isinstance(choices[0], dict):
        last = choices
    else:
        last = []
    titles = [
        str(item.get("title") or "")
        for item in last
        if isinstance(item, dict)
    ]
    if not titles:
        titles = [str(title) for title in (dump.get("titles") or []) if title]
    return titles


def _n_choices(dump: dict[str, Any]) -> int:
    return len(_titles(dump))


def _names(dump: dict[str, Any]) -> list[str]:
    names = [str(name) for name in (dump.get("names") or dump.get("itemNames") or []) if name]
    if names:
        return names
    items = dump.get("items") or []
    out: list[str] = []
    for item in items:
        if isinstance(item, dict) and item.get("name"):
            out.append(str(item["name"]))
        elif isinstance(item, str):
            out.append(item)
    return out


def _ids(dump: dict[str, Any]) -> list[str]:
    return [str(item) for item in (dump.get("ids") or []) if item]


def _todo_blob(dump: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in dump.get("todos") or []:
        if isinstance(item, dict):
            parts.append(str(item.get("title") or item))
        else:
            parts.append(str(item))
    return " ".join(parts).lower()


def _tool_names(dump: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for item in dump.get("tools") or dump.get("tool_names") or []:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
        else:
            name = str(item).strip()
        if name:
            names.append(name)
    return names


def assert_dump_flow(spec: dict[str, Any], dump: dict[str, Any] | None) -> None:
    """Fail if a dump contradicts conversation-flow marks. Skip-shaped: no dump is ok."""
    if not isinstance(dump, dict):
        return
    marks = set(spec.get("marks") or [])
    titles = _titles(dump)
    title_blob = " ".join(titles).lower()
    names = _names(dump)
    n_choices = _n_choices(dump)

    if "clarify" in marks:
        assert n_choices == 0, titles
        assert not names

    if "chitchat" in marks or "never-mind" in marks:
        assert n_choices == 0, titles
        assert "update this board" not in title_blob
        assert "replace with a new design" not in title_blob

    if "none-of-these" in marks:
        assert not names

    if "you-pick" in marks:
        assert n_choices != 4

    if "declutter" in marks:
        assert "update this board" not in title_blob
        assert "replace with a new design" not in title_blob

    if "wipe" in marks or "wipe-confirm" in marks or spec.get("gate") == "confirm-wipe":
        if n_choices == 2:
            assert "confirm wipe" in title_blob
            assert title_blob.count("no") >= 1 or "no" in titles
            assert "update this board" not in title_blob
            assert "clear the board" not in title_blob
            assert "replace with a new design" not in title_blob

    if (
        "update-vs-replace" in marks
        and spec.get("gate") == "update-vs-replace"
        and n_choices == 2
    ):
        assert "update this board" in title_blob or "replace" in title_blob

    if spec.get("gate") == "update" and spec.get("mutated") is False:
        prior = [str(item) for item in (dump.get("prior_ids") or []) if item]
        current = _ids(dump)
        if prior and current:
            assert set(prior) <= set(current)

    prior = [str(item) for item in (dump.get("prior_ids") or []) if item]
    current = _ids(dump)
    if spec.get("gate") in ("replace-draw", "replace") and prior and current:
        assert set(prior).isdisjoint(set(current)), (prior, current)

    tools = _tool_names(dump)
    todos = _todo_blob(dump)
    if "search_icons" in tools and todos:
        assert "search icons" in todos, todos[:400]

    named = str(spec.get("named_box") or "")
    if named:
        blob = " ".join(names + [todos]).lower()
        assert named.lower() in blob, blob[:400]
