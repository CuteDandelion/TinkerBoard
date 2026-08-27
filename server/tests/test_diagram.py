import copy

from app.diagram import (
    MIN_GAP,
    add_item,
    add_rectangle,
    add_text,
    already_connected,
    client_diagram,
    coerce_diagram,
    compact_to_model,
    connect,
    disconnect,
    empty_model,
    ensure_trust_zones,
    move_item,
    normalize_rectangle,
    normalize_textbox,
    remove_item,
    replace_diagram,
    to_compact,
    trust_zone_layout_issues,
    update_item,
)
from app.icons import icon_for_name, search_icons


SIMPLE_WEB = {
    "t": "Simple Web App Architecture",
    "i": [
        ["Web App", "web", "Frontend application"],
        ["API Gateway", "api", "API management layer"],
        ["Database", "storage", "User data storage"],
        ["Cache", "cache", "Redis caching layer"],
    ],
    "v": [
        [
            [[0, -6, 0], [1, 0, 0], [2, 6, 0], [3, 0, -4]],
            [[0, 1], [1, 2], [1, 3]],
        ]
    ],
    "_": {"f": "compact", "v": "1.0"},
}


def test_empty_model_has_one_view():
    model = empty_model()
    assert model["items"] == []
    assert len(model["views"]) == 1
    assert model["views"][0]["connectors"] == []
    assert model["icons"] == []


def test_compact_to_model_simple_web_app():
    model = compact_to_model(SIMPLE_WEB)
    names = [item["name"] for item in model["items"]]
    assert names == ["Web App", "API Gateway", "Database", "Cache"]
    tiles = {vi["id"]: vi["tile"] for vi in model["views"][0]["items"]}
    web_id = next(i["id"] for i in model["items"] if i["name"] == "Web App")
    assert tiles[web_id] == {"x": -6, "y": 0}
    assert len(model["views"][0]["connectors"]) == 3
    compact = to_compact(model)
    assert compact["t"] == "Simple Web App Architecture"
    assert [row[0] for row in compact["i"]] == names
    assert compact["v"][0][0][0] == [0, -6, 0]
    assert compact["v"][0][1] == [[0, 1], [1, 2], [1, 3]]


def test_add_item_places_named_node():
    model = empty_model()
    model, msg = add_item(model, "Redis", "cache", "In-memory cache", 6, 0)
    assert "added Redis" in msg
    assert model["items"][0]["name"] == "Redis"
    assert model["views"][0]["items"][0]["tile"] == {"x": 6, "y": 0}


def test_add_item_rejects_duplicate_name():
    model = empty_model()
    model, _ = add_item(model, "API", "api", "", 0, 0)
    try:
        add_item(model, "API", "api", "", 1, 1)
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "API" in str(exc)


def test_unknown_icon_falls_back():
    model = empty_model()
    model, msg = add_item(model, "Thing", "not-a-real-icon", "", 0, 0)
    assert model["items"][0]["icon"] == "server"
    assert "not-a-real-icon" in msg
    assert "server" in msg


def test_add_item_guesses_icon_from_name_when_default():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "server", "Caches at the edge", -4, 0)
    model, _ = add_item(model, "Web App", "server", "Serves the UI", 0, 0)
    model, _ = add_item(model, "Postgres DB", "server", "Stores app data", 6, 0)
    icons = {item["name"]: item["icon"] for item in model["items"]}
    assert icons["CloudFront"] == "aws-cloudfront"
    assert icons["Web App"] == "desktop"
    assert icons["Postgres DB"] == "storage"


def test_move_and_connect_and_remove():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    model, _ = add_item(model, "DB", "storage", "", 4, 0)
    model, _ = move_item(model, "DB", 6, -2)
    db_item = next(i for i in model["items"] if i["name"] == "DB")
    tile = next(v for v in model["views"][0]["items"] if v["id"] == db_item["id"])
    assert tile["tile"] == {"x": 6, "y": -2}
    model, _ = connect(model, "Web", "DB", "sql")
    assert len(model["views"][0]["connectors"]) == 1
    model, _ = disconnect(model, "Web", "DB")
    assert model["views"][0]["connectors"] == []
    model, _ = remove_item(model, "Web")
    names = [i["name"] for i in model["items"]]
    assert names == ["DB"]


def test_connect_missing_name_leaves_model_unchanged():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    before = copy.deepcopy(model)
    try:
        connect(model, "Web", "Missing", None)
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "Missing" in str(exc)
    assert model == before


def _item_tile(model, name: str) -> tuple[float, float]:
    item_id = next(item["id"] for item in model["items"] if item["name"] == name)
    view_item = next(row for row in model["views"][0]["items"] if row["id"] == item_id)
    tile = view_item["tile"]
    return float(tile["x"]), float(tile["y"])


def _chebyshev(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def test_connect_same_pair_does_not_duplicate():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    model, _ = add_item(model, "DB", "storage", "", 4, 0)
    model, msg = connect(model, "Web", "DB")
    assert "connected" in msg.lower()
    assert "already" not in msg.lower()
    web_id = next(item["id"] for item in model["items"] if item["name"] == "Web")
    db_id = next(item["id"] for item in model["items"] if item["name"] == "DB")
    assert already_connected(model, web_id, db_id)
    model, again = connect(model, "Web", "DB")
    assert len(model["views"][0]["connectors"]) == 1
    assert "already connected" in again.lower()
    assert "Web" in again
    assert "DB" in again
    model, reverse = connect(model, "DB", "Web")
    assert len(model["views"][0]["connectors"]) == 1
    assert "already connected" in reverse.lower()
    assert already_connected(model, db_id, web_id)


def test_connect_missing_name_after_link_leaves_model_unchanged():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    model, _ = add_item(model, "DB", "storage", "", 4, 0)
    model, _ = connect(model, "Web", "DB")
    before = copy.deepcopy(model)
    try:
        connect(model, "Web", "Missing", None)
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "Missing" in str(exc)
    assert model == before
    assert len(model["views"][0]["connectors"]) == 1


def test_add_item_first_tile_allowed():
    model = empty_model()
    model, msg = add_item(model, "Web", "web", "", 0, 0)
    assert "added Web" in msg
    assert _item_tile(model, "Web") == (0.0, 0.0)


def test_add_item_snaps_fractional_tile_to_integer():
    model = empty_model()
    model, _ = add_item(model, "WAF", "firewall", "", -1.5, 4.5)
    tile = _item_tile(model, "WAF")
    assert tile[0] == int(tile[0])
    assert tile[1] == int(tile[1])
    assert tile == (float(round(-1.5)), float(round(4.5)))


def test_add_item_nudges_or_rejects_when_too_close():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    try:
        model, msg = add_item(model, "API", "api", "", 1, 0)
    except ValueError as exc:
        assert "could not place" in str(exc).lower()
        assert len(model["items"]) == 1
        return
    assert len(model["items"]) == 2
    gap = _chebyshev(_item_tile(model, "Web"), _item_tile(model, "API"))
    assert gap >= MIN_GAP
    api_tile = _item_tile(model, "API")
    assert f"{api_tile[0]:g},{api_tile[1]:g}" in msg.replace(" ", "")


def test_move_item_nudges_or_rejects_when_too_close():
    model = empty_model()
    model, _ = add_item(model, "Web", "web", "", 0, 0)
    model, _ = add_item(model, "DB", "storage", "", 4, 0)
    try:
        model, msg = move_item(model, "DB", 1, 0)
    except ValueError as exc:
        assert "could not place" in str(exc).lower() or "could not apply" in str(exc).lower()
        assert _item_tile(model, "DB") == (4.0, 0.0)
        return
    gap = _chebyshev(_item_tile(model, "Web"), _item_tile(model, "DB"))
    assert gap >= MIN_GAP
    db_tile = _item_tile(model, "DB")
    assert db_tile != (1.0, 0.0)
    assert f"{db_tile[0]:g},{db_tile[1]:g}" in msg.replace(" ", "")


def test_add_item_rejects_when_neighborhood_full():
    model = empty_model()
    view = model["views"][0]
    items = []
    view_items = []
    index = 0
    for x in range(-12, 13):
        for y in range(-12, 13):
            item_id = f"occ-{index}"
            index += 1
            items.append({"id": item_id, "name": item_id, "description": "", "icon": "server"})
            view_items.append({"id": item_id, "tile": {"x": x, "y": y}})
    model["items"] = items
    view["items"] = view_items
    before = copy.deepcopy(model)
    try:
        add_item(model, "New", "server", "", 0, 0)
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "could not place" in str(exc).lower()
    assert model == before


def test_update_item_changes_description():
    model = empty_model()
    model, _ = add_item(model, "API", "api", "old", 0, 0)
    model, _ = update_item(model, "API", description="new")
    assert model["items"][0]["description"] == "new"


def test_replace_diagram_from_compact():
    model, msg = replace_diagram(SIMPLE_WEB)
    assert "replaced diagram" in msg
    names = [item["name"] for item in model["items"]]
    assert names == ["Web App", "API Gateway", "Database", "Cache"]


def test_replace_diagram_full_model_drops_broken_connector_and_snaps_tiles():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "cloud", "", 0, 0)
    model, _ = add_item(model, "ALB", "loadbalancer", "", 4, 0)
    model, _ = connect(model, "CloudFront", "ALB")
    payload = copy.deepcopy(model)
    payload["views"][0]["items"][0]["tile"] = {"x": -1.5, "y": 4.5}
    payload["views"][0]["connectors"][0]["anchors"][0]["ref"]["item"] = "missing"
    payload["views"][0]["connectors"][0]["width"] = "2"
    payload["views"][0]["connectors"].append(
        {"id": "orphan", "anchors": [{"id": "a1", "ref": {"item": "nope"}}]}
    )
    out, msg = replace_diagram(payload)
    assert "replaced diagram" in msg
    view = out["views"][0]
    tiles = [row["tile"] for row in view["items"]]
    assert all(tile["x"] == int(tile["x"]) and tile["y"] == int(tile["y"]) for tile in tiles)
    ids = {item["id"] for item in out["items"]}
    for connector in view.get("connectors") or []:
        anchors = connector.get("anchors") or []
        assert len(anchors) >= 2
        for anchor in anchors:
            ref = (anchor.get("ref") or {}).get("item")
            assert ref in ids
        assert connector.get("width") in (None, 2)
    slim = client_diagram(out)
    assert slim["items"]
    assert slim["views"][0]["items"]


def test_coerce_diagram_empty_and_full():
    empty = coerce_diagram(None)
    assert empty["items"] == []
    assert empty["views"]
    model = coerce_diagram(SIMPLE_WEB)
    assert [item["name"] for item in model["items"]][0] == "Web App"


def test_client_diagram_drops_unused_icons():
    model = empty_model()
    model, _ = add_item(model, "Redis", "cache", "", 0, 0)
    slim = client_diagram(model)
    assert [icon["id"] for icon in slim["icons"]] == ["cache"]
    assert slim["items"][0]["name"] == "Redis"


def test_coerce_diagram_drops_unused_icon_copies():
    model = empty_model()
    model, _ = add_item(model, "Redis", "cache", "", 0, 0)
    fat = copy.deepcopy(model)
    fat["icons"] = list(fat.get("icons") or []) + [
        {"id": f"noise-{index}", "name": "noise", "url": "x"} for index in range(40)
    ]
    slim = coerce_diagram(fat)
    ids = [icon["id"] for icon in slim["icons"]]
    assert "cache" in ids
    assert all(not str(icon_id).startswith("noise-") for icon_id in ids)


def test_add_rectangle_has_no_title():
    model = empty_model()
    model, msg = add_rectangle(model, -6, -2, 2, 6, color="color1", label="Public edge")
    assert "rectangle" in msg
    rect = model["views"][0]["rectangles"][0]
    assert "title" not in rect
    assert set(rect) <= {"id", "from", "to", "color"}
    assert rect["from"] == {"x": -6, "y": -2}
    assert rect["to"] == {"x": 2, "y": 6}
    assert rect["color"] == "color1"
    boxes = model["views"][0]["textBoxes"]
    assert boxes[0]["content"] == "Public edge"
    assert boxes[0]["tile"] == {"x": -6, "y": -2}


def test_normalize_rectangle_strips_title():
    rect = normalize_rectangle(
        {
            "id": "zone-public",
            "from": {"x": -8, "y": 0},
            "to": {"x": 0, "y": 6},
            "color": "color1",
            "title": "Public edge",
        }
    )
    assert rect is not None
    assert "title" not in rect
    assert rect["id"] == "zone-public"
    assert rect["from"] == {"x": -8, "y": 0}
    assert rect["to"] == {"x": 0, "y": 6}
    box = normalize_textbox({"id": "lbl", "tile": {"x": -8, "y": 6}, "content": "Public edge"})
    assert box is not None
    assert box["content"] == "Public edge"
    assert box["tile"] == {"x": -8, "y": 6}


def test_add_text_labels_zone():
    model = empty_model()
    model, msg = add_text(model, -8, 4, "Public edge")
    assert "Public edge" in msg
    box = model["views"][0]["textBoxes"][0]
    assert box["content"] == "Public edge"
    assert box["tile"] == {"x": -8, "y": 4}
    assert "id" in box


def test_compact_roundtrip_rectangles_and_textboxes():
    payload = {
        "t": "Zones",
        "i": [["Web App", "web", ""], ["RDS", "storage", ""]],
        "v": [[[[0, -4, 0], [1, 4, -4]], [[0, 1]]]],
        "r": [[-8, -2, 0, 4, "color1"], [0, -6, 8, 0, "color4"]],
        "b": [[-8, 4, "Public edge"], [0, -6, "Data"]],
        "_": {"f": "compact", "v": "1.0"},
    }
    model = compact_to_model(payload)
    rectangles = model["views"][0]["rectangles"]
    assert len(rectangles) >= 2
    assert all("title" not in rect for rect in rectangles)
    labels = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels
    compact = to_compact(model)
    assert len(compact["r"]) == 2
    assert [row[2] for row in compact["b"]] == ["Public edge", "Data"]


def test_replace_diagram_compact_includes_rectangles():
    payload = {
        "t": "Zones",
        "i": [["Web App", "web", ""], ["RDS", "storage", ""]],
        "v": [[[[0, -4, 0], [1, 4, -4]], [[0, 1]]]],
        "r": [[-8, -2, 0, 4, "color1"], [0, -6, 8, 0, "color4"]],
        "b": [[-8, 4, "Public edge"], [0, -6, "Data"]],
        "_": {"f": "compact", "v": "1.0"},
    }
    model, msg = replace_diagram(payload)
    assert "replaced diagram" in msg
    rectangles = model["views"][0]["rectangles"]
    assert len(rectangles) >= 2
    assert all("title" not in rect for rect in rectangles)
    labels = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels


def test_compact_dict_rectangles_drop_title():
    payload = {
        "t": "Dict zones",
        "i": [["Web App", "web", ""], ["RDS", "storage", ""]],
        "v": [[[[0, -4, 0], [1, 4, -4]], [[0, 1]]]],
        "r": [
            {
                "from": {"x": -8, "y": -2},
                "to": {"x": 0, "y": 4},
                "color": "color1",
                "title": "Public edge",
            },
            {"from": [0, -6], "to": [8, 0], "color": "color4"},
        ],
        "b": [{"tile": {"x": -8, "y": 4}, "content": "Public edge"}, [0, -6, "Data"]],
        "_": {"f": "compact", "v": "1.0"},
    }
    model = compact_to_model(payload)
    rectangles = model["views"][0]["rectangles"]
    assert len(rectangles) >= 2
    assert all("title" not in rect for rect in rectangles)
    labels = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels


def test_ensure_trust_zones_adds_public_and_data():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    model = ensure_trust_zones(model, ["Public edge", "Data"])
    assert len(model["views"][0]["rectangles"]) >= 2
    assert all("title" not in rect for rect in model["views"][0]["rectangles"])
    contents = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in contents
    assert "Data" in contents


def test_ensure_trust_zones_with_one_item():
    model = empty_model()
    model, _ = add_item(model, "RDS", "storage", "", 0, 0)
    model = ensure_trust_zones(model, ["Public edge", "Data"])
    assert len(model["views"][0]["rectangles"]) >= 2
    assert all("title" not in rect for rect in model["views"][0]["rectangles"])
    contents = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in contents
    assert "Data" in contents


def test_ensure_trust_zones_empty_board_skips():
    model = ensure_trust_zones(empty_model(), ["Public edge", "Data"])
    assert model["views"][0]["rectangles"] == []
    assert model["views"][0]["textBoxes"] == []


def test_ensure_trust_zones_does_not_duplicate_labels():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    model = ensure_trust_zones(model, ["Public edge", "Data"])
    again = ensure_trust_zones(model, ["Public edge", "Data"])
    assert len(again["views"][0]["rectangles"]) >= 2
    contents = [box["content"] for box in again["views"][0]["textBoxes"]]
    assert contents.count("Public edge") == 1
    assert contents.count("Data") == 1


def test_ensure_trust_zones_ignores_zone_label_case():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    model, _ = add_rectangle(model, -8, 0, 0, 8, label="Public Edge")
    model, _ = add_rectangle(model, 0, -8, 8, 0, label="Data")
    next_model = ensure_trust_zones(model, ["Public edge", "Data"])
    contents = [box["content"] for box in next_model["views"][0]["textBoxes"]]
    keys = [text.casefold() for text in contents]
    assert keys.count("public edge") == 1
    assert keys.count("data") == 1


def test_ensure_trust_zones_canonicalizes_semantic_duplicate_labels():
    model = empty_model()
    model, _ = add_item(model, "API", "server", "", 0, 0)
    model, _ = add_item(model, "Worker", "server", "", 6, 0)
    model, _ = add_rectangle(model, -6, 0, 0, 4, label="Public Zone")
    model, _ = add_rectangle(model, 0, -4, 6, 0, label="Compute Zone")
    model, _ = add_text(model, -6, 0, "Public edge")
    model, _ = add_text(model, 0, -4, "App")

    next_model = ensure_trust_zones(model, ["Public edge", "Application"])

    labels = [box["content"] for box in next_model["views"][0]["textBoxes"]]
    tiles = [box["tile"] for box in next_model["views"][0]["textBoxes"]]
    assert labels == ["Public edge", "Application"]
    assert len({(tile["x"], tile["y"]) for tile in tiles}) == 2


def test_trust_zone_layout_detects_nearby_label_collision():
    model = empty_model()
    model, _ = add_item(model, "API", "server", "", 0, 0)
    model, _ = add_item(model, "Worker", "server", "", 6, 0)
    model = ensure_trust_zones(model, ["Public edge", "Application"])
    boxes = model["views"][0]["textBoxes"]
    boxes[1]["tile"] = {"x": boxes[0]["tile"]["x"] + 0.5, "y": boxes[0]["tile"]["y"]}

    assert "trust zone labels overlap" in trust_zone_layout_issues(
        model, ["Public edge", "Application"]
    )


def test_trust_zone_layout_rejects_partial_overlap_but_allows_touching_edges():
    model = empty_model()
    model, _ = add_item(model, "API", "server", "", -4, 0)
    model, _ = add_item(model, "Worker", "server", "", 4, 0)
    model, _ = add_rectangle(model, -8, -4, 0, 4, label="Public edge")
    model, _ = add_rectangle(model, -1, -4, 8, 4, label="Application")
    assert "trust zone rectangles overlap" in trust_zone_layout_issues(
        model, ["Public edge", "Application"]
    )
    repaired = ensure_trust_zones(model, ["Public edge", "Application"])
    assert "trust zone rectangles overlap" not in trust_zone_layout_issues(
        repaired, ["Public edge", "Application"]
    )

    touching = empty_model()
    touching, _ = add_rectangle(touching, -8, -4, 0, 4, label="Public edge")
    touching, _ = add_rectangle(touching, 0, -4, 8, 4, label="Application")
    assert "trust zone rectangles overlap" not in trust_zone_layout_issues(
        touching, ["Public edge", "Application"]
    )


def test_ensure_trust_zones_replaces_prior_custom_zone_labels():
    model = empty_model()
    model, _ = add_item(model, "API", "server", "", 0, 0)
    model, _ = add_item(model, "Worker", "server", "", 6, 0)
    model = ensure_trust_zones(model, ["Network", "Secrets"])

    next_model = ensure_trust_zones(model, ["Audit", "Runtime"])

    assert [box["content"] for box in next_model["views"][0]["textBoxes"]] == [
        "Audit",
        "Runtime",
    ]


def test_ensure_trust_zones_replaces_custom_labels_when_zone_count_changes():
    for before, after in (
        (["Network", "Secrets", "Audit"], ["Ingress", "Runtime"]),
        (["Network", "Secrets"], ["Ingress", "Runtime", "Audit"]),
    ):
        model = empty_model()
        model, _ = add_item(model, "API", "server", "", 0, 0)
        model, _ = add_item(model, "Worker", "server", "", 6, 0)
        model = ensure_trust_zones(model, before)

        next_model = ensure_trust_zones(model, after)

        assert [box["content"] for box in next_model["views"][0]["textBoxes"]] == [
            "Public edge",
            *after[1:],
        ]


def test_add_rectangle_assigns_distinct_colors_and_labels():
    model = empty_model()
    model, _ = add_rectangle(model, -8, 0, 0, 8, label="Public edge")
    model, _ = add_rectangle(model, 0, -8, 8, 0, label="Data")
    rectangles = model["views"][0]["rectangles"]
    colors = [rect.get("color") for rect in rectangles]
    assert len(colors) == 2
    assert None not in colors
    assert colors[0] != colors[1]
    labels = [box["content"] for box in model["views"][0]["textBoxes"]]
    assert "Public edge" in labels
    assert "Data" in labels


def test_ensure_trust_zones_uses_distinct_colors():
    model = empty_model()
    model, _ = add_item(model, "CloudFront", "cloud", "", -6, 4)
    model, _ = add_item(model, "RDS", "storage", "", 6, -4)
    model = ensure_trust_zones(model, ["Public edge", "Data"])
    colors = [rect.get("color") for rect in model["views"][0]["rectangles"]]
    assert len(colors) >= 2
    assert None not in colors
    assert len(set(colors)) == len(colors)


def test_search_icons_alias_and_isoflow():
    hits = search_icons("redis")
    ids = [hit["id"] for hit in hits]
    assert "cache" in ids
    assert hits[0]["id"] == "cache"
    postgres = search_icons("postgres")
    assert postgres[0]["id"] == "storage"
    assert any(hit["collection"] == "isoflow" for hit in postgres)


def test_search_icons_caps_at_five():
    hits = search_icons("server", limit=40)
    assert 1 <= len(hits) <= 5
    empty = search_icons("", limit=15)
    assert len(empty) <= 5
    assert all(hit["collection"] == "isoflow" for hit in empty)


def test_icon_for_name_maps_common_components():
    assert icon_for_name("CloudFront") == "aws-cloudfront"
    assert icon_for_name("Web App") == "desktop"
    assert icon_for_name("API") == "function-module"
    assert icon_for_name("Postgres DB") == "storage"
    assert icon_for_name("Thing") is None


def test_compact_flattened_view_coerces():
    payload = {
        "t": "Flat",
        "i": [["Web App", "web", ""], ["API", "api", ""]],
        "v": [[[0, -6, 0], [1, 0, 0]], [[0, 1]]],
        "_": {"f": "compact", "v": "1.0"},
    }
    model = compact_to_model(payload)
    assert [item["name"] for item in model["items"]] == ["Web App", "API"]
    assert len(model["views"][0]["connectors"]) == 1


def test_compact_string_and_dict_items():
    named = compact_to_model(
        {"t": "Names", "i": ["Web App", "API"], "v": [], "_": {"f": "compact"}}
    )
    assert [item["name"] for item in named["items"]] == ["Web App", "API"]
    dict_item = compact_to_model(
        {
            "t": "Dict",
            "i": [{"name": "Web App", "icon": "web"}],
            "v": [],
            "_": {"f": "compact"},
        }
    )
    assert dict_item["items"][0]["name"] == "Web App"
    assert dict_item["items"][0]["icon"]


def test_compact_int_rows_raise_value_error_not_type_error():
    try:
        compact_to_model({"t": "x", "i": [0, 1], "v": [], "_": {"f": "compact"}})
        raise AssertionError("expected ValueError")
    except TypeError as exc:
        raise AssertionError("should be ValueError not TypeError") from exc
    except ValueError:
        pass
    try:
        compact_to_model(
            {"t": "x", "i": [["A", "web"]], "v": [0, 1], "_": {"f": "compact"}}
        )
        raise AssertionError("expected ValueError")
    except TypeError as exc:
        raise AssertionError("should be ValueError not TypeError") from exc
    except ValueError:
        pass
