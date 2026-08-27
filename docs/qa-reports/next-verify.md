# PHASE VERIFY — next-brief.md

Date: 2026-08-24  
Phase: **VERIFY only.** No product patches. Skeptic. Do not copy a prior conversation PASS.

Locked brief: `docs/qa-reports/next-brief.md`. Sheet: `docs/qa-critic.md`.

Method: read the brief, then the files that actually implement A–F. Repo has **no git commits** (`git log` fatal; all files untracked), so there is no `git diff` — evidence is the working tree. `grep` + `read_file`. `make test` run live this phase. **No live Vite/Chrome walk this phase.** Conversation / friendliness / architecture-quality ship bars are **not** re-scored here.

Graph still `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` (`server/app/graph.py:113-123`). No `create_agent` / `create_react_agent` in `server/app/**/*.py` (`server/tests/test_graph.py:18-39`).

---

## Checks (1–10)

### 1. Architecture brief persisted and quoted on Update/Replace and finish — **PASS**

Persisted on graph state **and** the project, not only in chat messages.

| Piece | Evidence |
|---|---|
| `BoardState.brief` | `server/app/state.py:39-45` (`ArchitectureBrief`: title, summary, placement, scale, tradeoffs, zones); `server/app/state.py:60-61` last-write on `BoardState` |
| Set after a design pick | `server/app/nodes/propose.py:90-121` `_draw_picked` → `brief_from_option` + `emit_brief` + `result["brief"]`; replace pick stores `previous_brief` |
| SSE | `server/app/nodes/common.py:856-860` `event: brief`; `server/app/graph.py:217-218` custom stream; `server/app/main.py:86-89` also copies brief onto `done` |
| Client persist | `web/src/lib/storage.ts:44-60` `Project.brief`; `web/src/lib/storage.ts:202-231` `parseBrief` (placements `aws\|gcp\|azure\|on-prem\|none`); `web/src/App.tsx:343-350` `persistBrief`; `web/src/App.tsx:572-590` handles `event: brief` and `done.brief`; POST echo `web/src/App.tsx:492` |
| Refresh | `web/src/lib/storage.ts:343-351` round-trips `pendingGate` **and** `brief` |
| Update/Replace quote | `server/app/nodes/common.py:876-911` `replace_approval_options(brief)` — keep: `Keep the {title} ({one-line summary}) and edit in place.`; replace: `Replace the {title}; you'll pick a new architecture next.`; ids still `keep-surgical` / `replace-board` |
| Plan uses it | `server/app/nodes/plan.py:89-90` `replace_approval_options(state.get("brief"))`; phase `Keep this board or replace it?` |
| Finish brief+delta | `server/app/nodes/finish.py:46-47` prompt; `server/app/nodes/finish.py:164-227` `_fallback` uses `Kept {title}` / restate new brief + `Replaced {old}`; `server/app/nodes/finish.py:272-284` injects brief+delta into the model note |
| Tests | `server/tests/test_propose.py:153-174` persist + SSE; `server/tests/test_plan.py:194-217` dislike cards mention title, not “current nodes” / “clear the board”; `server/tests/test_finish.py:117-158` fallback title + surgical keep + replace contrast |

POST still has no `OPENCODE_KEY` (`server/app/main.py:39-44` fields are `messages`, `diagram`, `choice`, `options`, `brief`). `brief` on the body is the persisted ArchitectureBrief, not a key.

### 2. No 4th choice card — **PASS**

Gate stays keys `1` / `2` / `3`. On-prem / none / I’ll-type are **not** cards.

- Server cap: `server/app/nodes/common.py:1322-1324` and `:1361-1371` `parse_options` stops at 3 and rewrites keys to `1..3`.
- API: `server/app/main.py:57-71` `_parse_choice` / `choice must be 1, 2, or 3.`
- Client parse: `web/src/lib/sse.ts:97-120` only keys `1\|2\|3`, break at length 3.
- UI: `web/src/chat/ChatPanel.tsx:235` keys filtered `1..3`; `:310` `onChoose: (choice: 1 \| 2 \| 3)`; `:512-515` confirm only 1/2/3; `:289-292` extra control is **None of these** (reject), not a 4th design card; hidden on the 2-card replace gate.
- You-pick is typed, not a card: `server/app/nodes/propose.py:134-149`; `server/tests/test_intent.py:399-409`.
- e2e: `web/e2e/chat.spec.ts:112-113` `.choice-card` count 3; `on-prem|I'll type|no preference` button count 0.

### 3. Clarify includes on-prem / no preference — **PASS**

- Question: `server/app/nodes/common.py:598-603`  
  `Which cloud should this run on — AWS, GCP, Azure, on-prem, or no preference?`
- Placement parse: `server/app/nodes/common.py:640-663` — on-prem / on prem / on-premise / self-hosted → `on-prem`; no preference / doesn’t matter / you pick the cloud / either → `none`.
- Specified-architecture uses `infer_placement`, not the old AWS/GCP/Azure-only `_CLOUD` regex (`server/app/nodes/common.py:503-507`).
- Tests: `server/tests/test_intent.py:338-393` vague payments/wiki ask that line; `on-prem` / `no preference` skip a second placement question and go to `propose`.

On-prem / no-preference are **answers**, not a 4th card (check 2).

### 4. None of these still a new trio — **PASS** (empty 3-card gate)

- Regex: `server/app/nodes/common.py:387-396` `\bnone of (?:these|them|this)\b`.
- Empty board: `server/app/graph.py:71-72` `after_start` → `propose`; `server/tests/test_intent.py:103-106`, `:267`.
- Propose: `server/app/nodes/propose.py:150-152` clears incoming, excludes rejected titles, emits three (`:232-235` fallback if LLM short).
- Tests: `server/tests/test_propose.py:315-332` rejected title not reused, `len==3`; `:377-391` alternate fallback, no title overlap.
- Button: `web/src/chat/ChatPanel.tsx:517` `onSend('none of these')`; still shown only when `options.length >= 3` and not replace gate (`:289-292`).

Filled-board `none of these` is **Update vs Replace** (`test_intent.py:267` empty=`propose`, filled=`plan`) — that matches brief §1.4, not a 4th card and not a silent redraw.

### 5. `OPENCODE_BASE_URL` from env; `MAX_CYCLES` not in `.env` — **PASS**

- `server/app/llm.py:36-38` `base_url()` reads `OPENCODE_BASE_URL`, falls back to `https://opencode.ai/zen/go/v1`.
- Timeout / judge: `server/app/llm.py:41-56` `OPENCODE_TIMEOUT_S` default 70; `OPENCODE_JUDGE_MODEL` defaults to chat model.
- Chat + judge both use `base_url()` (`server/app/llm.py:59-84`).
- Caps in code: `server/app/state.py:9-11` `MAX_CYCLES = 3`, `MAX_TOOL_CALLS_PER_WAVE = 12`, `MAX_TODOS = 12`. `after_observe` uses `MAX_CYCLES` (`server/app/graph.py:104-107`).
- `.env.example:1-5` lists `OPENCODE_KEY`, `OPENCODE_MODEL`, `OPENCODE_BASE_URL`, `OPENCODE_TIMEOUT_S`, `OPENCODE_JUDGE_MODEL` only. `grep` of `.env*` finds **no** `MAX_CYCLES` / `MAX_TODOS` / `MAX_TOOL_CALLS_PER_WAVE`.
- Test: `server/tests/test_llm.py:94-105` example lists the five knobs, not caps.

### 6. DeepEval judge temperature 1 and `OPENCODE_KEY` (not `OPENAI_API_KEY`) — **PASS** (code)

- Factory: `server/app/llm.py:73-84` `make_judge_model` → `api_key=get_api_key()` (`OPENCODE_KEY` / `OPENCODE_API_KEY`, `:24-29`), `temperature=1`, `base_url=base_url()`.
- Wrapper: `server/tests/evals/judge.py:48-56` `OpenCodeJudge` loads `make_judge_model`; parse fail-closed `:17-21`.
- Unit: `server/tests/test_eval_judge.py:39-70` temperature 1, `OPENCODE_KEY` monkeypatch, key not in generate output.
- Repo `grep` of `OPENAI_API_KEY` / `openai_api_key` in `*.py` / `*.ts` / `*.tsx` / `*.md` / `*.toml`: **no matches**.
- Docs: `docs/qa-reports/deepeval.md:34-43` “Do not point the judge at OpenAI.”

Short live DeepEval on hello + `surg-web-api-postgres` dumps passed this patch (OpenCode judge, `temperature=1`). Full n=50 / conversation suite was not run. Missing key is still skip, not a fake 5.

### 7. Architecture dataset is constraints, not a frozen CloudFront list — **PASS** (dataset shape)

PROMPT_BANK architecture rows carry `placement` / `scale` / `min_rectangles` / `expects_choices` / optional `forbidden_icon_prefixes` and **empty** `expected_items` (`scripts/eval_prompts.py:313-374`; `_p` defaults `expected_items or []` at `:153`).

- AWS / GCP / Azure / on-prem / none are all present (`:313-374`). `auto_choice` mixes 1, 2, and 3.
- DeepEval conversion: `server/tests/evals/dataset.py:1` and `:40-43` — architecture keep-names are `keep_names=`, not an item-F1 shopping list. `server/tests/evals/.dataset.json` `arch-aws-photo` has `"expected_items": []` (around `:787`).
- Scorer: `server/app/eval_scorer.py:785-802` architecture + empty gold items → item F1 **1.0** (does not fail a valid AWS draw for missing CloudFront+RDS). Test: `server/tests/test_eval_dataset.py:10-20`; `server/tests/test_eval_scorer.py:384-388`, `:429-462`.
- Negative geometry gold `docs/qa-reports/evals/architecture-missing-edges.json:5-16` still has a CloudFront/S3/RDS **list**. Brief §6.2 explicitly keeps that file as a **geometry** fixture for `make eval`, not the live architecture pass bar.

Constraint **enforcement** is now in `placement_hit` / class `forbidden_icon_prefixes` (P-002/P-003). Dataset shape is still constraints, not frozen arch node lists.

### 8. `eval_scorer` still used — **PASS**

- `make eval` → `scripts/eval_report.py` imports `app.eval_scorer.score_fixture` (`scripts/eval_report.py:17-25`; `Makefile:18-19`).
- `make eval-live` → `scripts/eval_live.py:25-31` same scorer; stratified `sample_prompt_bank` (`scripts/eval_prompts.py:896-922`; `scripts/eval_live.py:1-3`, `:472`).
- DeepEval agent suite imports `score_fixture` and runs geometry **before** GEval (`server/tests/evals/test_tinkerboard_agent.py:22`, `:99-106`). Metrics module: `server/tests/evals/metrics.py:1-7`.
- `docs/qa-reports/evals.md:29` states DeepEval does not replace the geometry table.
- `Makefile:24-25` `eval-deepeval` is a separate target. `server/pyproject.toml:24` `make test` `--ignore=tests/evals`.

### 9. `make test` passes — **PASS**

Ran this phase:

```
cd server && uv run pytest -q
253 passed, 2 warnings in 0.62s
```

Warnings: DeepEval `asyncio.iscoroutinefunction` deprecation in tracing — not a fail. `tests/evals/` ignored by design (`server/pyproject.toml:21-24`). Short live DeepEval hello + surgical dump replay (not n=50) also passed with `OPENCODE_KEY` set.

### 10. No login added — **PASS**

`grep` of `login|signup|oauth|csrf` in `*.py` / `*.ts` / `*.tsx`: **no product matches** (docs mention “do not add login” only). No `SessionMiddleware`, cookie auth, or `Authorization` handlers. `server/app/main.py:25-36` is FastAPI + loopback CORS only. `ChatRequest` has no session/token field (`:39-44`).

---

## Summary of 1–10

| # | Check | Result |
|---|---|---|
| 1 | Brief persist + quoted Update/Replace + finish | **PASS** |
| 2 | No 4th choice card | **PASS** |
| 3 | Clarify names on-prem / no preference | **PASS** |
| 4 | None of these → new trio (empty gate) | **PASS** |
| 5 | `OPENCODE_BASE_URL` from env; caps not in `.env` | **PASS** |
| 6 | Judge `temperature=1`, `OPENCODE_KEY` | **PASS** (code) |
| 7 | Arch dataset = constraints, not CloudFront list | **PASS** (shape) |
| 8 | `eval_scorer` still used | **PASS** |
| 9 | `make test` | **PASS** (253) |
| 10 | No login | **PASS** |

This is **not** a conversation C1–C10 ship PASS, not a friendliness PASS, and not an architecture-quality PASS. Those bars need a new live walk. Prior `finish-conversation.md` avg 4.8 is **not** copied.

---

## Punch list (phase patch 2026-08-24)

Closed this execute pass. Not a conversation C1–C10 ship PASS.

| Id | Status | Evidence |
|---|---|---|
| **P-001** | **DONE** | `_placement_class` keeps `none`. `fallback_options(placement="none")` is mixed-across-cards (AWS serverless / GKE / Azure Functions); alt trio is EKS / AKS / Cloud Run. Tests: `test_fallback_options_none_not_aws_canned`, `test_fallback_options_exclude_none_stays_mixed`. Propose prompt: no-preference mixes across cards. |
| **P-002** | **DONE** | `arch-gcp-video` forbids `aws-`+`azure-`; `arch-azure-iot` `aws-`+`gcp-`; `arch-onprem` `aws-`+`azure-`+`gcp-`. `none` still has no prefixes (mix allowed). Datasets regenerated. |
| **P-003** | **DONE** | `placement_hit` + `expects_choices_hit` on `score_fixture`. GCP ECS/EKS → `placement_hit` 0 and `forbidden_icon_hit` 0. Empty prefixes inherit class prefixes. Tests: `test_placement_hit_fails_gcp_ecs_eks`. |
| **P-004** | **DONE** | Spoken-subset GEval `evaluation_params` includes `RETRIEVAL_CONTEXT`. Agent passes board names as `retrieval_context` and appends them to `context`. Replay `_trace_dict` from mutating tools so StepEfficiency is not null-trace 0. ToolCorrectness uses `make_judge_model` (no `OPENAI_API_KEY`). |
| **P-005** | **DONE** | `bind_live_dump` copies `placement` / `scale` / `expects_choices`. Test: `test_bind_live_dump_copies_architecture_constraints`. |

Not in the punch list (optional / already done / out of scope):

- FT leftovers: error chip is `Error` not `Stopped` (`web/src/chat/ChatPanel.tsx:127-131`); quota survives New (`web/src/App.tsx:707`); Isoflow Reload (`web/src/canvas/IsoflowBoard.tsx:48-50`); execute timeout (`server/app/nodes/execute.py:284-288`). Slice E is optional.
- Caps in `.env`, 4th card, login, Paper.js, `create_agent`, `TINKERBOARD_LLM=fake`, replacing `eval_scorer` with DeepEval: **not** present.

`make test`: **253 passed**. Short DeepEval (hello + `surg-web-api-postgres` dumps only, not architecture n=50): **PASS**. Judge is OpenCode Go `temperature=1`. Full `make eval-deepeval` / `make eval-live N=20` not re-run this patch.

---

## Explicit non-claims

- No live architecture POST / Chrome isolated walk this phase → fail-closed on conversation dims, friendliness, and architecture quality.
- Full `make eval-deepeval` (all goldens + conversation C-walks) was **not** run; only hello + surgical dump replay.
- `make eval-live N=20` was **not** re-run; stratification exists in `sample_prompt_bank` but live tables in `evals.md` are the previous gold/live-dump rows.
