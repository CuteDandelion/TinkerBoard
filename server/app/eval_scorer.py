"""Pure scorer for live-tool gold traces. No LLM. No hosted RAGAS."""

from __future__ import annotations

import re
from typing import Any

from app.icons import DEFAULT_ICON
from app.nodes.common import is_placing_two_adds

SLICES = frozenset(
    {
        "hello",
        "greeting",
        "surgical",
        "architecture",
        "edge",
        "multi-turn",
        "mixed-cloud",
        "conversation",
    }
)
SLICE_GROUPS = {
    "hello": ("hello", "greeting"),
    "surgical": ("surgical",),
    "architecture": ("architecture",),
    "edge": ("edge", "mixed-cloud"),
    "multi-turn": ("multi-turn",),
    "conversation": ("conversation",),
}
MUTATING_SLICES = frozenset(
    {"surgical", "architecture", "edge", "multi-turn", "mixed-cloud", "conversation"}
)

_ARTICLE = re.compile(r"(?i)^(an?|the)\s+")
_STOP = frozenset(
    """
    a an the and or to of for with on in so that this is are was be as at by from
    it its we you they i me my your our hello hi hey thanks thank ready sketch
    help can how what who today please tinkerboard assistant
    when board added connected moved updated removed replaced disconnected
    writing looking drafting placing matching reviewing revising
    """.split()
)
MUTATING_TOOLS = frozenset(
    {
        "add_item",
        "move_item",
        "update_item",
        "remove_item",
        "connect",
        "disconnect",
        "add_rectangle",
        "add_text",
        "replace_diagram",
    }
)
_ADD_TITLE = re.compile(
    r"(?i)^add\s+(?:an?\s+|the\s+)?(.+?)(?:\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+(?:\.\d+)?)?$"
)
_CONNECTED = re.compile(r"(?i)^connected\s+(.+?)\s+to\s+(.+)$")
_ADDED = re.compile(r"(?i)^added\s+(.+?)(?:\s+·|\s+at\s+|$)")


def _norm(name: str) -> str:
    return _ARTICLE.sub("", (name or "").strip()).strip().lower()


def _match_name(present: set[str], name: str) -> str | None:
    want = _norm(name)
    if not want:
        return None
    if want in present:
        return want
    for have in present:
        if want in have or have in want:
            return have
    return None


def _f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def item_scores(predicted: list[str], gold: list[str]) -> dict[str, float]:
    present = {_norm(name) for name in predicted if _norm(name)}
    used: set[str] = set()
    tp = 0
    for name in gold:
        matched = _match_name(present - used, name)
        if matched is None:
            continue
        used.add(matched)
        tp += 1
    fp = max(0, len(present) - tp)
    fn = max(0, len(gold) - tp)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": _f1(precision, recall),
        "tp": float(tp),
        "fp": float(fp),
        "fn": float(fn),
    }


def _pairs(raw: list[Any]) -> set[frozenset[str]]:
    pairs: set[frozenset[str]] = set()
    for item in raw or []:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        left, right = _norm(str(item[0])), _norm(str(item[1]))
        if left and right:
            pairs.add(frozenset({left, right}))
    return pairs


def connector_f1(predicted: list[Any], gold: list[Any]) -> float:
    pred_pairs = _pairs(predicted)
    gold_pairs = _pairs(gold)
    if not gold_pairs and not pred_pairs:
        return 1.0
    if not gold_pairs or not pred_pairs:
        return 0.0
    tp = 0
    remaining = set(pred_pairs)
    for pair in gold_pairs:
        gold_names = list(pair)
        hit = None
        for candidate in remaining:
            have = list(candidate)
            if _match_name(set(have), gold_names[0]) and _match_name(
                set(have), gold_names[1]
            ):
                hit = candidate
                break
        if hit is not None:
            remaining.remove(hit)
            tp += 1
    fp = len(pred_pairs) - tp
    fn = len(gold_pairs) - tp
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    return _f1(precision, recall)


def rectangle_hit(count: int, min_rectangles: int) -> float:
    if min_rectangles <= 0:
        return 1.0
    return 1.0 if int(count) >= int(min_rectangles) else 0.0


def description_coverage(descriptions: list[Any], item_count: int | None = None) -> float:
    texts = [str(item or "").strip() for item in (descriptions or [])]
    n = int(item_count) if item_count is not None else len(texts)
    if n <= 0:
        return 1.0
    filled = sum(1 for text in texts if text)
    return filled / n


_CAPACITY_TOKEN = re.compile(
    r"(?i)\b(autoscale|autoscaled|rps|qps|users?|viewers?|burst|fixed(?:\s+size)?)\b"
)
_CAPACITY_NUMBER = re.compile(r"\d")


def capacity_clause_coverage(descriptions: list[Any], item_count: int | None = None) -> float:
    texts = [str(item or "").strip() for item in (descriptions or [])]
    n = int(item_count) if item_count is not None else len(texts)
    if n <= 0:
        return 1.0
    hits = sum(
        1 for text in texts if _CAPACITY_TOKEN.search(text) and _CAPACITY_NUMBER.search(text)
    )
    return hits / n


def icon_non_default_rate(icons: list[Any], item_count: int | None = None) -> float:
    values = [str(item or "").strip() for item in (icons or [])]
    n = int(item_count) if item_count is not None else len(values)
    if n <= 0:
        return 1.0
    nonempty = [value for value in values if value]
    if not nonempty:
        return 0.0 if n else 1.0
    non_default = sum(1 for value in nonempty if value != DEFAULT_ICON)
    return non_default / n


def label_visible(names: list[Any]) -> float:
    labels = [str(name or "").strip() for name in (names or [])]
    if not labels:
        return 1.0
    return 1.0 if all(labels) else 0.0


def zone_color_distinct(colors: list[Any], min_rectangles: int = 0) -> float:
    if int(min_rectangles) <= 0:
        return 1.0
    present = [str(color or "").strip() for color in (colors or []) if str(color or "").strip()]
    return 1.0 if len(present) >= 2 and len(set(present)) >= 2 else 0.0


def zone_labeled(text_boxes: list[Any], min_rectangles: int = 0) -> float:
    if int(min_rectangles) <= 0:
        return 1.0
    labels = [str(box or "").strip() for box in (text_boxes or []) if str(box or "").strip()]
    return 1.0 if len(labels) >= 2 else 0.0


def _chebyshev(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _as_tile_pair(raw: Any) -> tuple[float, float] | None:
    if isinstance(raw, dict):
        x, y = raw.get("x"), raw.get("y")
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            return float(x), float(y)
        return None
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        x, y = raw[0], raw[1]
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            return float(x), float(y)
    return None


def spacing_ok(tiles: list[Any], *, min_gap: float = 3.0) -> float:
    points: list[tuple[float, float]] = []
    for raw in tiles or []:
        pair = _as_tile_pair(raw)
        if pair is not None:
            points.append(pair)
    if len(points) < 2:
        return 1.0
    gap = min(
        _chebyshev(a, b)
        for index, a in enumerate(points)
        for b in points[index + 1 :]
    )
    return 1.0 if gap >= min_gap else 0.0


def surgical_preserved(prior_ids: list[Any], current_ids: list[Any]) -> float:
    prior = [str(item) for item in (prior_ids or []) if str(item)]
    if not prior:
        return 1.0
    have = {str(item) for item in (current_ids or []) if str(item)}
    return 1.0 if set(prior).issubset(have) else 0.0


def _diagram_counts(snapshot: Any) -> tuple[int, int]:
    if not isinstance(snapshot, dict):
        return 0, 0
    items = snapshot.get("items")
    if isinstance(items, int):
        n_items = items
    elif isinstance(items, list):
        n_items = len(items)
    else:
        names = snapshot.get("names")
        n_items = len(names) if isinstance(names, list) else 0
    connectors = snapshot.get("connectors")
    if isinstance(connectors, int):
        n_conn = connectors
    elif isinstance(connectors, list):
        n_conn = len(connectors)
    else:
        n_conn = 0
    return n_items, n_conn


def one_at_a_time(
    diagrams: list[Any] | None,
    tools: list[str] | None,
    *,
    mutating_count: int | None = None,
) -> float:
    mutating = [name for name in (tools or []) if name in MUTATING_TOOLS]
    n_mut = int(mutating_count) if mutating_count is not None else len(mutating)
    if n_mut <= 0:
        return 1.0
    if not diagrams:
        return 1.0
    counts = [_diagram_counts(item) for item in (diagrams or [])]
    growing = sum(
        1
        for prev, nxt in zip(counts, counts[1:])
        if nxt[0] > prev[0] or nxt[1] > prev[1]
    )
    dumped = "replace_diagram" in mutating and (counts[-1][0] if counts else 0) > 1
    if dumped and growing < 2:
        return 0.0
    if n_mut == 1:
        return 1.0
    return 1.0 if growing >= 2 or len(counts) >= 2 and growing >= 1 else 0.0


def replace_gated_score(
    *,
    expects_gate: bool,
    awaiting_choice: bool,
    items_wiped: bool,
    replace_applied: bool,
) -> float:
    if not expects_gate:
        return 1.0
    if items_wiped or replace_applied:
        return 0.0
    return 1.0 if awaiting_choice and not items_wiped else 0.0


def forbidden_icon_hit(icons: list[Any], prefixes: list[str] | None) -> float:
    if not prefixes:
        return 1.0
    lowered = [str(icon or "").strip().lower() for icon in (icons or [])]
    for icon in lowered:
        if any(icon.startswith(prefix.lower()) for prefix in prefixes if prefix):
            return 0.0
    return 1.0


_CLASS_NAME_RE = {
    "aws": re.compile(
        r"(?i)\b(gke|aks|cloud run|cloud sql|azure functions|cosmos db|blob storage|"
        r"memorystore|front door|container apps)\b"
    ),
    "gcp": re.compile(
        r"(?i)\b(ecs|eks|lambda|cloudfront|dynamodb|elasticache|api gateway|aks|"
        r"app runner|amplify|alb|rds)\b"
    ),
    "azure": re.compile(
        r"(?i)\b(ecs|eks|lambda|cloudfront|gke|cloud run|cloud sql|dynamodb|"
        r"elasticache|app runner)\b"
    ),
    "on-prem": re.compile(
        r"(?i)\b(cloudfront|lambda|ecs|eks|gke|aks|cloud run|dynamodb|api gateway|"
        r"elasticache|app runner|\bs3\b|cloud sql|cosmos|front door)\b"
    ),
}
_CLASS_ICON_PREFIXES = {
    "aws": ("azure-", "gcp-"),
    "gcp": ("aws-", "azure-"),
    "azure": ("aws-", "gcp-"),
    "on-prem": ("aws-", "azure-", "gcp-"),
}


def class_forbidden_icon_prefixes(placement: str | None) -> list[str]:
    klass = (placement or "").strip().lower()
    return list(_CLASS_ICON_PREFIXES.get(klass) or ())


def placement_hit(
    *,
    placement: str,
    items: list[str],
    icons: list[Any] | None = None,
) -> float:
    klass = (placement or "").strip().lower()
    if klass in {"", "none", "unspecified", "any"}:
        return 1.0
    if not items and not icons:
        return 1.0
    names = " ".join(str(item or "") for item in items)
    pattern = _CLASS_NAME_RE.get(klass)
    if pattern and pattern.search(names):
        return 0.0
    prefixes = class_forbidden_icon_prefixes(klass)
    if prefixes and forbidden_icon_hit(list(icons or []), prefixes) == 0.0:
        return 0.0
    return 1.0


def expects_choices_hit(
    *,
    expects_choices: Any,
    awaiting_choice: bool,
    n_items: int,
) -> float:
    if expects_choices is None:
        return 1.0
    if expects_choices:
        return 1.0 if awaiting_choice or n_items > 0 else 0.0
    return 1.0 if n_items == 0 else 0.0


def tool_diff(predicted: list[str], gold: list[str] | None) -> dict[str, list[str]]:
    if gold is None:
        return {"extras": [], "missing": []}
    pred = {name for name in predicted if name in MUTATING_TOOLS}
    want = {name for name in gold if name in MUTATING_TOOLS}
    return {
        "extras": sorted(pred - want),
        "missing": sorted(want - pred),
    }


def _add_names(todos: list[str]) -> list[str]:
    names: list[str] = []
    for title in todos or []:
        match = _ADD_TITLE.match((title or "").strip())
        if not match:
            continue
        name = match.group(1).strip()
        if name:
            names.append(name)
        if len(names) >= 2:
            break
    return names


def chip_coverage(
    chips: list[str],
    *,
    todos: list[str] | None = None,
    tools: list[str] | None = None,
) -> float:
    mutating = [name for name in (tools or []) if name in MUTATING_TOOLS]
    later = len(mutating) >= 2 or len(chips) >= 2
    if not later:
        return 1.0
    names = _add_names(todos or [])
    if any(is_placing_two_adds(chip) for chip in chips):
        return 0.0
    if len(names) >= 2:
        target = f"placing {names[0]} and {names[1]}".lower()
        if any(chip.strip().lower() == target for chip in chips):
            return 0.0
    return 1.0


def _spoken_candidates(text: str) -> set[str]:
    candidates: set[str] = set()
    for match in re.finditer(
        r"\b([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)*)\b", text or ""
    ):
        phrase = _norm(match.group(1))
        if phrase and phrase not in _STOP:
            candidates.add(phrase)
    return candidates


def spoken_faithfulness(
    spoken: str,
    board_names: list[str],
    allowlist: list[str] | None = None,
) -> float:
    allowed = {_norm(name) for name in list(board_names) + list(allowlist or []) if _norm(name)}
    if not allowed:
        return 1.0
    candidates = _spoken_candidates(spoken)
    extra = []
    for name in candidates:
        if name in _STOP:
            continue
        if not allowed:
            extra.append(name)
            continue
        if _match_name(allowed, name) is None:
            extra.append(name)
    return 0.0 if extra else 1.0


def gold_expected(fixture: dict[str, Any]) -> dict[str, Any]:
    items = fixture.get("expected_items")
    if items is None:
        items = fixture.get("expected_item_names")
    connectors = fixture.get("expected_connectors")
    if connectors is None:
        connectors = fixture.get("expected_connector_pairs")
    allow = fixture.get("spoken_allowlist")
    if allow is None:
        allow = fixture.get("spoken_name_allowlist")
    tools = fixture.get("expected_tools")
    prefixes = fixture.get("forbidden_icon_prefixes")
    placement = str(fixture.get("placement") or "")
    forbidden = list(prefixes or []) or class_forbidden_icon_prefixes(placement)
    return {
        "expected_items": list(items or []),
        "expected_connectors": list(connectors or []),
        "min_rectangles": int(fixture.get("min_rectangles") or 0),
        "expected_tools": list(tools) if tools is not None else None,
        "spoken_allowlist": list(allow or []),
        "todos": [str(title) for title in (fixture.get("todos") or [])],
        "expects_replace_gate": bool(fixture.get("expects_replace_gate")),
        "forbidden_icon_prefixes": forbidden,
        "prior_ids": [str(item) for item in (fixture.get("prior_ids") or [])],
        "placement": placement,
        "scale": str(fixture.get("scale") or ""),
        "expects_choices": fixture.get("expects_choices"),
    }


def is_gold_fixture(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    if str(payload.get("slice") or "") not in SLICES:
        return False
    return "expected_items" in payload or "expected_item_names" in payload


def is_live_dump(payload: Any) -> bool:
    if not isinstance(payload, dict) or is_gold_fixture(payload):
        return False
    return bool(
        payload.get("diagrams")
        or payload.get("model")
        or payload.get("phases")
        or payload.get("tools")
        or payload.get("predicted")
    )


def extract_from_model(model: dict[str, Any] | None) -> dict[str, Any]:
    empty = {
        "items": [],
        "connectors": [],
        "rectangles": 0,
        "item_ids": [],
        "descriptions": [],
        "icons": [],
        "tiles": [],
        "rectangle_colors": [],
        "text_boxes": [],
    }
    if not isinstance(model, dict):
        return empty
    items: list[str] = []
    item_ids: list[str] = []
    descriptions: list[str] = []
    icons: list[str] = []
    id_to_name: dict[str, str] = {}
    for item in model.get("items") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        item_id = str(item.get("id") or "").strip()
        if item_id:
            item_ids.append(item_id)
            if name:
                id_to_name[item_id] = name
        if name:
            items.append(name)
            descriptions.append(str(item.get("description") or "").strip())
            icons.append(str(item.get("icon") or "").strip())
    views = model.get("views") or []
    view = views[0] if views and isinstance(views[0], dict) else {}
    tile_by_id: dict[str, tuple[float, float]] = {}
    for view_item in view.get("items") or []:
        if not isinstance(view_item, dict):
            continue
        item_id = str(view_item.get("id") or "").strip()
        pair = _as_tile_pair(view_item.get("tile"))
        if item_id and pair is not None:
            tile_by_id[item_id] = pair
    tiles: list[tuple[float, float]] = []
    for item in model.get("items") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        item_id = str(item.get("id") or "").strip()
        if name and item_id in tile_by_id:
            tiles.append(tile_by_id[item_id])
    pairs: list[list[str]] = []
    for connector in view.get("connectors") or []:
        if not isinstance(connector, dict):
            continue
        ids: list[str] = []
        for anchor in connector.get("anchors") or []:
            if not isinstance(anchor, dict):
                continue
            ref = anchor.get("ref") or {}
            item_id = ref.get("item") if isinstance(ref, dict) else None
            if item_id:
                ids.append(str(item_id))
        if len(ids) >= 2:
            left, right = id_to_name.get(ids[0]), id_to_name.get(ids[1])
            if left and right:
                pairs.append([left, right])
    colors: list[str] = []
    for rect in view.get("rectangles") or []:
        if not isinstance(rect, dict):
            continue
        color = str(rect.get("color") or "").strip()
        if color:
            colors.append(color)
    boxes: list[str] = []
    for box in view.get("textBoxes") or []:
        if not isinstance(box, dict):
            continue
        content = str(box.get("content") or box.get("text") or box.get("label") or "").strip()
        if content:
            boxes.append(content)
    return {
        "items": items,
        "connectors": pairs,
        "rectangles": len(view.get("rectangles") or []),
        "item_ids": item_ids,
        "descriptions": descriptions,
        "icons": icons,
        "tiles": tiles,
        "rectangle_colors": colors,
        "text_boxes": boxes,
    }


def _tool_names(raw: Any) -> list[str]:
    names: list[str] = []
    for item in raw or []:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict) and item.get("name"):
            names.append(str(item.get("name")))
    return names


def _pairs_from_tools(raw: Any) -> list[list[str]]:
    pairs: list[list[str]] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        summary = str(item.get("summary") or "").strip()
        match = _CONNECTED.match(summary)
        if match:
            pairs.append([match.group(1).strip(), match.group(2).strip()])
    return pairs


def _items_from_tools(raw: Any) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        summary = str(item.get("summary") or "").strip()
        match = _ADDED.match(summary)
        if not match:
            continue
        name = match.group(1).strip()
        key = _norm(name)
        if name and key not in seen:
            seen.add(key)
            names.append(name)
    return names


def _as_pairs(value: Any) -> list[list[str]] | None:
    if not isinstance(value, list):
        return None
    if not value:
        return []
    if all(isinstance(item, (list, tuple)) and len(item) >= 2 for item in value):
        return [[str(item[0]), str(item[1])] for item in value]
    return None


def _chips_from_dump(dump: dict[str, Any]) -> list[str]:
    chips: list[str] = []
    for phase in dump.get("phases") or []:
        if not isinstance(phase, dict):
            continue
        if str(phase.get("phase") or "") != "execute":
            continue
        summary = str(phase.get("summary") or "").strip()
        if summary:
            chips.append(summary)
    if chips:
        return chips
    if isinstance(dump.get("chips"), list):
        return [str(chip) for chip in dump["chips"]]
    return []


def _spoken_from_messages(messages: Any) -> str:
    for message in reversed(list(messages or [])):
        if not isinstance(message, dict):
            continue
        if str(message.get("role") or "") != "assistant":
            continue
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return content
    return ""


def extract_predicted(dump: dict[str, Any]) -> dict[str, Any]:
    predicted = dump.get("predicted") if isinstance(dump.get("predicted"), dict) else {}
    model = dump.get("model")
    if not isinstance(model, dict):
        model = predicted.get("model") if isinstance(predicted.get("model"), dict) else None
    from_model = extract_from_model(model if isinstance(model, dict) else None)

    if "items" in predicted:
        items = [str(name) for name in (predicted.get("items") or [])]
    elif from_model["items"]:
        items = list(from_model["items"])
    elif isinstance(dump.get("itemNames"), list):
        items = [str(name) for name in dump["itemNames"]]
    else:
        diagrams = dump.get("diagrams") or []
        last = diagrams[-1] if diagrams and isinstance(diagrams[-1], dict) else {}
        items = [str(name) for name in (last.get("names") or [])]
        if not items:
            items = _items_from_tools(dump.get("tools"))

    if "connectors" in predicted:
        connectors = list(predicted.get("connectors") or [])
    elif from_model["connectors"]:
        connectors = list(from_model["connectors"])
    else:
        as_pairs = _as_pairs(dump.get("connectors"))
        connectors = as_pairs if as_pairs is not None else _pairs_from_tools(dump.get("tools"))

    if "rectangles" in predicted:
        rectangles = int(predicted.get("rectangles") or 0)
    elif isinstance(model, dict):
        rectangles = int(from_model["rectangles"])
    elif isinstance(dump.get("rectangles"), int):
        rectangles = int(dump["rectangles"])
    else:
        diagrams = dump.get("diagrams") or []
        last = diagrams[-1] if diagrams and isinstance(diagrams[-1], dict) else {}
        rectangles = int(last.get("rectangles") or 0)

    if "tools" in predicted:
        tools = [str(name) for name in (predicted.get("tools") or [])]
    else:
        tools = _tool_names(dump.get("tools"))

    if "chips" in predicted:
        chips = [str(chip) for chip in (predicted.get("chips") or [])]
    else:
        chips = _chips_from_dump(dump)

    if "spoken" in predicted:
        spoken = str(predicted.get("spoken") or "")
    elif dump.get("spoken"):
        spoken = str(dump.get("spoken") or "")
    else:
        spoken = _spoken_from_messages(dump.get("messages"))

    diagrams = dump.get("diagrams") if isinstance(dump.get("diagrams"), list) else []
    last = diagrams[-1] if diagrams and isinstance(diagrams[-1], dict) else {}

    def _list_field(key: str, fallback: list[Any]) -> list[Any]:
        if key in predicted and isinstance(predicted.get(key), list):
            return list(predicted.get(key) or [])
        if key in dump and isinstance(dump.get(key), list):
            return list(dump.get(key) or [])
        if key in last and isinstance(last.get(key), list):
            return list(last.get(key) or [])
        return list(fallback)

    descriptions = _list_field("descriptions", from_model.get("descriptions") or [])
    icons = _list_field("icons", from_model.get("icons") or [])
    tiles = _list_field("tiles", from_model.get("tiles") or [])
    item_ids = _list_field("item_ids", from_model.get("item_ids") or [])
    rectangle_colors = _list_field(
        "rectangle_colors", from_model.get("rectangle_colors") or []
    )
    text_boxes = _list_field("text_boxes", from_model.get("text_boxes") or [])
    prior_ids = [str(item) for item in (dump.get("prior_ids") or predicted.get("prior_ids") or [])]
    awaiting = dump.get("awaitingChoice")
    if awaiting is None:
        awaiting = dump.get("awaiting_choice")
    replace_used = dump.get("replace_diagram_used")
    if replace_used is None:
        replace_used = "replace_diagram" in tools

    return {
        "items": items,
        "connectors": connectors,
        "rectangles": rectangles,
        "tools": tools,
        "chips": chips,
        "spoken": spoken,
        "descriptions": descriptions,
        "icons": icons,
        "tiles": tiles,
        "item_ids": item_ids,
        "rectangle_colors": rectangle_colors,
        "text_boxes": text_boxes,
        "diagrams": diagrams,
        "prior_ids": prior_ids,
        "awaiting_choice": bool(awaiting),
        "replace_diagram_used": bool(replace_used),
    }


def bind_live_dump(
    dump: dict[str, Any],
    golds: list[dict[str, Any]],
    *,
    dump_id: str = "",
) -> dict[str, Any] | None:
    gold: dict[str, Any] | None = None
    prompt = str(dump.get("prompt") or "").strip().lower()
    if prompt:
        for item in golds:
            if str(item.get("prompt") or "").strip().lower() == prompt:
                gold = item
                break
    if gold is None:
        slice_name = str(dump.get("slice") or "")
        matches = [item for item in golds if str(item.get("slice") or "") == slice_name]
        if len(matches) == 1:
            gold = matches[0]
    if gold is None:
        return None
    expected = gold_expected(gold)
    todos = dump.get("todos") if dump.get("todos") is not None else expected["todos"]
    allow = dump.get("spoken_allowlist")
    if allow is None:
        allow = dump.get("spoken_name_allowlist")
    if allow is None:
        allow = expected["spoken_allowlist"]
    return {
        "id": str(dump.get("id") or dump_id or f"live-{gold.get('slice')}"),
        "prompt": dump.get("prompt") or gold.get("prompt"),
        "slice": dump.get("slice") or gold.get("slice"),
        "expected_items": expected["expected_items"],
        "expected_connectors": expected["expected_connectors"],
        "min_rectangles": expected["min_rectangles"],
        "expected_tools": expected["expected_tools"],
        "spoken_allowlist": list(allow or []),
        "todos": [str(title) for title in (todos or [])],
        "predicted": extract_predicted(dump),
        "source": "live-dump",
        "expects_replace_gate": bool(
            dump.get("expects_replace_gate") or expected.get("expects_replace_gate")
        ),
        "forbidden_icon_prefixes": list(
            dump.get("forbidden_icon_prefixes") or expected.get("forbidden_icon_prefixes") or []
        ),
        "prior_ids": [str(item) for item in (dump.get("prior_ids") or expected.get("prior_ids") or [])],
        "placement": str(dump.get("placement") or expected.get("placement") or ""),
        "scale": str(dump.get("scale") or expected.get("scale") or ""),
        "expects_choices": (
            dump["expects_choices"]
            if "expects_choices" in dump
            else expected.get("expects_choices")
        ),
        "model": dump.get("model"),
        "diagrams": dump.get("diagrams") or [],
        "awaiting_choice": bool(dump.get("awaitingChoice") or dump.get("awaiting_choice")),
        "replace_diagram_used": bool(dump.get("replace_diagram_used")),
    }


def score_fixture(fixture: dict[str, Any]) -> dict[str, Any]:
    expected = gold_expected(fixture)
    predicted = extract_predicted(fixture)
    arch_slice = str(fixture.get("slice") or "") in SLICE_GROUPS["architecture"]
    gold_items = list(expected["expected_items"])
    if arch_slice and not gold_items:
        # Architecture pass bar is constraints (placement, zones, forbidden cloud),
        # not item F1 against a frozen CloudFront+RDS list. placement_hit scores class.
        items = {
            "precision": 1.0,
            "recall": 1.0,
            "f1": 1.0,
            "tp": 0.0,
            "fp": 0.0,
            "fn": 0.0,
        }
    else:
        items = item_scores(
            list(predicted.get("items") or []),
            gold_items,
        )
    conn = connector_f1(
        list(predicted.get("connectors") or []),
        list(expected["expected_connectors"]),
    )
    rect = rectangle_hit(
        int(predicted.get("rectangles") or 0),
        int(expected["min_rectangles"]),
    )
    gold_tools = expected["expected_tools"]
    tools = tool_diff(
        [str(name) for name in (predicted.get("tools") or [])],
        list(gold_tools) if gold_tools is not None else None,
    )
    board_names = [str(name) for name in (predicted.get("items") or [])]
    spoken = spoken_faithfulness(
        str(predicted.get("spoken") or ""),
        board_names,
        list(expected["spoken_allowlist"] or []) or None,
    )
    chips = [str(chip) for chip in (predicted.get("chips") or [])]
    tool_names = [str(name) for name in (predicted.get("tools") or [])]
    coverage = chip_coverage(
        chips,
        todos=[str(title) for title in (fixture.get("todos") or expected["todos"] or [])],
        tools=tool_names,
    )
    n_items = len(board_names)
    descriptions = list(predicted.get("descriptions") or [])
    icons = list(predicted.get("icons") or [])
    source = str(fixture.get("source") or "gold")
    measured = source == "live" or isinstance(fixture.get("model"), dict)
    desc = description_coverage(descriptions, n_items) if measured else 1.0
    icon_rate = icon_non_default_rate(icons, n_items) if measured else 1.0
    capacity = (
        capacity_clause_coverage(descriptions, n_items)
        if measured and arch_slice
        else 1.0
    )
    min_rects = int(expected["min_rectangles"])
    colors = list(predicted.get("rectangle_colors") or [])
    boxes = list(predicted.get("text_boxes") or [])
    if measured:
        zone_colors = zone_color_distinct(colors, min_rects)
        zone_labels = zone_labeled(boxes, min_rects)
        space = spacing_ok(list(predicted.get("tiles") or []))
    else:
        zone_colors = 1.0 if min_rects <= 0 or int(predicted.get("rectangles") or 0) >= min_rects else 0.0
        zone_labels = 1.0
        space = 1.0
    prior_ids = list(predicted.get("prior_ids") or expected.get("prior_ids") or [])
    current_ids = list(predicted.get("item_ids") or [])
    seed_count = len(fixture.get("prior_ids") or prior_ids)
    items_wiped = bool(seed_count) and n_items == 0
    replace_applied = bool(
        predicted.get("replace_diagram_used") or fixture.get("replace_diagram_used")
    )
    awaiting = bool(predicted.get("awaiting_choice") or fixture.get("awaiting_choice"))
    expects_gate = bool(expected.get("expects_replace_gate") or fixture.get("expects_replace_gate"))
    return {
        "id": str(fixture.get("id") or ""),
        "slice": str(fixture.get("slice") or ""),
        "source": source,
        "item_precision": items["precision"],
        "item_recall": items["recall"],
        "item_f1": items["f1"],
        "connector_f1": conn,
        "rectangle_hit": rect,
        "tool_extras": tools["extras"],
        "tool_missing": tools["missing"],
        "chip_coverage": coverage,
        "spoken_faithfulness": spoken,
        "description_coverage": desc,
        "capacity_clause_coverage": capacity,
        "icon_non_default": icon_rate,
        "n_items": float(n_items),
        "label_visible": label_visible(board_names),
        "zone_color_distinct": zone_colors,
        "zone_labeled": zone_labels,
        "spacing_ok": space,
        "surgical_preserved": surgical_preserved(prior_ids, current_ids),
        "one_at_a_time": one_at_a_time(list(predicted.get("diagrams") or []), tool_names),
        "replace_gated": replace_gated_score(
            expects_gate=expects_gate,
            awaiting_choice=awaiting,
            items_wiped=items_wiped,
            replace_applied=replace_applied and expects_gate,
        ),
        "forbidden_icon_hit": forbidden_icon_hit(
            icons, list(expected.get("forbidden_icon_prefixes") or [])
        ),
        "placement_hit": placement_hit(
            placement=str(expected.get("placement") or fixture.get("placement") or ""),
            items=board_names,
            icons=icons,
        ),
        "expects_choices_hit": expects_choices_hit(
            expects_choices=expected.get("expects_choices"),
            awaiting_choice=awaiting,
            n_items=n_items,
        ),
    }


def _mean(rows: list[dict[str, Any]], key: str) -> float | None:
    if not rows:
        return None
    return sum(float(row.get(key) or 0) for row in rows) / len(rows)


def live_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if str(row.get("source") or "") == "live"]


def gold_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if str(row.get("source") or "gold") != "live"]


def slice_rows(rows: list[dict[str, Any]], slice_name: str) -> list[dict[str, Any]]:
    aliases = SLICE_GROUPS.get(slice_name, (slice_name,))
    return [row for row in rows if str(row.get("slice") or "") in aliases]


def gate_k_failures(rows: list[dict[str, Any]], *, live: bool = False) -> list[str]:
    failures: list[str] = []
    surgical_all = [row for row in rows if row.get("slice") == "surgical"]
    surgical_live = [row for row in surgical_all if str(row.get("source") or "") == "live"]
    surgical_gold = [row for row in surgical_all if str(row.get("source") or "") != "live"]
    if live:
        if len(surgical_live) < 3:
            failures.append(f"live surgical n={len(surgical_live)} < 3")
        else:
            mean_item = _mean(surgical_live, "item_f1") or 0.0
            mean_conn = _mean(surgical_live, "connector_f1") or 0.0
            if mean_item < 0.8:
                failures.append(f"surgical live mean item F1 {mean_item:.2f} < 0.8")
            if mean_conn < 0.8:
                failures.append(f"surgical live mean connector F1 {mean_conn:.2f} < 0.8")
        mutating = [
            row
            for row in live_rows(rows)
            if str(row.get("slice") or "") in MUTATING_SLICES and float(row.get("n_items") or 0) > 0
        ]
        if mutating:
            mean_desc = _mean(mutating, "description_coverage") or 0.0
            if mean_desc < 0.8:
                failures.append(f"mutating description coverage {mean_desc:.2f} < 0.8")
        check_gold = surgical_gold
    else:
        if not surgical_all:
            failures.append("no surgical fixtures")
        check_gold = surgical_all
    for row in check_gold:
        ident = str(row.get("id") or "surgical")
        if float(row.get("item_f1") or 0) < 0.8:
            failures.append(f"{ident} item F1 {row['item_f1']:.2f} < 0.8")
        if float(row.get("connector_f1") or 0) < 0.8:
            failures.append(f"{ident} connector F1 {row['connector_f1']:.2f} < 0.8")
        if float(row.get("chip_coverage") or 0) < 1:
            failures.append(f"{ident} chip coverage failed")
    architecture = [row for row in rows if row.get("id") == "architecture-missing-edges"]
    if not architecture:
        failures.append("missing architecture-missing-edges fixture")
    elif float(architecture[0].get("connector_f1") or 0) >= 0.8:
        failures.append("architecture-missing-edges connector F1 should fail")
    return failures
