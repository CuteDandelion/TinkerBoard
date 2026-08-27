# QA critic — security (localhost v1, no login)

Date: 2026-08-23  
Method: read-only code review + live `curl`/`urllib` against FastAPI `http://127.0.0.1:8000` and Vite `http://127.0.0.1:5173`. Isolated process evidence; no Chrome login, no sessions, no CSRF, no browser API keys.

### OBSERVE-2 addendum (same day)

Fix for UI-024/UI-025 did **not** touch key isolation, bind/CORS, or redaction. No new security critic walk; scores below are **not** a copied re-PASS of a fresh 10-dim audit.

Live Chrome isolated `qa-harden-observe2-20260823` still: HTML has no `OPENCODE_KEY`; five `POST /api/chat/stream` bodies had keys `messages`+`diagram` (`+choice` on approve), `requestHasKey: false`, `iconsLen: 0`. Do **not** add login.  
Sources: `server/app/main.py`, `llm.py`, `tools.py`, `graph.py`, `state.py`, `web/src/lib/model.ts` (`slimDiagram`), `.gitignore`, `docker-compose.yml`, Makefile, `web/src/lib/storage.ts`, `web/src/lib/sse.ts`, `web/src/App.tsx`.  
Live: `GET /api/health` `{"ok":true}`; `POST /api/chat/stream` hello 200 SSE; invalid `choice: 9` 400; empty `messages` 400; garbage diagram SSE `error` one-liner.

**Do not add login.** Auth / accounts / OAuth / CSRF / browser keys are out of scope for this sheet.

**Verdict: PASS.** Every dimension ≥ 4, average **4.8** ≥ 4.2, 0 blockers, 0 majors. Dims 7 and 10 are 4 with explicit residuals (prompt injection; Docker `0.0.0.0`). Key isolation is proven on the wire: live POST body has no `OPENCODE_KEY` and `diagram.icons` is `[]`.

---

## Scorecard

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | Key isolation | 5 | `OPENCODE_KEY` is read only in `server/app/llm.py` (`os.environ`, `load_dotenv` of repo/server `.env`). `web/src/**` has no `OPENCODE_KEY` / `sk-or`. Vite HTML + `/src/main.tsx` + `/src/lib/model.ts` + `/src/lib/sse.ts` + `/src/App.tsx` + `/src/lib/storage.ts` scanned live: name absent, actual key absent. `App.tsx` posts `slimDiagram(project.model)` which hard-sets `icons: []`. Live POST body keys `messages` + `diagram` only; `icons: []`; request/response flags `has_OPENCODE_KEY_name=false`, `has_actual_key=false`, `has_sk_or=false`. `.gitignore` line 1 `.env`. |
| 2 | Bind / CORS | 5 | Makefile `dev-server`: `uvicorn … --host 127.0.0.1 --port 8000`. Live `lsof`: FastAPI `127.0.0.1:8000`, Vite `127.0.0.1:5173`. `main.py` CORS allowlist is only `http://127.0.0.1:5173` and `http://localhost:5173`. Live Origin `127.0.0.1:5173` → `access-control-allow-origin: http://127.0.0.1:5173`; `localhost:5173` echoed; `http://evil.example` and `http://0.0.0.0:5173` → **no** ACAO. Preflight Vite 200 with ACAO the Vite origin; preflight `evil.example` 400, ACAO None. Not `*` CORS. |
| 3 | Error redaction | 5 | SSE errors go through `llm.public_error` (`main.py` 87, `graph.py` 235–238): recursion → “The agent hit the step limit.”; auth-ish → “Couldn't reach the agent. Check OPENCODE_KEY.”; else “Couldn't reach the agent.” `_redact` strips the live key from Go log bodies. Tools `_fail` → “could not apply that change” / “could not apply that diagram”. Live garbage diagram: `event: error` `{"message": "Couldn't reach the agent."}` then `done`; no Traceback, no Go body, no key, no `opencode.ai`. Invalid choice: JSON `{"error":"choice must be 1, 2, or 3."}` one line. |
| 4 | Agent blast radius | 5 | `TOOLS` in `tools.py` are Isoflow-only: `search_icons`, `add_item`, `move_item`, `update_item`, `remove_item`, `connect`, `disconnect`, `add_rectangle`, `add_text`, `replace_diagram`, `get_diagram`. `search_icons` hits the in-process catalog (`app.icons`), not HTTP. `execute.py` is the only `bind_tools(TOOLS)` / `ToolNode(TOOLS)` node. No `subprocess`, `os.system`, `httpx`, `requests`, or extra HTTP tools under `server/app`. No `create_agent`. Mutations stay on the in-memory `BoardSession` model. |
| 5 | Caps | 5 | `state.py`: `MAX_CYCLES = 3`, `MAX_TOOL_CALLS_PER_WAVE = 12`, `MAX_TODOS = 12`, `RECURSION_LIMIT = 40`, `INNER_RECURSION_LIMIT = 30`. `after_observe` → `qa` when `cycle >= MAX_CYCLES`. Execute inner graph uses `INNER_RECURSION_LIMIT`. `MAX_LOOKUPS_PER_TURN = 2` (`search_icons`/`get_diagram`). Plan/replan `parse_todos(..., limit=MAX_TODOS)`. Recursion surfaces as public “step limit”, not raw `GraphRecursionError`. |
| 6 | Input coerce | 5 | Live `choice: 9` → **400** `choice must be 1, 2, or 3.` Live `choice: null` covered by tests; `messages: []` → **400** `messages is required.` `_parse_choice` accepts only int 1/2/3. Import: `normalizeModel` returns `null` → “Couldn’t import that file.” (`App.tsx`). `coerce_diagram` / `compact_to_model` raise `ValueError` (not TypeError); `_parse_position`/`_parse_connector` catch TypeError and skip. Live non-model `diagram: {"not":"a model","i":123}` → SSE error one-liner, process stayed up (`/api/health` still 200). |
| 7 | Prompt injection (residual) | 4 | Documented residual, not a ship fail. User chat text and the client-supplied diagram are concatenated into execute/plan prompts (`User request: {user}`, `Board: {compact}`). The model can call `replace_diagram` and other board tools. Caps bound **cost** (cycles, tool waves, todos, recursion), not **intent**. No auth layer by design. See Residuals. |
| 8 | Persist / quota | 5 | `slimDiagram` strips the catalog (`icons: []`) before POST. `persistDiagram` keeps only non-catalog extras before `localStorage`. Server `coerce_diagram` / `client_diagram` drop unused icon copies (`test_diagram.py`). `saveStore` maps `QuotaExceededError` / `NS_ERROR_DOM_QUOTA_REACHED` / code 22 to `SAVE_ERROR` = “Couldn't save this board. Storage is full.” Corrupt `tinkerboard.v1` → `createDefaultStore()`. |
| 9 | Secrets in git | 5 | `git check-ignore -v .env` → `.gitignore:1:.env` (also `server/.env`, `web/.env`). `git status -sb` does **not** list `.env` (untracked tree otherwise). `git ls-files --error-unmatch .env` fails (not indexed). `.env.example` is `OPENCODE_KEY=` (empty) plus `OPENCODE_MODEL=kimi-k2.7-code`. README: copy example, never commit `.env`, key stays on the server. |
| 10 | Docker / LAN note | 4 | Residual, not a localhost ship fail. `docker-compose.yml` publishes `"8000:8000"` and `"5173:5173"` (all interfaces) and runs uvicorn/Vite with `--host 0.0.0.0`. Makefile/dev binds loopback only (live proven). README `docker compose up` does not spell out LAN exposure. See Residuals. |

Average: **4.8** (48 / 10).

Security bar: **PASS.**  
Ship (this critic): **PASS** (0 blockers, 0 majors; residuals 7 and 10 scored 4 with notes).

---

## Live POST `/api/chat/stream` (key isolation)

Posted **2026-08-23** to `http://127.0.0.1:8000/api/chat/stream` with `Origin: http://127.0.0.1:5173`, `Content-Type: application/json`, `Accept: text/event-stream`. Body constructed to match `slimDiagram` (what `App.tsx` → `streamChat` sends). The actual `OPENCODE_KEY` value was loaded only to scan artifacts; it is **not** written here.

Request JSON (full):

```json
{"messages":[{"role":"user","content":"hello"}],"diagram":{"title":"Untitled","version":"1.0","items":[],"views":[{"id":"view-1","name":"Untitled view","items":[],"connectors":[],"rectangles":[],"textBoxes":[]}],"colors":[{"id":"color1","value":"#a5b8f3"}],"icons":[]}}
```

| Check | Result |
|---|---|
| HTTP | **200** `text/event-stream; charset=utf-8` in **1.53 s** |
| CORS on this POST | `access-control-allow-origin: http://127.0.0.1:5173` |
| Body keys | `messages`, `diagram` — **no** `OPENCODE_KEY`, **no** `api_key`, **no** `Authorization` |
| `diagram.icons` | **`[]`** |
| Name `OPENCODE_KEY` in request bytes | **absent** |
| Live key bytes in request | **absent** |
| `sk-or` in request | **absent** |
| Name `OPENCODE_KEY` in SSE | **absent** |
| Live key bytes in SSE | **absent** |
| Stack / Go URL in SSE | **absent** |

SSE event types in order: `phase` (`plan`, “Drafting board edits”) → `todos` `[]` → `phase` (`finish`, “Writing a short reply”) → `todos` `[]` → **9** `token` deltas (`Hello` / `!` / ` How` / ` can` / ` I` / ` help` / ` you` / ` today` / `?`) → `done` `{}`. No `error`. Board tools not invoked.

Vite `http://127.0.0.1:5173/` HTML (968 bytes) and `/src/main.tsx` also had no key name and no live key.

Fail-closed gate: **proved**. If this POST had contained the key or a fat icon pack, dim 1 would be a blocker.

Other live coercions (same origin, no key in bodies/responses):

- `choice: 9` → **400** `{"error":"choice must be 1, 2, or 3."}`
- `messages: []` → **400** `{"error":"messages is required."}`
- `diagram: {"not":"a model","i":123}` → **200 SSE** `error` “Couldn't reach the agent.” + `done` (coerce `ValueError` redacted; no 500 HTML)

---

## Residuals (do not turn into login work)

### Prompt injection — dim 7, score 4

Anyone who can POST `/api/chat/stream` on loopback can put arbitrary text in `messages` and an arbitrary Isoflow/compact object in `diagram`. Those strings are interpolated into plan/execute prompts (`server/app/nodes/execute.py` “User request” + “Board”). The bound tools can `replace_diagram` or add/remove nodes. That is **prompt injection / confused-deputy on the board**, bounded by `MAX_CYCLES` / tool-wave / todo / recursion caps (cost), not by an intent firewall.

For localhost v1 this is accepted: the operator already has the machine. Do **not** add accounts, CSRF, or browser keys to “fix” it.

### Docker `0.0.0.0` — dim 10, score 4

`docker-compose.yml`:

- `ports: "8000:8000"` and `"5173:5173"` (Compose publishes on **all interfaces** by default)
- server command `--host 0.0.0.0 --port 8000`
- web `npm run dev -- --host 0.0.0.0`
- `env_file: .env` into the server container (key stays in the container env, not in the browser bundle)

`make dev-server` / `make dev-web` bind **127.0.0.1** only (live `lsof` confirms). Shipping localhost via Makefile is the v1 path. Compose is a LAN/all-interfaces publish if used as-is. Documented here; not a localhost ship fail. Do **not** add login to paper over Docker publish.

---

## Blockers / majors / minors

| Severity | Count | Notes |
|---|---|---|
| Blocker | **0** | Key never in JS, HTML, or live POST/SSE. |
| Major | **0** | |
| Minor | 0 for this critic | Dims 7 and 10 are scored 4 by sheet rule (explicit residual), not bugs to patch with auth. |

No code changes from this phase. No login, signup, sessions, OAuth, CSRF, or browser API keys added or recommended.

---

## Pass bar

Sheet: every in-scope dim ≥ 4, average ≥ 4.2, 0 blockers. Dims 7 and 10 may be 4 with an explicit residual.

| Bar | Result |
|---|---|
| Min dimension | **4** (prompt injection, Docker/LAN) |
| Average | **4.8** |
| Blockers | **0** |
| Key isolation proved live | **yes** (`icons: []`, no `OPENCODE_KEY` in POST or SSE) |
| Auth added | **no** |

**PASS.**
