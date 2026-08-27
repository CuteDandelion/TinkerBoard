# TinkerBoard — PHASE FINISH (live-tool gates H–N)

Date: 2026-08-24  
Source: **new** isolated Chrome DevTools MCP walk `qa-finish-hn-20260824` (live OpenCode Go on `:8000`). Not a copy of OBSERVE-2 `latest.md` or the 2026-08-23 harden `finish.md`.  
Critic sheet: `docs/qa-critic.md` (friendliness + architecture quality + evals)  
Locked brief: `docs/qa-reports/live-tool-brief.md` rev 2  
Dump: `docs/qa-reports/finish-live-model.json`  
Evals: independent `score_fixture(bind_live)` of `docs/qa-reports/evals/live/*.json` (n=20)

Health: `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; page `fetch('/api/health')` → `{"ok":true}`. Bind: FastAPI `127.0.0.1:8000`, Vite `127.0.0.1:5173`. Inner ~1280×648 then emulated `390x844x2,mobile,touch`.

**Verdict: FAIL** the ship bar. Friendliness **PASS** (every dim ≥ 4, avg **4.7**). Architecture quality **FAIL** (dim 6 spacing = **3**; avg **4.3** but every dim must be ≥ 4). Evals critic **PASS** (every dim ≥ 4, avg **4.8**). **0 blockers, 0 majors.** Gates **H–N** evidenced. Do not inflate: this walk recovered connectors (Gate B / UI-026 **closed**) but architecture tiles still sit **2** apart.

Friendliness: **PASS** (avg **4.7**).  
Architecture quality: **FAIL** (min dim **3**, avg **4.3**).  
Evals: **PASS** (avg **4.8**, live n=**20**).  
Ship: **FAIL**.

Graph: `langgraph.graph.StateGraph` in `server/app/graph.py` with `propose` + `await_choice`. No `create_agent` / `create_react_agent` in `server/app/**/*.py`. FossFLOW `Isoflow` in `web/src/canvas/IsoflowBoard.tsx`. No Paper.js. No `TINKERBOARD_LLM=fake`. `OPENCODE_KEY` absent from HTML and chat POST bodies (`requestHasKey: false`, `icons: []`). **Do not add login.**

---

## Pass bar (three critics)

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Friendliness | **4** | **4.7** | **0** | **0** | **PASS** |
| Architecture quality | **3** | **4.3** | **0** | **0** | **FAIL** (dim 6 < 4) |
| Evals | **4** | **4.8** | **0** | **0** | **PASS** |

Ship: **FAIL**. Auth / accounts are out of scope and were not implemented.

---

## 1. Friendliness (1–5)

Score from this isolated load + walk, not from reading CSS.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | First-run clarity | 5 | Isolated load: Syne **TinkerBoard**, **Untitled**, isometric grid, “Ask the board to design or edit this project.”, photo-sharing AWS + “Add a CDN…” chips, composer “Ask the board…”, Send disabled. Chat 300×600 at inner 1280×648. | PASS |
| 2 | Layout | 5 | Chat left 300px, canvas x=300 w=980. Collapse: chat 48px, canvas x=48 w=1232; Isoflow Select/Pan/Add/Rectangle/Connector/Text stay on the canvas. | PASS |
| 3 | Quietness | 5 | Open thread = user / current-tool chip / spoken why. No tool JSON / `search_icons`. Expand **Done**: surgical **5** `.todo-item` / architecture **12**, **`.activity-line` 0**. Chip stayed “Adding Web App” / “Adding Route 53”, never `Placing A and B`. | PASS |
| 4 | Project switcher | 5 | Top-bar title menu: list + relative time, New, Rename, Import, Export, Delete. Last-project Delete disabled (`Cannot delete the last project`); enabled with two+. New emptied chat + canvas (3 projects by hello). Switch after emulate restored architecture 7/5/4. | PASS |
| 5 | Canvas controls | 4 | Select / Pan / Add / Rectangle / Connector / Text / zoom with chat open and collapsed. Freeze during draw hides edit tools (zoom remains) and restores on Done / Stop / await-choice. At 390px zoom-in/fit overlap the view chip (UI-001). | PASS |
| 6 | Feedback | 5 | Waiting label is a task sentence — “Drafting three AWS designs”, “Adding Route 53”, “Adding Web App”, “Connect Web App to API”, never Planning / Working / Checking. Rainbow conic shimmer on wait row and focused Keep-surgical card. UI **Done** / **Stopped**. | PASS |
| 7 | Recovery | 5 | Stop on the redraw 2-choice gate → **Stopped**, tools restored, **7 items unchanged**. “hello” finished in 5.5s (`plan`→`finish`, items 0). Canvas unfreezes on Done. | PASS |
| 8 | Density | 4 | 48px top bar, 300px chat. Three architecture cards overflow the pane (first screenshot showed only card 3). Isoflow balloons overlap icons and neighbors. Spoken `for50k` missing a space. | PASS |
| 9 | Keyboard / focus | 5 | Empty Send disabled. Keys `1` `2` `3` announced. Key `2` then Enter posted `choice: 2`. Composer outline `rgb(44, 106, 100) solid 1px` / `outline-offset: 2px`. `[` collapse control present. | PASS |
| 10 | Narrow viewport | 4 | Emulated 390×844: `chatCollapsed: true`, canvas full width 390, chat rail 48. Open chat is a 300×796 left drawer (canvas still 390 under it). Hello thread restored. Zoom / fit overlap “Untitled > Untitled view” (UI-001). Emulate remounted (`__QA_SSE__` dropped). | PASS |

Average: **4.7** (47 / 10). No friendliness dimension below 4.

Friendliness bar: **PASS**.

---

## 2. Architecture quality (1–5)

Score from screenshots + `__TINKERBOARD__.model` after the Containerized ECS Fargate approve (key `2`) plus the 3-item surgical. **Not** from reading execute prompts.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Label visible | 4 | All 7 architecture names readable (Route 53, CloudFront, S3, Application Load Balancer, ECS Fargate, RDS Aurora PostgreSQL, ElastiCache Redis). Balloons overlap isometric icons (UI-006) and neighbors. Surgical Web App / API / Postgres also named on-canvas. | PASS |
| 2 | Description / metadata | 4 | Architecture 7/7 non-empty descriptions. Icons mixed: `aws-route-53`, `aws-cloudfront`, `loadbalancer`, `cube`, `storage`, `cache`, plus one `server` fallback (`aws-s3` unknown). Not all `server`. Surgical 3/3 name + description. | PASS |
| 3 | Connectors | 4 | Architecture: **5** connectors (Route 53→CloudFront, CloudFront→S3, CloudFront→ALB, ALB→ECS Fargate, ECS→RDS). Redis has no edge. Gate B ≥ 3 **pass this walk** (OBSERVE-2 had 2). Surgical 3-tier: both requested edges. | PASS |
| 4 | Zone color | 5 | **4** rectangles, colors `color1` `#a5b8f3` / `color2` `#bbadfb` / `color3` `#f4eb8e` / `color4` `#f0aca9`. Schema `{id, from, to, color}` — no title. | PASS |
| 5 | Zone labels | 5 | textBoxes **Public edge** / **App** / **Data** / **Cache**. Readable on the isometric board. | PASS |
| 6 | Spacing / readable | 3 | Architecture min Chebyshev gap **2** (Route 53 vs CloudFront at y=4, x −8 / −6). Below the ~4–6 tile bar. Balloons cover neighbors. Surgical 3-tier was 4 tiles (`−4,0` / `0,2` / `4,0`). Do not score 4. | FAIL |
| 7 | Surgical honesty | 5 | Redraw gate on the 7-item board: same 7 ids, `diagrams: []`. Stop cancelled; items still 7. 3-item surgical never used `replace_diagram`. | PASS |
| 8 | One-at-a-time | 4 | Surgical: 6 `event:diagram` items **1→2→3** then connectors **0→1→2** before finish. Architecture: rectangles 1→4, then items **0→1→2→…→7**, connectors **0→5**, with a late inner flush (items 3–7 share dt ~276921–276934). ≥2 growing diagram events. Never one `replace_diagram` dump. | PASS |
| 9 | Spoken vs board | 4 | Spoken names ⊆ board (Route53, CloudFront, S3, ALB, ECS Fargate, Aurora PostgreSQL, ElastiCache Redis). Why: low-latency assets; Redis cuts DB load. Missing Cognito / SQS / Lambda / WAF framed as missing. `for50k` missing a space. | PASS |
| 10 | Chip honesty | 5 | Architecture: `Adding Route 53` (through four `add_rectangle`) → `Adding CloudFront` → `Connect Route 53 to CloudFront` → `Adding S3` → `Connect CloudFront to S3` → `Adding Application Load Balancer`. Surgical: `Adding Web App` → `Adding API` → `Adding Postgres` → `Connect Web App to API` → `Connect API to Postgres`. Two `search_icons` did **not** steal the chip. Never `Placing Web App and API`. | PASS |

Average: **4.3** (43 / 10). Dim **6** is below 4.

Architecture-quality bar: **FAIL**.

---

## 3. Evals critic (1–5)

Live OpenCode Go samples. Independent re-score this finish — **not gold-only**. Live n=**20**. Prompt bank 52; first 20 dumped under `docs/qa-reports/evals/live/`. `make eval` gold; `make eval-live N=20` live (`scripts/eval_live.py --n $(N)`; `--fresh` exists on the script, not this Makefile target). This finish **did not** re-run `--fresh` (would be hours); dumps were re-scored via `score_fixture(bind_live)`. Chrome 3-item surgical this walk corroborates the surgical slice.

| Slice | n | item F1 | connector F1 | desc coverage |
|---|---:|---:|---:|---:|
| hello | 3 | 1.00 | 1.00 | 1.00 |
| surgical | 5 | **1.00** | **0.97** | **1.00** |
| architecture | 5 | 0.46 | **0.20** | 1.00 |
| edge | 6 | 0.83 | 0.67 | 1.00 |
| multi-turn | 1 | 0.44 | 0.00 | 1.00 |

No single accuracy headline. Architecture connector F1 0.20 is a Gate B residual on the **eval dumps**, not a Gate K fail. This Chrome approve board had **5** connectors.

| # | Dimension | Score | Live evidence | Pass |
|---|---|---|---|---|
| 1 | Live coverage | 5 | 20 live OpenCode Go POSTs, each dump `http_status: 200`, `source: live`. Raw files `evals/live/{hello,hi,weather,surg-*,arch-*,redraw,delete-everything,mixed-k8s-aws-cloudsql,mt-aws-then-cdn,stop-mid-draw,typo-postgers,missing-names}.json`. `OPENCODE_KEY` absent from dumps. Gold fixtures scored **beside** live rows in `evals.md`, not instead. | PASS |
| 2 | Prompt variety | 5 | First-20 slices: hello 3, surgical 5, architecture 5, edge 6, multi-turn 1. Bank 52. Covers AWS photo, GCP video, Azure IoT, payments, wiki, surgical add/cdn/redis/rename/move, greetings, weather, redraw, delete, typo, missing names, mixed K8s/AWS/Cloud SQL, Stop mid-draw. | PASS |
| 3 | Item F1 (surgical slice) | 5 | This re-score: live surgical mean item F1 **1.00** (n=5 ≥ 3). Gate K item bar ≥ 0.8. Chrome 3-item walk: Web App + API + Postgres. | PASS |
| 4 | Connector F1 (surgical) | 5 | Live surgical mean connector F1 **0.97** (n=5). redis 0.86; others 1.00. ≥ 0.8. Architecture live connector F1 **0.20** reported separately. Chrome architecture this walk had **5** connectors. | PASS |
| 5 | Description coverage | 5 | Mutating live rows: **1.00**. Chrome 3-item: 3/3. Architecture 7/7. ≥ 0.8. | PASS |
| 6 | Chip coverage | 5 | Live chip coverage **1.00** on all 20. Chrome: `Adding Web App` → `Adding API` → `Adding Postgres`; `Adding Route 53` → `Adding CloudFront`. Never a frozen two-name `Placing A and B` headline. | PASS |
| 7 | Replace gated | 5 | `redraw` dump: **6 ms**, `replace_diagram_used: false`, `awaitingChoice: true`, Keep surgical / Replace board. All 20 `replace_gated` 1.00. Chrome redraw on the 7-item board: `phase`/`choices`/`todos`/`done.await=choice`, **diagrams []**, same 7 ids; Stop cancelled. | PASS |
| 8 | One-at-a-time | 4 | No live `replace_diagram`. surg-web-api-postgres 6 `event:diagram` (items 1→2→3 then connectors). Chrome surgical matched. Residuals: **surg-rename** 0; **delete-everything** 0. Mean **0.90**. Architecture inner flush this walk is the same residual. | PASS |
| 9 | Faithfulness | 4 | Greetings 1.00. Mean spoken **0.75**. Three surgical dump rows score 0 (scorer extras HTTPS/SQL). Chrome surgical spoken named Web App, API, Postgres — on the board. Not a 5 while three dump rows score 0. | PASS |
| 10 | Reporting | 5 | `evals.md`: per-slice tables, live means, quality subtables, residuals. `make eval` gold; `make eval-live N=20` live. Missing key exits 2. No single accuracy headline. | PASS |

Average: **4.8** (48 / 10). Every dim ≥ 4.

Evals critic: **PASS**. Live n=**20**.

---

## Live gates H–N (locked brief rev 2)

| Gate | Result |
|---|---|
| **H Current tool** | **PASS.** Architecture chips: `Adding Route 53` → `Adding CloudFront` → `Connect Route 53 to CloudFront` → `Adding S3` (never `Placing Web App and API`). 3-item surgical: `Adding Web App` → `Adding API` → `Adding Postgres` → `Connect Web App to API` → `Connect API to Postgres`. Lookups / rectangles did **not** steal the chip. |
| **I One-at-a-time canvas** | **PASS.** 3-item surgical SSE `event:diagram`: items **1 → 2 → 3** then connectors **0 → 1 → 2** before finish. Architecture: rectangles **1→4**, items **0→1→2→…→7**, connectors **0→5**. Nodes visible before observe. Residual: late architecture items flushed at one timestamp. |
| **J Incremental todos** | **PASS.** After first `add_item` on the 3-item surgical: Web App **done**, API **in progress**, Postgres + connects **pending** (1 in_progress). Architecture after Route 53: Route 53 **done**, CloudFront **in progress**, rest pending. |
| **K Live evals** | **PASS.** n=**20** live OpenCode Go dumps, independently re-scored. Surgical live item F1 **1.00**, connector F1 **0.97** (n=5 ≥ 3). Description coverage **1.00**. Architecture connector F1 0.20 is a dump residual; this Chrome approve board had **5** connectors. `make eval-live N=20` would resume; `--fresh` was not run this finish. |
| **L Done not redundant** | **PASS.** Expand Done on the 3-item surgical: **5** `.todo-item`, **0** `.activity-line`. Architecture expand Done: **12** todo rows, **0** activity lines. Collapsed: user / Done / spoken why. |
| **M Replace gated** | **PASS.** “redraw the whole board from scratch” on the 7-item board → SSE `choices` **Keep surgical** / **Replace board**, `done.await=choice`, **diagrams []**, same 7 ids. Stop cancelled; items still 7; tools restored. |
| **N Metadata** | **PASS.** After the 3-item surgical: Web App / API / Postgres each have a name and a non-empty description. Hover tooltip `role=tooltip`: **Web App** + “Frontend web application serving user requests.” Architecture: 4 distinct rectangle colors + Public edge / App / Data / Cache. |

Harden kept (this walk, not a substitute for H–N):

| Gate | Result |
|---|---|
| **A 3 choices; items 0** | **PASS.** Photo-sharing AWS prompt. Exactly **3** options with titles, summaries, **2 tradeoffs**, zones. Keys announced. Board **empty** until execute (`items: 0`). Propose **199268 ms**. Key `2` then Enter approved Fargate-shaped design. |
| **B Approve draws** | **PASS this walk.** After the Containerized draw: **`items: 7`, `connectors: 5`, `rectangles: 4`**. UI **Done**, spoken why (latency at the edge; Redis hot reads). Gate B ≥ 3 connectors. UI-026 closed. |
| **C Hello + surgical skip 3-gate** | **PASS.** Hello: 0 choice cards, `plan`→`finish`, spoken greeting, items 0. 3-item surgical: **0 choices**. |
| **E Streaming tokens** | **PASS.** 3-item surgical: **39** `event:token` over **1030 ms** (12 unique dts). Architecture **115** / 3610 ms / 25 dts. Hello: 9 tokens (span 4 ms — multiple events, almost a blob; residual). Not one joined architecture blob. |
| **F Hover tooltip** | **PASS.** Hovered drawn **Web App**. Tooltip name **Web App**, description **Frontend web application serving user requests.** Distinct from always-on Isoflow balloons. |
| **G Stop + phase sentences** | **PASS.** Stop on the redraw 2-choice gate → **Stopped**, unfrozen, items 7, Select/Add restored. Phase labels were task sentences throughout. |

---

## Graph / SSE

| Check | Result |
|---|---|
| Harness | `from langgraph.graph import END, START, StateGraph` in `server/app/graph.py`. Nodes: `plan`, `propose`, `await_choice`, `execute`, `observe`, `replan`, `qa`, `finish`. |
| Banned | `create_agent` / `create_react_agent` **absent** from `server/app/**/*.py`. No Paper.js in `web/src`. FossFLOW `Isoflow`. No `TINKERBOARD_LLM=fake`. |
| Caps | `MAX_CYCLES=3` in `server/app/state.py`. |
| Live SSE | `POST /api/chat/stream` **200** `text/event-stream; charset=utf-8`. Hello: `phase`/`todos`/`token`×9/`done`. 3-item surgical: mutating tools one-at-a-time + **6** `event:diagram` + **39** tokens. Architecture propose: `phase`/`choices`/`done.await=choice` (items 0). Approve `choice:2`: execute→observe→qa→finish, 115 tokens. Redraw: `phase`/`choices`/`todos`/`done.await=choice`, diagrams []. No `OPENCODE_KEY` in HTML or POST body. |
| `phase` copy | Propose: “Drafting three AWS designs”. Draw: “Adding Route 53” / “Adding CloudFront” / “Connect Route 53 to CloudFront”. Observe/QA/finish: “Matching the board to the plan” / “Reviewing the architecture” / “Writing a short reply”. Hello/surgical plan: “Drafting board edits”. Never Planning / Working / Checking. |

---

## 10-step UI bugs audit

Walked ~1280×648 (Chrome, isolated) and ~390×844.

| Step | Result |
|---|---|
| 1 Fresh load | **pass** — Untitled, empty grid, empty chat, Isoflow tools |
| 2 Collapse chat | **pass** — canvas grows to x=48 width 1232 |
| 3 New / rename / switch | **pass with note** — New emptied chat + canvas twice (architecture, hello). Menu lists projects + New/Rename/Import/Export/Delete. Switch restored architecture 7/5/4. Rename not typed |
| 4 Import / export | **not re-walked** — menu items present |
| 5 Delete last blocked | **pass** — Delete disabled on a single project; enabled with two+ |
| 6 Complex generate | **pass Gate B** — 3-choice gate then draw **7 items / 5 connectors / 4 rectangles**, Done, spoken why |
| 7 Simple surgical | **pass** — 3-item add skipped 3-gate (3 items / 2 connectors, descriptions non-empty) |
| 8 Greeting / unrelated | **pass** — hello `plan`→`finish`, 0 items, no SSE error, short spoken reply |
| 9 Multi-turn + Stop | **pass** — redraw gate on the architecture board; Stop mid-await cancelled replace; items unchanged |
| 10 Refresh + narrow | **pass with minor** — 390px drawer chat collapsed by default; hello thread restored; zoom/chip overlap (UI-001). Emulate remounted |

```
- id: UI-001
  severity: minor
  repro: Emulate ~390×844 with chat collapsed. Isoflow zoom-in/fit sit under / beside the “Untitled > Untitled view” chip.
  screenshot: Chrome MCP narrow (this walk)
  status: open

- id: UI-006
  severity: minor
  repro: Drawn Isoflow items (Route 53 / CloudFront / Web App balloons). Item label overlaps the isometric icon; neighbors overlap.
  status: open

- id: UI-007
  severity: minor
  repro: Top-bar title Untitled; Isoflow view chip stays “Untitled > Untitled view”. Rename not typed this walk.
  status: open

- id: UI-018
  severity: minor
  repro: Await three architecture cards in the 300px chat.
  actual: Cards overflow the pane (screenshot showed only card 3 until scroll).
  status: open

- id: UI-019
  severity: minor
  repro: Load FossFLOW board.
  actual: Console unique "key" prop + findDOMNode deprecated (fossflow.js). Not shown in the open thread.
  status: open

- id: UI-020
  severity: minor
  repro: Collapse chat or open the project menu while a toolbar / rail button is focused.
  actual: This walk: “Blocked aria-hidden … descendant retained focus” on `.chat-rail` (`button.icon-btn.chat-rail-btn`).
  status: open

- id: UI-021
  severity: minor
  repro: FossFLOW pointer (prior walks).
  actual: Not re-hit as a hang this walk. Keep open.
  status: open

- id: UI-022
  severity: minor
  repro: Architecture spoken reply.
  actual: “for50k users” — missing space after for.
  status: open

- id: UI-026
  severity: major
  repro: Fresh empty project, photo-sharing AWS prompt, key 2 then Enter. Inspect views[0].connectors.
  actual: items 7, rectangles 4, connectors **5**. Gate B ≥ 3.
  status: closed-this-walk
```

Open majors: **none**. Open blockers: **none**. Open minors: UI-001, UI-006, UI-007, UI-018, UI-019, UI-020, UI-021, UI-022.

---

## Residuals

- **Architecture spacing (ship fail).** Dim 6 = 3. Architecture min Chebyshev gap **2** (Route 53 at −8,4 vs CloudFront at −6,4). Brief wants ~4–6 tile gaps. Balloons cover neighbors. Not a one-line H–N miss; not implemented this finish.
- **Architecture eval connector F1 0.20.** Dump residual / Gate B on the n=20 harness (several architecture rows never drew past the 3-choice gate). This Chrome approve board had **5** connectors. Not a Gate K fail.
- **Inner flush.** Architecture `event:diagram` timestamps collide for items 3–7 (dt ~276921–276934). Surgical path is one-at-a-time. Residual for dim 8, not a Gate I fail.
- **Live evals not `--fresh`.** `eval_live.py` supports `--fresh`; Makefile `eval-live` is `python ../scripts/eval_live.py --n $(N)` and **resumes** existing dumps. This finish independently re-scored those 20 files. Surgical F1 still meets Gate K. Chrome 3-item walk matches.
- **Hello token span.** 9 `event:token` over **4 ms**. Multiple events, almost one blob. Architecture/surgical finish streams were clearly over time (115 / 39 tokens).
- **Spoken extras.** Eval scorer spoken=0 on surg-web-api-postgres / surg-rename / surg-move (HTTPS/SQL). Chrome surgical names were on the board.
- **S3 icon fallback.** `unknown icon aws-s3, using server`. Not all icons `server`.
- **Redis unwired.** ElastiCache Redis sits in Cache with no connector. Dim 3 scored 4, not 5.
- **Chrome MCP `take_screenshot` `filePath`** into `docs/qa-reports/` is denied by the MCP workspace root; stills stayed in the MCP attachment stream.
- **No auth by design.** Localhost v1: no accounts, sessions, OAuth, CSRF, or browser API keys. **Do not implement login.**

---

## Notes

- Isolated context `qa-finish-hn-20260824`. Fetch tee recorder (`Response` + `body.tee()`) did not break streams until emulate remount dropped `__QA_SSE__`.
- Window `keydown` `2` then `Enter` posted `choice: 2`. Prompt chips fill the composer; Send submits.
- Connectors live on `views[0].connectors` (anchors.ref.item). Gate B counted that array (**5** after approve).
- No authentication, sessions, CSRF, or browser API keys added or recommended.
- No product code changed this finish (no open one-line H–N miss).
