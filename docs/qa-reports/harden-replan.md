# Harden replan (PHASE REPLAN)

Date: 2026-08-23  
Scope: **docs only**. No product code in this phase.  
Sources (live, fail-closed):

- Friendliness: `docs/qa-reports/latest.md` + `docs/qa-reports/latest/live-model.json` (Chrome isolated `qa-harden-observe-20260823`)
- Security: `docs/qa-reports/security.md` (code + live POST `:8000`)
- Fault-tolerance: `docs/qa-reports/fault-tolerance.md` (Chrome isolated `qa-ft-critic-20260823` / `qa-ft-storage-20260823`)
- Locked brief: `docs/qa-reports/harden-brief.md`
- Sheet: `docs/qa-critic.md`

Harness (locked): `langgraph.graph.StateGraph` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. FossFLOW `Isoflow` only — **no Paper.js**. No `TINKERBOARD_LLM=fake`. `OPENCODE_KEY` stays on the server; never in the browser, POST bodies, or logs.

**Ship bar: FAIL.** Friendliness **FAIL** (dim 3 Quietness = **3**). Audit: **0 blockers**, **2 majors** (UI-024 hover tooltip, UI-025 TODO dump). Gates **D** and **F** failed live. Security **PASS**. Fault-tolerance **PASS**. Re-score is wasted until the two majors and dim 3 are gone.

---

## Out of scope: login

Do **not** implement or recommend:

- Authentication, login, signup, user accounts
- Sessions, cookies, OAuth, CSRF tokens
- Browser API keys, `OPENCODE_KEY` in JS / HTML / Vite env, client `Authorization` headers

Localhost v1 is a single-machine app. Security residuals (prompt injection; Docker `0.0.0.0`) stay **documented**, not turned into login work. Sheet: “Auth / login is out of scope… Do not fail the ship bar for missing accounts.”

---

## Score snapshot (this observe)

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Friendliness | **3** (Quietness) | 4.5 | 0 | **2** | **FAIL** |
| Security | 4 | 4.8 | 0 | 0 | PASS |
| Fault-tolerance | 4 | 4.7 | 0 | 0 | PASS |

Friendliness dims < 4:

| # | Dimension | Score | Why |
|---|---|---|---|
| 3 | Quietness | **3** | 12 TODO/progress rows sit in the **open thread** during execute and after Done. Expand Done only shows `replaced diagram · 7 items`. Tool JSON / `search_icons` already quiet. |

All other friendliness dims ≥ 4 (1, 2, 4–10). Security dims 7 and 10 are 4 with explicit residuals — not patches. FT has no dim < 4.

---

## Ordered remaining patches

Next phase (execute) does **§B only**, then a live walk on a **fresh empty project**. Do not start §D minors or chrome polish while UI-024 / UI-025 are open. Do not touch bind, CORS, keys, or compose.

```
B1 UI-025  quiet TODOs under the Done chevron   ← dim 3 / Gate D
B2 UI-024  hover tooltip name + description     ← Gate F
B3 spoken why in FINISH_PROMPT + fallback       ← keep Gate spoken-why from regressing
then live A → B → D/F on one architecture project; C hello on a new empty project
```

Token deltas, freeze, and redaction already **pass** live. File hints below are no-regression, not new work.

---

### A. Blockers — none

| id | Status | Notes |
|---|---|---|
| — | none | Latest walk: generate drew 7 items / 5 connectors / 3 rectangles; hello skipped execute-heavy architecture; Stop unfroze. Do not reopen UI-009 / UI-004. |

---

### B. Majors — required before re-score

#### 1. UI-025 — TODO/progress only under the Done chevron (do this first)

**Severity:** major · **status:** open · **Gate D / dim 3**  
**Repro:** Approve architecture option 2. Watch the open thread during execute and after **Done**. Expand Done.  
**Expected (harden brief):** open thread = user / **task summary** / spoken **why**. Tool-call lines **and** TODO/progress rows live only under a collapsed chevron.  
**Actual (live):** 12 rows (`in progress/done Add Route 53 at -8,6` …) stay in the open thread without expanding. After surgical: 14 TODO rows still open. Expand Done: `replaced diagram · 7 items` only. Hello thread was already clean (0 TODOs).  
**Evidence:** `docs/qa-reports/latest.md` Gate D; `live-model.json` `todosInOpenThread`.

The RESET-era sheet line “TODOs visible in the open thread” is **superseded** by the harden brief and critic dim 3 (“TODOs and tool lines only under the Done chevron”). Do **not** put the plan dump back in the open thread.

**What is broken**

`web/src/chat/ChatPanel.tsx` renders `<TodoList>` as a **sibling of** `StatusRow` for both persisted assistant turns (~line 418) and the live turn (~line 435). `StatusRow.canExpand` only looks at `visibleActivity(activity)` — tool summaries — so the chevron never owns the TODO list.

SSE `event: todos` is fine. Keep emitting it. This is a **layout** bug, not a graph bug.

**Patch — quiet TODOs**

| File | Change |
|---|---|
| `web/src/chat/ChatPanel.tsx` | Pass `todos` into `StatusRow`. `canExpand` if `visibleActivity(activity).length` **or** `todos.length`. When the chevron is **open**, render `TodoList` then `ActivityLines`. Remove the open-thread `<TodoList>` siblings. Default `open === false`. |
| `web/src/styles/app.css` | Keep `.todo-list` / `.todo-item` under the expanded working block. Do not restyle them as a second chat column. |
| `web/src/App.tsx` / `web/src/lib/sse.ts` | **No change required.** `parseTodos` + `live.todos` already work. Do not drop `event: todos`. |
| Server `emit_todos` (`server/app/nodes/common.py`, plan / execute / observe / replan / finish) | **No change.** Keep streaming titles; the UI hides them until expand. |

Do not dump tool JSON, `search_icons`, or Python traces in the open thread (already quiet).

**Pass (live):** after approve, query the open thread for `in progress` / `todo-list` **before** clicking Done — count **0**. Click Done chevron — TODO titles **and** `replaced diagram · N items` appear. Task-summary chip stays visible (`Drafting three AWS designs` / `Placing …`). Spoken paragraph still in the open thread. Hello remains 0 TODOs.

---

#### 2. UI-024 — hover tooltip with name + description

**Severity:** major · **status:** open · **Gate F**  
**Repro:** Hover **CloudFront** on the drawn board, or **Server** on an imported board.  
**Expected:** a hover tooltip shows **name + description**. Always-on Isoflow balloons alone do not pass.  
**Actual:** always-on FossFLOW balloons (Quill `ql-editor`) already show name + description without hover. `[role=tooltip]` / `.tooltip` count **0**.

Isoflow (`fossflow` `IsoflowProps`) has **no** tooltip prop. Do not fork fossflow. Do **not** write Paper.js.

**Patch — hover tooltip**

| File | Change |
|---|---|
| `web/src/canvas/IsoflowBoard.tsx` | Add a sibling overlay inside `.isoflow-host` (or in `App.tsx` `<main class="canvas">` if the Isoflow memo is in the way). On pointer over a node, show `role="tooltip"` (class `isoflow-tooltip` / `.tooltip`) with **name** and **description** from `model.items[]`. Hide on pointer leave / when no node. `pointer-events: none` on the tooltip itself so pan/zoom/Select still work. |
| `web/src/App.tsx` | Pass current `active.model.items` (id, name, description) into the overlay. `IsoflowBoard`’s custom `memo` only compares `editorMode` + `revision` — if the overlay lives **inside** `IsoflowBoardInner`, update that comparator **or** keep the overlay **outside** Isoflow so item text can change without remounting the canvas. |
| `web/src/styles/app.css` | Style `.isoflow-tooltip` / `[role=tooltip]` near the cursor or node. Do not cover Isoflow tools. |
| `web/src/lib/model.ts` | Items already have `name` + `description` (live dump: CloudFront “AWS CloudFront CDN…”). No schema change. |

Hit-test without Paper.js: `pointerover` on `.isoflow-host`, walk the FossFLOW node/label DOM (always-on balloon / `ql-editor` already contains the name), match `items[].name`, fill the tooltip. Empty description → still show the name.

Do not remove Isoflow balloons (optional). Gate F only requires a **hover** tooltip in addition.

**Pass (live):** hover CloudFront (or imported Server) → `[role=tooltip]` or `.tooltip` count ≥ 1, text includes that **name** and its **description**. Tools still Select/Pan/Add after Done. No Paper.js in `web/src`.

---

#### 3. Spoken why — keep Gate “spoken why” from regressing

Live Gate B **passed** (spoken line included why: public edge + API layer; 50k users still want DB/cache/observability). Not a new major. Harden still requires **why** (scale, ops, cost, or latency) — not only a component list. `_fallback` today is list-only (`Placed CloudFront, ALB, ….`), which would fail the gate if Go is quiet.

**Patch**

| File | Change |
|---|---|
| `server/app/nodes/finish.py` `FINISH_PROMPT` | After a design or surgical edit, the one–two sentences must include **why** in terms of scale, ops, cost, or latency — not only names. Still no icon ids, tool names, JSON, todos, “12 steps”, or “Done”. |
| `server/app/nodes/finish.py` `_fallback` | If there are item names, append a short why clause (e.g. edge cache / ops / 50k scale), not `Placed A, B, C.` alone. Greeting fallback stays one sentence, no why required. |
| `server/tests/test_finish.py` | Fallback for a named board contains a why token (scale/ops/cost/latency or equivalent), not a bare name list. |

Do not invent nodes that are not on the canvas (FT dim 9 ding: SQS-backed Lambda). Why must match `__TINKERBOARD__.model.items`.

**Pass:** after approve and after surgical CDN, the assistant `<p class="chat-assistant">` mentions a board name **and** a why. Hello stays a greeting.

---

### C. Friendliness dimensions < 4

| # | Dim | Score | Why it is 3 | Fixed by |
|---|---|---|---|---|
| 3 | Quietness | 3 | Plan dump in the open thread after Done | **B1 UI-025** |

Dims 1, 2, 4, 5, 6, 7, 8, 9, 10 were ≥ 4. Leave them alone unless a §B fix regresses them.

Spoken why and hover are **gates**, not extra friendliness dims, but they block the ship bar (majors / Gate D+F).

---

### File hints (quiet TODOs, spoken why, hover, tokens, freeze, redaction)

#### Quiet TODOs — **patch** (UI-025)

- `web/src/chat/ChatPanel.tsx` — `TodoList`, `StatusRow` (~97–188, 407–435). Move lists under the chevron.
- `web/src/styles/app.css` — `.todo-list` (~584).
- Keep: `web/src/lib/sse.ts` `parseTodos`; `web/src/App.tsx` `event === 'todos'`; `server/app/nodes/common.py` `emit_todos`.

#### Spoken why — **harden prompt** (not a live fail this walk)

- `server/app/nodes/finish.py` — `FINISH_PROMPT`, `_fallback`, `finish_node` (already streams tokens).
- `server/tests/test_finish.py`.
- Client display: `web/src/chat/ChatPanel.tsx` `.chat-assistant` / `live.answer`. Do not use `spokenFromActivity` as the product (`App.tsx` ~593 is last resort).

#### Hover tooltips — **patch** (UI-024)

- `web/src/canvas/IsoflowBoard.tsx` — overlay; keep `Isoflow` from `fossflow`.
- `web/src/App.tsx` — pass `active.model.items`; `<main class="canvas">`.
- `web/src/styles/app.css` — `.isoflow-host` (~742), new tooltip rule.
- Data: `model.items[].name` + `.description` (see `docs/qa-reports/latest/live-model.json`).

#### Token deltas — **no-regression** (Gate E **PASS**)

Live: architecture finish **92** `event:token` over **853 ms** (25 unique timestamps); surgical 40 / 706 ms; hello 13 / 77 ms. Not one blob.

- `server/app/nodes/finish.py` `token_delta` + `emit({"event": "token", "text": delta})` inside `astream`.
- `server/tests/test_finish.py` `test_token_delta_*`, `test_finish_emits_each_delta`.
- `web/src/lib/sse.ts` `{ event: 'token'; data: { text: string } }`; `App.tsx` appends `answer`.

Do **not** join chunks server-side and emit once after `finish`. Do not skip `token_delta` for OpenAI-style cumulative suffixes.

#### Freeze — **no-regression** (Gate G / FT dim 6 **PASS**)

Live: propose/draw hide Select/Pan/Add (zoom remains); **EDITABLE** on await-choice, Done, Stop.

- `web/src/App.tsx` `editorMode = running ? 'EXPLORABLE_READONLY' : 'EDITABLE'` (~130); `onStop` AbortController (~364); `runningRef` false on await-choice (~572).
- `web/src/canvas/IsoflowBoard.tsx` `editorMode` passed to `Isoflow`.
- `server/app/main.py` `request.is_disconnected()` stops yielding (~78).

Hover overlay must not leave the board frozen. Do not freeze while awaiting 1/2/3. Unfreeze on done / error / Stop / await-choice.

#### Redaction — **no-regression** (security dim 3 **PASS**)

Live: garbage diagram → SSE `Couldn't reach the agent.`; invalid choice 400 one-liner; tools `_fail` → `could not apply that change` / `could not apply that diagram`. No Traceback, Go body, or key on the wire.

- `server/app/llm.py` `_redact`, `public_error`, `log_go_error` (key stripped from logs).
- `server/app/tools.py` `_fail` (user-facing summary; `exc_info` server-side only).
- `server/app/main.py` / `graph.py` SSE `error` uses `public_error` only.
- `web/src/lib/model.ts` `slimDiagram` → `icons: []` on POST.

Do not put `str(exc)`, stack traces, or `OPENCODE_KEY` into SSE / chat. Do not add CSRF or browser keys “for redaction.”

---

### D. Minors — do not start while the ship bar fails

Friendliness (latest.md): UI-001, UI-006, UI-007, UI-018, UI-019, UI-020, UI-021, UI-022 (`For50k users` missing space — finish stream), UI-023 (duplicate Public Edge / Public edge labels).

FT (all minor): FT-001 Isoflow boundary lacks Reload; FT-002 error outcome labeled **Stopped**; FT-003 quota banner swallowed on New; FT-005 spoken names a suggested SQS/Lambda add; FT-006 no client timeout; FT-007 fossflow `t.closest` console noise.

Security: **0** minors to patch. Dims 7 and 10 are residuals.

---

## Security / FT — no execute work

| Residual | Score | Action |
|---|---|---|
| Prompt injection (user text + client diagram can steer board tools) | 4 | Keep the paragraph in `docs/qa-reports/security.md`. Caps bound cost, not intent. **Not login.** |
| Docker Compose publishes `0.0.0.0` / all interfaces | 4 | Keep the compose note. Makefile/dev stays `127.0.0.1`. **Not login.** |

FT already: Stop + AbortController, missing-key 503 one-liner, inner execute catch, public step-limit, error boundaries, freeze contract, quota sentence, multi-token finish, `/api/health` `{"ok":true}`.

---

## Keep / do not touch

**Keep:** FossFLOW `Isoflow`; `StateGraph` nodes `plan` `propose` `await_choice` `execute` `observe` `replan` `qa` `finish`; `MAX_CYCLES=3`, 12 tools/wave, 12 todos; 3-choice gate + shimmer ring; surgical/hello skip choices; trust `views[0].rectangles` + `textBoxes`; slim POST `icons: []`; loopback CORS.

**Ban:** `create_agent` / `create_react_agent`; Paper.js; `TINKERBOARD_LLM=fake`; printing or sending `OPENCODE_KEY`; login / signup / sessions / OAuth / CSRF / browser API keys; raising caps to paper over cost.

---

## Live re-score (after execute, not this phase)

Health fail-closed: `GET /api/health` → `{"ok":true}` and Vite `http://127.0.0.1:5173/` 200. Isolated Chrome context. `list_pages` + `select_page` before every click. Dump `__TINKERBOARD__` to `docs/qa-reports/latest/live-model.json`.

| Gate | Fresh? | Pass |
|---|---|---|
| A 3 choices | **New empty project** | Exactly 3 cards, items 0 until approve, keys 1/2/3 Enter Escape, shimmer |
| B Approve 2 | same | ≥4 items, ≥3 connectors, ≥2 rectangles, spoken **why**, UI **Done**, unfrozen, no `error` |
| C Hello + surgical | hello on **new** empty; surgical on B board | No 3-gate; hello Done items 0; CDN keeps prior nodes |
| D Quiet thread | during B | Open thread has **no** TODO rows; expand Done shows TODOs + tool lines; task summary visible while running |
| E Streaming | during B / hello | Multiple `event: token` over time during `finish` |
| F Hover tooltip | on B board (and import Server) | Hover → `role=tooltip` or `.tooltip` with name + description |
| G Stop + phases | mid-propose | Stop unfreezes; labels are task sentences, never Planning / Working / Checking |

Ship when: every friendliness **and** security **and** FT dim ≥ 4, averages ≥ 4.2, **0 blockers, 0 majors**. Do not claim pass without that live walk.
