# Speech / memory / wipe / inspector — evals

Date: 2026-08-27  
Phase: **TESTS+DOCS+DEEPEVAL**. Product speech, wipe cards, full transcript, and the right inspector are already in the app. This sheet records how those contracts are scored.

Locked brief: `docs/qa-reports/speech-memory-brief.md`.

---

## Live trace vs eval metrics

| Path | Handler | Metrics |
|---|---|---|
| Live `/api/chat/stream` (`server/app/graph.py` `stream_chat`) | `CallbackHandler(metrics=None)` when `deepeval` imports; else a **flat** `astream` `updates` trace | **None.** SSE `trace` `{name, type, parent, status, started, ended}` only. Inspector Trace pane must not be empty on a live turn. |
| `tests/evals` graph invoke | `CallbackHandler()` on `graph.ainvoke` (`metrics.invoke_graph_for_eval`) | `assert_test(golden=..., metrics=[TaskCompletionMetric()])`. Judge **glm-5.3** temperature 1. |
| Frozen dump JSON | none | `flow_asserts` only. `replay_trace` is a handmade dict — **not** TaskCompletion input. |
| `make eval` / `eval_scorer` | none | Geometry constraints (item/connector F1, zones, forbidden icons). Not TaskCompletion. Not GEval spoken onto the wrong turn. |

`make test` ignores `tests/evals/` (`server/pyproject.toml`). `make eval-deepeval` is the DeepEval CLI.

Do **not** call `TaskCompletionMetric`, `evaluate()`, or `evals_iterator` inside FastAPI `stream_chat`. Do **not** require `CONFIDENT_API_KEY` for the inspector.

---

## Strata

`make eval-live` uses `sample_prompt_bank(n)` — **not** `PROMPT_BANK[:20]`. That sampler is geometry. DeepEval headlines are unseen letters from `live_break_goldens.py`.

| n | hello / chitchat | surgical | architecture | conversation | notes |
|---|---:|---:|---:|---:|---|
| 10 | 2 | 3 | 3 | 2 | mixed `auto_choice`; two surgical seeds |
| 20 | 3 | 6 | 5 | 6 | suggested ship set |
| 50 | 8 | 14 | 12 | 12 | + 4 edge |

Architecture `auto_choice` mixes keys **1 / 2 / 3**. Placement classes include AWS, GCP, Azure, on-prem, and no preference.

Rebuild goldens JSON:

```sh
cd server && uv run python -m tests.evals.dataset
```

---

## Wipe vs dislike

| User line (filled board) | Gate | Cards |
|---|---|---|
| don't like this / none of these / cheaper / suggest another | Keep vs Replace | **Update this board** / **Replace with a new design** |
| wipe the board / clear the board / start over / from scratch / replace the architecture | Confirm wipe | **Confirm wipe** / **No** |

Goldens: `wipe-helsinki`, `conv-wipe-then-replace`, `conv-lagos-wipe`. `flow_asserts` mark `wipe` / `wipe-confirm` / `gate=confirm-wipe` rejects Update this board and Clear the board.

Chitchat marks still reject replace cards.

---

## Speech

Finish and clarify `astream` the model. Thought is mandatory (`<thought>` or provider `reasoning` / `reasoning_content`). Chat bubble is spoken tokens only. Empty thought is an error SSE, empty spoken — not a skip, not `_chitchat_reply`.

`test_chitchat_game_glm_judge` must **not** require canned “I missed it”. Judge `glm-5.3` temperature 1.

---

## How to run

```sh
cd server && uv run pytest -q          # make test; ignores tests/evals
make eval                              # geometry only
make eval-deepeval                     # TaskCompletion on live graph + dump flow_asserts
```

Optional cheap check:

```sh
cd server && uv run --extra eval deepeval test run \
  tests/evals/test_tinkerboard_agent.py \
  --skip-on-missing-params
```

Missing `OPENCODE_KEY` is a skip, not a fake pass.
