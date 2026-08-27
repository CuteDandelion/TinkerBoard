"""Pure Isoflow model operations used by agent tools."""

from __future__ import annotations

import copy
import re
import uuid
from typing import Any

from app.icons import DEFAULT_COLORS, DEFAULT_ICON, icon_for_name, lookup_icon, resolve_icon

_PALETTE_IDS = {color["id"] for color in DEFAULT_COLORS}

Model = dict[str, Any]


def _new_id() -> str:
    return str(uuid.uuid4())


def _clone(model: Model) -> Model:
    return copy.deepcopy(model)


def _primary_view(model: Model) -> dict[str, Any]:
    views = model.get("views") or []
    if not views:
        raise ValueError("model has no views")
    return views[0]


def _item_by_name(model: Model, name: str) -> dict[str, Any]:
    for item in model.get("items") or []:
        if item.get("name") == name:
            return item
    raise ValueError(f"unknown item {name}")


def _require_unique_name(model: Model, name: str) -> None:
    for item in model.get("items") or []:
        if item.get("name") == name:
            raise ValueError(f"item {name} already exists")


def _view_item(view: dict[str, Any], item_id: str) -> dict[str, Any] | None:
    for view_item in view.get("items") or []:
        if view_item.get("id") == item_id:
            return view_item
    return None


def _ensure_icon(model: Model, icon_id: str) -> None:
    icons = model.setdefault("icons", [])
    if any(icon.get("id") == icon_id for icon in icons):
        return
    found = lookup_icon(icon_id)
    if found is not None:
        icons.append(found)


def _anchor_item_ids(connector: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for anchor in connector.get("anchors") or []:
        ref = anchor.get("ref") or {}
        item_id = ref.get("item")
        if item_id:
            ids.append(item_id)
    return ids


def _connector_between(connector: dict[str, Any], a_id: str, b_id: str) -> bool:
    ids = [str(item_id) for item_id in _anchor_item_ids(connector)]
    return len(ids) >= 2 and {ids[0], ids[1]} == {str(a_id), str(b_id)}


MIN_GAP = 3
_NUDGE_BOUND = 12


def already_connected(model: Model, left_id: str, right_id: str) -> bool:
    """True if a connector already joins these two item ids (either order)."""
    views = model.get("views") or []
    view = views[0] if views and isinstance(views[0], dict) else {}
    for connector in view.get("connectors") or []:
        if _connector_between(connector, left_id, right_id):
            return True
    return False


def _empty_view() -> dict[str, Any]:
    return {
        "id": _new_id(),
        "name": "Untitled view",
        "items": [],
        "connectors": [],
        "rectangles": [],
        "textBoxes": [],
    }


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _as_tile(value: Any) -> dict[str, float] | None:
    if isinstance(value, dict):
        x = _as_number(value.get("x"))
        y = _as_number(value.get("y"))
        if x is None or y is None:
            return None
        return {"x": x, "y": y}
    if _is_seq(value) and len(value) >= 2:
        x = _as_number(value[0])
        y = _as_number(value[1])
        if x is None or y is None:
            return None
        return {"x": x, "y": y}
    return None


def _palette_color(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text in _PALETTE_IDS:
        return text
    lowered = text.lower()
    for color in DEFAULT_COLORS:
        if color["id"] == lowered or color["value"].lower() == lowered:
            return color["id"]
    return "color1"


def normalize_rectangle(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    from_tile = _as_tile(raw.get("from"))
    to_tile = _as_tile(raw.get("to"))
    if from_tile is None or to_tile is None:
        return None
    rect: dict[str, Any] = {
        "id": str(raw.get("id") or _new_id()),
        "from": from_tile,
        "to": to_tile,
    }
    color = _palette_color(raw.get("color"))
    if color:
        rect["color"] = color
    return rect


def normalize_textbox(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    tile = _as_tile(raw.get("tile"))
    content = str(raw.get("content") or raw.get("text") or raw.get("label") or "").strip()
    if tile is None or not content:
        return None
    box: dict[str, Any] = {
        "id": str(raw.get("id") or _new_id()),
        "tile": tile,
        "content": content,
    }
    return box


def _normalize_view_zones(view: dict[str, Any]) -> None:
    rectangles: list[dict[str, Any]] = []
    for raw in view.get("rectangles") or []:
        rect = normalize_rectangle(raw)
        if rect is not None:
            rectangles.append(rect)
    text_boxes: list[dict[str, Any]] = []
    for raw in view.get("textBoxes") or []:
        box = normalize_textbox(raw)
        if box is not None:
            text_boxes.append(box)
    view["rectangles"] = rectangles
    view["textBoxes"] = text_boxes


def _parse_rectangle_row(row: Any) -> dict[str, Any] | None:
    if isinstance(row, dict):
        return normalize_rectangle(row)
    if not _is_seq(row) or len(row) < 4:
        return None
    return normalize_rectangle(
        {
            "from": {"x": row[0], "y": row[1]},
            "to": {"x": row[2], "y": row[3]},
            "color": row[4] if len(row) > 4 else None,
        }
    )


def _parse_textbox_row(row: Any) -> dict[str, Any] | None:
    if isinstance(row, dict):
        return normalize_textbox(row)
    if not _is_seq(row) or len(row) < 3:
        return None
    return normalize_textbox({"tile": {"x": row[0], "y": row[1]}, "content": row[2]})


def _palette_ids() -> list[str]:
    return [str(color["id"]) for color in DEFAULT_COLORS]


def _next_zone_color(view: dict[str, Any]) -> str:
    used = {
        str(rect.get("color") or "")
        for rect in view.get("rectangles") or []
        if rect.get("color")
    }
    for color_id in _palette_ids():
        if color_id not in used:
            return color_id
    palette = _palette_ids()
    return palette[len(view.get("rectangles") or []) % len(palette)]


def _ensure_distinct_rectangle_colors(view: dict[str, Any]) -> None:
    used: set[str] = set()
    palette = _palette_ids()
    for index, rect in enumerate(view.get("rectangles") or []):
        color = str(rect.get("color") or "")
        if color and color not in used:
            used.add(color)
            continue
        assigned = None
        for candidate in palette:
            if candidate not in used:
                assigned = candidate
                break
        if assigned is None:
            assigned = palette[index % len(palette)]
        rect["color"] = assigned
        used.add(assigned)


def add_rectangle(
    model: Model,
    from_x: int | float,
    from_y: int | float,
    to_x: int | float,
    to_y: int | float,
    color: str | None = None,
    label: str | None = None,
) -> tuple[Model, str]:
    next_model = _clone(model)
    view = _primary_view(next_model)
    _normalize_view_zones(view)
    chosen = _palette_color(color) if color else _next_zone_color(view)
    rect = normalize_rectangle(
        {
            "from": {"x": from_x, "y": from_y},
            "to": {"x": to_x, "y": to_y},
            "color": chosen,
        }
    )
    if rect is None:
        raise ValueError("rectangle needs from and to tiles")
    view["rectangles"].append(rect)
    label_text = (label or "").strip()
    if label_text:
        if not _has_zone_label(view, label_text):
            box = normalize_textbox({"tile": {"x": from_x, "y": from_y}, "content": label_text})
            if box is not None:
                view["textBoxes"].append(box)
        return next_model, f"added rectangle {label_text}"
    return next_model, "added rectangle"


def add_text(
    model: Model,
    x: int | float,
    y: int | float,
    content: str,
) -> tuple[Model, str]:
    next_model = _clone(model)
    view = _primary_view(next_model)
    _normalize_view_zones(view)
    box = normalize_textbox({"tile": {"x": x, "y": y}, "content": content})
    if box is None:
        raise ValueError("text box needs tile and content")
    view["textBoxes"].append(box)
    return next_model, f"added text {box['content']}"


def _zone_labels(zones: list[str] | None) -> list[str]:
    labels = canonical_zone_labels(zones)
    if len(labels) < 2:
        return ["Public edge", "Data"]
    return labels


_ZONE_SUFFIX = re.compile(r"(?i)\s+(?:zone|tier|boundary)$")
_ZONE_ROLES = {
    "public": "Public edge",
    "public edge": "Public edge",
    "edge": "Public edge",
    "ingress": "Public edge",
    "compute": "Application",
    "app": "Application",
    "application": "Application",
    "service": "Application",
    "data": "Data",
    "database": "Data",
    "storage": "Data",
}


def canonical_zone_role(label: str) -> str | None:
    key = re.sub(r"\s+", " ", (label or "").strip()).casefold()
    key = _ZONE_SUFFIX.sub("", key).strip()
    return _ZONE_ROLES.get(key)


def canonical_zone_labels(zones: list[str] | None) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for zone in zones or []:
        raw = re.sub(r"\s+", " ", str(zone or "").strip())
        if not raw:
            continue
        label = canonical_zone_role(raw) or raw
        key = label.casefold()
        if key in seen:
            continue
        seen.add(key)
        labels.append(label)
    return labels


def _item_bounds(view: dict[str, Any]) -> tuple[float, float, float, float] | None:
    xs: list[float] = []
    ys: list[float] = []
    for item in view.get("items") or []:
        tile = item.get("tile") or {}
        x = _as_number(tile.get("x"))
        y = _as_number(tile.get("y"))
        if x is None or y is None:
            continue
        xs.append(x)
        ys.append(y)
    if not xs or not ys:
        return None
    return min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3


def _trust_zone_specs(
    view: dict[str, Any], labels: list[str]
) -> list[tuple[str, float, float, float, float, str]]:
    bounds = _item_bounds(view) or (-12.0, 12.0, -8.0, 8.0)
    min_x, max_x, min_y, max_y = bounds
    if len(labels) >= 3:
        width = (max_x - min_x) / len(labels)
        colors = ("color1", "color6", "color4", "color2", "color5")
        return [
            (
                label,
                min_x + index * width,
                min_y,
                min_x + (index + 1) * width,
                max_y,
                colors[index % len(colors)],
            )
            for index, label in enumerate(labels)
        ]
    mid_y = (min_y + max_y) / 2
    return [
        (labels[0], min_x, mid_y, max_x, max_y, "color1"),
        (labels[1], min_x, min_y, max_x, mid_y, "color4"),
    ]


def _zone_label_key(text: str) -> str:
    canonical = canonical_zone_role(text)
    return (canonical or re.sub(r"\s+", " ", (text or "").strip())).casefold()


def _has_zone_label(view: dict[str, Any], label: str) -> bool:
    want = _zone_label_key(label)
    if not want:
        return False
    return any(
        _zone_label_key(str(box.get("content") or "")) == want
        for box in view.get("textBoxes") or []
    )


def _rectangle_bounds(rectangle: dict[str, Any]) -> tuple[float, float, float, float] | None:
    start = rectangle.get("from") or {}
    end = rectangle.get("to") or {}
    x1, y1 = _as_number(start.get("x")), _as_number(start.get("y"))
    x2, y2 = _as_number(end.get("x")), _as_number(end.get("y"))
    if None in (x1, y1, x2, y2):
        return None
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def _rectangles_overlap(left: dict[str, Any], right: dict[str, Any]) -> bool:
    a, b = _rectangle_bounds(left), _rectangle_bounds(right)
    if a is None or b is None:
        return False
    width = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    intersection = width * height
    return intersection > 1e-9


def trust_zone_layout_issues(model: Model, zones: list[str] | None) -> list[str]:
    labels = _zone_labels(zones)
    view = _primary_view(_clone(model))
    rectangles = [rect for rect in view.get("rectangles") or [] if isinstance(rect, dict)]
    issues: list[str] = []
    if any(
        _rectangles_overlap(left, right)
        for index, left in enumerate(rectangles)
        for right in rectangles[index + 1 :]
    ):
        issues.append("trust zone rectangles overlap")
    wanted = {_zone_label_key(label) for label in labels}
    boxes = [
        box
        for box in view.get("textBoxes") or []
        if isinstance(box, dict)
        and _zone_label_key(str(box.get("content") or "")) in wanted
    ]
    counts: dict[str, int] = {}
    tiles: list[tuple[float, float]] = []
    for box in boxes:
        key = _zone_label_key(str(box.get("content") or ""))
        if key:
            counts[key] = counts.get(key, 0) + 1
        tile = box.get("tile") or {}
        x, y = _as_number(tile.get("x")), _as_number(tile.get("y"))
        if x is not None and y is not None:
            tiles.append((x, y))
    if (
        any(counts.get(_zone_label_key(label), 0) != 1 for label in labels)
        or _zone_label_boxes_overlap(boxes)
    ):
        issues.append("trust zone labels overlap")
    return issues


def _zone_label_boxes_overlap(boxes: list[dict[str, Any]]) -> bool:
    spans: list[tuple[float, float, float]] = []
    for box in boxes:
        tile = box.get("tile") or {}
        x, y = _as_number(tile.get("x")), _as_number(tile.get("y"))
        if x is None or y is None:
            continue
        width = max(2.0, len(str(box.get("content") or "")) / 3.5)
        if any(
            abs(y - other_y) < 1.0 and x < other_end and x + width > other_x
            for other_x, other_end, other_y in spans
        ):
            return True
        spans.append((x, x + width, y))
    return False


def _reconcile_zone_labels(
    view: dict[str, Any],
    labels: list[str],
    *,
    prior_owned_ids: set[str] | None = None,
) -> None:
    known_roles = set(_ZONE_ROLES.values())
    wanted_keys = {_zone_label_key(label) for label in labels}
    owned_ids = _owned_zone_label_ids(view) | set(prior_owned_ids or ())
    existing = {
        _zone_label_key(str(box.get("content") or "")): box
        for box in view.get("textBoxes") or []
        if isinstance(box, dict) and _zone_label_key(str(box.get("content") or ""))
    }
    view["textBoxes"] = [
        box
        for box in view.get("textBoxes") or []
        if str(box.get("id") or "") not in owned_ids
        and canonical_zone_role(str(box.get("content") or "")) not in known_roles
        and _zone_label_key(str(box.get("content") or "")) not in wanted_keys
    ]
    placed: list[dict[str, Any]] = []
    for rect, label in zip(view.get("rectangles") or [], labels):
        origin = rect.get("from") or {}
        tile = dict(origin) if isinstance(origin, dict) else {"x": 0, "y": 0}
        while _zone_label_boxes_overlap(
            [*placed, {"tile": tile, "content": label}]
        ):
            tile["y"] = float(tile.get("y") or 0) + 1.25
        prior = existing.get(_zone_label_key(label)) or {}
        _append_zone_label(view, tile, label, box_id=str(prior.get("id") or ""))
        placed.append({"tile": tile, "content": label})


def _owned_zone_label_ids(view: dict[str, Any]) -> set[str]:
    boxes = [box for box in view.get("textBoxes") or [] if isinstance(box, dict)]
    used: set[str] = set()
    max_shift = max(3.0, 1.25 * len(view.get("rectangles") or []))
    for rectangle in view.get("rectangles") or []:
        origin = rectangle.get("from") or {}
        x, y = _as_number(origin.get("x")), _as_number(origin.get("y"))
        if x is None or y is None:
            continue
        candidates: list[tuple[float, str]] = []
        for box in boxes:
            box_id = str(box.get("id") or "")
            tile = box.get("tile") or {}
            box_x, box_y = _as_number(tile.get("x")), _as_number(tile.get("y"))
            if (
                not box_id
                or box_id in used
                or box_x is None
                or box_y is None
                or abs(box_x - x) > 1e-9
                or box_y < y - 1e-9
                or box_y - y > max_shift
            ):
                continue
            candidates.append((box_y - y, box_id))
        if candidates:
            used.add(min(candidates)[1])
    return used


def _append_zone_label(
    view: dict[str, Any],
    tile: dict[str, Any],
    label: str,
    *,
    box_id: str = "",
) -> None:
    if _has_zone_label(view, label):
        return
    box = normalize_textbox(
        {
            "id": box_id,
            "tile": {"x": tile.get("x", 0), "y": tile.get("y", 0)},
            "content": label,
        }
    )
    if box is not None:
        view.setdefault("textBoxes", []).append(box)


def ensure_trust_zones(model: Model, zones: list[str] | None = None) -> Model:
    next_model = _clone(model)
    view = _primary_view(next_model)
    _normalize_view_zones(view)
    labels = _zone_labels(zones)
    prior_owned_ids = _owned_zone_label_ids(view)
    if len(view["rectangles"]) >= len(labels) and not any(
        _rectangles_overlap(left, right)
        for index, left in enumerate(view["rectangles"])
        for right in view["rectangles"][index + 1 :]
    ):
        view["rectangles"] = view["rectangles"][: len(labels)]
        _ensure_distinct_rectangle_colors(view)
        _reconcile_zone_labels(view, labels, prior_owned_ids=prior_owned_ids)
        return next_model
    has_items = bool(next_model.get("items") or view.get("items"))
    if not has_items:
        return next_model
    view["rectangles"] = []
    _reconcile_zone_labels(view, [], prior_owned_ids=prior_owned_ids)
    for label, fx, fy, tx, ty, color in _trust_zone_specs(view, labels):
        rect = normalize_rectangle(
            {"from": {"x": fx, "y": fy}, "to": {"x": tx, "y": ty}, "color": color}
        )
        if rect is None:
            continue
        view["rectangles"].append(rect)
    _reconcile_zone_labels(view, labels)
    _ensure_distinct_rectangle_colors(view)
    return next_model


def empty_model() -> Model:
    return {
        "title": "Untitled",
        "version": "1.0",
        "items": [],
        "views": [_empty_view()],
        "icons": [],
        "colors": [dict(color) for color in DEFAULT_COLORS],
    }


def _is_compact(payload: dict[str, Any]) -> bool:
    meta = payload.get("_") or {}
    if meta.get("f") == "compact":
        return True
    return "i" in payload and "v" in payload and "items" not in payload


def _is_full_model(payload: dict[str, Any]) -> bool:
    return isinstance(payload.get("items"), list) and isinstance(payload.get("views"), list)


def _is_int_like(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_seq(value: Any) -> bool:
    return isinstance(value, (list, tuple))


def _is_position_row(row: Any) -> bool:
    return _is_seq(row) and len(row) >= 3 and not _is_seq(row[0])


def _is_connector_row(row: Any) -> bool:
    return _is_seq(row) and len(row) >= 2 and _is_int_like(row[0]) and _is_int_like(row[1])


def _looks_like_position_list(value: Any) -> bool:
    return _is_seq(value) and bool(value) and _is_position_row(value[0])


def _looks_like_connector_list(value: Any) -> bool:
    if not _is_seq(value):
        return False
    if not value:
        return True
    return _is_connector_row(value[0])


def _split_rows(rows: Any) -> tuple[list[Any], list[Any]]:
    positions: list[Any] = []
    connectors: list[Any] = []
    if not _is_seq(rows):
        return positions, connectors
    for row in rows:
        if _is_int_like(row):
            continue
        if _is_position_row(row):
            positions.append(row)
        elif _is_connector_row(row):
            connectors.append(row)
    return positions, connectors


def _coerce_compact_item(entry: Any) -> tuple[str, Any, Any]:
    if isinstance(entry, str):
        name = entry.strip()
        if not name:
            raise ValueError("compact item must be [name, icon]")
        return name, DEFAULT_ICON, ""
    if isinstance(entry, dict):
        name = str(entry.get("name") or entry.get("title") or "").strip()
        if not name:
            raise ValueError("compact item must be [name, icon]")
        icon = entry.get("icon") or DEFAULT_ICON
        description = entry.get("description") or ""
        return name, icon, description
    if _is_seq(entry) and len(entry) >= 1:
        name = entry[0]
        if _is_seq(name) or isinstance(name, dict) or name is None:
            raise ValueError("compact item must be [name, icon]")
        name_s = str(name).strip()
        if not name_s:
            raise ValueError("compact item must be [name, icon]")
        icon = entry[1] if len(entry) > 1 else DEFAULT_ICON
        description = entry[2] if len(entry) > 2 else ""
        return name_s, icon, description
    raise ValueError("compact item must be [name, icon]")


def _coerce_one_view(view_raw: Any) -> tuple[list[Any], list[Any]]:
    if not _is_seq(view_raw):
        raise ValueError("compact view must be positions and connectors")
    if not view_raw:
        return [], []
    first = view_raw[0]
    if _is_int_like(first):
        if len(view_raw) == 3 and all(not _is_seq(part) for part in view_raw):
            return [list(view_raw)], []
        return _split_rows(view_raw)
    if _is_position_row(first):
        return _split_rows(view_raw)
    positions_raw = view_raw[0] if len(view_raw) > 0 else []
    connectors_raw = view_raw[1] if len(view_raw) > 1 else []
    positions, extra = _split_rows(positions_raw)
    _, connectors = _split_rows(connectors_raw)
    return positions, extra + connectors


def _coerce_views(views_raw: Any) -> list[tuple[list[Any], list[Any]]]:
    if views_raw is None or views_raw == []:
        return []
    if not _is_seq(views_raw):
        raise ValueError("compact view must be positions and connectors")
    if views_raw and all(_is_int_like(row) for row in views_raw):
        raise ValueError("compact view must be positions and connectors")
    first = views_raw[0]
    if _looks_like_position_list(first):
        positions, extra = _split_rows(first)
        connectors = extra
        if len(views_raw) > 1 and _looks_like_connector_list(views_raw[1]):
            _, more = _split_rows(views_raw[1])
            connectors = connectors + more
        elif len(views_raw) > 1 and _is_connector_row(views_raw[1]):
            connectors.append(views_raw[1])
        return [(positions, connectors)]
    return [_coerce_one_view(view_raw) for view_raw in views_raw]


def _parse_position(pos: Any) -> tuple[int, Any, Any] | None:
    if _is_int_like(pos) or not _is_seq(pos) or len(pos) < 3:
        return None
    try:
        return int(pos[0]), pos[1], pos[2]
    except (TypeError, ValueError):
        return None


def _parse_connector(pair: Any) -> tuple[int, int] | None:
    if _is_int_like(pair) or not _is_seq(pair) or len(pair) < 2:
        return None
    try:
        return int(pair[0]), int(pair[1])
    except (TypeError, ValueError):
        return None


def compact_to_model(payload: dict[str, Any]) -> Model:
    if not isinstance(payload, dict):
        raise ValueError("unrecognized diagram format")
    if _is_full_model(payload) and not _is_compact(payload):
        model = _clone(payload)
        if not model.get("views"):
            model["views"] = [_empty_view()]
        view = model["views"][0]
        view.setdefault("items", [])
        view.setdefault("connectors", [])
        _normalize_view_zones(view)
        model.setdefault("colors", [dict(color) for color in DEFAULT_COLORS])
        used = {item.get("icon") for item in model.get("items") or [] if item.get("icon")}
        model["icons"] = [
            icon for icon in (model.get("icons") or []) if icon.get("id") in used
        ]
        for item in model.get("items") or []:
            icon_id = item.get("icon")
            if isinstance(icon_id, str) and icon_id:
                _ensure_icon(model, icon_id)
        return sanitize_model(model)
    if not _is_compact(payload):
        raise ValueError("unrecognized diagram format")

    model = empty_model()
    model["title"] = str(payload.get("t") or "Untitled")
    items_raw = payload.get("i") or []
    if not _is_seq(items_raw):
        raise ValueError("compact item must be [name, icon]")
    item_ids: list[str] = []
    items: list[dict[str, Any]] = []
    for entry in items_raw:
        name, icon, description = _coerce_compact_item(entry)
        icon_id, _ = resolve_icon(icon if isinstance(icon, str) else None)
        item_id = _new_id()
        items.append(
            {
                "id": item_id,
                "name": str(name),
                "description": "" if description is None else str(description),
                "icon": icon_id,
            }
        )
        item_ids.append(item_id)
        _ensure_icon(model, icon_id)
    model["items"] = items

    views_out: list[dict[str, Any]] = []
    for positions, connectors_raw in _coerce_views(payload.get("v") or []):
        view = _empty_view()
        view_items: list[dict[str, Any]] = []
        for pos in positions:
            parsed = _parse_position(pos)
            if parsed is None:
                continue
            idx, x, y = parsed
            if idx < 0 or idx >= len(item_ids):
                continue
            view_items.append({"id": item_ids[idx], "tile": {"x": x, "y": y}})
        connectors: list[dict[str, Any]] = []
        for pair in connectors_raw:
            parsed_pair = _parse_connector(pair)
            if parsed_pair is None:
                continue
            from_idx, to_idx = parsed_pair
            if from_idx < 0 or to_idx < 0 or from_idx >= len(item_ids) or to_idx >= len(item_ids):
                continue
            connectors.append(
                {
                    "id": _new_id(),
                    "anchors": [
                        {"id": _new_id(), "ref": {"item": item_ids[from_idx]}},
                        {"id": _new_id(), "ref": {"item": item_ids[to_idx]}},
                    ],
                }
            )
        view["items"] = view_items
        view["connectors"] = connectors
        views_out.append(view)
    model["views"] = views_out or [_empty_view()]
    primary = model["views"][0]
    rectangles_raw = payload.get("r") or payload.get("rectangles") or []
    textboxes_raw = payload.get("b") or payload.get("tb") or payload.get("textBoxes") or []
    if _is_seq(rectangles_raw):
        for row in rectangles_raw:
            rect = _parse_rectangle_row(row)
            if rect is not None:
                primary.setdefault("rectangles", []).append(rect)
    if _is_seq(textboxes_raw):
        for row in textboxes_raw:
            box = _parse_textbox_row(row)
            if box is not None:
                primary.setdefault("textBoxes", []).append(box)
    _normalize_view_zones(primary)
    return sanitize_model(model)


def to_compact(model: Model) -> dict[str, Any]:
    items = model.get("items") or []
    id_to_index = {item["id"]: index for index, item in enumerate(items)}
    compact_items = [
        [
            item.get("name") or "",
            item.get("icon") or DEFAULT_ICON,
            item.get("description") or "",
        ]
        for item in items
    ]
    compact_views: list[list[Any]] = []
    for view in model.get("views") or []:
        positions = []
        for view_item in view.get("items") or []:
            idx = id_to_index[view_item["id"]]
            tile = view_item.get("tile") or {}
            positions.append([idx, tile.get("x", 0), tile.get("y", 0)])
        connectors = []
        for connector in view.get("connectors") or []:
            ids = _anchor_item_ids(connector)
            if len(ids) >= 2 and ids[0] in id_to_index and ids[1] in id_to_index:
                connectors.append([id_to_index[ids[0]], id_to_index[ids[1]]])
        compact_views.append([positions, connectors])
    compact: dict[str, Any] = {
        "t": model.get("title") or "",
        "i": compact_items,
        "v": compact_views,
        "_": {"f": "compact", "v": "1.0"},
    }
    primary = (model.get("views") or [{}])[0]
    rectangles: list[list[Any]] = []
    for rect in primary.get("rectangles") or []:
        if not isinstance(rect, dict):
            continue
        origin = rect.get("from") or {}
        dest = rect.get("to") or {}
        row: list[Any] = [
            origin.get("x", 0),
            origin.get("y", 0),
            dest.get("x", 0),
            dest.get("y", 0),
        ]
        if rect.get("color"):
            row.append(rect.get("color"))
        rectangles.append(row)
    boxes: list[list[Any]] = []
    for box in primary.get("textBoxes") or []:
        if not isinstance(box, dict):
            continue
        tile = box.get("tile") or {}
        content = str(box.get("content") or "").strip()
        if not content:
            continue
        boxes.append([tile.get("x", 0), tile.get("y", 0), content])
    if rectangles:
        compact["r"] = rectangles
    if boxes:
        compact["b"] = boxes
    return compact


def _chebyshev(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _snap_coord(value: float) -> int:
    return int(round(float(value)))


def _item_tiles(
    view: dict[str, Any], *, skip_id: str | None = None
) -> list[tuple[float, float]]:
    occupied: list[tuple[float, float]] = []
    skip = str(skip_id) if skip_id else None
    for view_item in view.get("items") or []:
        if skip is not None and str(view_item.get("id") or "") == skip:
            continue
        tile = _as_tile(view_item.get("tile") or {})
        if tile is None:
            continue
        occupied.append((tile["x"], tile["y"]))
    return occupied


def _tile_free(tile: tuple[float, float], occupied: list[tuple[float, float]]) -> bool:
    return all(_chebyshev(tile, other) >= MIN_GAP for other in occupied)


def _nudge_tile(
    x: int | float,
    y: int | float,
    occupied: list[tuple[float, float]],
    *,
    bound: int = _NUDGE_BOUND,
) -> tuple[int, int] | None:
    requested = (float(_snap_coord(x)), float(_snap_coord(y)))
    if _tile_free(requested, occupied):
        return int(requested[0]), int(requested[1])
    for radius in range(1, bound + 1):
        best_key: tuple[float, int, int, int, int] | None = None
        found: tuple[float, float] | None = None
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if max(abs(dx), abs(dy)) != radius:
                    continue
                cand = (requested[0] + dx, requested[1] + dy)
                if not _tile_free(cand, occupied):
                    continue
                key = (float(dx * dx + dy * dy), abs(dy), abs(dx), dy, dx)
                if best_key is None or key < best_key:
                    best_key = key
                    found = cand
        if found is not None:
            return int(_snap_coord(found[0])), int(_snap_coord(found[1]))
    return None


def _resolve_tile(
    view: dict[str, Any],
    x: int | float,
    y: int | float,
    *,
    name: str,
    skip_id: str | None = None,
) -> tuple[int, int]:
    placed = _nudge_tile(
        _snap_coord(x),
        _snap_coord(y),
        _item_tiles(view, skip_id=skip_id),
    )
    if placed is None:
        raise ValueError(f"could not place {name}")
    return placed


def add_item(
    model: Model,
    name: str,
    icon: str,
    description: str,
    x: int | float,
    y: int | float,
) -> tuple[Model, str]:
    _require_unique_name(model, name)
    chosen = (icon or "").strip()
    if not chosen or chosen.lower() == DEFAULT_ICON:
        guessed = icon_for_name(name)
        if guessed:
            chosen = guessed
    icon_id, used_fallback = resolve_icon(chosen)
    next_model = _clone(model)
    item_id = _new_id()
    next_model.setdefault("items", []).append(
        {
            "id": item_id,
            "name": name,
            "description": description or "",
            "icon": icon_id,
        }
    )
    view = _primary_view(next_model)
    px, py = _resolve_tile(view, x, y, name=name)
    view.setdefault("items", []).append({"id": item_id, "tile": {"x": px, "y": py}})
    view.setdefault("connectors", [])
    _ensure_icon(next_model, icon_id)
    msg = f"added {name} · {px},{py}"
    if used_fallback:
        original = icon or ""
        msg = f"added {name} · {px},{py} (unknown icon {original}, using {DEFAULT_ICON})"
    return next_model, msg


def move_item(model: Model, name: str, x: int | float, y: int | float) -> tuple[Model, str]:
    item = _item_by_name(model, name)
    next_model = _clone(model)
    next_item = _item_by_name(next_model, name)
    view = _primary_view(next_model)
    view_item = _view_item(view, next_item["id"])
    px, py = _resolve_tile(view, x, y, name=name, skip_id=next_item["id"])
    if view_item is None:
        view.setdefault("items", []).append({"id": item["id"], "tile": {"x": px, "y": py}})
    else:
        view_item["tile"] = {"x": px, "y": py}
    return next_model, f"moved {name} · {px},{py}"


def update_item(
    model: Model,
    name: str,
    *,
    description: str | None = None,
    icon: str | None = None,
    new_name: str | None = None,
) -> tuple[Model, str]:
    _item_by_name(model, name)
    if new_name is not None and new_name != name:
        _require_unique_name(model, new_name)
    next_model = _clone(model)
    item = _item_by_name(next_model, name)
    if new_name is not None:
        item["name"] = new_name
    if description is not None:
        item["description"] = description
    if icon is not None:
        icon_id, _ = resolve_icon(icon)
        item["icon"] = icon_id
        _ensure_icon(next_model, icon_id)
    label = item["name"]
    return next_model, f"updated {label}"


def remove_item(model: Model, name: str) -> tuple[Model, str]:
    item = _item_by_name(model, name)
    item_id = item["id"]
    next_model = _clone(model)
    next_model["items"] = [entry for entry in next_model.get("items") or [] if entry.get("id") != item_id]
    for view in next_model.get("views") or []:
        view["items"] = [entry for entry in view.get("items") or [] if entry.get("id") != item_id]
        view["connectors"] = [
            connector
            for connector in view.get("connectors") or []
            if item_id not in _anchor_item_ids(connector)
        ]
    return next_model, f"removed {name}"


def connect(
    model: Model,
    from_name: str,
    to_name: str,
    label: str | None = None,
) -> tuple[Model, str]:
    from_item = _item_by_name(model, from_name)
    to_item = _item_by_name(model, to_name)
    if already_connected(model, from_item["id"], to_item["id"]):
        return model, f"already connected {from_name} to {to_name}"
    next_model = _clone(model)
    view = _primary_view(next_model)
    connectors = view.setdefault("connectors", [])
    connector: dict[str, Any] = {
        "id": _new_id(),
        "anchors": [
            {"id": _new_id(), "ref": {"item": from_item["id"]}},
            {"id": _new_id(), "ref": {"item": to_item["id"]}},
        ],
    }
    if label:
        connector["description"] = label
    connectors.append(connector)
    msg = f"connected {from_name} to {to_name}"
    if label:
        msg = f"{msg} ({label})"
    return next_model, msg


def disconnect(model: Model, from_name: str, to_name: str) -> tuple[Model, str]:
    from_item = _item_by_name(model, from_name)
    to_item = _item_by_name(model, to_name)
    next_model = _clone(model)
    view = _primary_view(next_model)
    before = view.get("connectors") or []
    view["connectors"] = [
        connector
        for connector in before
        if not _connector_between(connector, from_item["id"], to_item["id"])
    ]
    return next_model, f"disconnected {from_name} from {to_name}"


def _int_tile(value: Any) -> dict[str, int] | None:
    tile = _as_tile(value)
    if tile is None:
        return None
    try:
        return {"x": _snap_coord(tile["x"]), "y": _snap_coord(tile["y"])}
    except (TypeError, ValueError, KeyError):
        return None


def sanitize_model(model: Model) -> Model:
    """Rebuild a FossFLOW-safe Isoflow model. Drops broken refs; snaps tiles to ints."""
    source = model if isinstance(model, dict) else {}
    next_model = empty_model()
    title = str(source.get("title") or "").strip() or "Untitled"
    next_model["title"] = title
    if source.get("version"):
        next_model["version"] = str(source.get("version"))
    colors: list[dict[str, Any]] = []
    seen_colors: set[str] = set()
    for raw in source.get("colors") or []:
        if not isinstance(raw, dict):
            continue
        color_id = str(raw.get("id") or "").strip()
        value = str(raw.get("value") or "").strip()
        if not color_id or not value or color_id in seen_colors:
            continue
        colors.append({"id": color_id, "value": value})
        seen_colors.add(color_id)
    if colors:
        next_model["colors"] = colors
    color_ids = {str(color["id"]) for color in next_model["colors"]}

    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw in source.get("items") or []:
        if not isinstance(raw, dict):
            continue
        item_id = str(raw.get("id") or "").strip() or _new_id()
        if item_id in seen_ids:
            continue
        name = str(raw.get("name") or "").strip()
        if not name:
            continue
        icon_raw = raw.get("icon")
        icon_id, _ = resolve_icon(icon_raw if isinstance(icon_raw, str) else None)
        items.append(
            {
                "id": item_id,
                "name": name,
                "description": "" if raw.get("description") is None else str(raw.get("description")),
                "icon": icon_id,
            }
        )
        seen_ids.add(item_id)
        _ensure_icon(next_model, icon_id)
    next_model["items"] = items
    item_ids = {item["id"] for item in items}

    views_out: list[dict[str, Any]] = []
    for raw_view in source.get("views") or []:
        if not isinstance(raw_view, dict):
            continue
        view = _empty_view()
        view_id = str(raw_view.get("id") or "").strip()
        if view_id:
            view["id"] = view_id
        name = str(raw_view.get("name") or "").strip()
        if name:
            view["name"] = name
        used_view: set[str] = set()
        view_items: list[dict[str, Any]] = []
        for raw_item in raw_view.get("items") or []:
            if not isinstance(raw_item, dict):
                continue
            vid = str(raw_item.get("id") or "")
            if vid not in item_ids or vid in used_view:
                continue
            tile = _int_tile(raw_item.get("tile"))
            if tile is None:
                continue
            entry: dict[str, Any] = {"id": vid, "tile": tile}
            label_h = _as_number(raw_item.get("labelHeight"))
            if label_h is not None:
                entry["labelHeight"] = float(label_h)
            view_items.append(entry)
            used_view.add(vid)
        occupied = [(row["tile"]["x"], row["tile"]["y"]) for row in view_items]
        for item in items:
            if item["id"] in used_view:
                continue
            placed = _nudge_tile(0, 0, occupied)
            if placed is None:
                continue
            view_items.append({"id": item["id"], "tile": {"x": placed[0], "y": placed[1]}})
            occupied.append(placed)
            used_view.add(item["id"])
        view["items"] = view_items
        view_item_ids = {row["id"] for row in view_items}

        connectors: list[dict[str, Any]] = []
        seen_pairs: set[frozenset[str]] = set()
        for raw_conn in raw_view.get("connectors") or []:
            if not isinstance(raw_conn, dict):
                continue
            anchors_out: list[dict[str, Any]] = []
            for raw_anchor in raw_conn.get("anchors") or []:
                if not isinstance(raw_anchor, dict):
                    continue
                ref = raw_anchor.get("ref") or {}
                if not isinstance(ref, dict):
                    continue
                item_ref = str(ref.get("item") or "")
                if not item_ref or item_ref not in view_item_ids:
                    continue
                anchors_out.append(
                    {
                        "id": str(raw_anchor.get("id") or _new_id()),
                        "ref": {"item": item_ref},
                    }
                )
            if len(anchors_out) < 2:
                continue
            pair = frozenset({anchors_out[0]["ref"]["item"], anchors_out[1]["ref"]["item"]})
            if len(pair) < 2 or pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            connector: dict[str, Any] = {
                "id": str(raw_conn.get("id") or _new_id()),
                "anchors": anchors_out[:2],
            }
            desc = raw_conn.get("description")
            if isinstance(desc, str) and desc.strip():
                connector["description"] = desc.strip()
            if raw_conn.get("color"):
                color = _palette_color(raw_conn.get("color"))
                if color and color in color_ids:
                    connector["color"] = color
            width = _as_number(raw_conn.get("width"))
            if width is not None:
                connector["width"] = float(width)
            style = str(raw_conn.get("style") or "").upper()
            if style in ("SOLID", "DOTTED", "DASHED"):
                connector["style"] = style
            connectors.append(connector)
        view["connectors"] = connectors

        rectangles: list[dict[str, Any]] = []
        for raw_rect in raw_view.get("rectangles") or []:
            rect = normalize_rectangle(raw_rect)
            if rect is None:
                continue
            origin = _int_tile(rect.get("from"))
            dest = _int_tile(rect.get("to"))
            if origin is None or dest is None:
                continue
            rect["from"] = origin
            rect["to"] = dest
            if rect.get("color") and rect["color"] not in color_ids:
                rect["color"] = "color1"
            rectangles.append(rect)
        view["rectangles"] = rectangles

        boxes: list[dict[str, Any]] = []
        for raw_box in raw_view.get("textBoxes") or []:
            box = normalize_textbox(raw_box)
            if box is None:
                continue
            tile = _int_tile(box.get("tile"))
            if tile is None:
                continue
            box["tile"] = tile
            boxes.append(box)
        view["textBoxes"] = boxes
        views_out.append(view)

    next_model["views"] = views_out or [_empty_view()]
    used_icons = {item.get("icon") for item in items if item.get("icon")}
    icons_out: list[dict[str, Any]] = []
    seen_icon: set[str] = set()
    for raw_icon in list(source.get("icons") or []) + list(next_model.get("icons") or []):
        if not isinstance(raw_icon, dict):
            continue
        icon_id = str(raw_icon.get("id") or "")
        url = str(raw_icon.get("url") or "")
        name = str(raw_icon.get("name") or icon_id)
        if not icon_id or icon_id not in used_icons or icon_id in seen_icon or not url:
            continue
        entry: dict[str, Any] = {"id": icon_id, "name": name, "url": url}
        if raw_icon.get("collection"):
            entry["collection"] = str(raw_icon.get("collection"))
        if "isIsometric" in raw_icon:
            entry["isIsometric"] = bool(raw_icon.get("isIsometric"))
        icons_out.append(entry)
        seen_icon.add(icon_id)
    for icon_id in used_icons:
        if icon_id in seen_icon:
            continue
        _ensure_icon(next_model, str(icon_id))
        for raw_icon in next_model.get("icons") or []:
            if raw_icon.get("id") == icon_id and raw_icon.get("url"):
                icons_out.append(raw_icon)
                seen_icon.add(str(icon_id))
                break
    next_model["icons"] = icons_out
    return next_model


def replace_diagram(payload: dict[str, Any]) -> tuple[Model, str]:
    next_model = compact_to_model(payload)
    count = len(next_model.get("items") or [])
    return next_model, f"replaced diagram · {count} items"


def coerce_diagram(payload: Any) -> Model:
    if not payload:
        return empty_model()
    if not isinstance(payload, dict):
        raise ValueError("unrecognized diagram format")
    return compact_to_model(payload)


def client_diagram(model: Model) -> Model:
    """Isoflow model with only icons referenced by items (client merges the rest)."""
    safe = sanitize_model(model)
    used = {item.get("icon") for item in safe.get("items") or [] if item.get("icon")}
    icons = [icon for icon in (safe.get("icons") or []) if icon.get("id") in used]
    out = dict(safe)
    out["icons"] = icons
    return out
