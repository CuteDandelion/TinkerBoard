# QA critic — latest (PHASE OBSERVE-2, live-tool gates H–N)

Date: 2026-08-24  
Browser: Chrome DevTools MCP isolated context `qa-observe2-hn-20260824` (live OpenCode Go)  
App: Vite `http://127.0.0.1:5173/` → FastAPI `:8000` (`GET /api/health` `{"ok":true}`, origin 200)  
Walk: ~1280×648 (resize 1280×800) then emulated `390x844x2,mobile,touch`. Score from this live walk + screenshots + `__TINKERBOARD__.model`, **not copied** from `qa-friendliness-20260824` / prior PASS.

**Verdict: FAIL** the ship bar. Friendliness **PASS** (every dim ≥ 4, avg **4.7**). Architecture quality **FAIL** (dim 3 connectors = 3, dim 6 spacing = 3; avg **4.2** but every dim must be ≥ 4). Evals critic **PASS** (every dim ≥ 4, avg **4.8**). Conversation critic **PASS** (every dim ≥ 4, avg **4.9**; 0 blockers, 0 majors; C1–C10 live). **0 blockers, 1 major** (UI-026: architecture draw **2** connectors, Gate B needs ≥ 3). Gates **H, I, J, K, L, M, N** evidenced. Harden **A, C, E, F, G** held. Harden **B fails** this walk.

Friendliness bar: **PASS**.  
Architecture-quality bar: **FAIL**.  
Evals bar: **PASS**.  
Conversation bar: **PASS**.  
Ship bar (this critic): **FAIL** (1 major; architecture quality dims < 4).

Graph check: **StateGraph** (`server/app/graph.py`). No `create_agent` / `create_react_agent` in `server/app/**/*.py`. `OPENCODE_KEY` absent from HTML and chat POST bodies (`requestHasKey: false`, request `icons: []`). `window.__TINKERBOARD__` exposes `choices`, `awaitingChoice`, `phaseSummary`.

Dump: `docs/qa-reports/latest/live-model.json`. Conversation dump: `docs/qa-reports/conversation/live-walk.json`.

---

## Conversation critic (C1–C10, 2026-08-24 PHASE FIX)

Chrome MCP isolated tab blocked (`chrome-profile` already running). Live walk: Playwright Chromium isolated context → `http://127.0.0.1:5173/`. Spec: `docs/qa-reports/conversation.md`. Fixes this pass: reject fallback trio, propose/plan 70s timeout, surgical plan skips LLM, spoken `50k` spacing.

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | Clarifying questions | 5 | C1 `design a payments API` → `clarify` / Asking one question, spoken cloud question, items 0, no 3 cards. C2 AWS 50k photo-sharing skipped clarify. |
| 2 | Usefulness of options | 5 | C2: Serverless on AWS / Containers on ECS / Kubernetes on EKS; tradeoffs + zones + todos. C4 new trio EC2 / event-driven / Amplify. |
| 3 | Choice-gate smoothness | 5 | Chip **Pick a design** (not Drafting). Composer enabled. None of these → new trio. Key `2`+Enter. Escape → Stopped, items 0. |
| 4 | Post-choice honesty | 5 | First SSE after confirm: **Drawing Event-driven async serverless**, then Adding CloudFront. POST `choice: 2` + `options` (todos 7/9/9). No second Drafting. `EXPLORABLE_READONLY` until Done. |
| 5 | Alternative re-selection | 5 | None of these → new empty-board trio. Filled “I don't like this, show me other architectures” → Update vs Replace, not “I only edit this architecture board”. |
| 6 | Update vs replace clarity | 5 | C5/C7/C8 cards **Update this board** / **Replace with a new design**, phase **Keep this board or replace it?**. Board not wiped. |
| 7 | Topic currency | 5 | C9 “Now add a CDN…” surgical (CDN + Web App). C7 serverless and C8 Azure → replace gate, no extra Azure box. |
| 8 | Transcript honesty | 5 | `Pick a design:` listings + `Use option 2: Event-driven async serverless` + `none of these` in messages the next POST sends. |
| 9 | Friendliness | 4 | Clarify/hello/reject are specific; C9 spoken places the CDN. Residual: C3 `from50k users` missing a space. |
| 10 | Clarity of state | 5 | Drafting only while proposing; Pick a design / Keep this board or replace it? / Drawing {title} / Done / Stopped. Stop unfreezes. Residual: filled C6 execute can stall. |

Average: **4.9**. Conversation bar: **PASS**.

C1–C10 all **PASS** for conversation routing (hello skips; Escape at cards unfreezes, items 0). C6 routing only: no 3-gate, prior nodes remain; CDN node not added this walk.

---

## User-friendliness

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | First-run clarity | 5 | Isolated load: Syne **TinkerBoard**, **Untitled**, isometric grid, “Ask the board to design or edit this project.”, photo-sharing AWS + “Add a CDN…” prompts, composer “Ask the board…”, Send disabled. Chat 300×600 at inner 1280×648. |
| 2 | Layout | 5 | Chat left 300px, canvas right 980. Collapse (button): chat 48px, canvas x=48 width 1232; Isoflow Select/Pan/Add/Rectangle/Connector/Text stay on the canvas. |
| 3 | Quietness | 5 | Open thread = user / current-tool chip / spoken why. No tool JSON / `search_icons` in the open thread. Expand **Done**: todos only (architecture 12, surgical 5), **`.activity-line` 0**. Chip stayed “Adding Web App” through two `search_icons` (not “Looking up icons”, not `Placing A and B`). |
| 4 | Project switcher | 5 | Top-bar title menu: list + relative time, New, Rename, Import, Export, Delete. Last-project Delete disabled (`Cannot delete the last project`). New project emptied chat + canvas (architecture project `4fea69ec-…`; two projects after New). |
| 5 | Canvas controls | 4 | Select / Pan / Add / Rectangle / Connector / Text / zoom reachable with chat open and collapsed. Freeze during draw hides edit tools (zoom remains) and restores on Done/Stop/await-choice. At 390px zoom-in/fit overlap the view chip (UI-001). |
| 6 | Feedback | 5 | Waiting label is a task sentence — “Drafting three AWS designs”, “Adding Route 53”, “Adding Web App”, “Connect ALB to ECS Fargate”, never Planning / Working / Checking. Rainbow conic shimmer on wait row and focused choice card. UI **Done** / **Stopped**. |
| 7 | Recovery | 5 | Stop on the redraw 2-choice gate → **Stopped**, tools restored, **3 items unchanged**. “hello” finished in 6.5s (`plan`→`finish`, items 0). Canvas unfreezes on Done. |
| 8 | Density | 4 | 48px top bar, 300px chat. Three stacked architecture cards overflow the pane (screenshot showed only card 3). Isoflow item labels overlap icons. Spoken `your50k-user` missing a space. |
| 9 | Keyboard / focus | 5 | Empty Send disabled. Keys `1` `2` `3` announced. Key `2` selected Containerized Microservices (`aria-pressed`); Enter confirmed. `[` collapse control present. Composer outline `rgb(44, 106, 100) solid 1px` / `outline-offset: 2px`. Shift+Enter newline not retyped this walk. |
| 10 | Narrow viewport | 4 | 390×844: `chatCollapsed: true`, canvas full width 390, chat rail 48. Open chat is a 300px left drawer (canvas still 390 under it). Zoom / fit overlap “Untitled > Untitled view” (UI-001). 10-item architecture board + thread restored. |

Average: **4.7**. No friendliness dimension below 4.

Friendliness bar: **PASS**.

---

## Architecture quality

Score from the Containerized Microservices draw (key `2`) plus the 3-item surgical on the prior project. Screenshots + `__TINKERBOARD__.model`.

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | Label visible | 4 | All 10 architecture names readable on-canvas (Route 53, CloudFront, ALB, Cognito, ECS Fargate, ECR, S3 images bucket, Aurora PostgreSQL, ElastiCache Redis, CloudWatch). Balloons overlap isometric icons (UI-006). |
| 2 | Description / metadata | 4 | 10/10 non-empty descriptions. Icons mixed: `dns`, `aws-cloudfront`, `aws-cognito`, `storage`, `cache`, plus four `server` fallbacks (`aws-alb` / `aws-ecs` unknown). Not all `server`. 3-item surgical: name + description each. |
| 3 | Connectors | 3 | Architecture draw: **2** connectors (Route 53→CloudFront, CloudFront→ALB). ALB→ECS, ECS→Aurora, Cognito wiring, S3/Redis edges absent. Spoken admitted “proper connections are still missing.” Gate B ≥ 3 **fail**. Surgical 3-tier had both requested edges. |
| 4 | Zone color | 5 | 3 rectangles, colors `color1` `#a5b8f3` / `color2` `#bbadfb` / `color3` `#f4eb8e`. Schema `{id, from, to, color}` — no title. |
| 5 | Zone labels | 5 | textBoxes **Public edge** / **App** / **Data**. Readable on the isometric board. |
| 6 | Spacing / readable | 3 | min Chebyshev gap **2** (Route 53 vs CloudFront at y=4; ECS vs ECR). Below the ~4–6 tile bar. Balloons cover neighbors. Surgical 3-tier was 6 tiles apart (`-6,0` / `0,0` / `6,0`). |
| 7 | Surgical honesty | 5 | Connect-ALB follow-up kept all 10 ids; connectors 2→3. Redraw gate on the 3-item board: same 3 ids, `diagrams: []`. |
| 8 | One-at-a-time | 4 | 3-item surgical: 5 `event:diagram` items **1→2→3** then connectors **0→1→2** before finish. Architecture: items **0→10** across many diagram events; chips named the current component. Residual: items 6–10 and both connectors share dt **384629** (inner flush). |
| 9 | Spoken vs board | 4 | Spoken names ⊆ board (Route53, CloudFront, ALB, ECS Fargate, Cognito, S3, Aurora PostgreSQL, ElastiCache Redis, CloudWatch). “API” is the Fargate service. Why: low-latency image delivery. Honest about missing edges. |
| 10 | Chip honesty | 5 | Architecture: `Adding Route 53` → `Adding CloudFront` → `Adding ALB` → `Adding Cognito` → `Adding ECS Fargate` → `Adding ECR`. Surgical: `Adding Web App` → `Adding API` → `Adding Postgres` → `Connect Web App to API` → `Connect API to Postgres`. Never `Placing Web App and API`. |

Average: **4.2**. Dims **3** and **6** are below 4.

Architecture-quality bar: **FAIL**.

---

## Graph / SSE (required)

| Check | Result |
|---|---|
| Harness | `from langgraph.graph import END, START, StateGraph` in `server/app/graph.py`. Nodes: `plan`, `propose`, `await_choice`, `execute`, `observe`, `replan`, `qa`, `finish`. |
| Banned | `create_agent` / `create_react_agent` **absent** from `server/app/**/*.py`. No Paper.js in `web/src`. |
| Caps | `MAX_CYCLES=3` in `server/app/state.py`. |
| Live SSE | `POST /api/chat/stream` **200** `text/event-stream; charset=utf-8`. Hello: `phase`/`todos`/`token`×12/`done`. 3-item surgical: mutating tools one-at-a-time + **6** `event:diagram` growing items/connectors + **57** tokens. Architecture propose: `phase`/`choices`/`done.await=choice` (items 0). Approve key 2: execute→observe→qa→finish, 91 tokens. Redraw: `phase` → `choices` → `done` `{await:"choice"}` (23 ms, diagrams []). No `OPENCODE_KEY` in HTML or POST body. |
| `phase` copy | Propose: “Drafting three AWS designs”. Draw: “Adding Route 53” / “Adding CloudFront” / “Adding ALB”. Observe/QA/finish: “Matching the board to the plan” / “Reviewing the architecture” / “Writing a short reply”. Hello/surgical plan: “Drafting board edits”. Never Planning / Working / Checking. |
| Tokens | Hello **12** / 6.5s. 3-item surgical finish **57** / 53 timestamps / **5767 ms**. Architecture **91** / 29 dts / **2431 ms**. Connect ALB **45** / **1107 ms**. Not one joined blob. |

---

## Live gates H–N (locked brief rev 2)

| Gate | Result |
|---|---|
| **H Current tool** | **PASS.** Architecture chips: `Adding Route 53` → `Adding CloudFront` → `Adding ALB` (never `Placing Web App and API`). 3-item surgical: `Adding Web App` → `Adding API` → `Adding Postgres` → `Connect Web App to API` → `Connect API to Postgres`. Two `search_icons` before the first add did **not** steal the chip. |
| **I One-at-a-time canvas** | **PASS.** 3-item surgical SSE `event:diagram`: items **1 → 2 → 3** then connectors **0 → 1 → 2** before finish. Architecture poll: items **0 → 1 → 2 → … → 10**, connectors **0 → 2**. Nodes visible before observe. Residual: late architecture items flushed at one timestamp. |
| **J Incremental todos** | **PASS.** After first `add_item` on the 3-item surgical: Web App **done**, API **in progress**, Postgres + connects **pending** (1 in_progress). Architecture after Route 53: Route 53 **done**, CloudFront **in progress**, rest pending. Expanded during Adding ALB: two done, one in progress, rest pending. |
| **K Live evals** | **PASS** (resumed dumps + independent `score_fixture`). `make eval-live N=20` wrote/resumed `evals.md` + `evals/live/*.json`. n=20 live OpenCode Go, **not gold-only**. Surgical live item F1 **1.00**, connector F1 **0.97** (n=5 ≥ 3). Description coverage **1.00**. Architecture connector F1 0.20 is a Gate B residual, not a K fail. This Chrome walk’s 3-item surgical also landed 3 named items + 2 connectors + non-empty descriptions. `execute.py` is newer than the dumps; Makefile has no `--fresh`, so this `make eval-live` **resumed**. |
| **L Done not redundant** | **PASS.** Expand Done on the 3-item surgical: **5** `.todo-item`, **0** `.activity-line`. Architecture expand Done: **12** todo rows, **0** activity lines. Collapsed: user / Done / spoken why. |
| **M Replace gated** | **PASS.** “redraw the whole board from scratch” on the 3-item board → SSE `choices` **Keep surgical** / **Replace board**, `done.await=choice`, **diagrams []**, same 3 ids. Stop cancelled; items still 3; tools restored. |
| **N Metadata** | **PASS.** After the 3-item surgical: Web App / API / Postgres each have a name and a non-empty description. Hover tooltip `role=tooltip`: **Web App** + “User-facing web application frontend.” (distinct from always-on balloons). Surgical had no zones. Architecture (separate project) had 3 distinct rectangle colors + Public edge / App / Data. |

---

## Harden A–C, E–G (kept)

| Gate | Result |
|---|---|
| **A 3 choices; items 0** | **PASS.** Photo-sharing AWS prompt. Exactly **3** options (Serverless / Containerized / PaaS) with titles, summaries, **2 tradeoffs**, zones. Keys announced. Focused card in a shimmering ring. Wait chip “Drafting three AWS designs”. **`items: 0`** until execute. Key `2` then Enter approved Fargate-shaped design. |
| **B Approve draws** | **FAIL this walk.** After the Containerized draw: **`items: 10`, `connectors: 2`, `rectangles: 3`**. UI **Done**, spoken why (latency at the edge; Redis hot reads) **and** an admission that connections are missing. Gate B critic sheet needs ≥ 3 connectors. Prior friendliness walk (4 connectors) **did not hold**. A later surgical `Connect ALB to ECS Fargate` grew connectors to **3** without a 3-choice gate; that does not rescue the architecture draw. |
| **C Hello + surgical skip 3-gate** | **PASS.** Hello on `28084596-…`: 0 choice cards, `plan`→`finish`, spoken greeting, items 0, `running: false`, no SSE `error`. 3-item surgical: **0 choices**. Follow-up `Connect ALB to ECS Fargate`: **0 `choices` events**. |
| **E Streaming tokens** | **PASS.** 3-item surgical: **57** `event:token` over **5767 ms** (53 unique dts). Architecture **91** / 2431 ms. Hello: 12. Connect: 45 / 1107 ms. Not one blob after `finish`. |
| **F Hover tooltip** | **PASS.** Hovered drawn **Web App**. Tooltip name **Web App**, description **User-facing web application frontend.** Distinct from always-on Isoflow balloons (screenshot: balloon + follow-cursor tooltip). |
| **G Stop + phase sentences** | **PASS.** Stop on the redraw 2-choice gate → **Stopped**, unfrozen, items 3, Select/Add restored. Phase labels were task sentences throughout. |

---

## Choices / wait ring / trust

1. Empty-board design prompt → 3 options with tradeoffs + zones. Board empty until execute.  
2. Waiting status sits in a shimmering rainbow ring. Focused approval card uses the same ring (Keep surgical selected on redraw; card 1 then key-2 on architecture).  
3. Keys announced (`1` `2` `3` architecture; `1` `2` replace). Enter confirms, Escape/Stop cancels.  
4. Surgical 3-tier, `hello`, and `Connect ALB to ECS Fargate` do **not** show the 3-choice gate.  
5. Architecture draw used FossFLOW rectangles (`id, from, to, color`) plus textBox labels. 3-item surgical: no zones.  
6. Tool JSON / `search_icons` never appeared in the open thread. Expand Done is todos only.

---

## UI bugs audit

Walked ~1280×648 (Chrome, isolated) and ~390×844.

| Step | Result |
|---|---|
| 1 Fresh load | **pass** — Untitled, empty grid, empty chat, Isoflow tools |
| 2 Collapse chat | **pass** — canvas grows to x=48 width 1232 |
| 3 New / rename / switch | **pass with note** — New project emptied chat + canvas. Menu lists projects + New/Rename/Import/Export/Delete. Rename not typed this walk |
| 4 Import / export | **not re-walked** — menu items present |
| 5 Delete last blocked | **pass** — Delete disabled (`Cannot delete the last project`) on a single project; two projects existed after New |
| 6 Complex generate | **fail Gate B** — 3-choice gate then draw **10 items / 2 connectors / 3 rectangles**, Done, spoken why |
| 7 Simple surgical | **pass** — 3-item add skipped 3-gate (3 items / 2 connectors); also `Connect ALB to ECS Fargate` skipped 3-gate; prior 10 ids remained; connectors 3 after |
| 8 Greeting / unrelated | **pass** — hello `plan`→`finish`, 0 items, no SSE error, short spoken reply |
| 9 Multi-turn ReACT | **pass** — connect follow-up + redraw gate on boards in this context; Stop mid-await cancelled replace |
| 10 Refresh + narrow | **pass with minor** — 390px drawer chat collapsed by default; zoom/chip overlap (UI-001). Architecture board restored |

```
- id: UI-001
  severity: minor
  repro: Emulate ~390×844 with chat collapsed. Isoflow zoom-in/fit sit under / beside the “Untitled > Untitled view” chip (screenshot: 13% zoom overlapping the view chip).
  screenshot: Chrome MCP narrow (this walk)
  status: open

- id: UI-006
  severity: minor
  repro: Drawn Isoflow items (Route 53 / CloudFront / Web App balloons). Item label overlaps the isometric icon.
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
  actual: Console Warning unique "key" prop + findDOMNode deprecated (fossflow.js). Not shown in the open thread.
  status: open

- id: UI-020
  severity: minor
  repro: Collapse chat or open the project menu while a toolbar button is focused.
  actual: Not re-hit this walk. Keep open.
  status: open

- id: UI-021
  severity: minor
  repro: FossFLOW pointer (prior walks).
  actual: Not re-hit as a hang this walk. Keep open unless a later walk is clean.
  status: open

- id: UI-022
  severity: minor
  repro: Architecture / connect spoken reply.
  actual: “your50k-user API” — missing space after your.
  status: open

- id: UI-023
  severity: minor
  repro: Approve an architecture; inspect views[0].textBoxes.
  actual: This walk: Public edge / App / Data (no duplicate Public Edge). Not reproduced.
  status: closed-this-walk

- id: UI-024
  severity: major
  repro: Hover Web App on the 3-item board.
  actual: Tooltip name Web App + description “User-facing web application frontend.” Gate F pass.
  status: closed

- id: UI-025
  severity: major
  repro: Expand Done after architecture / 3-item surgical.
  actual: 12 / 5 todo rows, 0 activity-line. Gate L pass.
  status: closed

- id: UI-026
  severity: major
  repro: Fresh empty project, photo-sharing AWS prompt, approve a design, inspect connectors after draw.
  actual: items 10, rectangles 3, connectors **2** (Route 53→CloudFront, CloudFront→ALB). Gate B ≥ 3 fail.
  status: open

- id: UI-027
  severity: minor
  repro: 3-item surgical “Add a web app, an API, and Postgres, connected.”
  actual: Chip stayed “Adding Web App” through two search_icons (not “Looking up icons”). Not reproduced this walk.
  status: closed-this-walk
```

Open majors: **UI-026**. Open blockers: none. Open minors: UI-001, UI-006, UI-007, UI-018, UI-019, UI-020, UI-021, UI-022. Closed this walk: UI-023, UI-024, UI-025, UI-027.

---

## Notes for the next loop

- Gate B / UI-026 **reproduced** (2 connectors on the Fargate-shaped photo app). Prior friendliness walk’s 4-connector pass did not hold. Execute still plans only two connect todos (`Connect Route 53 to CloudFront`, `Connect CloudFront to ALB`) and then observe/qa/finish. Fix should keep connecting (ALB→ECS, ECS→Aurora, cache, identity) before finish, or replan while `cycle < MAX_CYCLES`.
- Architecture spacing min gap 2 and overlapping balloons keep architecture-quality dim 6 below 4 even if connectors recover.
- Late architecture `event:diagram` timestamps collide (items 6–10 at dt 384629). Surgical path is one-at-a-time; architecture inner flush is a residual for dim 8, not a Gate I fail.
- `make eval-live N=20` **resumed** dumps. `execute.py` mtime is after those dumps; a `--fresh` n=20 was not run this critic. Surgical live F1 on disk still meets Gate K; this Chrome 3-item walk matches.
- Chrome MCP `take_screenshot` filePath into `docs/qa-reports/latest/` is denied by the MCP workspace root; stills stayed in the MCP attachment stream.
- Fetch tee recorder (`Response` + `body.tee()`) did not break streams this walk.
- Security / FT scorecards were **not** rewritten this phase.
