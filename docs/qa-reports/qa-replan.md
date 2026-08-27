# QA replan (RESET, PHASE REPLAN)

Date: 2026-08-23  
Scope: **docs only**. No product code in this phase.  
Source of scores: live RESET observe walk in `docs/qa-reports/latest.md` + `docs/qa-reports/latest/live-model.json` (Chrome isolated `qa-reset-observe-20260823`, OpenCode Go). File hints below are for the next execute pass, not a rescore from reading the graph.

**Ship bar: FAIL.** Friendliness **FAIL** (dims 3, 6, 7 = **3**; average **4.1** < 4.2). Audit: **1 blocker** (UI-009), **4 majors** (UI-010, UI-011, UI-012, UI-013). Do not copy observe-2.

Harness (locked): `langgraph.graph.StateGraph` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent` in `server/app`. Caps stay 12 tools/wave and 12 todos unless noted. LLM is OpenCode Go via `OPENCODE_KEY`. Never mock chat. Never print or send the key to the browser. Embed fossflow Isoflow; do not write Paper.js.

Live gates A–D all fail closed on **empty board after Done**. Until generate draws ≥4 items and ≥3 connectors, re-score is wasted.

---

## Ordered remaining patches

Implement in this order. Next phase (execute) does **§A then §B**, then a live walk on a **fresh empty project**. Do not start §D minors or chrome polish while UI-009 is open.

```
A1 compact_to_model coerce   ← board never draws without this
A2 search_icons must not eat the 12-call wave
A3 user-facing tool fail (kills TypeError in the thread)
B3 after_observe uses MAX_CYCLES (bump to 3)
B2 greeting / unrelated skip execute
B1 TODO list in the open chat (todos SSE)
B4 empty-state prompts
then live A → B → D on one architecture project; C on a new empty project
```

---

### A. Blockers — required before any re-score

#### 1. UI-009 — generate must mutate the board (do this first)

**Severity:** blocker · **status:** open  
**Repro:** Fresh empty project. Type exactly:

> I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?

Wait until UI **Done**.  
**Expected:** ≥4 items, ≥3 connectors, AWS-shaped board, spoken architecture/AWS reply, SSE `plan`→…→`finish`, unfreeze, no `event:error`.  
**Actual (live):** SSE 200, phases `plan → execute → observe → replan → execute → observe → qa → finish`, spoken Cognito / API Gateway / Lambda or ECS / S3 / CloudFront / DynamoDB / CDK, **`items: 0`, `connectors: 0`**. Assistant: “I hit my drawing limit…”. `replace_diagram` summary `'int' object is not subscriptable`. Execute spent the 12-call wave on `search_icons`.  
**Evidence:** `docs/qa-reports/latest.md` gate A; `docs/qa-reports/latest/live-model.json` turn `A-complex` (180s). Same crash on simple, hello, and multi-turn.

This is UI-004 regressed: the outer graph now reaches `finish`, but the board never changes.

**What is broken (two cooperating faults)**

1. **Malformed compact payload → TypeError.** `replace_diagram` → `compact_to_model` in `server/app/diagram.py` does `name = entry[0]` / `pos[0]` with no type check. Live Go compact is one nesting level off. Typical shape that explodes:

   Correct (`server/tests/test_diagram.py` `SIMPLE_WEB`):
   `v: [ [ [[idx,x,y], …], [[from,to], …] ] ]`

   Likely live payload:
   `v: [ [[idx,x,y], …], [[from,to], …] ]`  
   then `view_raw[0]` is `[0, -6, 0]`, `for pos in positions` yields **ints**, `pos[0]` → `TypeError: 'int' object is not subscriptable`. Same if `i` is a flat list of ints.

   `_apply` in `server/app/tools.py` catches that, so the graph does **not** die — the tool returns the Python message as the summary, the board stays empty, finish apologizes.

2. **`search_icons` consumes the mutate budget.** `EXECUTE_PROMPT` (`server/app/nodes/execute.py`) says search before every unfamiliar icon. AWS photo-share has many AWS ids. `tally` counts every tool, including `search_icons`, toward `MAX_TOOL_CALLS_PER_WAVE=12`. Live: mostly `search_icons` until the cap, one broken `replace_diagram`, then “drawing/tool limit”.

**Patch A1 — coerce compact, do not rewrite Isoflow ops**

File: `server/app/diagram.py` (`compact_to_model`, maybe a `_coerce_compact_item` / `_coerce_view`). Tests: `server/tests/test_diagram.py`.

Keep `add_item` / `connect` / `to_compact` as they are. Only harden ingest:

- Item row is a string → `[name, DEFAULT_ICON, ""]`.
- Item row is a dict → `[name, icon, description]`.
- Item row is not a sequence of length ≥ 1 → `ValueError("compact item must be [name, icon]")`, never TypeError.
- View: if `view_raw[0]` is an int or a 3-length `[idx,x,y]` triple, treat `view_raw` as **positions** and connectors as `[]` (or split when a pair-looking tail appears).
- Connector pair / position that is an `int` → skip that row, do not subscript it.

Tests to add (must pass without Go):

- Current `SIMPLE_WEB` still round-trips.
- Flattened `v` (`[[[0,-6,0],[1,0,0]], [[0,1]]]`) yields 2 items + 1 connector.
- `i` as `["Web App", "API"]` yields two named items.
- `i` as `[{"name":"Web App","icon":"web"}]` yields one item.
- `i: [0, 1]` or `v` ints → `ValueError`, not TypeError.

`replace_diagram` / `coerce_diagram` then succeed on the shapes Go actually sends.

**Patch A2 — stop lookups from eating the wave**

Files: `server/app/nodes/execute.py` (`EXECUTE_PROMPT`, `tally`), optionally `server/app/tools.py`.

- Prompt: at most **two** `search_icons` per wave; then `add_item` / `connect` / one `replace_diagram`. Do not search every AWS product. Unknown icons already fall back to `"server"`.
- `tally`: do **not** count `search_icons` or `get_diagram` against `MAX_TOOL_CALLS_PER_WAVE`. The 12 is for mutating calls. Keep the inner recursion limit.
- Empty board + architecture: one `replace_diagram` **or** add-then-connect is fine; both must land. Existing board: named `add_item` then `connect` in a **later** inner step (already in the prompt).

Do not raise the 12-mutate cap. Do not add `create_agent`.

**Patch A3 — do not leak Python traces into chat**

File: `server/app/tools.py` `_fail`.

Today `_fail` puts `str(exc)` in both tool content and SSE `summary`. That is how `'int' object is not subscriptable` reached the activity list (UI-014). Log the real exception server-side. SSE summary: one sentence, e.g. `could not apply that diagram`. After A1 this path should be rare; still required so a bad payload does not pollute Quietness.

**Pass (live, fresh empty project):** `__TINKERBOARD__.model.items.length >= 4`, `views[0].connectors.length >= 3`, spoken reply mentions architecture or AWS, UI **Done**, `running === false`, editor `EDITABLE`, no `event:error`. Dump `__TINKERBOARD__` to `docs/qa-reports/latest/live-model.json`.

---

### B. Majors — required before re-score

#### 2. UI-013 — simple surgical must mutate (blocked by §A)

**Severity:** major · **status:** open  
**Repro:** After A, same board: `Add a CDN in front of the web app.`  
**Actual:** another plan→replan→finish, CloudFront sentence, **0 nodes**, same TypeError. Nothing to “keep”.

**Patch:** unblocked by A1/A2. Execute prompt already says existing board → surgical named ops, keep prior nodes. After A, this turn should `add_item` CloudFront (or CDN) and `connect` it in front of the web app. Observe already flags missing connections (`server/app/nodes/observe.py` `validate_diagram`).

**Pass:** prior A nodes remain; CDN/CloudFront present; at least one new connector. Do not `replace_diagram` the whole AWS board away.

#### 3. UI-012 — `after_observe` must honor `MAX_CYCLES`

**Severity:** major · **status:** open  
**Repro:** Any turn with leftover todos after the first execute wave. Live: one `replan` (cycle 0→1) then `qa` with open work (“drawing/tool limit”).

File: `server/app/graph.py` `after_observe`. Today:

```python
if int(state.get("cycle") or 0) >= 1:
    return "qa"
```

`MAX_CYCLES` is **2** in `server/app/state.py`. `plan_node` sets `cycle=0`. `replan_node` does `cycle += 1`. So cycle is “replans already done”, and `>= 1` hard-stops after the first replan even when `MAX_CYCLES` is raised.

**Patch**

```python
from app.state import MAX_CYCLES, ...

def after_observe(state: BoardState) -> Literal["replan", "qa"]:
    cycle = int(state.get("cycle") or 0)
    if cycle >= MAX_CYCLES:
        return "qa"
    if open_todos(list(state.get("todos") or [])) or (state.get("observation") or "").strip():
        return "replan"
    return "qa"
```

Set **`MAX_CYCLES = 3`**. Live complex AWS still had 12 open todos after two execute waves; with A1/A2 two waves may suffice, but the extra cycle is the product requirement while generate still leaves work.

Follow-up user messages already restart the graph with history (`web/src/App.tsx` `onSend` sends the full thread + current diagram). Keep that. `plan` / `execute` must keep using the existing board (already: surgical todos when `items` nonempty).

**Tests:** `server/tests/test_observe.py`

- Replace `test_after_observe_qa_when_cycle_1`: cycle **1** + open todos → **`"replan"`**.
- Add `test_after_observe_qa_when_cycle_at_max`: cycle `MAX_CYCLES` + open todos → `"qa"`.
- Keep `test_after_observe_replans_on_open_todos` (cycle 0) and `test_after_observe_qa_when_clean`.

Do not add a third outer node. Do not use `create_agent`.

#### 4. UI-011 — hello / unrelated must not run an architecture ReACT

**Severity:** major · **status:** open  
**Repro:** New empty project. `hello` then `what's the weather`.  
**Actual:** both reached **Done**, `running: false`, items 0, no SSE `error` (mechanical pass). `hello` planned Web App / API / Database and ran 119s; weather planned Location / Weather API / displays (61s). Spoken replies were about a failed board job.

Why:

- `PLAN_PROMPT` (`server/app/nodes/plan.py`): “Empty board → architecture as todos.” Go obeys that for `hello`.
- `fallback_todos` (`server/app/nodes/common.py`) uses the user string as the only todo (`"hello"`, `"what's the weather"`). Weather live todos started with that title.
- Graph is `START → plan → execute` always (`server/app/graph.py`). Empty todos still enter `execute_model`, which calls Go because the early-out is `if todos and not open_todos`.
- Finish prompt assumes architecture (`server/app/nodes/finish.py`).

**Patch**

1. `PLAN_PROMPT`: if the user is not asking to design or edit the board (greeting, chitchat, weather, trivia), reply `{"todos": []}` and do not invent architecture.
2. `fallback_todos`: return `[]` for non-board text (hello, hi, thanks, weather, what time is it). Do **not** title a todo with the user line.
3. Graph: add `after_plan`. No open todos → **`finish`** (skip execute / observe / replan / qa). Open todos → `execute`. Spoken reply still comes from `finish_node`.
4. `FINISH_PROMPT`: if the board is empty and todos were empty, answer the user in one sentence (greeting / “I only edit this architecture board”) — never “partial architecture” / “drawing limit”.
5. `execute_model`: if there are no pending todos, return `{}` immediately (defense in depth).

**Tests:** plan hello → `todos == []`; `after_plan` empty → `"finish"`; weather does not call `fallback_todos` with that title. No `TINKERBOARD_LLM=fake`.

**Pass:** `hello` reaches Done in well under a full ReACT (seconds, not ~2 min), items 0, composer usable, unfrozen. Off-topic line same. No `event:error`.

#### 5. UI-010 — plan TODOs visible without a chevron

**Severity:** major · **status:** open  
**Repro:** During generate, do not click Working. Open thread is only **Working** / **Planning**. Live evaluate at first todo arrival: `chevron: true`, `activityOpen: false`, `activityLines: []`. Titles existed in SSE `event: tool` `name=plan`. No pending / in progress / done chips.

Today plan/replan emit fake tool rows (`server/app/nodes/plan.py` `_emit_todo_titles`, `replan.py` same). `web/src/lib/sse.ts` `formatActivity` turns those into activity lines. `ChatPanel` `StatusRow` keeps activity **collapsed** until click (`web/src/chat/ChatPanel.tsx`). Observe never pushes status to the client.

**Patch — first-class `todos` SSE**

| File | Change |
|---|---|
| `server/app/nodes/plan.py` | After writing todos, `emit({"event": "todos", "todos": todos})`. Keep or drop the per-title `tool`/`plan` emits; titles must not rely on the chevron. |
| `server/app/nodes/replan.py` | Same emit of the new incomplete list. |
| `server/app/nodes/observe.py` `observe_node` | After `observe_todos`, emit the updated todos (status may flip pending → in_progress → done). |
| `server/app/nodes/execute.py` | Already marks in_progress; emit todos once at execute start so the chip can show in progress. |
| `server/app/graph.py` `_custom_event` | `event == "todos"` → `("todos", {"todos": data["todos"]})`. |
| `web/src/lib/sse.ts` | Add `{ event: 'todos'; data: { todos: … } }` to `ChatEvent`. |
| `web/src/App.tsx` | On `todos`, store on `live` (do not append as activity). Persist onto the assistant message at finish. |
| `web/src/chat/ChatPanel.tsx` | New open todo list (not behind `StatusChevron`). Show title + status. `LiveTurn` grows a `todos` field. Activity chevron may remain for tool lines only. |

Do not dump tool JSON in the main thread. Filter `search_icons` / `get_diagram` as now. Hide `'int' object is not subscriptable` via A3.

**Pass:** during `plan`/`replan` of gate A, TODO titles visible in the open chat with no click; status can update; no raw JSON.

#### 6. Empty-state prompts (friendliness + RESET copy)

File: `web/src/chat/ChatPanel.tsx` `PROMPTS`.

Today:

```ts
'Design a three-tier web app with Redis and Postgres.',
'Add a CDN in front of the web app.',
```

Replace the first with a **natural architecture/AWS question** (the headline generate, or a close paraphrase a person would type). Keep one **simple surgical**. Example:

```ts
const PROMPTS = [
  "I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?",
  'Add a CDN in front of the web app.',
]
```

Surgical “Add a web app, an API, and Postgres, connected.” stays **optional extra**, not the empty-state headline.

---

### C. Friendliness dimensions < 4

Do not add separate chrome work. These three are the gate failures above.

| # | Dim | Score | Why it is 3 | Fixed by |
|---|---|---|---|---|
| 3 | Quietness | 3 | TODOs only behind a chevron; expanded Done shows duplicated plan titles + `'int' object is not subscriptable` | B UI-010 + A3 |
| 6 | Feedback | 3 | Phase label exists, but generate/simple/multi-turn end Done on an **empty** board with “drawing/tool limit”; no one-sentence error unless activity is expanded | A UI-009 + A3 + B UI-010 |
| 7 | Recovery | 3 | Unfreeze/Send work; hello/weather reach Done but each is a 1–2 min architecture ReACT that talks like the board job failed. Stop / missing-key 503 **not re-walked** this observe | B UI-011; re-walk Stop after A |

Dims 1, 2, 4, 5, 8, 9, 10 were ≥ 4 on the live walk. Leave them alone until A/B pass.

---

### D. Minors — do not start while the ship bar fails

| id | Sev | Notes |
|---|---|---|
| UI-001 | minor | 390px: Isoflow zoom-in / fit sit under the view chip. `IsoflowBoard` / top-bar chip. |
| UI-006 | minor | Import fixture: item label overlaps the isometric icon. Fossflow, not our chrome. |
| UI-007 | minor | Rename updates the title menu; Isoflow view chip stays “Untitled > Untitled view” until remount. |
| UI-014 | minor | Raw TypeError in expanded activity. **Fold into A3**; do not schedule separately. |
| UI-005 | — | Stop mid-run **not re-walked**. Re-prove after A (abort still unfreezes). Not a patch unless that walk fails. |
| UI-002 / UI-003 | fixed | Tokens nonempty; `#root` mounted. Do not reopen. |

---

## Tests the execute phase must touch

| File | Assert |
|---|---|
| `server/tests/test_diagram.py` | Coerced compact shapes; ints do not TypeError |
| `server/tests/test_observe.py` | `after_observe` uses `MAX_CYCLES`; cycle 1 + open todos → replan |
| `server/tests/test_graph.py` | Still StateGraph; still bans `create_agent` / `create_react_agent` in `server/app` |
| `server/tests/test_execute.py` | Empty todos short-circuit; inner failure still contained |
| new plan/greeting test | `hello` → `todos == []`; `after_plan` → finish |

No `create_agent`. No fake LLM in the app.

---

## Live re-score (after execute, not this phase)

Health fail-closed: `GET /api/health` → `{"ok":true}` and Vite `http://127.0.0.1:5173/` 200. Isolated Chrome context. `list_pages` + `select_page` before every click. Dump `__TINKERBOARD__` to `docs/qa-reports/latest/live-model.json`. Screenshots attached even if `filePath` into the repo is denied.

| Gate | Fresh? | Pass |
|---|---|---|
| A Complex | **New empty project** | ≥4 items, ≥3 connectors, TODOs visible in the open thread during plan, spoken AWS/architecture, Done, unfreeze, phases include `plan` and `finish`, no `error` |
| E TODO UI | during A | Titles + status without a chevron; no tool JSON |
| B Simple | **same** A board | CDN (or CloudFront) added; prior nodes remain |
| D Multi-turn | **same** A board | `Now show the AWS deploy path with CloudFront, an ALB, ECS or Lambda, and RDS.` Another plan/execute/observe (replan allowed while `cycle < MAX_CYCLES`); history in the POST; board grows |
| C Hello / unrelated | **New empty project** | `hello` then weather: Done, items 0, composer usable, no freeze, no SSE error, no 1–2 min architecture plan |

Stop mid-run: abort during A or D still unfreezes (UI-005).

Ship when: every friendliness dim ≥ 4, average ≥ 4.2, **0 blockers, 0 majors**.
