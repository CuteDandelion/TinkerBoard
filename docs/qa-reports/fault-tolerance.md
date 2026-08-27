# QA critic — fault-tolerance (PHASE FAULT-TOLERANCE)

Date: 2026-08-23  
Browser: Chrome DevTools MCP isolated contexts `qa-ft-critic-20260823` (chat/abort/hello/tokens/spoken) and `qa-ft-storage-20260823` (quota + corrupt). Inner 1280×800.

### OBSERVE-2 addendum (same day)

Fix for UI-024/UI-025 did **not** change `AbortController`, `is_disconnected`, or `token_delta`. No new 10-dim FT critic walk; scores below are **not** a copied re-PASS.

Live isolated `qa-harden-observe2-20260823` still: Stop during “Drafting three AWS designs” → UI **Stopped**, tools restored, items 0 (stream 4: `phase` propose, no `done`). Architecture finish **62** `event:token` over **980 ms** (17 unique timestamps). Hello **13** tokens / 4 dts. Spoken names after approve were on-canvas (Route53, CloudFront, Fargate, Aurora, Redis).  
App: Vite `http://127.0.0.1:5173/` → FastAPI `:8000` (`GET /api/health` `{"ok":true}`). Live OpenCode Go.  
Throwaway API `http://127.0.0.1:8010` started with `OPENCODE_KEY=` / `OPENCODE_API_KEY=` (process env empty so `load_dotenv` did not refill). **Did not touch `.env`.** Killed after the 503 probes.  
Critic sheet: `docs/qa-critic.md`  
Dump: `docs/qa-reports/fault-tolerance/live-model.json`

**Verdict: PASS** against the ship bar. Every FT dimension ≥ 4, average **4.7** ≥ 4.2, **0 blockers, 0 majors**. Missing client timeout is a **minor** (no freeze-without-Stop demonstrated). No login / fake LLM / `create_agent`.

FT bar: **PASS**.  
Ship bar (this critic): **PASS**.

---

## Pass bar

| Gate | Required | This walk |
|---|---|---|
| Every FT dimension | ≥ 4 | **PASS** — lowest 4 |
| Average | ≥ 4.2 | **4.7** |
| Blockers | 0 | **0** |
| Majors | 0 | **0** |
| No auth / no fake LLM | — | **PASS** |

---

## Fault-tolerance (1–5)

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | Abort | 5 | Client `AbortController` (`web/src/App.tsx` `onStop` / `runChat`). Server `request.is_disconnected()` stops yielding (`server/app/main.py`). Live: architecture POST on `154cddbf-…` showed **Stop** + “Drafting three AWS designs”; canvas edit tools hidden (zoom only). Click **Stop** → UI **Stopped**, `running: false`, `outcome: "stopped"`, items 0, Select/Pan/Add restored, composer **Ask the board…** / Send. Captured SSE for that request: **1** event (`phase` propose), no `done` (clone reader never finished). |
| 2 | Missing key | 5 | Live throwaway `:8010` `POST /api/chat/stream` → **503** `{"error":"The server has no OPENCODE_KEY."}` (one sentence, `application/json`). Same JSON from the isolated page `fetch('http://127.0.0.1:8010/api/chat/stream', …)`. `GET /api/health` on `:8000` and `:8010` stayed **200** `{"ok":true}`. `GET /api/chat/stream` is **405** (POST-only). Pytest `test_chat_stream_requires_key` passed. UI (composer send with a one-shot 503 intercept matching that body, `.env` untouched): red `.chat-error` **The server has no OPENCODE_KEY.**, `outcome: "error"`, composer usable, canvas Select restored. StatusRow still prints **Stopped** for `outcome === 'error'` (FT-002 minor). |
| 3 | Inner execute | 5 | `execute_node` inner `astream` is wrapped in `except Exception`; comment: inner Go/tool failures must not abort the outer graph; observe still runs (`server/app/nodes/execute.py`). Pytest `test_execute_node_contains_inner_failure` passed. Live approve wave: `propose` → `execute` → `observe` → `qa` → `finish` (outer continued; 71 finish tokens; UI **Done**). |
| 4 | Recursion | 4 | `GraphRecursionError` → `public_error` **The agent hit the step limit.** (`graph.py` + `llm.py`). Caps: `RECURSION_LIMIT=40`, `INNER_RECURSION_LIMIT=30`, `MAX_CYCLES=3`. UI maps SSE `error` to a one-liner and unfreezes (`eventErrorMessage` / `outcome: 'error'`). **Not live-hit** this walk (no forced recursion). Score 4, not 5. |
| 5 | UI crash | 4 | `RootErrorBoundary` in `web/src/main.tsx`: “Something went wrong.” + **Reload**. `BoardErrorBoundary` in `IsoflowBoard.tsx`: “Couldn’t load the canvas.” (no Reload). Live: no white screen; wordmark + Isoflow tools. Console stack lists both `BoardErrorBoundary` and `RootErrorBoundary` wrapping Isoflow. FossFLOW unique-key + `findDOMNode` + `t.closest is not a function` (FT-007); UI stayed **Done**. Sheet 5 wants Isoflow boundary **with Reload** — not present, so 4. |
| 6 | Freeze contract | 5 | `editorMode = running ? 'EXPLORABLE_READONLY' : 'EDITABLE'`. Live propose: Select/Pan/Add/Rectangle/Connector/Text **absent**, zoom remains. Live await-choice (3 cards): **EDITABLE**, Select/Pan/Add visible, items 0. Live execute “Placing CloudFront and S3 Static website”: zoom only. Live **Done** and **Stop**: tools restored. |
| 7 | Storage | 5 | `saveStore` returns `Couldn't save this board. Storage is full.` on `QuotaExceededError` / code 22 (`web/src/lib/storage.ts`). Live `qa-ft-storage-20260823`: fill until overflow (`name: QuotaExceededError`, `code: 22`); Hide chat with `tinkerboard.v1` missing → `.chat-error` **Couldn't save this board. Storage is full.** (no white screen). Corrupt: `initScript` `localStorage.setItem('tinkerboard.v1', '{not-json')` then load → **Untitled**, 1 project, 0 items, composer + Select; stored JSON rewritten by `loadStore` catch → `createDefaultStore()`. Minor: `adoptProject` `setError(null)` can swallow the quota banner on New/switch (FT-003); Hide-chat persist still showed it. |
| 8 | Stream tokens | 5 | `token_delta` in `server/app/nodes/finish.py` emits each delta. Pytest `test_token_delta_openai_style_suffixes`, `test_token_delta_cumulative_chunks`, `test_finish_emits_each_delta` passed. Live hello: **13** `event: token` over **103 ms** (4 unique timestamps) — `Hello` `!` ` How` ` can` ` I` ` help` … Live approve finish: **71** tokens over **584 ms** (21 unique timestamps); first eight `This` ` board` ` already` ` has` ` the` ` main` ` pieces` `:`. Direct curl hello to `:8000` also streamed many `event: token` frames, not one blob. |
| 9 | Spoken vs board | 4 | `__TINKERBOARD__.model.items` (7): CloudFront, S3 Static website, Cognito User Pool, ALB, ECS Fargate Photo API, Aurora PostgreSQL, S3 Photo store. Spoken: “This board already has the main pieces: CloudFront, S3 … Cognito, ALB, ECS Fargate, and Aurora PostgreSQL.” Those names are on the canvas. Follow-up clause names **SQS-backed Lambda** which is **not** an item (framed as “add …”). Sheet 1 is “names nodes that are not on the canvas” — ding from 5 to 4. Connectors 5, rectangles 3 (`id, from, to, color`), textBoxes Public edge / App / Data. |
| 10 | Health / hang | 5 | Live `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}` (also from the page `fetch('/api/health')`). Vite `:5173` 200. `web/src/lib/sse.ts` has **no** client timeout; Vite proxy `timeout: 0` / `proxyTimeout: 0`. Abort is Stop-only. No freeze-without-Stop this walk. Sheet 5 is exactly health + “note: no client timeout unless Stop”. Missing client timeout logged as **minor** FT-006. |

Average: **4.7**. No dimension below 4.

---

## Live probes (required)

| Probe | Result |
|---|---|
| Stop mid-run | **PASS.** New empty project, photo-sharing AWS prompt. While “Drafting three AWS designs”, canvas frozen (zoom only), **Stop** visible. Click Stop → **Stopped**, unfrozen, items 0, composer usable. SSE aborted after `phase` propose. |
| Hello | **PASS.** Isolated empty project. “hello” → `plan` “Drafting board edits” → `finish` “Writing a short reply”. Spoken “Hello! How can I help you with your architecture board today?”. `running: false`, items 0, no SSE `error`, no 3-choice gate, 13 tokens / 103 ms. Tools Select/Add present after. |
| Missing key | **PASS without destroying `.env`.** Throwaway `:8010` POST **503** one-sentence JSON; health **200**. UI showed the same sentence; composer usable. GET chat **405**. |
| Corrupt / quota | **PASS.** QuotaExceeded live → one-sentence save error. Corrupt `{not-json` via initScript before React → default Untitled board, no white screen. |
| Error boundaries | **PASS with ding.** Root + Isoflow boundaries present in the live React tree (console stack). Root has Reload; Isoflow does not. No white screen. |
| Finish tokens | **PASS.** `token_delta` + 71 live `event: token` over 584 ms during `finish`. |
| Spoken vs `model.items` | **PASS with ding.** On-board names match; SQS/Lambda named only as a suggested add. |

---

## Graph / SSE

| Check | Result |
|---|---|
| Harness | `StateGraph` in `server/app/graph.py`. Nodes: plan, propose, await_choice, execute, observe, replan, qa, finish. `execute` → `observe` always. |
| Banned | `create_agent` / `create_react_agent` absent (`test_no_create_agent_in_harness`). |
| Live SSE (approve) | `POST /api/chat/stream` **200** `text/event-stream`. Body keys `messages`, `diagram`, `choice`. `requestHasKey: false`. Events: phase, todos, tool, diagram, token ×71, done. No `error`. Phases: propose / execute / observe / qa / finish. |
| `OPENCODE_KEY` | Absent from HTML and POST bodies. Key only on the server. |

---

## Bugs (this critic)

```
- id: FT-001
  severity: minor
  dim: 5
  repro: Inspect IsoflowBoard BoardErrorBoundary.
  actual: Canvas fallback is “Couldn’t load the canvas.” with no Reload. Root boundary has Reload.
  status: open

- id: FT-002
  severity: minor
  dim: 2
  repro: POST /api/chat/stream returns 503 JSON; UI shows the sentence.
  actual: StatusRow maps outcome "error" to the label “Stopped”. Error text is still the one-liner under the composer.
  status: open

- id: FT-003
  severity: minor
  dim: 7
  repro: Fill localStorage until QuotaExceeded, then New project.
  actual: persist queues SAVE_ERROR then adoptProject setError(null). Banner can vanish on New/switch. Hide chat (persist without adoptProject) still showed “Couldn't save this board. Storage is full.”
  status: open

- id: FT-005
  severity: minor
  dim: 9
  repro: Approve architecture option 2; compare spoken paragraph to __TINKERBOARD__.model.items.
  actual: On-board names match. Spoken also says “add an SQS-backed Lambda tier” — those nodes are not items.
  screenshot: Chrome MCP Done board (this walk)
  status: open

- id: FT-006
  severity: minor
  dim: 10
  repro: Read sse.ts / vite proxy. No freeze-without-Stop this walk.
  actual: No client timeout except AbortController on Stop. Sheet: minor unless freeze-without-Stop is demonstrated.
  status: open

- id: FT-007
  severity: minor
  dim: 5
  repro: Load FossFLOW / Stop / approve.
  actual: Console unique "key" prop, findDOMNode deprecated, Uncaught TypeError t.closest is not a function. UI still Done / Stopped / unfrozen.
  status: open
```

Open majors: none. Open blockers: none.

GET `/api/chat/stream` **405** is REST-correct (POST-only); not filed. Recursion public path not live-hit; dim 4 covers it.

---

## Notes

- No authentication, sessions, CSRF, or browser API keys added or recommended.
- No `TINKERBOARD_LLM=fake`. Live Go on `:8000`.
- Isoflow / FossFLOW only; no Paper.js.
- `OPENCODE_KEY` never in the browser or this report’s live POST bodies.
- Chrome MCP `take_screenshot` filePath into `docs/qa-reports/fault-tolerance/` was denied by the MCP workspace root; screenshots exist on the walk (empty / hello / Stopped / 503 / quota / Done board). Dump JSON is committed.
- 8010 throwaway process was killed after the 503 probes. `:8000` `.env` left intact.
