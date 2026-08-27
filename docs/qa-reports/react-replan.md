# ReACT replan (PHASE REPLAN)

Date: 2026-08-23  
Scope: **docs only**. No product code in this phase.  
Sources: `docs/qa-reports/latest.md`, `docs/qa-reports/latest/live-model.json`, `docs/qa-reports/react-plan.md`, `docs/qa-critic.md`.  
Harness (locked): `langgraph.graph.StateGraph` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. Caps stay `max_cycles=2`, 12 tools/wave, 12 todos, `recursion_limit=40`.

**Ship bar: FAIL.** Friendliness **PASS** (all dimensions ≥ 4, average **4.4**). Audit: **0 blockers**, **1 major** (UI-004), open minors listed below. Re-score is not allowed until the major is gone and a live generate reaches `finish`.

---

## Ordered remaining patches

Fix in this order. Next phase (execute) implements **§B only**, then live-proof. Do not start minors or chrome polish while UI-004 is open.

### A. Blockers — none

| id | Status | Notes |
|---|---|---|
| UI-003 quota / `#root` white-screen | **fixed** | Two empty boards = 1228 bytes this walk. Keep quota slim; do not reintroduce full icon packs into localStorage. |

No new blocker. Missing-key 503 was not re-walked; do not stub the LLM.

---

### B. Majors — required before re-score

One open major. Three patches, in order: the crash is the cause; connectors and spoken reply are the ship criteria that crash currently blocks.

#### 1. UI-004 — stop the post-tool crash (do this first)

**Severity:** major · **status:** open  
**Repro:** “Add a web app, an API, and Postgres, connected.” SSE: `phase: plan` → five plan todo lines → `phase: execute` → `search_icons` ×4 → `add_item` ×3 + three `diagram` events → `event: error` `Couldn't reach the agent.` → `done`. Same death after surgical tools (Redis add + two connects).  
**Evidence:** `docs/qa-reports/latest.md`, `docs/qa-reports/latest/13-live-generate.png`, `docs/qa-reports/latest/live-model.json`.  
**Never emitted:** `observe`, `replan`, `qa`, `finish`, `token`. Generate also never emitted `connect`.

**What is broken**

- Outer graph is correct: `START → plan → execute → observe ⇄ replan → qa → finish` (`server/app/graph.py`).
- Inner execute (`server/app/nodes/execute.py`) has **no try/except**. The second `execute_model` `ainvoke` (the continuation after ToolNode) raises. That exception leaves `execute_node`, is caught only in `stream_chat`, and is mapped by `public_error` to `"Couldn't reach the agent."` Outer nodes never run.
- Typical Go cause (same as `react-plan.md` risk 2): OpenCode Go **400** on an assistant message with `tool_calls` and empty content. `fill_empty_assistant` runs on Python objects, but `ChatOpenAI` may still serialize `"content": ""` when `tool_calls` are present. Execute also forwards the full tool transcript even though the system prompt already has compact board + pending todos.
- `public_error` still hides the real exception. Server `stream_chat failed` logs are the source of truth — read them; do not guess past the first 400.

**Patch**

1. **Contain:** `execute_node` must catch inner-graph / Go failures, log the real exception, and return the last good `diagram` / `messages` / `todos` / `tool_calls_this_wave`. Never raise into `stream_chat` after tools have landed. Outer routing then hits `observe`.
2. **Unblock the continuation:** do not send raw `AIMessage(tool_calls)` + `ToolMessage` history back to Go on the next execute step. Prefer system (pending todos + compact board) + user (+ short **text** tool summaries if needed). Keep `fill_empty_assistant` on every remaining `ainvoke` / `astream` (plan / execute / replan / qa / finish). If ChatOpenAI still emits empty content with tool_calls, fill **after** serialization (dict messages with `"content": " "`).
3. Log the Go body/status at `exception` level. `public_error` stays generic for SSE.

Do not add `create_agent` middleware. Do not mock Go.

#### 2. UI-004 ship criterion — first-turn generate must connect

**Blocked by §B.1.** Nodes-only is not Done.

After “Add a web app, an API, and Postgres, connected.” assert:

```
window.__TINKERBOARD__.model.views[0].connectors.length >= 2
```

This walk: generate items Web App / API / Postgres, **0 connectors**. Plan *did* write `Connect Web App to API` and `Connect API to Postgres`; execute died before `connect`. Surgical later did connect Redis (2 connectors) then hit the same error.

**Patch (after execute no longer aborts the graph)**

- Observe already flags `"asked for connections but the board has none"` (`server/app/nodes/observe.py` `validate_diagram` / `test_unconnected_generate`). Keep that.
- `after_observe`: `cycle == 0` and (open todos **or** non-empty `observation`) → `replan` → second execute. Connect todos that stayed `in_progress` must go back to `pending` (already: unsatisfied `in_progress` → `pending`).
- Execute prompt already says connect after items exist, never in the same batch as the `add_item` calls they depend on. Once the continuation works, the *same* wave may `connect`; if it does not, replan wave 2 must. Cap still 12 tools/wave, one replan max.
- Optional hardening (only if live still ships 0 connectors after §B.1): empty-board + “connected” may use one `replace_diagram` with items **and** connectors (already in `EXECUTE_PROMPT`). Do not rewrite `diagram.py`.

Pass: live generate model has ≥ 2 connectors **and** prior nodes remain on a surgical “Add Redis in front of Postgres.”

#### 3. UI-004 / UI-002 — spoken reply, `phase: finish`, UI **Done**

**Blocked by §B.1.** UI-002 is filed minor only because the stream never reaches finish; it is still a **ship criterion**.

This walk: assistant `content: ""`, `outcome: error`, Working label **Stopped**, composer `Couldn't reach the agent.` Finish node (`server/app/nodes/finish.py`) already streams `token` and has a name-list fallback — it never ran.

**Patch**

- After observe (and replan/execute if needed) the graph must emit `phase: qa` then `phase: finish`, then FastAPI `done`, **no** `event: error`.
- Finish must yield a non-empty spoken sentence (stream `token`). Fallback `Placed Web App, API, Postgres.` is acceptable if Go is quiet; empty `""` is not. Client `spokenFromActivity` is last resort, not the product (`react-plan.md` risk 8).
- Finish/qa/replan also pass `fill_messages(state["messages"])` into Go. If that transcript still 400s, they already `try/except` — keep those guards so a finish 400 still emits the fallback token instead of killing the stream.
- Chat UI: successful turn → **Done**, not **Stopped**. `outcome: error` may stay **Error** later (UI-008, minor); do not block re-score on that label if the turn is actually `done`.

Pass: screenshot **and** `__TINKERBOARD__.messages` show a non-empty assistant paragraph; live SSE `phases` include `observe` (and `replan` if connectors were missing) + `qa` + `finish`; Working row ends **Done**.

---

### C. Dimensions < 4 — none

| # | Dimension | Score | Action |
|---|---|---|---|
| 1 | First-run clarity | 5 | none |
| 2 | Layout | 5 | none |
| 3 | Quietness | 4 | none unless §B.3 leaves Stopped/empty answer (then it can drop) |
| 4 | Project switcher | 5 | none |
| 5 | Canvas controls | 4 | none (zoom/chip is UI-001 minor) |
| 6 | Feedback | 4 | none unless generate still has no Done |
| 7 | Recovery | 4 | none (Stop/unfreeze already pass) |
| 8 | Density | 4 | none |
| 9 | Keyboard / focus | 5 | none |
| 10 | Narrow viewport | 4 | none (drawer + UI-001) |

Average **4.4**. No dimension patch is in the execute budget. If a §B fix regresses any score below 4, fix that regression before calling re-score.

---

### D. Optional minors — do not block re-score

Only after §B is proven live. Friendliness already passes.

| id | Severity | Repro | When |
|---|---|---|---|
| UI-001 | minor | ~390px: Isoflow zoom-in / fit-to-screen under the view chip | after ship bar |
| UI-002 | minor | Empty assistant paragraph | **closes with §B.3** if finish speaks |
| UI-006 | minor | Item labels overlap isometric icons | after ship bar (Isoflow, not our chrome) |
| UI-007 | minor | Rename updates top bar; Isoflow chip stays “Untitled > Untitled view” until remount | after ship bar |
| UI-008 | minor | SSE `outcome: error` reuses **Stopped**; want **Error** | after ship bar |

Fixed already (do not reopen): UI-003, UI-005.

---

## Next-phase execute order

1. Reproduce UI-004 from **server logs** on one tiny live prompt (do not mock). Confirm 400 vs other.
2. Patch `execute_node` so inner failures cannot abort the outer graph.
3. Stop sending empty-content `tool_calls` transcripts to Go on the execute continuation (and keep fill on every node).
4. Confirm observe → replan → execute actually `connect`s when the first wave only `add_item`s.
5. Confirm finish tokens + `phase` sequence + UI Done.
6. Live proof (real `OPENCODE_KEY`, no fake chat UI):
   - Generate: “Add a web app, an API, and Postgres, connected.”
   - Surgical: “Add Redis in front of Postgres.”
   - Then Stop on a third prompt (already passing; do not regress).
7. Hand back to observe/QA critic. Do not claim pass without screenshot + `live-model.json` showing connectors, spoken reply, no SSE `error`, `phase` reaching `finish`.

Caps, StateGraph node names, and the create_agent ban stay as-is (`server/tests/test_graph.py`, `server/tests/test_observe.py`).

---

## Keep / do not touch

**Keep:** FossFLOW `Isoflow` (no Paper.js of ours); `diagram.py` / `icons.py` / `llm.py`; nine board tools; FastAPI SSE envelope (`phase` \| `token` \| `tool` \| `diagram` \| `error` \| `done`); Codex-quiet left chat; top project selector; freeze `EXPLORABLE_READONLY` while running; Stop/unfreeze; quota-slim storage; Planning label on `phase: plan`.

**Ban:** `langchain.agents.create_agent`, `create_react_agent`, mocked chat UI, committing secrets, raising caps, rewriting Isoflow.

---

## Done when (re-score gate)

From `docs/qa-reports/latest.md` “What must change before a re-score”:

1. No post-tool SSE `error` on a live generate.
2. `__TINKERBOARD__.model.views[0].connectors.length >= 2` after the generate prompt.
3. Non-empty spoken assistant reply; SSE `phase` includes `finish`; UI **Done**.

Friendliness still every dimension ≥ 4, average ≥ 4.2, **0 blockers, 0 majors**.
