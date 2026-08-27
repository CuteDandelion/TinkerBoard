"""Observe node: validators + todo status from the actual diagram. No tools."""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from app.diagram import MIN_GAP, trust_zone_layout_issues
from app.icons import DEFAULT_ICON, lookup_icon
from app.nodes.common import (
    emit_phase,
    emit_todos,
    is_impossible_board_todo,
    is_lookup_todo_title,
    last_user_text,
    lookup_calls_from_messages,
    parse_add_todo,
    trust_zone_labels_for_plan,
    upsert_lookup_todo,
)
from app.state import BoardState, Todo

_CONNECT = re.compile(r"(?i)^connect\s+(.+?)\s+to\s+(.+)$")
_REMOVE = re.compile(r"(?i)^(?:remove|delete)\s+(.+)$")
_MOVE = re.compile(r"(?i)^move\s+(.+?)(?:\s+to\b|\s+at\b|$)")
_MOVE_TO = re.compile(
    r"(?i)^move\s+(?:an?\s+|the\s+)?(.+?)\s+(?:to|at)\s+"
    r"([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)\s*[.!?]*$"
)
_ARTICLE = re.compile(r"(?i)^(an?|the)\s+")


def _norm(name: str) -> str:
    return _ARTICLE.sub("", (name or "").strip()).strip().lower()


def _match_present(present: set[str], name: str) -> str | None:
    want = _norm(name)
    if not want:
        return None
    if want in present:
        return want
    for have in present:
        if want in have or have in want:
            return have
    tokens = set(want.split())
    if tokens & {"web", "app", "frontend"}:
        for have in present:
            if "cdn" in have or "cloudfront" in have:
                continue
            if any(key in have for key in ("web", "alb", "frontend", "static", "load balancer")):
                return have
    return None


def _authoritative_match(present: set[str], name: str) -> str | None:
    want = _norm(name)
    if not want:
        return None
    if want in present:
        return want
    candidates = sorted(have for have in present if want in have or have in want)
    return candidates[0] if len(candidates) == 1 else None


def _item_names(diagram: dict[str, Any]) -> list[str]:
    return [str(item.get("name") or "") for item in diagram.get("items") or []]


def _name_set(diagram: dict[str, Any]) -> set[str]:
    return {_norm(name) for name in _item_names(diagram) if name}


def _item_ids(diagram: dict[str, Any]) -> set[str]:
    return {str(item.get("id")) for item in diagram.get("items") or [] if item.get("id")}


def _anchor_ids(connector: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for anchor in connector.get("anchors") or []:
        ref = anchor.get("ref") or {}
        item_id = ref.get("item")
        if item_id:
            ids.append(str(item_id))
    return ids


def _connectors(diagram: dict[str, Any]) -> list[dict[str, Any]]:
    views = diagram.get("views") or []
    if not views:
        return []
    return list(views[0].get("connectors") or [])


def _id_to_name(diagram: dict[str, Any]) -> dict[str, str]:
    return {
        str(item["id"]): str(item.get("name") or "")
        for item in diagram.get("items") or []
        if item.get("id")
    }


def _connector_pairs(diagram: dict[str, Any]) -> set[frozenset[str]]:
    names = _id_to_name(diagram)
    pairs: set[frozenset[str]] = set()
    for connector in _connectors(diagram):
        ids = _anchor_ids(connector)
        if len(ids) < 2:
            continue
        left, right = names.get(ids[0]), names.get(ids[1])
        if left and right:
            pairs.add(frozenset({_norm(left), _norm(right)}))
    return pairs


def _all_tiles(diagram: dict[str, Any]) -> list[tuple[float, float]]:
    view = (diagram.get("views") or [{}])[0]
    if not isinstance(view, dict):
        return []
    tiles: list[tuple[float, float]] = []
    for view_item in view.get("items") or []:
        tile = (view_item or {}).get("tile") or {}
        try:
            tiles.append((float(tile.get("x")), float(tile.get("y"))))
        except (TypeError, ValueError):
            continue
    return tiles


def _min_chebyshev(tiles: list[tuple[float, float]]) -> float | None:
    if len(tiles) < 2:
        return None
    return min(
        max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        for index, a in enumerate(tiles)
        for b in tiles[index + 1 :]
    )


def _tiles_by_norm(diagram: dict[str, Any]) -> dict[str, tuple[float, float]]:
    names = _id_to_name(diagram)
    view = (diagram.get("views") or [{}])[0]
    tiles: dict[str, tuple[float, float]] = {}
    for view_item in view.get("items") or []:
        item_id = str(view_item.get("id") or "")
        name = names.get(item_id)
        if not name:
            continue
        tile = view_item.get("tile") or {}
        try:
            tiles[_norm(name)] = (float(tile.get("x")), float(tile.get("y")))
        except (TypeError, ValueError):
            continue
    return tiles


def _wants_connections(user_text: str, todos: list[Todo]) -> bool:
    if re.search(r"(?i)connect", user_text or ""):
        return True
    return any(re.search(r"(?i)^connect\b", todo.get("title") or "") for todo in todos)


def add_todo_name(title: str) -> str | None:
    parsed = parse_add_todo(title)
    if not parsed:
        return None
    return parsed[0]


def add_todo_target(title: str) -> tuple[str, float, float] | None:
    parsed = parse_add_todo(title)
    if not parsed or parsed[1] is None or parsed[2] is None:
        return None
    return parsed[0], parsed[1], parsed[2]


def connect_todo_names(title: str) -> tuple[str, str] | None:
    match = _CONNECT.match((title or "").strip())
    if not match:
        return None
    return match.group(1).strip(), match.group(2).strip()


def move_todo_target(title: str) -> tuple[str, float, float] | None:
    match = _MOVE_TO.match((title or "").strip())
    if not match:
        return None
    return match.group(1).strip(), float(match.group(2)), float(match.group(3))


_REPAIR_TOKENS = (
    "stacked tiles",
    "missing connectors",
    "almost no edges",
    "not connected",
    "no connector",
    "broken connector",
    "wrong position",
    "planned component",
    "planned connection",
    "trust zone",
    "trust zones",
    "region conflict",
    "excluded technology",
)
_NO_ITEM_NAMED = re.compile(r"(?i)no item named\s+(.+)")


def is_repairable_issue(text: str) -> bool:
    blob = (text or "").lower()
    return any(token in blob for token in _REPAIR_TOKENS)


def is_impossible_missing_name(
    observation: str,
    todos: list[Todo] | None = None,
    diagram: dict[str, Any] | None = None,
) -> bool:
    blob = (observation or "").strip()
    if not blob:
        return False
    match = _NO_ITEM_NAMED.search(blob)
    if not match:
        return False
    name = match.group(1).strip().rstrip(".")
    want = _norm(name)
    if not want:
        return False
    for todo in todos or []:
        if todo.get("status") in ("done", "failed"):
            continue
        added = add_todo_name(todo.get("title") or "")
        if not added:
            continue
        have = _norm(added)
        if want == have or want in have or have in want:
            return False
    return True


def validate_diagram(
    diagram: dict[str, Any],
    todos: list[Todo] | None = None,
    user_text: str = "",
) -> list[str]:
    """Pure checks over the Isoflow model. No LLM."""
    todos = todos or []
    issues: list[str] = []
    ids = _item_ids(diagram)
    names = _item_names(diagram)

    for connector in _connectors(diagram):
        anchors = _anchor_ids(connector)
        if len(anchors) < 2 or any(item_id not in ids for item_id in anchors):
            issues.append("broken connector")
            break

    counts = Counter(name for name in names if name)
    dupes = [name for name, count in counts.items() if count > 1]
    if dupes:
        issues.append(f"duplicate name {dupes[0]}")

    for item in diagram.get("items") or []:
        icon = str(item.get("icon") or "").strip()
        if not icon:
            issues.append(f"missing icon on {item.get('name') or 'item'}")
            break
        if icon != DEFAULT_ICON and lookup_icon(icon) is None:
            issues.append(f"missing icon {icon}")
            break

    items = diagram.get("items") or []
    tiles = _all_tiles(diagram)
    gap = _min_chebyshev(tiles)
    if gap is not None and gap < MIN_GAP:
        issues.append("stacked tiles")
    if len(items) >= 4 and len(_connectors(diagram)) < 3:
        issues.append("missing connectors (architecture with almost no edges)")
    if (
        _wants_connections(user_text, todos)
        and len(items) >= 2
        and not _connectors(diagram)
    ):
        issues.append("asked for connections but the board has none")

    present = _name_set(diagram)
    for todo in todos:
        target = add_todo_target(todo.get("title") or "")
        if target:
            name, x, y = target
            matched = _match_present(present, name)
            if matched is None:
                if todo.get("status") == "done":
                    issues.append(f"no item named {name}")
                continue
            tile = _tiles_by_norm(diagram).get(matched)
            if tile is None:
                issues.append(f"missing position for {name}")
                continue
            if abs(tile[0] - x) >= 0.51 or abs(tile[1] - y) >= 0.51:
                issues.append(
                    f"wrong position {name}: expected {x:g},{y:g}; "
                    f"got {tile[0]:g},{tile[1]:g}"
                )
            continue
        if todo.get("status") != "done":
            continue
        added = add_todo_name(todo.get("title") or "")
        if added and _norm(added) not in present:
            issues.append(f"no item named {added}")

    return issues


_REGION = re.compile(
    r"(?i)\b(?:af|ap|ca|eu|il|me|mx|sa|us(?:-gov)?)-"
    r"(?:central|east|north|northeast|northwest|south|southeast|southwest|west)-\d\b"
)


def _region_names(value: Any) -> set[str]:
    if isinstance(value, str):
        blob = value
    else:
        try:
            blob = json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            blob = str(value or "")
    return {match.lower() for match in _REGION.findall(blob)}


def _diagram_contract_text(diagram: dict[str, Any]) -> str:
    parts = [str(diagram.get("title") or "")]
    for item in diagram.get("items") or []:
        if isinstance(item, dict):
            parts.extend(
                [str(item.get("name") or ""), str(item.get("description") or "")]
            )
    for view in diagram.get("views") or []:
        if not isinstance(view, dict):
            continue
        for box in view.get("textBoxes") or []:
            if isinstance(box, dict):
                parts.append(str(box.get("content") or ""))
        for connector in view.get("connectors") or []:
            if isinstance(connector, dict):
                parts.append(str(connector.get("description") or ""))
    return "\n".join(part for part in parts if part)


def approved_coordinate_facts(
    diagram: dict[str, Any], todos: list[Todo] | None = None
) -> list[dict[str, Any]]:
    """Return plan-vs-board coordinates as deterministic Inspector facts."""
    present = _name_set(diagram)
    tiles = _tiles_by_norm(diagram)
    facts: list[dict[str, Any]] = []
    seen: set[str] = set()
    for todo in todos or []:
        target = add_todo_target(str(todo.get("title") or ""))
        if target is None:
            continue
        name, approved_x, approved_y = target
        key = _norm(name)
        if not key or key in seen:
            continue
        seen.add(key)
        matched = _authoritative_match(present, name)
        actual = tiles.get(matched) if matched is not None else None
        actual_payload = (
            {"x": float(actual[0]), "y": float(actual[1])}
            if actual is not None
            else None
        )
        facts.append(
            {
                "name": name,
                "approved": {"x": float(approved_x), "y": float(approved_y)},
                "actual": actual_payload,
                "match": bool(
                    actual is not None
                    and abs(actual[0] - approved_x) < 1e-9
                    and abs(actual[1] - approved_y) < 1e-9
                ),
            }
        )
    return facts


def validate_architecture_contract(
    diagram: dict[str, Any],
    todos: list[Todo] | None = None,
    *,
    brief: dict[str, Any] | None = None,
    banned: frozenset[str] | set[str] | None = None,
) -> list[str]:
    """Check approved-plan facts that a model critic is not allowed to waive."""
    todos = todos or []
    issues: list[str] = []
    present = _name_set(diagram)
    for todo in todos:
        title = str(todo.get("title") or "")
        added = add_todo_name(title)
        if added:
            if _match_present(present, added) is None:
                issues.append(f"planned component {added} is missing")
            continue
        pair = connect_todo_names(title)
        if pair is None:
            continue
        left = _match_present(present, pair[0])
        right = _match_present(present, pair[1])
        if left is None or right is None or frozenset({left, right}) not in _connector_pairs(
            diagram
        ):
            issues.append(f"planned connection {pair[0]} to {pair[1]} is missing")

    zone_labels = trust_zone_labels_for_plan(todos, brief=brief)
    if zone_labels:
        view = (diagram.get("views") or [{}])[0]
        actual_zones = len(view.get("rectangles") or []) if isinstance(view, dict) else 0
        if actual_zones < len(zone_labels):
            issues.append(
                f"architecture needs at least {len(zone_labels)} trust zones; "
                f"board has {actual_zones}"
            )
        else:
            issues.extend(trust_zone_layout_issues(diagram, zone_labels))

    expected_regions = _region_names(brief or {})
    board_text = _diagram_contract_text(diagram)
    board_regions = _region_names(board_text)
    unexpected_regions = sorted(board_regions - expected_regions) if expected_regions else []
    if unexpected_regions:
        issues.append(
            "region conflict: plan requires "
            + ", ".join(sorted(expected_regions))
            + " but board shows "
            + ", ".join(unexpected_regions)
        )

    board_blob = board_text.lower()
    present_bans = sorted(
        token
        for token in (banned or set())
        if re.search(rf"(?<![a-z0-9]){re.escape(token.lower())}(?![a-z0-9])", board_blob)
    )
    if present_bans:
        issues.append(f"excluded technology present: {', '.join(present_bans)}")

    return issues


def _todo_satisfied(todo: Todo, diagram: dict[str, Any]) -> bool | None:
    """True/False if we can tell; None if the title is not a known shape."""
    title = todo.get("title") or ""
    if is_lookup_todo_title(title):
        if todo.get("status") == "done":
            return True
        return None
    present = _name_set(diagram)
    add_target = add_todo_target(title)
    if add_target:
        name, x, y = add_target
        matched = _match_present(present, name)
        if matched is None:
            return False
        tile = _tiles_by_norm(diagram).get(matched)
        if tile is None:
            return False
        return abs(tile[0] - x) < 0.51 and abs(tile[1] - y) < 0.51
    added = add_todo_name(title)
    if added:
        return _match_present(present, added) is not None
    pair = connect_todo_names(title)
    if pair:
        left = _match_present(present, pair[0])
        right = _match_present(present, pair[1])
        if left is None or right is None:
            return False
        return frozenset({left, right}) in _connector_pairs(diagram)
    match = _REMOVE.match(title.strip())
    if match:
        return _norm(match.group(1)) not in present
    target = move_todo_target(title)
    if target:
        name, x, y = target
        matched = _match_present(present, name)
        if matched is None:
            return False
        tile = _tiles_by_norm(diagram).get(matched)
        if tile is None:
            return False
        return abs(tile[0] - x) < 0.51 and abs(tile[1] - y) < 0.51
    move_match = _MOVE.match(title.strip())
    if move_match:
        named = move_match.group(1).strip()
        if _match_present(present, named) is not None:
            return True
        return False
    return None


def progress_todos(todos: list[Todo], diagram: dict[str, Any]) -> list[Todo]:
    """Mark satisfied titles done; at most one remaining todo is in_progress."""
    next_todos: list[Todo] = []
    for todo in todos or []:
        updated: Todo = {
            "id": todo.get("id") or "",
            "title": todo.get("title") or "",
            "status": todo.get("status") or "pending",
        }
        if updated["status"] == "failed":
            next_todos.append(updated)
            continue
        if is_impossible_board_todo(updated["title"], diagram, todos):
            updated["status"] = "done"
            next_todos.append(updated)
            continue
        satisfied = _todo_satisfied(updated, diagram)
        if satisfied is True:
            updated["status"] = "done"
        elif satisfied is False:
            updated["status"] = "pending"
        elif updated["status"] not in ("done", "failed"):
            updated["status"] = "pending"
        next_todos.append(updated)
    assigned = False
    for todo in next_todos:
        if todo["status"] in ("done", "failed"):
            continue
        if not assigned:
            todo["status"] = "in_progress"
            assigned = True
        else:
            todo["status"] = "pending"
    return next_todos


def observe_todos(
    diagram: dict[str, Any],
    todos: list[Todo],
    user_text: str = "",
) -> tuple[list[Todo], str]:
    issues = validate_diagram(diagram, todos, user_text)
    next_todos: list[Todo] = []
    for todo in todos:
        updated: Todo = {
            "id": todo.get("id") or "",
            "title": todo.get("title") or "",
            "status": todo.get("status") or "pending",
        }
        if is_impossible_board_todo(updated["title"], diagram, todos):
            updated["status"] = "done"
            next_todos.append(updated)
            continue
        satisfied = _todo_satisfied(updated, diagram)
        if satisfied is True:
            updated["status"] = "done"
        elif satisfied is False:
            if updated["status"] == "done":
                updated["status"] = "failed"
            elif updated["status"] == "in_progress":
                updated["status"] = "pending"
        next_todos.append(updated)
    observation = "; ".join(issues)
    return next_todos, observation


def observe_node(state: BoardState) -> dict:
    emit_phase("observe", "Reviewing the board")
    diagram = state.get("diagram") or {}
    todos = list(state.get("todos") or [])
    for tool, query in lookup_calls_from_messages(state.get("messages") or []):
        todos = upsert_lookup_todo(todos, tool=tool, query=query, status="done")
    user = last_user_text(state.get("messages") or [])
    next_todos, observation = observe_todos(diagram, todos, user)
    emit_todos(next_todos)
    return {"todos": next_todos, "observation": observation}
