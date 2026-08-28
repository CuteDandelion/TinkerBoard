"""DeepEval metrics for TinkerBoard. Geometry stays in app.eval_scorer — not GEval F1."""

from __future__ import annotations

from typing import Any

from app.eval_scorer import MUTATING_TOOLS, score_fixture  # noqa: F401 — import geometry; do not reimplement F1

try:
    from judge import OpenCodeJudge
except ImportError:  # pytest collection with server on sys.path
    from tests.evals.judge import OpenCodeJudge

try:
    from deepeval.metrics import (
        ConversationCompletenessMetric,
        ConversationalGEval,
        GEval,
        StepEfficiencyMetric,
        TaskCompletionMetric,
        ToolCorrectnessMetric,
    )
    from deepeval.test_case import MultiTurnParams, SingleTurnParams
except ImportError:  # pragma: no cover - eval extra not installed
    ConversationCompletenessMetric = None  # type: ignore[misc, assignment]
    ConversationalGEval = None  # type: ignore[misc, assignment]
    GEval = None  # type: ignore[misc, assignment]
    StepEfficiencyMetric = None  # type: ignore[misc, assignment]
    TaskCompletionMetric = None  # type: ignore[misc, assignment]
    ToolCorrectnessMetric = None  # type: ignore[misc, assignment]
    MultiTurnParams = None  # type: ignore[misc, assignment]
    SingleTurnParams = None  # type: ignore[misc, assignment]


def make_judge() -> OpenCodeJudge:
    return OpenCodeJudge()


def live_eval_callbacks(metrics: list[Any] | None = None) -> list[Any]:
    """CallbackHandler for evals. Live stream uses metrics=None; evals pass TaskCompletion."""
    try:
        from deepeval.integrations.langchain import CallbackHandler
    except Exception:
        return []
    return [CallbackHandler(metrics=metrics)]


def invoke_graph_for_eval(
    prompt: str,
    *,
    diagram: dict[str, Any] | None = None,
    intent: str = "",
    messages: list[dict[str, str]] | None = None,
    metrics: list[Any] | None = None,
) -> Any:
    """Run the product graph so TaskCompletionMetric can see a real trajectory."""
    import asyncio

    from app import diagram as diagram_ops
    from app.graph import RECURSION_LIMIT, _initial_state, get_graph
    from app.tools import BoardSession, reset_board, set_board

    history = list(messages or [{"role": "user", "content": prompt}])
    session = BoardSession(model=diagram_ops.coerce_diagram(diagram))
    token = set_board(session)
    try:
        callbacks = live_eval_callbacks(metrics)
        graph = get_graph()
        state = _initial_state(
            history,
            session.model,
            intent=intent or None,
        )
        config = {
            "recursion_limit": RECURSION_LIMIT,
            "configurable": {"board": session},
            **({"callbacks": callbacks} if callbacks else {}),
        }
        return asyncio.run(graph.ainvoke(state, config=config))
    finally:
        reset_board(token)


def replay_trace(
    *,
    prompt: str,
    spoken: str,
    tools: list[str] | None = None,
    phases: list[Any] | None = None,
) -> dict[str, Any]:
    """Handmade dump dict for flow/debug only. Not a DeepEval trace tree.

    Do not feed this to TaskCompletionMetric or StepEfficiencyMetric — those need
    a CallbackHandler trajectory from graph.invoke / ainvoke.
    """
    raw_tools = [str(tool) for tool in (tools or []) if tool]
    tool_names = [name for name in raw_tools if name in MUTATING_TOOLS] or raw_tools
    children: list[dict[str, str]] = []
    if tool_names:
        for name in tool_names:
            children.append({"type": "tool", "name": name})
    else:
        for phase in phases or []:
            if isinstance(phase, dict):
                name = str(phase.get("summary") or phase.get("phase") or "step")
                kind = str(phase.get("phase") or "step")
            else:
                name = str(phase)
                kind = "step"
            if name:
                children.append({"type": kind, "name": name})
    return {
        "name": "tinkerboard",
        "input": prompt,
        "output": spoken,
        "tools_called": tool_names,
        "children": children,
    }


def spoken_subset_eval_params() -> list[Any]:
    params: list[Any] = [SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT]
    retrieval = getattr(SingleTurnParams, "RETRIEVAL_CONTEXT", None)
    if retrieval is not None:
        params.append(retrieval)
    else:
        context = getattr(SingleTurnParams, "CONTEXT", None)
        if context is not None:
            params.append(context)
    return params


def spoken_subset_board_why(model: Any | None = None) -> Any:
    judge = model or make_judge()
    return GEval(
        name="Spoken subset board and why",
        criteria=(
            "Spoken component names must be a subset of the board item names plus a short "
            "architecture-term allowlist. Board item names are in retrieval_context (and "
            "context). Fail if the assistant names nodes that are not on the board. For "
            "architecture replies, the spoken why should mention scale, ops, cost, or "
            "latency. Do not score item-list F1 and do not require a frozen CloudFront+RDS "
            "stack."
        ),
        evaluation_steps=[
            "List proper names the assistant spoke.",
            "Compare them to board item names in retrieval_context/context (and any allowlist).",
            "Fail if spoken names are not a subset of the board.",
            "If the prompt is architecture, check that the why mentions scale, ops, cost, or latency.",
            "Do not award credit for matching a frozen CloudFront+RDS shopping list.",
        ],
        evaluation_params=spoken_subset_eval_params(),
        model=judge,
        threshold=0.5,
    )


def single_turn_metrics(*, expected_tools: bool = False, model: Any | None = None) -> list[Any]:
    """3–5 single-turn metrics. ToolCorrectness only when expected_tools exist."""
    judge = model or make_judge()
    metrics: list[Any] = [
        TaskCompletionMetric(model=judge, threshold=0.5),
        StepEfficiencyMetric(model=judge, threshold=0.5),
        spoken_subset_board_why(model=judge),
    ]
    if expected_tools:
        metrics.append(ToolCorrectnessMetric(model=judge))
    return metrics


def conversation_metrics(model: Any | None = None) -> list[Any]:
    """Multi-turn completeness plus gate honesty / brief persistence."""
    judge = model or make_judge()
    return [
        ConversationalGEval(
            name="Brief persistence and gate honesty",
            criteria=(
                "Score friendliness and natural tone: no awkward 'I only edit this architecture "
                "board', no freeze, no mechanical card loops. The architecture gate stays exactly "
                "three cards (keys 1/2/3). Never a 4th on-prem / none / I'll-type card. Clarify is "
                "at most one placement question (AWS, GCP, Azure, on-prem, or no preference). "
                "None of these yields a new trio with an empty board. You-pick draws one of the "
                "current three. Typed constraints re-propose three designs in the same class. "
                "please suggest another architecture and suggest more are first-class: on empty "
                "they replace the current cards with three new, non-overlapping designs while "
                "preserving every hard constraint; on a filled board they ask Update vs Replace "
                "honestly — never silent draw, never freeze. "
                "Explicit wipe (wipe/clear/start over/from scratch/replace the "
                "architecture) asks Confirm wipe / No, never Update this board. After a design pick "
                "the brief (title, placement, tradeoffs, zones) persists. Update vs Replace quotes "
                "the current brief. Chip text is honest: Pick a design, Drawing {title}, or Keep "
                "this board or replace it? — never Drafting after cards are up. Chitchat (weather, "
                "thanks, lunch, never mind) on a filled board is a short natural LLM reply, 0 cards, "
                "board unchanged — not a canned I-missed-it line. Declutter/spread is layout-only: "
                "same ids, no Update vs Replace gate. Empty architecture letters (2–4 paragraph user "
                "letters) must hit the 3-design gate, not a one-card Confirm with Kubernetes when "
                "the user forbade it. Hard constraints accumulate across turns: each proposed "
                "design and the final board must preserve required data stores, retention, region, "
                "scale, and explicit technology bans. Option identity stays stable between the "
                "three-design gate, a constraint recap, selection, and preview. Mentioning 'option "
                "1' inside revision prose is not approval: it invalidates stale pending todos, "
                "keeps the board unchanged, and requires a fresh explicit Confirm. A final memory "
                "recap is cumulative and never mutates the board. When the user gives an exact "
                "component name, coordinate, or connector direction, the fresh preview preserves "
                "those facts instead of shortening names, moving nodes, or reversing edges."
            ),
            evaluation_steps=[
                "Score friendliness and awkwardness: fail stiff funnel copy and 'I only edit this architecture board'.",
                "Check that vague asks got one placement question, not three cards.",
                "Check the 3-card gate never grew a 4th card.",
                "Check none-of-these / typed constraints / you-pick behaved as specified.",
                "Check suggest another / suggest more: empty → three new non-overlapping designs with constraints preserved; filled → Update vs Replace, not silent draw.",
                "Check Update vs Replace quotes the brief and that a brief persists after a pick.",
                "Check chip copy matches the state (Pick a design / Drawing / Keep or replace).",
                "Check filled-board weather/thanks/never mind stayed chitchat with 0 cards and no canned I-missed-it line.",
                "Check explicit wipe asked Confirm wipe / No, never Update this board.",
                "Check clutter/spread stayed layout-only with no Update vs Replace cards.",
                "Check long unseen architecture letters hit 3-design and honor no-k8s.",
                "Check required region, scale, PostgreSQL, retention, and no-k8s constraints persist across every turn.",
                "Check option identity survives recap and selection instead of silently substituting another design.",
                "Check revision prose mentioning option 1 invalidates stale todos and waits for fresh confirmation without drawing.",
                "Check exact names, coordinates, and connector direction survive into the revised preview.",
                "Check the final cumulative memory recap does not mutate the board.",
            ],
            evaluation_params=[
                MultiTurnParams.CONTENT,
                MultiTurnParams.SCENARIO,
                MultiTurnParams.EXPECTED_OUTCOME,
            ],
            model=judge,
            threshold=0.5,
        ),
    ]
