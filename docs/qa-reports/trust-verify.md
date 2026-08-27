# Trust VERIFY — one trail, conversational preview, glm-5.3 judge

Date: 2026-08-26  
Phase: **VERIFY**. Skeptic. Read of `docs/qa-reports/trust-brief.md` plus the files that implement A–H. **Did not copy PASS** from the 2026-08-25 verify (that sheet still scored Tools expander / How I got here / 2-card Do it). **Did not implement.**

Locked brief: `docs/qa-reports/trust-brief.md` (already conversational Brief — not a Do-it wizard, not a How I got here panel).  
Prior live walk (not this phase): `docs/qa-reports/trust-break.md` + `docs/qa-reports/trust-break/patch/`.

App contract this VERIFY: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`.

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` (`server/app/main.py:52-54`) |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |
| `make test` | **381 passed**, 2 warnings, 0.92s |
| `make eval-deepeval` | **47 passed**, 5 warnings, 67.89s. GEval **glm-5.3**, scores **1.0 / 1.0**, not stubbed, not skip-only |

Graph nodes remain the locked nine (`server/app/graph.py:64-74`, `compile_graph` `271-309`). Caps stay in `server/app/state.py:9-13` (`MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`, `MAX_TODOS=20`) plus `server/app/nodes/execute.py:93-94` (`MAX_LOOKUPS_PER_TURN=2`, `MAX_SEARCHES_PER_TURN=1`). No `create_agent` / `create_react_agent` in product. No `TINKERBOARD_LLM=fake`. No Paper.js (`web/src/canvas/IsoflowBoard.tsx:12` `fossflow`). `OPENCODE_KEY` absent from `web/` `*.ts` / `*.tsx` / `*.html`. Chat `.env` `OPENCODE_MODEL=kimi-k2.7-code`. `OPENCODE_JUDGE_MODEL` **unset** in `.env` → default `glm-5.3`.

---

## Verdict

**All 14 checks PASS** against product code, pytest, health, and this VERIFY’s DeepEval run. Punch list is residuals only (none fail the 14). This VERIFY **did not** re-walk live BREAK T-gates; do not treat the prior walk as this phase’s evidence.

---

## Checks

### 1. No ToolsExpander / no How I got here — **PASS**

Product grep of `ToolsExpander` / `RationaleExpander` in `*.ts` / `*.tsx` / `*.py`: **0**.

Open thread is user / chip / spoken why. Expand Done is **todos only**:

```108:121:web/src/chat/ChatPanel.tsx
function TodoList({ todos }: { todos: BoardTodo[] }) {
  if (!todos.length) {
    return null
  }
  return (
    <ul className="todo-list" aria-label="Plan">
      {todos.map((todo) => (
        <li key={todo.id} className={`todo-item is-${todo.status}`}>
          <span className="todo-status">{todoStatusLabel(todo.status)}</span>
          <span className="todo-title">{todo.title}</span>
        </li>
      ))}
    </ul>
  )
}
```

`StatusRow` renders `TodoList` under Done / plan-gate (`234`). No second tools list. Composer / footer have no Tools or How I got here control (`604-667`).

E2e: `web/e2e/chat.spec.ts:1232-1247` — Tools button **0**, How I got here **0**, `.rationale-text` **0**, `.activity-line` **0**, `.todo-list .tool-line` **0**; Done expands `Search icons for alb` / `Add ALB at 0,0` / `Connect ALB to ECS`.

Residual (not a fail): unused CSS `.activity-line` (`web/src/styles/app.css:649-656`); finish still emits `rationale` (`server/app/nodes/finish.py:355-357`) and `web/src/lib/storage.ts:22` still types `rationale?` — **UI does not render it**. App.tsx never reads `rationale`.

### 2. Lookup todos legal and upserted — **PASS**

Lookups are first-class todo titles, not a side HUD:

- `is_lookup_todo_title` / `lookup_todo_title` → `Search icons for {q}` / `Search the web for {q}` (`server/app/nodes/common.py:1443-1456`).
- `_board_edit_todo` **keeps** lookup titles (`1567-1573`).
- `upsert_lookup_todo` inserts/updates and respects `MAX_TODOS` (`1517-1564`).
- Plan prompt asks for them up front (`server/app/nodes/plan.py:53-56`).
- Execute upserts on live tool (`server/app/nodes/execute.py:628-642`) — in_progress then done, then chip follows the next open todo (`Searching icons for alb` then `Adding ALB`).
- Observe upserts lookups found in messages as done (`server/app/nodes/observe.py:344-345`); lookup titles are not stacked-tile issues (`249-252`).
- Chip gerund: `execute_phase_summary` (`common.py:1769-1774`) and `todoGerund` (`web/src/lib/sse.ts:474-483`).

`MAX_TODOS=20` (`server/app/state.py:11`). Tests: `server/tests/test_plan.py:109-133` (lookups + mutations fit 20), `150+` (plan keeps model lookup titles), `server/tests/test_execute.py:1143-1204`, `server/tests/test_observe.py:285-329`.

### 3. Inspector default OFF — **PASS** (right column, tokens)

Not a footer of bytes. Chat left, canvas center, collapsible inspector right.

- Default: `web/src/lib/storage.ts` `debugOpen: false`; load coerce `parsed.debugOpen === true`.
- Render: `App.tsx` right `Inspector`; no footer **Observability**. Three panes: Context (token mix), Thought (CoT), Trace (LangGraph spans).
- Payload omits missing fields and **never** prints `unknown`: `server/app/graph.py` `_debug_payload`. Tokens only if `int`. Mix is token slices (est until usage), never bytes, no compact-soon.
- UI: Context drops empty slices; `debugCount` rejects the string `unknown`. Thought pane scrolls independently. Trace nests llm/tool under graph nodes.
- E2e: `web/e2e/chat.spec.ts` — panel hidden until opened, no `unknown`, no Compact soon, thought and trace regions after a mocked stream.
- Tests: `server/tests/test_graph.py` debug payload + live trace SSE.

No phase/tool HUD in Context (`assert "nodes" not in payload`).

### 4. Conversational preview — **PASS**

One **Confirm** card. No 2-card Do it / Change the plan pair. Composer stays enabled.

```1359:1384:server/app/nodes/common.py
def plan_approval_options(todos: list[Todo] | None) -> list[ChoiceOption]:
    ...
    return [
        {
            "id": "do-it",
            "key": 1,
            "title": PLAN_CONFIRM_TITLE,
            "summary": PLAN_PREVIEW_HINT,
            ...
        },
    ]
```

`PLAN_CONFIRM_TITLE = "Confirm"` (`869`). Hint: “Here is what I would change — send another message to adjust, or confirm to draw.” (`866-868`). NL agree: `is_plan_agreement` (`870-902`) — yes / go ahead / looks good / do it / confirm / …. Internal id may stay `do-it`.

Board waits: `after_plan` open todos without `plan_approved` → `await_choice` (`server/app/graph.py:212-218`). Chitchat `_empty_plan` skips the gate (`plan.py:119-124`). Typed revise at the gate is a new user message (composer textarea has **no** `disabled`; Send is only `disabled={!draft.trim()}` at `ChatPanel.tsx:637`). Empty-draft Enter at the gate confirms the focused card (`423-428`, `487-495`) — not a freeze.

Tests: `server/tests/test_plan.py:245-248` (`len(options)==1`, no `change-plan`), `736-750`. E2e: `web/e2e/chat.spec.ts:808-841`, `997-998` — Confirm visible, chip is **not** `Do it or change the plan?`.

3-design on empty architecture stays (propose; keys 1/2/3; no 4th card; None of these only when `options.length >= 3` and not plan/replace — `ChatPanel.tsx:312-322`).

### 5. Connect idempotent — **PASS**

`server/app/diagram.py:71-73` unordered pair `{ids[0], ids[1]}`. `80-87` `already_connected`. `877-886` `connect()` returns the **same** model and `already connected {from} to {to}`. Missing names still raise before mutate (`32-36`). Tests: `server/tests/test_diagram.py:145-178`.

### 6. Min gap 3 — **PASS**

`server/app/diagram.py:76` `MIN_GAP = 3`. `_tile_free` Chebyshev `>= MIN_GAP` (`735-736`). `_nudge_tile` / `_resolve_tile` on **add** (`811`) and **move** (`829`). Tests: `server/tests/test_diagram.py:181-241`. Observe flags `gap < MIN_GAP` as stacked (`server/app/nodes/observe.py:9,224-227`).

### 7. No `Updating the board` — **PASS**

Server: `common.py:43-56` `_GENERIC_PHASE` includes `updating the board`; fallback `_PHASE_FALLBACK = "Working on your question"` (`56`, `59-62`). Client: `sse.ts:214-248` `GENERIC_PHASE` + `isForbiddenChip`; `ChatPanel.tsx:167` last resort `Working on your question`. Product `*.py` / `*.ts` / `*.tsx` only mention the forbidden phrase in tests that assert it is rewritten (`server/tests/test_plan.py:208-212`, `web/e2e/chat.spec.ts:747-779`). Hello plan emits `Writing a reply` (`plan.py:122`).

### 8. Wipe gated — **PASS**

Filled **dislike / cheaper / none of these** still hits **Update this board / Replace with a new design**. **Explicit wipe** (`wipe the board`, `clear the board`, `start over`, `from scratch`, `replace the architecture`) is **Confirm wipe / No**, never Update vs Replace, never **Clear the board** as a card:

- Wipe cards: `wipe_approval_options` ids `confirm-wipe` / `keep-board`. Chip **Wipe this board?**
- Dislike cards: `replace_approval_options` ids `keep-surgical` / `replace-board`. Chip `Keep this board or replace it?`
- Confirm wipe empties items this turn. No keeps the board and finishes. Wipe+redesign proposes 3 after `replace_approved`.
- Ambiguous dislike does **not** wipe until Replace and a later design pick.

Tests: `server/tests/test_plan.py` wipe-gate titles, `test_flow_contract.py` Confirm wipe / No.

### 9. Judge default `glm-5.3` ≠ chat model — **PASS**

```20:22:server/app/llm.py
DEFAULT_MODEL = "kimi-k2.7-code"
DEFAULT_JUDGE_MODEL = "glm-5.3"
JUDGE_FALLBACK_MODEL = "deepseek-v4-flash"
```

`judge_model_name()` (`57-62`): empty / whitespace env → `glm-5.3`, **never** `OPENCODE_MODEL`. `make_judge_model` temperature **1**, same `OPENCODE_KEY`, OpenCode Go base URL (`79-90`). Wrapper `server/tests/evals/judge.py:17-21` fail-closed parse (no invented scores). Tests: `server/tests/test_llm.py:51-62`, `server/tests/test_eval_judge.py:39-47`.

This VERIFY: `.env` has `OPENCODE_MODEL=kimi-k2.7-code` and **no** `OPENCODE_JUDGE_MODEL`. DeepEval table: `evaluation model=glm-5.3`.

### 10. DeepEval goldens are unseen long letters — **PASS**

Source: `server/tests/evals/live_break_goldens.py`. Letters are 2–4 paragraph named-industry notes (Helsinki vet, Oaxaca mezcal, Ulaanbaatar cashmere, Hobart resupply, Accra radio, …) with numbers, typos (`Postgers`), mixed clouds, `please suggest another`. Outcomes are **constraints** (gate, mutated?, named box, no k8s, description specificity) — not `expected_items` CloudFront+RDS.

Banned headlines are listed as `BANNED_HEADLINES` (`232-239`) and **asserted absent** from the dataset blob (`server/tests/test_eval_dataset.py:10-25,91-96`). No `arch-aws-photo` / `surg-web-api-postgres` / `conv-c2-photo`.

This VERIFY grepped product DeepEval goldens: those headlines are only in the ban list and in the pytest that forbids them — not as golden prompts.

Residual: `scripts/eval_prompts.py` still holds the old overfit bank for `make eval-live`. That is **not** `make eval-deepeval`.

### 11. Update / Replace descriptions specific — **PASS** (pytest)

Ban as the whole description: `server` / `A cloud service` / `Component` / empty / `{name} in this architecture` / `{name} handles this architecture's {name} workload` / `sized for 4k users` (`common.py:1141-1225`). `add_item` / `update_item` rewrite generics and attach a capacity/config clause (`tools.py:352-403`). `apply_plan_todos` rewrites after Update and after Replace+draw (`execute.py:570-572`). Distinct sentences: `rewrite_generic_item_descriptions` (`1233-1264`).

Tests: `server/tests/test_execute.py:1337-1401` — architecture draw, replace-approved helper draw, Update rewrite of `server` / `A cloud service` / `Component`, lazy workload + 4k users. Postgres vs RDS: self-hosted vs managed (`1356-1359`).

Live hover after both paths: **not re-run this VERIFY**. Prior BREAK T7 (Oaxaca Update hover: name + role + `Self-hosted Single-AZ, not autoscaled; size for 35 concurrent`) is previous-phase evidence. Residual template: `is a dedicated {name} node in this design` (`role_description` fallback `1207`) — not on the banned whole-string list; still same-shape.

### 12. No login — **PASS**

Grep of `login|signup|oauth|csrf|SessionMiddleware` in `*.py` / `*.ts` / `*.tsx` / `*.html`: **no product matches**. `ChatRequest` is `messages`, `diagram`, `choice`, `options`, `brief` only (`main.py:39-44`). CORS is Vite-origin (`27-36`). BoardSession is the Isoflow lock, not a user session.

### 13. `make test` green — **PASS**

```
cd server && uv run pytest -q
381 passed, 2 warnings in 0.92s
```

`[tool.pytest.ini_options] addopts = "--ignore=tests/evals"` (`server/pyproject.toml:21-24`). Warnings are DeepEval `asyncio.iscoroutinefunction` deprecation in the venv, not product failures. Count moved from the old 343 — new lookup / preview / description / judge tests, not a skip.

### 14. `make eval-deepeval` passed (not stub) — **PASS**

Makefile: `uv run --extra eval deepeval test run … --skip-on-missing-params` (`Makefile:24-25`). This VERIFY had a key. Result:

```
47 passed, 5 warnings in 67.89s
test_chitchat_game_glm_judge  67.55s
evaluation model=glm-5.3
Conversation Completeness  1.0  PASSED
Brief persistence and gate honesty [ConversationalGEval]  1.0  PASSED
Pass Rate: 100.0% | Passed: 1 | Failed: 0
```

Judge JSON parse is fail-closed (`judge.py:17-21`). No stub scores. Skip-on-missing-params was **not** the path.

Residual: the live glm-5.3 GEval is the canned GAME chitchat (`test_tinkerboard_conversation.py:157-178`). Long letters are constraint-scored in the same 47, not GEval’d one-by-one. That does not fail this check.

---

## Already-shipped (spot-checked, do not revert)

| Keep | Evidence this VERIFY |
|---|---|
| Idempotent `connect` | check 5 |
| Chebyshev `MIN_GAP=3` | check 6 |
| Honest chips | check 7 |
| Wipe Confirm wipe / No (dislike stays Update vs Replace) | check 8 |
| Observe stacked + sparse edges | `observe.py:224-227` |
| QA `timeout_s()` + QA may replan | `qa.py:43-46`; `after_qa` `258-268` → `{replan, finish}` |
| Tooltip config clause | `split_role_and_config` `common.py:1267+` |
| Isoflow, no login, 3-design on empty | checks 12 / 4 |
| Judge ≠ chat | check 9 |

---

## Punch list

None of the 14 failed. Residuals:

| id | Where | Expected / note |
|---|---|---|
| R1 unused CSS | `web/src/styles/app.css:649` `.activity-line` | Dead style. Not rendered. Delete later; not a check-1 fail. |
| R2 rationale leftover | `finish.py:355-357`, `storage.ts:22`, `graph.py:395-398` | SSE `rationale` still emitted. UI does not show How I got here / `.rationale-text`. Spoken why is the assistant paragraph. |
| R3 `formatToolLine` | `web/src/lib/sse.ts:304-306` | Alias of `formatActivity`. No ToolsExpander consumer. |
| R4 `unknown` default string | `main.py:90-92` | `done_payload` `.get(..., "unknown")` only if the key is present. `_debug_payload` omits non-ints, so this path should not print. Still a landmine. |
| R5 dedicated-node template | `common.py:1207` | Fallback `{name} is a dedicated {name} node in this design` + capacity. Not the banned whole-string list. Live BREAK still saw it on unnamed NUCs. |
| R6 old prompt bank | `scripts/eval_prompts.py` | Still contains photo-sharing / CDN / payments / weather headlines. DeepEval goldens do not. |
| R7 GEval coverage | `tests/evals/test_tinkerboard_conversation.py:157-178` | glm-5.3 grades canned chitchat, not the 2–4 paragraph letters. Letters are constraint-scored. |
| R8 live hover this phase | (not run) | Pytest covers Update + Replace+draw descriptions. Hover after both paths was prior BREAK T7, not this VERIFY. |
| R9 Send hidden at preview | `ChatPanel.tsx:633` | `awaitingChoice && !draft.trim()` hides Send. Textarea stays enabled. Type-to-revise still works. |
| R10 `change-plan` id | `common.py:895`, `sse.ts:455` | `isPlanGate` still recognizes a sibling that `plan_approval_options` no longer emits. |

---

## Hard-rule spot checks (not extra ship scores)

| Rule | Evidence |
|---|---|
| Nine graph nodes | `graph.py:64-74`, `273-281` |
| Caps in code, not `.env` | `state.py:9-13`; `.env` has model/key/timeout only |
| No 4th design card | Plan gate is 1 Confirm; architecture stays 3; reject hidden on plan/replace (`ChatPanel.tsx:312-318`) |
| FossFLOW Isoflow only | `IsoflowBoard.tsx:12` |
| Key isolation | `OPENCODE_KEY` absent from `web/` |
| Composer always on | textarea never `disabled` |
| `please suggest another` first-class | goldens `empty-suggest-another`, `SUGGEST_ANOTHER`; metrics criteria `metrics.py:140-156` |

---

**Ship of these 14 checks: PASS.** Next live critic still owes a fresh BREAK on a running Vite+API pair if product moves; do not copy `trust-break.md` or this sheet as that walk.
