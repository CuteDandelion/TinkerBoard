# DeepEval

DeepEval **does not replace** `make eval` / `server/app/eval_scorer.py`. Gold fixtures and live board geometry (item F1 for surgical, connector F1, zones, chip, replace gated, one-at-a-time, forbidden icons) stay on the existing scorer.

There is **no single accuracy headline**. Slice tables live in `docs/qa-reports/evals.md`.

## How to run

Install the eval extra, then run the pytest-shaped suites with the DeepEval CLI (not raw `make test`):

```sh
cd server && uv sync --extra eval
make eval-deepeval
```

Equivalent:

```sh
cd server && uv run --extra eval deepeval test run \
  tests/evals/test_tinkerboard_agent.py \
  tests/evals/test_tinkerboard_conversation.py \
  --identifier tinkerboard-deepeval \
  --skip-on-missing-params
```

`make test` ignores `tests/evals/` so ordinary pytest stays fast and does not need the eval extra.

Missing `OPENCODE_KEY` is a **skip** (pause), not a fake pass. Do not stub judge scores.

## Live trace vs eval metrics

| Path | Handler | Metrics |
|---|---|---|
| Live `/api/chat/stream` | `CallbackHandler(metrics=None)` (or empty) plus a flat `astream` updates fallback | **None.** SSE `trace` only. Inspector Trace pane. No `TaskCompletionMetric`, `evaluate()`, or `evals_iterator`. No `CONFIDENT_API_KEY`. |
| `tests/evals` that **invoke the graph** | `CallbackHandler()` on `graph.ainvoke` | `assert_test(golden=..., metrics=[TaskCompletionMetric()])`. Judge `glm-5.3` temperature 1. |
| Frozen dump JSON | none | `flow_asserts` only. **Do not** run TaskCompletion on `replay_trace`. |
| `make eval` / `eval_scorer` | none | Geometry constraints. Not TaskCompletion. |

Chitchat is LLM speech (not a canned I-missed-it line). Explicit wipe goldens are **Confirm wipe / No**, not Update vs Replace. Ambiguous filled dislike stays Update vs Replace.

## Judge

- OpenCode Go via `app.llm.make_judge_model` (`server/tests/evals/judge.py`).
- `api_key` = `OPENCODE_KEY` (same server-only key as chat). Never in the browser, POST bodies, dumps, or logs.
- `base_url` = `OPENCODE_BASE_URL` (default `https://opencode.ai/zen/go/v1`).
- **Judge id:** `OPENCODE_JUDGE_MODEL` or, when that env is empty, **`glm-5.3`**. Never `OPENCODE_MODEL`. Never Kimi (`kimi-k2.7-code`). Never OpenAI. If `glm-5.3` is unavailable, set `OPENCODE_JUDGE_MODEL=deepseek-v4-flash` — still not Kimi.
- Chat stays `kimi-k2.7-code`.
- `temperature=1` always (Go rejects anything else).
- `generate` / `a_generate` accept an optional Pydantic `schema`, parse with `extract_json`, **fail closed** on parse failure (no invented 5s).

Do not point the judge at OpenAI. Do not let the judge default to the chat model.

## Unseen-prompt policy

DeepEval and live-break headlines are **unseen long letters** (2–4 paragraphs, named people, numbers, messy constraints). Convert live BREAK dumps into goldens **after** the walk.

**Banned as goldens or live headlines** (unit routing fixtures may keep tiny chitchat strings):

- photo-sharing ~50k AWS
- `Add a CDN in front of the web app`
- `design a payments API`
- `hello`
- `what's the weather`
- `Add a web app, an API, and Postgres`

Do **not** copy `scripts/eval_prompts.py` photo-sharing / CDN / payments / hello rows as the new headline goldens. Outcomes are **constraints** (gate, mutated?, specific descriptions, tool order, no k8s) — not `expected_items` CloudFront+RDS.

Live evidence: `docs/qa-reports/trust-break/`. Dataset builder: `server/tests/evals/live_break_goldens.py` → `server/tests/evals/dataset.py`.

## Suites

| File | Dataset | Metrics |
|---|---|---|
| `tests/evals/test_tinkerboard_agent.py` | `tests/evals/.dataset.json` | Dump: `flow_asserts` + geometry. Live graph: `CallbackHandler()` + `TaskCompletionMetric` on a cheap chitchat invoke. Do not TaskCompletion dump replay. |
| `tests/evals/test_tinkerboard_conversation.py` | `tests/evals/.dataset.conversation.json` | Dump: `flow_asserts`. glm-5.3 ConversationalGEval on GAME (not canned I-missed-it). Graph invoke + TaskCompletion on the same cheap chitchat. |

Conversation tests replay **scripted** turns from live-break walks. `ConversationSimulator` is not the first harness.

**Fail-fast vs judge:** Conversation **flow** is `server/tests/test_flow_contract.py` plus dump `flow_asserts` (no LLM). glm-5.3 `assert_test` is `test_chitchat_game_glm_judge` (ConversationalGEval gate honesty). Do not GEval dump.spoken onto the wrong turn. Do not run StepEfficiency or TaskCompletion on dump replay (no trace tree). Frozen dumps are evidence; the graph contract is the oracle for gate changes.

Geometry asserts import `app.eval_scorer.score_fixture`. Do **not** reimplement item F1 as GEval.

## Datasets

From live-break goldens (`server/tests/evals/dataset.py`), not a `PROMPT_BANK` clone:

```sh
cd server && uv run python -m tests.evals.dataset
```

- Single-turn: unseen architecture letters (Helsinki vet, cycling federation, Accra radio, dark kitchen, Reykjavik greenhouse, Patagonia glacier, Lagos danfo, Nuuk ice-pilot, Chiang Mai market, Tallinn choir), surgical named adds, chitchat, wipe.
- Conversation: long threads with typed revise at preview, Update vs Replace, Confirm wipe / No, never mind, suggest another, you-pick. Marks: `clarify`, `none-of-these`, `type`, `you-pick`, `update-vs-replace`, `wipe`, `chitchat`, `declutter`, `queued-send`.

## Low-n bias fix (strata)

`make eval-live` uses `sample_prompt_bank(n)` — **not** `PROMPT_BANK[:20]`. That sampler is geometry, not the DeepEval headline set.

| n | hello | surgical | architecture | conversation | notes |
|---|---:|---:|---:|---:|---|
| 10 | 2 | 3 | 3 | 2 | mixed `auto_choice`; two surgical seeds |
| 20 | 3 | 6 | 5 | 6 | suggested ship set |
| 50 | 8 | 14 | 12 | 12 | + 4 edge |

Architecture `auto_choice` mixes keys **1 / 2 / 3**. Placement classes include AWS, GCP, Azure, on-prem, and no preference.

Negative gold `docs/qa-reports/evals/architecture-missing-edges.json` stays a **geometry** fixture for `make eval`.
