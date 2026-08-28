# Server Agent Guide

This file extends the repository-root `AGENTS.md` for `server/`.

## Backend boundaries

- FastAPI and LangGraph own orchestration, provider calls, state transitions,
  plan validation, execution, observation, QA, finish, and sanitized SSE.
- Keep `OPENCODE_KEY` and all provider configuration server-side.
- The graph must terminate honestly on success, awaiting choice, stop, or error.
  Do not emit completion after a terminal error.
- Preserve hard caps on cycles, recursion, todos, tool waves, and context.
- Architecture mutation must pass the three-design gate and the concrete plan
  approval gate. Typed prose must never be interpreted as a click accidentally.
- Model output is untrusted input. Parse, coerce, validate, and compare it with
  approved facts before state mutation.
- Do not silently correct reversed edges, renamed nodes, or moved coordinates.
  Re-preview the corrected plan and require approval.

## Error and fallback rules

- Missing provider credentials are an actionable 503 or explicit test skip,
  never a stubbed success.
- Timeouts, recursion limits, malformed output, and tool failures must produce a
  sanitized visible error and diagnostic detail without secrets.
- Deterministic fallback options may keep the chooser usable only when they
  preserve placement and explicit bans. Emit a warning diagnostic and never
  score the result as a successful live-model proposal.
- Partial action waves are incomplete. Preserve applied canonical state, mark
  failed/pending todos accurately, and do not let the spoken answer claim the
  missing work exists.

## Python and tests

- Use Python 3.11+ conventions, typed state objects, small pure helpers, and
  explicit data validation at boundaries.
- Add a failing pytest regression before fixing server behavior. Prefer real
  graph/state behavior over mocks; mock only provider or external latency.
- Run focused tests from `server/` with `uv run pytest <path> -q`.
- Run the Python linter with `uv run ruff check app tests`.
- Run the full non-eval suite with `uv run pytest -q` or `make test` from root.
- `pyproject.toml` excludes `tests/evals` from ordinary pytest; do not claim
  DeepEval coverage from `make test`.

## DeepEval contract

- TinkerBoard is a multi-turn conversational agent. Evaluate complete
  conversations, approval gates, tool trajectory, constraint persistence,
  option identity, memory, and board faithfulness.
- Keep committed goldens in `tests/evals/live_break_goldens.py` and metrics in
  `tests/evals/metrics.py`.
- Treat `tests/evals/.dataset.conversation.json` as generated output. Change the
  golden source, then regenerate with:

  ```sh
  cd server
  uv run python tests/evals/dataset.py
  ```

- Add unseen, realistic conversation flows rather than paraphrases of only the
  happy path. Include long prompts, rejects, “suggest more,” revisions that
  mention option numbers, explicit confirmation, follow-up memory questions,
  stops, errors, and filled-board behavior.
- The judge model must differ from the chat model. Use `OPENCODE_JUDGE_MODEL`
  (default `glm-5.3`, temperature 1); never silently substitute the chat model.
- Run committed DeepEval suites with:

  ```sh
  cd server
  uv run --extra eval deepeval test run \
    tests/evals/test_tinkerboard_agent.py \
    tests/evals/test_tinkerboard_conversation.py \
    --identifier tinkerboard-deepeval \
    --skip-on-missing-params
  ```

- Report structural assertions separately from live model-judged metrics. A
  skipped or unavailable judge is not a pass.
- Keep geometry and exact canvas topology in deterministic scorer/tests; use
  LLM metrics for conversation quality, constraint retention, gate honesty, and
  semantic faithfulness.
- Never edit a golden only to make a failing implementation pass. A changed
  product contract requires an explicit rationale.
- When model defaults, timeouts, context limits, provider behavior, eval
  commands, or SSE contracts change, update the root README and applicable QA
  contract in the same change, then run `make docs-check` from the repository
  root.

## Server completion checklist

- focused regression passed after failing on the old behavior;
- full server suite passed;
- generated datasets are current and dataset contract tests passed;
- DeepEval ran when agent behavior changed, with pass/fail/skip counts reported;
- live provider/API behavior was verified when credentials and scope allow it;
- SSE contains a truthful terminal state and no secret-bearing diagnostics.
