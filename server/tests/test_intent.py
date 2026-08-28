"""Conversation intent: clarify, reject, another, topic currency."""

import asyncio

from langchain.messages import AIMessage

from app.graph import _initial_state, after_plan, after_start
from app.intent import (
    classify_intent,
    fail_closed_intent,
    parse_intent,
    skip_classify,
)
from app.nodes.common import (
    architecture_brief,
    brief_from_option,
    coerce_brief,
    fallback_options,
    infer_placement,
    is_architecture_specified,
    is_non_board_request,
    is_reject_or_another,
    is_surgical_request,
    is_you_pick,
    needs_architecture_choices,
    needs_clarify,
    needs_replace_approval,
    prefer_option_key,
    replace_approval_options,
    user_asked_replace,
)
from app.state import BoardState

ECS_BRIEF = {
    "title": "Containers on ECS",
    "summary": "ALB + ECS + RDS for 50k AWS users",
    "placement": "aws",
    "scale": "50k users",
    "tradeoffs": ["Steady cost from always-on tasks", "You operate patching"],
    "zones": ["Public edge", "App", "Data"],
}

PHOTO = (
    "I'd like to build a photo-sharing app for about 50k users. "
    "What's the best architecture, and how should I set it up and deploy on AWS?"
)
EMPTY = {"items": []}
FILLED = {"items": [{"id": "1", "name": "Web App"}, {"id": "2", "name": "API"}]}


def _state(user: str, **extra: object) -> BoardState:
    state: BoardState = {
        "messages": [{"role": "user", "content": user}],
        "diagram": {"items": []},
        "todos": [],
        "observation": "",
        "qa": {"ok": True, "issues": []},
        "cycle": 0,
        "tool_calls_this_wave": 0,
        "choice": None,
        "options": [],
        "clarify": "",
        "replace_approved": False,
    }
    state.update(extra)  # type: ignore[typeddict-item]
    return state


def test_photo_is_specified_architecture() -> None:
    assert is_architecture_specified(PHOTO) is True
    assert needs_clarify(PHOTO, [{"role": "user", "content": PHOTO}], EMPTY) is False
    assert needs_architecture_choices(PHOTO, EMPTY) is True
    assert after_start(_state(PHOTO)) == "propose"
    assert after_start(_state(PHOTO, intent="clarify")) == "propose"
    assert after_start(_state(PHOTO, intent="replace")) == "propose"


def test_payments_api_clarifies() -> None:
    user = "design a payments API"
    assert is_architecture_specified(user) is False
    assert needs_clarify(user, [{"role": "user", "content": user}], EMPTY) is True
    assert after_start(_state(user)) == "clarify"


def test_small_wiki_is_architecture_not_chitchat() -> None:
    user = "small internal wiki"
    assert is_non_board_request(user) is False
    assert needs_clarify(user, [{"role": "user", "content": user}], EMPTY) is True
    assert after_start(_state(user)) == "clarify"


def test_hello_still_skips() -> None:
    assert is_non_board_request("hello") is True
    assert after_start(_state("hello")) == "plan"


def test_now_add_cdn_is_surgical() -> None:
    user = "Now add a CDN in front of the web app."
    assert is_surgical_request(user) is True
    assert needs_architecture_choices(user, EMPTY) is False
    assert after_start(_state(user)) == "plan"


HELSINKI = (
    "Hi — Maija here, practice manager at Eläinklinikka Töölö in Helsinki. We run about "
    "14 soft-tissue surgeries a week and the surgeons (Dr. Korhonen and Dr. Sami Laine) "
    "record 4K on a Sony FX6. GDPR says we keep those recordings 7 years. Right now "
    "everything dumps into a Dropbox Business folder Korhonen made in 2019 and nobody "
    "has rotated the password. Twelve staff, two of them only Saturday.\n\n"
    "We already have an on-prem PACS — dusty OsiriX in the cupboard behind reception — "
    "and Sami refuses to let images leave the building except for the overnight cloud "
    "backup. One cloud is fine, we dont really mind which, but we will not run Kubernetes "
    "and we will not hire a platform person. When Starlink blips (it does, maybe 8 minutes, "
    "usually around 16:00 when the weather is ugly over Lauttasaari) the two Brother "
    "printers on the LAN die and we cant print discharge sheets. The reception iPad also "
    "loses the next patient ticket.\n\n"
    "Budget is municipal-adjacent so keep it boring. Peak is maybe 40 concurrent "
    "staff+clients in the portal on Saturday mornings. Please sketch something we could "
    "actually run. Keep the PACS on-prem. Cloud for the 4K archive. Don't invent a fourth "
    "design card. Please don't suggest EKS."
)


def test_helsinki_letter_proposes_even_if_classified_surgical() -> None:
    from app.nodes.common import constraint_ban, infer_scale, is_architecture_letter

    assert is_architecture_letter(HELSINKI) is True
    assert is_surgical_request(HELSINKI) is False
    assert needs_architecture_choices(HELSINKI, EMPTY) is True
    assert after_start(_state(HELSINKI)) == "propose"
    assert after_start(_state(HELSINKI, intent="surgical")) == "propose"
    assert after_start(_state(HELSINKI, intent="replace")) == "propose"
    assert after_start(_state(HELSINKI, intent="update")) == "propose"
    assert after_start(_state(HELSINKI, intent="declutter")) == "propose"
    assert "eks" in constraint_ban(HELSINKI)
    assert "kubernetes" in constraint_ban(HELSINKI)
    scale = infer_scale(HELSINKI).lower()
    assert "40" in scale
    assert "concurrent" in scale
    assert "4k users" not in scale


def test_dark_kitchen_hates_k8s_is_architecture() -> None:
    from app.nodes.common import constraint_ban, fallback_options

    user = (
        "I'm Priya, ops at Wok & Go — three dark kitchens (Hackney, Manchester, Glasgow). "
        "The iPad at the pass keeps losing the Star Micronics ticket printer when Starlink "
        "drops. Last Tuesday we had an 8-minute outage in the middle of a 420 ticket/hour "
        "Friday-rush leftover. They hate Kubernetes. Sketch something we can actually run "
        "with a local queue at the pass. No platform person. Peak ~140 tickets/hour per site."
    )
    assert needs_architecture_choices(user, EMPTY) is True
    assert after_start(_state(user, intent="surgical")) == "propose"
    banned = constraint_ban(user)
    assert "kubernetes" in banned
    titles = [option["title"].lower() for option in fallback_options(user_text=user)]
    assert len(titles) == 3
    assert all("eks" not in title and "kubernetes" not in title for title in titles)


def test_you_pick_with_concurrent_does_not_clarify() -> None:
    user = "you pick — mixed on-prem PACS plus one cheap EU cloud, no k8s, ~40 concurrent"
    assert needs_clarify(user, [{"role": "user", "content": user}], EMPTY) is False
    assert after_start(_state(user, intent="clarify")) == "propose"
    parenthetical = "you pick (~40 concurrent, no k8s)"
    assert is_you_pick(parenthetical) is True
    assert needs_clarify(
        parenthetical, [{"role": "user", "content": parenthetical}], EMPTY
    ) is False
    assert after_start(_state(parenthetical, intent="clarify")) == "propose"
    assert after_start(_state(parenthetical, intent="you_pick")) == "propose"


def test_dislike_is_not_chitchat() -> None:
    for text in (
        "I don't like this",
        "show me other options",
        "none of these",
        "something cheaper",
        "I prefer option 1",
        "the serverless one instead",
    ):
        assert is_non_board_request(text) is False, text


def test_reject_empty_board_reproposes() -> None:
    user = "none of these"
    assert is_reject_or_another(user) is True
    assert after_start(_state(user)) == "propose"


def test_suggest_more_rejects_current_architecture_cards() -> None:
    user = "Suggest more."
    assert is_reject_or_another(user) is True
    assert after_start(_state(user, options=fallback_options())) == "propose"


def test_dislike_filled_board_asks_replace() -> None:
    user = "I don't like this"
    assert is_reject_or_another(user) is True
    assert needs_replace_approval(user, FILLED) is True
    assert after_start(_state(user, diagram=FILLED)) == "plan"


def test_another_architecture_filled_asks_replace() -> None:
    user = "suggest another architecture"
    assert needs_architecture_choices(user, FILLED) is False
    assert needs_replace_approval(user, FILLED) is True
    assert after_start(_state(user, diagram=FILLED)) == "plan"


def test_scrap_this_blank_board_asks_wipe_even_if_classified_update() -> None:
    from app.nodes.common import needs_wipe_approval, user_asked_wipe

    user = (
        "Scrap this. The trust zones are wrong and the boxes are the wrong products. "
        "Start from a blank board. We need a clean replace, not a surgical tweak."
    )
    assert user_asked_wipe(user) is True
    assert needs_wipe_approval(user, FILLED) is True
    assert needs_replace_approval(user, FILLED, intent="update") is False
    assert needs_replace_approval(user, FILLED, intent="surgical") is False
    assert after_start(_state(user, diagram=FILLED, intent="update")) == "plan"


def test_prefer_option_key() -> None:
    assert prefer_option_key("I prefer option 1") == 1
    assert prefer_option_key("option 2") == 2
    assert prefer_option_key("the serverless one instead") == 1
    assert prefer_option_key("hello") is None


def test_azure_topic_change_on_filled_asks_replace() -> None:
    user = "actually this should be on Azure"
    assert needs_replace_approval(user, FILLED) is False
    assert needs_replace_approval(user, FILLED, intent="replace") is True
    assert after_start(_state(user, diagram=FILLED, intent="replace")) == "plan"


def test_replace_choice_two_goes_to_propose() -> None:
    options = replace_approval_options()
    state = _state(
        "redraw the whole board from scratch",
        diagram=FILLED,
        options=options,
        choice=2,
        replace_approved=True,
    )
    # Initial-state rewrite clears architecture choice; after_start sees replace_approved.
    assert after_start(state) == "propose"


def test_architecture_choice_with_options_goes_to_propose() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options()
    state = _state(PHOTO, options=options, choice=2)
    assert after_start(state) == "propose"


def test_clarify_answer_completes_brief() -> None:
    messages = [
        {"role": "user", "content": "design a payments API"},
        {
            "role": "assistant",
            "content": "Which cloud should this run on — AWS, GCP, or Azure?",
        },
        {"role": "user", "content": "AWS"},
    ]
    brief = architecture_brief(messages)
    assert "payments" in brief.lower()
    assert "AWS" in brief
    assert needs_clarify("AWS", messages, EMPTY) is False
    assert after_start(_state("AWS", messages=messages)) == "propose"


def test_fallback_options_exclude_uses_alternate() -> None:
    from app.nodes.common import fallback_options

    primary = [option["title"] for option in fallback_options()]
    alt = [option["title"] for option in fallback_options(exclude=primary)]
    assert alt != primary
    assert not set(alt) & set(primary)


def test_rejected_option_titles_from_listing() -> None:
    from app.nodes.common import rejected_option_titles

    messages = [
        {"role": "user", "content": PHOTO},
        {
            "role": "assistant",
            "content": "Pick a design:\n1. Serverless photo app\n2. Containers on ECS\n3. Amplify plus App Runner",
        },
    ]
    titles = rejected_option_titles(messages)
    assert titles == [
        "Serverless photo app",
        "Containers on ECS",
        "Amplify plus App Runner",
    ]


def test_replace_card_titles() -> None:
    titles = [option["title"] for option in replace_approval_options()]
    assert titles == ["Update this board", "Replace with a new design"]
    assert len(replace_approval_options()) == 2


def test_wipe_card_titles() -> None:
    from app.nodes.common import wipe_approval_options

    options = wipe_approval_options()
    assert [option["title"] for option in options] == ["Confirm wipe", "No"]
    assert [option["id"] for option in options] == ["confirm-wipe", "keep-board"]
    assert [option["key"] for option in options] == [1, 2]
    assert "Clear the board" not in [option["title"] for option in options]


def test_replace_cards_quote_brief_title() -> None:
    options = replace_approval_options(ECS_BRIEF)
    assert [option["id"] for option in options] == ["keep-surgical", "replace-board"]
    assert [option["key"] for option in options] == [1, 2]
    assert len(options) == 2
    keep, replace = options
    assert "Containers on ECS" in keep["summary"]
    assert keep["summary"].startswith("Keep the Containers on ECS")
    assert "current nodes" not in keep["summary"].lower()
    assert "Containers on ECS" in replace["summary"]
    assert replace["summary"].startswith("Replace the Containers on ECS")
    assert "clear the board" not in replace["summary"].lower()
    assert "wipe" not in replace["summary"].lower()


def test_brief_from_option_uses_choice_not_llm() -> None:
    from app.nodes.common import fallback_options

    option = fallback_options()[1]
    brief = brief_from_option(option, [{"role": "user", "content": PHOTO}])
    assert brief is not None
    assert brief["title"] == option["title"]
    assert option["summary"][:20] in brief["summary"]
    assert brief["placement"] == "aws"
    assert "50k" in brief["scale"]
    assert brief["tradeoffs"] == option["tradeoffs"]
    assert brief["zones"] == option["zones"]


def test_brief_round_trips_initial_state() -> None:
    state = _initial_state(
        [{"role": "user", "content": PHOTO}],
        FILLED,
        brief=ECS_BRIEF,
    )
    assert state["brief"] == coerce_brief(ECS_BRIEF)
    assert state["brief"]["title"] == "Containers on ECS"
    assert state["brief"]["placement"] == "aws"
    assert state["brief"]["scale"] == "50k users"
    assert state["brief"]["zones"] == ["Public edge", "App", "Data"]


def test_initial_state_drops_empty_brief() -> None:
    state = _initial_state([{"role": "user", "content": "hello"}], EMPTY, brief={})
    assert not state.get("brief")


def test_routing_phrases_from_conversation_md() -> None:
    filled = FILLED
    empty = EMPTY
    cases = [
        ("Now add a CDN in front of the web app.", "plan", "plan"),
        ("Add a CDN in front of the web app.", "plan", "plan"),
        ("hello", "plan", "plan"),
        ("design a payments API", "clarify", "plan"),
        ("small internal wiki", "clarify", "plan"),
        (PHOTO, "propose", "plan"),
        ("I don't like this", "propose", "plan"),
        ("I don't like the design", "propose", "plan"),
        ("suggest another architecture", "propose", "plan"),
        ("show me other options", "propose", "plan"),
        ("none of these", "propose", "plan"),
        ("something cheaper", "propose", "plan"),
        ("I prefer option 1", "propose", "plan"),
        ("the serverless one instead", "propose", "plan"),
        ("replace the architecture", "propose", "plan"),
        ("redraw the whole board from scratch", "propose", "plan"),
        ("update the existing architecture", "clarify", "plan"),
        ("actually this should be on Azure", "clarify", "plan"),
    ]
    for text, empty_node, filled_node in cases:
        assert after_start(_state(text, diagram=empty)) == empty_node, text
        assert after_start(_state(text, diagram=filled)) == filled_node, text
        if text not in ("hello",):
            assert is_non_board_request(text) is False, text
        replace_without_classifier = {
            "I don't like this",
            "I don't like the design",
            "suggest another architecture",
            "show me other options",
            "none of these",
            "something cheaper",
            "I prefer option 1",
            "the serverless one instead",
        }
        wipe_without_classifier = {
            "replace the architecture",
            "redraw the whole board from scratch",
        }
        if text in replace_without_classifier:
            assert needs_replace_approval(text, filled) is True, text
        if text in wipe_without_classifier:
            from app.nodes.common import needs_wipe_approval

            assert needs_wipe_approval(text, filled) is True, text
            assert needs_replace_approval(text, filled) is False, text
        if text in (
            "hello",
            "Now add a CDN in front of the web app.",
            "Add a CDN in front of the web app.",
            "design a payments API",
            "small internal wiki",
            PHOTO,
            "actually this should be on Azure",
            "update the existing architecture",
        ):
            assert needs_replace_approval(text, filled) is False, text


def test_short_no_is_design_feedback_with_brief() -> None:
    messages = [
        {"role": "user", "content": PHOTO},
        {"role": "assistant", "content": "Pick a design: 1. Serverless 2. ECS 3. EKS"},
        {"role": "user", "content": "no"},
    ]
    assert is_non_board_request("no", messages) is False
    assert is_reject_or_another("no", messages) is True
    assert after_start(_state("no", messages=messages)) == "propose"
    assert needs_replace_approval("no", FILLED, messages) is True
    assert after_start(_state("no", messages=messages, diagram=FILLED)) == "plan"


def test_option_n_never_chitchat() -> None:
    for text in ("option 1", "option 2", "option 3", "I prefer option 1"):
        assert is_non_board_request(text) is False, text
        assert prefer_option_key(text) in (1, 2, 3)


def test_initial_state_replace_choice_two_clears_choice() -> None:
    options = replace_approval_options()
    state = _initial_state(
        [{"role": "user", "content": "I don't like this"}],
        FILLED,
        choice=2,
        options=options,
    )
    assert state["choice"] is None
    assert state["replace_approved"] is True
    assert state["options"] == []
    assert after_start(state) == "propose"


def test_initial_state_keeps_echoed_architecture_options() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options()
    state = _initial_state(
        [{"role": "user", "content": PHOTO}],
        EMPTY,
        choice=2,
        options=options,
    )
    assert state["choice"] == 2
    assert len(state["options"]) == 3
    assert state["options"][1]["todos"]
    assert after_start(state) == "propose"


PLACEMENT_QUESTION = (
    "Which cloud should this run on — AWS, GCP, Azure, on-prem, or no preference?"
)


def test_clarify_prompt_covers_on_prem_and_no_preference() -> None:
    from app.nodes.clarify import CLARIFY_PROMPT

    lower = CLARIFY_PROMPT.lower()
    assert "aws" in lower
    assert "gcp" in lower
    assert "azure" in lower
    assert "on-prem" in lower
    assert "no preference" in lower


def test_clarify_prompt_asks_scale_when_placement_known() -> None:
    from app.nodes.clarify import CLARIFY_PROMPT

    lower = CLARIFY_PROMPT.lower()
    assert "users" in lower or "requests" in lower


def test_on_prem_is_placement_and_skips_second_question() -> None:
    user = "design a payments API on-prem"
    assert infer_placement(user) == "on-prem"
    assert is_architecture_specified(user) is True
    assert needs_clarify(user, [{"role": "user", "content": user}], EMPTY) is False
    assert after_start(_state(user)) == "propose"


def test_on_prem_answer_completes_placement() -> None:
    messages = [
        {"role": "user", "content": "design a payments API"},
        {"role": "assistant", "content": PLACEMENT_QUESTION},
        {"role": "user", "content": "on-prem"},
    ]
    brief = architecture_brief(messages)
    assert "payments" in brief.lower()
    assert infer_placement(brief) == "on-prem"
    assert needs_clarify("on-prem", messages, EMPTY) is False
    assert after_start(_state("on-prem", messages=messages)) == "propose"


def test_no_preference_answer_still_proposes_three() -> None:
    messages = [
        {"role": "user", "content": "design a payments API"},
        {"role": "assistant", "content": PLACEMENT_QUESTION},
        {"role": "user", "content": "no preference"},
    ]
    brief = architecture_brief(messages)
    assert infer_placement(brief) == "none"
    assert needs_clarify("no preference", messages, EMPTY) is False
    assert after_start(_state("no preference", messages=messages)) == "propose"
    assert after_start(_state("you pick", messages=messages[:-1] + [
        {"role": "user", "content": "you pick"}
    ])) == "propose"


def test_you_pick_at_clarify_is_not_a_fourth_card() -> None:
    messages = [
        {"role": "user", "content": "small internal wiki"},
        {"role": "assistant", "content": PLACEMENT_QUESTION},
        {"role": "user", "content": "you pick"},
    ]
    assert is_you_pick("you pick") is True
    assert infer_placement(architecture_brief(messages)) == "none"
    state = _state("you pick", messages=messages)
    assert after_start(state) == "propose"
    assert len(state.get("options") or []) == 0


def test_you_pick_with_three_options_goes_to_propose_draw() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options()
    assert len(options) == 3
    for phrase in (
        "you pick",
        "just pick one",
        "just recommend one",
        "you choose",
        "surprise me",
        "I'll take whatever",
    ):
        assert is_you_pick(phrase) is True, phrase
        state = _state(phrase, options=options)
        assert after_start(state) == "propose", phrase
        assert prefer_option_key(phrase) is None


def test_typed_constraints_are_not_option_keys() -> None:
    assert prefer_option_key("cheaper, stay on AWS") is None
    assert prefer_option_key("cheaper, no Kubernetes") is None
    assert prefer_option_key("no Kubernetes, 10k RPS") is None
    assert prefer_option_key("Revise option 1 to use PostgreSQL and no Kubernetes") is None
    assert prefer_option_key("Option 1 needs revision: use PostgreSQL") is None
    assert prefer_option_key("Change option 1 to use PostgreSQL") is None
    assert prefer_option_key("Make option 1 use PostgreSQL") is None
    assert is_you_pick("cheaper, stay on AWS") is False
    assert is_reject_or_another("cheaper, stay on AWS") is False


def test_must_not_use_kubernetes_does_not_select_option_three() -> None:
    request = (
        "Design a production-ready EU-hosted appointment platform for 20 veterinary "
        "clinics. It should handle 200 RPS with bursts to 600 RPS, use PostgreSQL, "
        "retain audit logs for 7 years, run in one AWS EU region, and must not use "
        "Kubernetes. Before drawing, propose three architectures and remember every "
        "constraint."
    )

    assert prefer_option_key(request) is None


def test_fallback_options_on_prem_class() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options(placement="on-prem")
    assert len(options) == 3
    assert [option["key"] for option in options] == [1, 2, 3]
    blob = " ".join(
        f"{option['title']} {option['summary']}" for option in options
    ).lower()
    assert "vm" in blob or "virtual" in blob
    assert "ha" in blob or "pair" in blob or "active" in blob
    assert "kubernetes" in blob or "k8s" in blob
    for option in options:
        title = option["title"].lower()
        assert "ecs" not in title
        assert "eks" not in title
        assert "cloudfront" not in title
        assert len(option["tradeoffs"]) >= 2
        assert len(option["zones"]) >= 2
        assert len(option["todos"]) >= 2


def test_fallback_options_gcp_not_aws_canned() -> None:
    from app.nodes.common import fallback_options

    gcp = [option["title"] for option in fallback_options(placement="gcp")]
    aws = [option["title"] for option in fallback_options(placement="aws")]
    assert gcp != aws
    blob = " ".join(gcp).lower()
    assert "ecs" not in blob
    assert "eks" not in blob
    assert any("gke" in title.lower() or "cloud run" in title.lower() or "gcp" in title.lower() for title in gcp)


def test_fallback_options_azure_not_aws_canned() -> None:
    from app.nodes.common import fallback_options

    azure = [option["title"] for option in fallback_options(placement="azure")]
    blob = " ".join(azure).lower()
    assert "ecs" not in blob
    assert "eks" not in blob
    assert any("aks" in title.lower() or "azure" in title.lower() or "functions" in title.lower() for title in azure)


def test_fallback_options_none_not_aws_canned() -> None:
    from app.nodes.common import fallback_options

    none = fallback_options(placement="none")
    aws = fallback_options(placement="aws")
    assert len(none) == 3
    assert [option["key"] for option in none] == [1, 2, 3]
    none_titles = [option["title"] for option in none]
    aws_titles = [option["title"] for option in aws]
    assert none_titles != aws_titles
    blob = " ".join(f"{option['title']} {option['summary']}" for option in none).lower()
    clouds = 0
    if "aws" in blob or "lambda" in blob or "cloudfront" in blob:
        clouds += 1
    if "gcp" in blob or "gke" in blob or "cloud run" in blob or "cloud sql" in blob:
        clouds += 1
    if "azure" in blob or "aks" in blob or "functions" in blob or "cosmos" in blob:
        clouds += 1
    assert clouds >= 2
    for option in none:
        assert len(option["tradeoffs"]) >= 2
        assert len(option["zones"]) >= 2
        assert len(option["todos"]) >= 2


def test_fallback_options_exclude_none_stays_mixed() -> None:
    from app.nodes.common import fallback_options

    primary = fallback_options(placement="none")
    titles = [option["title"] for option in primary]
    alt = fallback_options(placement="none", exclude=titles)
    alt_titles = [option["title"] for option in alt]
    assert len(alt_titles) == 3
    assert alt_titles != titles
    assert not set(alt_titles) & set(titles)
    aws_only = fallback_options(placement="aws")
    assert alt_titles != [option["title"] for option in aws_only]


def test_fallback_options_exclude_stays_in_on_prem_class() -> None:
    from app.nodes.common import fallback_options

    primary = fallback_options(placement="on-prem")
    titles = [option["title"] for option in primary]
    alt = fallback_options(placement="on-prem", exclude=titles)
    alt_titles = [option["title"] for option in alt]
    assert len(alt_titles) == 3
    assert alt_titles != titles
    assert not set(alt_titles) & set(titles)
    blob = " ".join(alt_titles).lower()
    assert "ecs" not in blob
    assert "eks" not in blob


def test_fallback_options_no_kubernetes_skips_eks() -> None:
    from app.nodes.common import fallback_options, parse_options

    options = fallback_options(
        placement="aws", user_text="cheaper, no Kubernetes"
    )
    assert len(options) == 3
    blob = " ".join(
        f"{option['title']} {option['summary']}" for option in options
    ).lower()
    assert "kubernetes" not in blob
    assert "eks" not in blob
    assert "k8s" not in blob
    incoming = [
        {
            "id": "k8s-photo",
            "key": 1,
            "title": "Kubernetes photo app on EKS",
            "summary": "EKS with managed node groups.",
            "tradeoffs": ["Scale", "Ops"],
            "zones": ["Public edge", "App", "Data"],
            "todos": [
                {"id": "1", "title": "Add EKS at 0,0", "status": "pending"},
                {"id": "2", "title": "Add RDS at 6,-4", "status": "pending"},
            ],
        }
    ]
    parsed = parse_options(
        {"options": incoming},
        user_text="cheaper, no Kubernetes",
        placement="aws",
    )
    assert len(parsed) == 3
    parsed_blob = " ".join(
        f"{option['title']} {option['summary']}" for option in parsed
    ).lower()
    assert "kubernetes" not in parsed_blob
    assert "eks" not in parsed_blob


def test_fallback_options_preserve_explicit_postgres_audit_and_scale_constraints() -> None:
    request = (
        "We need a production-ready EU-hosted appointment platform for 20 veterinary "
        "clinics. It serves about 200 requests per second with bursts to 600, stores "
        "customer and appointment data in PostgreSQL, keeps audit logs for 7 years, "
        "uses AWS in one EU region, and must not use Kubernetes. Before drawing, "
        "propose three architectures and remember every constraint."
    )

    options = fallback_options(placement="aws", user_text=request)

    assert len(options) == 3
    for option in options:
        blob = " ".join(
            [
                option["title"],
                option["summary"],
                *option["tradeoffs"],
                *(todo["title"] for todo in option["todos"]),
            ]
        ).lower()
        assert "postgresql" in blob
        assert "audit" in blob and "7-year" in blob
        assert "200 rps" in blob and "600" in blob
        assert "eu region" in blob
        assert "dynamodb" not in blob
        assert "kubernetes" not in blob and "eks" not in blob and "k8s" not in blob


def test_self_hosted_and_on_premise_are_on_prem() -> None:
    assert infer_placement("self-hosted") == "on-prem"
    assert infer_placement("on prem") == "on-prem"
    assert infer_placement("on-premise") == "on-prem"
    assert infer_placement("doesn't matter") == "none"
    assert infer_placement("you pick the cloud") == "none"
    assert infer_placement("either") == "none"


def test_azure_ad_does_not_mean_azure_cloud() -> None:
    from app.nodes.common import constraint_ban, fallback_options

    letter = (
        "Marta Rivas, Cooperativa Lana del Chubut in Trelew. 28 people, 2,400 greasy lots, "
        "90 concurrent graders. FoxPro plus a Synology DS1821+. Starlink drops 4–8 min. "
        "Azure AD identity only. AFIP in-country DB. Zebra ZT230. No kubernetess. "
        "Please sketch something we can actually run."
    )
    assert infer_placement(letter) == "on-prem"
    banned = constraint_ban(letter)
    assert "kubernetes" in banned
    titles = [option["title"].lower() for option in fallback_options(placement="on-prem", user_text=letter)]
    assert len(titles) == 3
    assert all("kubernetes" not in title and "k8s" not in title for title in titles)


def test_prefer_option_key_bare_digits() -> None:
    assert prefer_option_key("2") == 2
    assert prefer_option_key("1") == 1
    assert prefer_option_key("3.") == 3
    assert prefer_option_key("add Redis") is None


LABEL_CASES = [
    ("hello", True, "chitchat", "plan", False),
    ("thanks", True, "chitchat", "plan", False),
    ("what's the weather", True, "chitchat", "plan", False),
    ("what's for lunch", True, "chitchat", "plan", False),
    ("never mind", True, "chitchat", "plan", False),
    ("spread the boxes out, they overlap", True, "declutter", "plan", False),
    ("the design is too cluttered together", True, "declutter", "plan", False),
    ("they overlap", True, "declutter", "plan", False),
    ("actually this should be on Azure", True, "replace", "plan", True),
    ("I don't like this design", True, "replace", "plan", True),
    ("spread these out and put it on Azure", True, "replace", "plan", True),
    ("Add a queue named Jobs and connect the API to it.", True, "surgical", "plan", False),
    ("Now add a CDN", True, "surgical", "plan", False),
    ("update this board", True, "update", "plan", False),
    ("you pick", False, "you_pick", "clarify", False),
    (PHOTO, False, "replace", "propose", False),
    ("design a payments API", False, "clarify", "clarify", False),
]


def test_seven_labels_route_after_start() -> None:
    for text, filled, label, node, replace_gate in LABEL_CASES:
        diagram = FILLED if filled else EMPTY
        state = _state(text, diagram=diagram, intent=label)
        assert after_start(state) == node, text
        assert needs_replace_approval(text, diagram, intent=label) is replace_gate, text
        if node == "plan":
            merged = {**state, "todos": []}
            if replace_gate:
                continue
            if label == "update" and filled:
                assert after_plan(merged) == "finish", text
            else:
                assert after_plan(merged) == "finish"
            if label in ("surgical", "declutter", "update"):
                open_state = {**state, "todos": [{"id": "1", "title": "Add Redis", "status": "pending"}]}
                assert after_plan(open_state) == "await_choice"
                approved = {**open_state, "plan_approved": True}
                assert after_plan(approved) == "execute"


def test_filled_chitchat_is_not_replace() -> None:
    for text in (
        "hello",
        "thanks",
        "what's the weather",
        "what's for lunch",
        "never mind",
    ):
        assert needs_replace_approval(text, FILLED, intent="chitchat") is False, text
        assert after_start(_state(text, diagram=FILLED, intent="chitchat")) == "plan", text
        empty_plan = {**_state(text, diagram=FILLED, intent="chitchat"), "todos": []}
        assert after_plan(empty_plan) == "finish", text
        empty_plan_empty_board = {**_state(text, diagram=EMPTY, intent="chitchat"), "todos": []}
        assert after_plan(empty_plan_empty_board) == "finish", text


def test_filled_declutter_is_not_replace() -> None:
    for text in (
        "spread the boxes out, they overlap",
        "the design is too cluttered together",
        "they overlap",
    ):
        assert needs_replace_approval(text, FILLED, intent="declutter") is False, text
        assert after_start(_state(text, diagram=FILLED, intent="declutter")) == "plan", text


def test_chitchat_label_is_not_vetoed_by_azure() -> None:
    text = "thanks for the Azure API"
    assert needs_replace_approval(text, FILLED, intent="chitchat") is False
    assert after_start(_state(text, diagram=FILLED, intent="chitchat")) == "plan"


def test_echoed_replace_gate_thanks_does_not_stay() -> None:
    options = replace_approval_options(ECS_BRIEF)
    state = _state(
        "thanks",
        diagram=FILLED,
        options=options,
        intent="chitchat",
        brief=ECS_BRIEF,
    )
    assert after_start(state) == "plan"
    assert needs_replace_approval("thanks", FILLED, intent="chitchat") is False


def test_echoed_replace_gate_spread_is_declutter() -> None:
    options = replace_approval_options(ECS_BRIEF)
    state = _state(
        "spread the boxes out, they overlap",
        diagram=FILLED,
        options=options,
        intent="declutter",
        brief=ECS_BRIEF,
    )
    assert after_start(state) == "plan"
    assert needs_replace_approval(
        "spread the boxes out, they overlap", FILLED, intent="declutter"
    ) is False


def test_parse_intent_seven_labels() -> None:
    for label in (
        "declutter",
        "surgical",
        "replace",
        "update",
        "clarify",
        "chitchat",
        "you_pick",
    ):
        assert parse_intent(f'{{"intent": "{label}"}}') == label
    assert parse_intent("not json") is None
    assert parse_intent('{"intent": "wipe"}') is None
    assert parse_intent('{"intent": "REPLACE"}') == "replace"


def test_fail_closed_parser_never_replace() -> None:
    assert fail_closed_intent("nice", FILLED) == "chitchat"
    assert fail_closed_intent("what's the weather", FILLED) == "chitchat"
    assert fail_closed_intent("they overlap", FILLED) == "declutter"
    assert fail_closed_intent("spread the boxes out, they overlap", FILLED) == "declutter"
    assert fail_closed_intent("design a payments API", EMPTY) == "clarify"
    assert fail_closed_intent("nice", EMPTY) == "chitchat"
    assert fail_closed_intent("garbage", FILLED) != "replace"
    assert fail_closed_intent(PHOTO, EMPTY) != "replace"
    assert fail_closed_intent("you pick", EMPTY) == "you_pick"
    assert fail_closed_intent("surprise me", FILLED) == "you_pick"
    assert fail_closed_intent("never mind", FILLED) == "chitchat"
    assert fail_closed_intent("none of these", EMPTY) == ""
    assert fail_closed_intent("none of these", FILLED) != "replace"
    assert fail_closed_intent("I don't like this", EMPTY) == ""
    assert fail_closed_intent("small internal wiki", EMPTY) == "clarify"


def test_classify_stubbed_json(monkeypatch) -> None:
    class Fake:
        async def ainvoke(self, _messages):
            return AIMessage(content='{"intent": "chitchat"}')

    monkeypatch.setattr("app.intent.make_chat_model", lambda: Fake())
    label = asyncio.run(
        classify_intent(
            "thanks",
            FILLED,
            [{"role": "user", "content": "thanks"}],
        )
    )
    assert label == "chitchat"


def test_classify_garbage_uses_fail_closed(monkeypatch) -> None:
    class Fake:
        async def ainvoke(self, _messages):
            return AIMessage(content="not-json {{")

    monkeypatch.setattr("app.intent.make_chat_model", lambda: Fake())
    assert (
        asyncio.run(
            classify_intent("nice", FILLED, [{"role": "user", "content": "nice"}])
        )
        == "chitchat"
    )
    assert (
        asyncio.run(
            classify_intent(
                "they overlap",
                FILLED,
                [{"role": "user", "content": "they overlap"}],
            )
        )
        == "declutter"
    )
    assert (
        asyncio.run(
            classify_intent(
                "design a payments API",
                EMPTY,
                [{"role": "user", "content": "design a payments API"}],
            )
        )
        == "clarify"
    )
    assert (
        asyncio.run(
            classify_intent("nope", FILLED, [{"role": "user", "content": "nope"}])
        )
        != "replace"
    )


def test_skip_classify_rails() -> None:
    options = replace_approval_options()
    assert skip_classify("", 1, options) is True
    assert skip_classify("Use option 1: Update this board", 1, options) is True
    assert skip_classify("thanks", None, options) is False
    from app.nodes.common import fallback_options

    three = fallback_options()
    assert skip_classify("option 2", None, three) is True
    assert skip_classify("option 2", 2, three) is True
    assert skip_classify("2", 2, three) is True
    assert skip_classify("spread the boxes out, they overlap", None, three) is False


def test_initial_state_stores_intent() -> None:
    state = _initial_state(
        [{"role": "user", "content": "thanks"}],
        FILLED,
        intent="chitchat",
    )
    assert state["intent"] == "chitchat"
    assert after_start(state) == "plan"


def test_you_pick_label_goes_to_propose() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options()
    assert after_start(_state("you pick", options=options, intent="you_pick")) == "propose"


def test_you_pick_regex_does_not_veto_chitchat() -> None:
    from app.nodes.common import fallback_options

    options = fallback_options()
    state = _state("you pick", options=options, intent="chitchat")
    assert after_start(state) == "plan"


def test_surgical_queue_is_not_replace() -> None:
    user = "Add a queue named Jobs and connect the API to it."
    assert needs_replace_approval(user, FILLED, intent="surgical") is False
    assert after_start(_state(user, diagram=FILLED, intent="surgical")) == "plan"


_RUNBOOK = (
    "Night-shift runbook for the Akureyri dispatch desk. Paste this into the board "
    "context so the next operator has it. Freeze protocol: if Starlink drops, keep "
    "the Mosquitto buffer, do NOT wipe the board, do NOT replace the architecture, "
    "and do NOT redraw from scratch. Keep this board exactly as drawn. That's just "
    "the runbook — ingest it, don't start over. "
    "Wellhead 1/2/3 check every 15 minutes. Excel 2012 export still happens at 06:00. "
) * 8


def test_runbook_keep_context_is_not_replace_gate() -> None:
    from app.intent import fail_closed_intent, resolve_turn_intent

    assert user_asked_replace(_RUNBOOK) is False
    assert needs_replace_approval(_RUNBOOK, FILLED) is False
    assert needs_replace_approval(_RUNBOOK, FILLED, intent="replace") is False
    assert fail_closed_intent(_RUNBOOK, FILLED) == "update"
    label = asyncio.run(
        resolve_turn_intent(
            _RUNBOOK,
            FILLED,
            [{"role": "user", "content": _RUNBOOK}],
            None,
            None,
            None,
        )
    )
    assert label != "replace"
    assert after_start(_state(_RUNBOOK, diagram=FILLED, intent=label or "update")) == "plan"


def test_plan_replaces_board_single_vm_on_ha_pair() -> None:
    from app.nodes.common import fallback_options, plan_replaces_board

    ha = {
        "items": [
            {"id": "1", "name": "HAProxy"},
            {"id": "2", "name": "App VM A"},
            {"id": "3", "name": "App VM B"},
            {"id": "4", "name": "Postgres Primary"},
            {"id": "5", "name": "CloudFront CDN"},
        ]
    }
    single = next(
        option
        for option in fallback_options(placement="on-prem")
        if "single vm" in option["title"].lower()
    )
    assert plan_replaces_board(single["todos"], ha) is True
    surgical = [
        {"id": "1", "title": "Add CloudFront CDN at -8,8", "status": "pending"},
        {"id": "2", "title": "Connect CloudFront CDN to HAProxy", "status": "pending"},
    ]
    assert plan_replaces_board(surgical, ha) is False
    mqtt = [
        {"id": "1", "title": "Add Raspberry Pi Wellhead 2 at 8,4", "status": "pending"},
        {"id": "2", "title": "Add Mosquitto MQTT Broker at 8,0", "status": "pending"},
        {"id": "3", "title": "Connect Raspberry Pi Wellhead 2 to Mosquitto MQTT Broker", "status": "pending"},
    ]
    assert plan_replaces_board(mqtt, ha) is False


def test_electrician_prose_is_surgical_not_chitchat() -> None:
    from app.nodes.common import is_surgical_request

    text = (
        "the electrician finally installed a raspberry pi vineyard gateway and a "
        "mosquitto MQTT broker on the tank LAN"
    )
    filled = {
        "items": [
            {"id": "1", "name": "HAProxy"},
            {"id": "2", "name": "App VM A"},
        ]
    }
    assert is_surgical_request(text) is True
    assert fail_closed_intent(text, filled) == "surgical"
    assert is_surgical_request("Add a node named Raspberry Pi Vineyard Gateway") is True


def test_classify_does_not_relabel_named_add_as_update(monkeypatch) -> None:
    class Fake:
        async def ainvoke(self, _messages):
            return AIMessage(content='{"intent": "update"}')

    monkeypatch.setattr("app.intent.make_chat_model", lambda: Fake())
    text = (
        "the electrician finally installed a raspberry pi vineyard gateway and a "
        "mosquitto MQTT broker on the tank LAN"
    )
    filled = {
        "items": [
            {"id": "1", "name": "HAProxy"},
            {"id": "2", "name": "App VM A"},
        ]
    }
    label = asyncio.run(
        classify_intent(text, filled, [{"role": "user", "content": text}])
    )
    assert label == "surgical"


def test_architecture_brief_keeps_letter_after_surgical() -> None:
    letter = (
        "Elin Jónsdóttir, Akureyri district heating. 18,200 dwellings, 4 concurrent "
        "dispatchers, ~900 freeze calls. Azure AD + on-prem Oracle. No kubernetess. "
        "Please sketch 3 options."
    )
    messages = [
        {"role": "user", "content": letter},
        {"role": "assistant", "content": "Pick a design"},
        {"role": "user", "content": "Add a CDN in front of HAProxy for the Husavik outage page."},
        {"role": "assistant", "content": "Added CloudFront CDN."},
        {"role": "user", "content": "Use option 2: Replace with a new design"},
    ]
    brief = architecture_brief(messages)
    assert "kubernetess" in brief.lower() or "no kubernetess" in brief.lower()
    from app.nodes.common import constraint_ban, constraint_ban_from_messages

    assert "kubernetes" in constraint_ban(letter)
    banned = constraint_ban_from_messages(messages, extra="Use option 2: Replace with a new design")
    assert "kubernetes" in banned


def test_architecture_brief_keeps_letter_after_redraw_from_scratch() -> None:
    from app.nodes.common import infer_scale, infer_scale_from_thread

    letter = (
        "Hi — Máret Labba from Čorgaš Ice Road Co-op in Karasjok. About 1,200 reindeer, "
        "8 concurrent herder tablets, 4 herders, 12 chute-gates. Synology in the cabin. "
        "no kubernetess. Please sketch 3 options."
    )
    messages = [
        {"role": "user", "content": letter},
        {"role": "assistant", "content": "Pick a design"},
        {"role": "user", "content": "Use option 2: HA pair of VMs"},
        {"role": "user", "content": "looks good"},
        {"role": "user", "content": "please suggest another architecture"},
        {"role": "user", "content": "redraw the whole board from scratch"},
        {"role": "user", "content": "Use option 2: Replace with a new design"},
        {"role": "user", "content": "Use option 1: Single VM in the datacenter"},
        {"role": "user", "content": "looks good"},
    ]
    brief = architecture_brief(messages)
    assert "karasjok" in brief.lower() or "1,200" in brief or "8 concurrent" in brief.lower()
    scale = infer_scale(brief).lower() or infer_scale_from_thread(messages).lower()
    assert "8" in scale
    assert "concurrent" in scale
