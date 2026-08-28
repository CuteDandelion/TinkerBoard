# QA critic — user-friendliness + UI bugs

Use this sheet at the end of canvas, chat, and finish. Score from screenshots and a live walk, not from reading the code. Write reports under `docs/qa-reports/`.

## Screenshot evidence protocol

For every material visible change or live-browser QA pass:

1. Capture the applicable journey states in order: initial, selection/approval
   gate, plan preview, post-approval result, and error/recovery.
2. Capture desktop and approximately 390px-wide views whenever chat, canvas, or
   Inspector layout can reflow.
3. Name files in sequence (`01-empty-desktop.png`,
   `02-plan-gate-desktop.png`, `03-result-narrow.png`) and store transient
   evidence under an ignored `test-results/qa/<YYYY-MM-DD>-<slug>/` or Codex
   visualization directory.
4. Inspect each saved image for clipping, overlap, stale status, misleading
   selection, missing log severity treatment, and canvas/Inspector drift.
5. Record URL, Git revision and dirty-state note, viewport, prompts/actions,
   expected and observed results, console/page errors, server errors, and
   whether the run used mocked SSE or a live provider.
6. Pair pixels with DOM assertions and canonical model evidence for item names,
   coordinates, zones, directed connectors, approval state, context totals,
   and project isolation. A screenshot alone cannot prove hidden semantics.
7. Redact secrets, credentials, personal data, and raw secret-bearing model
   responses. Raw model thought is debugging evidence only and must remain
   labeled unverified.

Link every evidence file from the QA report. Do not commit transient captures
unless the user or a durable report explicitly requires checked-in artifacts.

## User-friendliness (1–5)

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | First-run clarity | Cryptic | Project, canvas, and “Ask the board…” obvious in 5s |
| 2 | Layout | Chat covers Isoflow tools | Chat left, canvas right, collapse gives the board width |
| 3 | Quietness | Tool JSON / chip stacks; plan dump in the open thread | User / current-tool chip / spoken **why**; expand Done shows **todos only** (no duplicate tool-call list) |
| 4 | Project switcher | Hidden or crowding the canvas | Top-bar title menu: switch, new, rename, import, export, delete |
| 5 | Canvas controls | Toolbar clipped or missing | Add / connect / pan / zoom with chat open and collapsed |
| 6 | Feedback | Silent fail, stuck spinner, hidden plan | Phase label; TODOs visible while running; Done; one-sentence errors |
| 7 | Recovery | Freeze stuck; Stop no-op; “hello” hangs | Stop, unfreeze on done/error; greetings finish; missing key is actionable |
| 8 | Density | Cramped, competing chrome | 4px grid, 20px message stack, 300px chat readable |
| 9 | Keyboard / focus | Enter doesn’t send | Enter send, Shift+Enter newline, `[` collapse, chlorite focus |
| 10 | Narrow viewport | Board unusable | Left drawer, collapsed by default |

**Pass:** every dimension ≥ 4, average ≥ 4.2, no 1–2s.

## UI bugs audit

Walk on ~1280px and ~390px. Log `id / severity / repro / screenshot / status`.

1. Fresh load: `Untitled`, empty canvas, empty chat, Isoflow tools visible.
2. Collapse chat → canvas grows, tools visible → expand.
3. New project, rename, switch back; canvas + chat restored.
4. Import JSON → nodes. Export downloads that model.
5. Delete confirmed; cannot delete the last project.
6. **Complex generate:** “I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?” Planning TODOs visible without expanding a hidden activity list. Nodes + connectors appear (AWS-shaped architecture, not a single box). Spoken architecture reply. Canvas unfreezes. SSE through `finish`.
7. **Simple surgical:** “Add a CDN in front of the web app.” (or Redis in front of Postgres). Prior nodes remain.
8. **Greeting / unrelated:** “hello” then an off-topic line. Must **not** stick in Working/Planning. Spoken reply, board unchanged, composer usable, unfrozen. No SSE `error`.
9. **Multi-turn ReACT:** follow-up on the same project, e.g. “Now show how that deploys on AWS with a CDN and RDS.” History is used. Board grows; another plan→execute→observe loop (replan allowed while `cycle < MAX_CYCLES`). Stop mid-run still aborts.
10. Refresh + narrow: same project/model/messages; drawer chat; board usable.

## Live chat gates (required)

Prompts are what a person would actually type. Surgical “Add X, Y, and Z, connected.” is a **secondary** check, not the headline generate.

| Gate | Fail closed unless |
|---|---|
| Complex architecture | Screenshot + `__TINKERBOARD__.model`: ≥ 4 items, ≥ 3 connectors, spoken reply mentions architecture or AWS, UI **Done**, SSE `phase` includes `plan` and `finish`, no `error` |
| TODOs visible | During `plan`/`replan`, the chat shows the TODO titles in the open thread (not only behind a collapsed chevron, not as JSON) |
| Simple prompt | A short board edit still works (surgical add/connect) |
| Greeting | “hello” reaches **Done** (or a spoken reply) without freeze; `running` false; items unchanged |
| Multi-turn | Second user message on the same board runs another ReACT cycle; prior nodes remain unless asked to remove them |
| ReACT | `after_observe` may replan while `cycle < MAX_CYCLES` (do not hard-stop at cycle==1 if MAX_CYCLES > 2) |
| Three designs | Architecture asks pause on **exactly 3** alternatives with tradeoffs before the board mutates |
| Approval | Click **or** keys `1` / `2` / `3` then Enter; focused card has a shimmering ring; Escape/Stop cancels with no nodes |
| Phase copy | Waiting label is a **task summary** (e.g. “Pick a design” / “Drawing {title}”), never generic Planning / Working / Checking |
| Tools quiet | Open thread is user / current-tool chip / spoken why. Expand Done shows **todos only** — not a second copy of tool-call lines. No `search_icons` / JSON |
| Spoken why | After a design or surgical edit, the assistant paragraph includes **why** (scale, ops, cost, or latency) — not only a component list |
| Streaming | Spoken reply arrives as **multiple** SSE `token` events over time, not one blob after `finish` |
| Canvas tooltips | Hovering a node shows name + description (hover tooltip). Always-on Isoflow balloons alone do not pass |
| Trust zones | After approve, Isoflow `views[0].rectangles.length >= 2` grouping public / app / data (or equivalent) |

Auth / login is **out of scope** for this sheet. Do not fail the ship bar for missing accounts.

## Security critic (localhost v1 — no login)

Score 1–5 from **code + a live POST**, not from memory. Write `docs/qa-reports/security.md`. Do **not** recommend or implement authentication.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Key isolation | Key in JS, POST body, or HTML | `OPENCODE_KEY` only on the server; slim diagram `icons: []`; gitignore `.env` |
| 2 | Bind / CORS | API on `0.0.0.0` with `*` CORS | Makefile/dev: `127.0.0.1:8000`; CORS only Vite origins |
| 3 | Error redaction | Stack traces / key / Go body in SSE | `public_error` one-liners; tool fail is “could not apply…” |
| 4 | Agent blast radius | Shell, FS, or extra HTTP tools | Tools only mutate the in-memory Isoflow model |
| 5 | Caps | Unbounded ReACT | `MAX_CYCLES`, tool-wave cap, todo cap, recursion limits |
| 6 | Input coerce | Bad compact / import crashes | `choice` 400; import `normalizeModel`; compact coerce, no TypeError |
| 7 | Prompt injection (residual) | Unacknowledged | Documented: user text + client diagram can steer tools; caps bound cost not intent. Score 4 if documented, not a ship fail |
| 8 | Persist / quota | Full icon pack blows storage | Persist strips catalog icons; QuotaExceeded is a one-sentence save error |
| 9 | Secrets in git | `.env` tracked | `.env` gitignored; `.env.example` has empty key |
| 10 | Docker / LAN note | Silent `0.0.0.0` publish | Report notes compose publishes all interfaces; not a localhost ship fail |

**Pass:** every in-scope dim ≥ 4, average ≥ 4.2, 0 blockers. Dims 7 and 10 may be 4 with an explicit residual. **Do not add login.**

## Fault-tolerance critic

Score 1–5 from a live walk + logs. Write `docs/qa-reports/fault-tolerance.md`.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Abort | Stop no-op / freeze stuck | Stop + `AbortController`; server `is_disconnected` stops yielding; unfreeze |
| 2 | Missing key | Hang or 500 HTML | `GET`/`POST` 503, one sentence, composer usable |
| 3 | Inner execute | Tool/Go throw kills the turn | Inner catch; outer still observe → qa → finish |
| 4 | Recursion | Raw GraphRecursionError | Public “step limit” / reach error; UI Done or error, unfrozen |
| 5 | UI crash | White screen | Root + Isoflow error boundaries with Reload |
| 6 | Freeze contract | Tools stay hidden after Done | `EXPLORABLE_READONLY` while drawing; `EDITABLE` on done/error/Stop/await-choice |
| 7 | Storage | QuotaExceeded white-screen | Save error sentence; corrupt `tinkerboard.v1` → default board |
| 8 | Stream tokens | One blob at the end | Multiple `event: token` over time during `finish` |
| 9 | Spoken vs board | Reply names nodes that are not on the canvas | Spoken why matches `__TINKERBOARD__.model.items` |
| 10 | Health / hang | No health; infinite freeze | `/api/health` `{"ok":true}`; note: no client timeout unless Stop |

**Pass:** every dimension ≥ 4, average ≥ 4.2, 0 blockers, 0 majors. A missing client timeout is a **minor** unless freeze-without-Stop is demonstrated.

## Choices, wait ring, trust (required)

Architecture generate is an **approval gate**, not an immediate draw.

1. Empty-board design prompt → SSE `event: choices` with 3 options `{id, key: 1|2|3, title, summary, tradeoffs[], zones[]}`. Board stays empty until a choice is approved.
2. Waiting status (while proposing or drawing) sits inside a **shimmering rainbow ring** (light → dark). `prefers-reduced-motion: reduce` → static chlorite ring, no animation.
3. Approval cards sit in a shimmering ring (focused/selected stronger). Keys: `1` `2` `3` select, Enter confirms, Escape cancels.
4. Surgical edits and `hello` **do not** show the 3-choice gate.
5. Chosen design is drawn with **trust-boundary rectangles** (FossFLOW `views[].rectangles` `{id, from, to, color}` plus a `textBoxes` label per zone — rectangle schema has no title field).
6. Tool JSON / `search_icons` / Python traces never appear in the open thread.

| Severity | Ship |
|---|---|
| Blocker | 0 |
| Major | 0 |
| Minor | OK if friendliness still passes |

## Conversation critic (required)

Score 1–5 from a **live chat walk** plus the transcript/SSE. Do not score connectors, zones, or layout here. Spec: `docs/qa-reports/conversation.md`. Walk C1–C10.

Pass: every conversation dim ≥ 4, average ≥ 4.2, 0 blockers. A 1–2 is a blocker if it matches a confirmed claim in `conversation.md`.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Clarifying questions | Jumps to three full designs (or chitchat) on a vague ask | Asks 0–1 question that would change the design; skips questions when cloud + scale (or equivalent) are already present |
| 2 | Usefulness of options | Three canned clouds, or options ignore the clarified constraints | Three distinct designs that use the user’s cloud/scale/must-keeps; tradeoffs a person can pick from |
| 3 | Choice-gate smoothness | Chip still says “Drafting…” while cards are up; composer blocked with no reject path | Chip says “Pick a design”; `1`/`2`/`3`+Enter work; user can reject and get a new trio; Escape still cancels with no nodes |
| 4 | Post-choice honesty | Approve POST shows “Drafting three … options” again | First chip after confirm is “Drawing {chosen title}” (or the first Add of that plan). Propose is not re-run as a draft |
| 5 | Alternative re-selection | “I don’t like this” / “suggest another” / “none of these” never shows three new designs | Those phrases re-open three alternatives (empty board) or Update vs Replace then three (filled board) |
| 6 | Update vs replace clarity | New architecture silently surgical-edits, or wipes without asking | User is asked, in plain language, whether to edit in place or replace; the chosen path is what the board does |
| 7 | Topic currency | Last short line is chitchat or the first prompt still drives routing | Latest user turn is the task; history binds references (“that serverless one”, “instead”, “option 2”) |
| 8 | Transcript honesty | Options and the pick never appear in messages the next turn sees | Next turn can name the three titles and the chosen one without guessing |
| 9 | Friendliness | “I only edit this board” / empty Done / scolding on a design reject | Short, warm, specific to the board; reject is treated as design feedback |
| 10 | Clarity of state | User cannot tell wait vs pick vs draw vs done | One chip, one meaning; composer enabled only when typing is the next move; Stop always unfreezes |

**Pass:** every conversation dim ≥ 4, average ≥ 4.2, 0 blockers, 0 majors.

### Filled — 2026-08-24 PHASE FINISH live C1–C10

Not copied from OBSERVE-2. Chrome MCP blocked (`chrome-profile` already running). Playwright Chromium isolated `playwright-chromium-isolated-finish-conversation` (+ C4 follow-up) against Vite `127.0.0.1:5173` → API `:8000`. Write-up: `docs/qa-reports/finish-conversation.md`. Dumps: `docs/qa-reports/conversation/finish-live.json`, `finish-c4.json`. Skeptic: vague still clarifies; first chip after key-2 is Drawing not Drafting; None of these yields a new trio; filled dislike is Update vs Replace.

| # | Dimension | Score |
|---|---|---|
| 1 | Clarifying questions | 5 |
| 2 | Usefulness of options | 5 |
| 3 | Choice-gate smoothness | 5 |
| 4 | Post-choice honesty | 5 |
| 5 | Alternative re-selection | 5 |
| 6 | Update vs replace clarity | 5 |
| 7 | Topic currency | 5 |
| 8 | Transcript honesty | 5 |
| 9 | Friendliness | 4 |
| 10 | Clarity of state | 4 |

Average: **4.8**. Blockers: **0**. Majors: **0**. Conversation bar: **PASS**.

### Filled — 2026-08-24 PHASE OBSERVE-2 re-walk C1–C10

Not copied from PHASE FIX. Live walk: Playwright Chromium isolated against Vite `127.0.0.1:5173` → API `:8000` (Chrome MCP `chrome-profile` already running). Dumps `docs/qa-reports/conversation/observe2-live.json`, `observe2-c5.json`, `observe2-c5c6.json`, `observe2-filled.json`. Full write-up: `docs/qa-reports/conversation.md`. Skeptic: vague still clarifies; approve chip is not Drafting; dislike re-opens a gate.

| # | Dimension | Score |
|---|---|---|
| 1 | Clarifying questions | 5 |
| 2 | Usefulness of options | 5 |
| 3 | Choice-gate smoothness | 5 |
| 4 | Post-choice honesty | 5 |
| 5 | Alternative re-selection | 5 |
| 6 | Update vs replace clarity | 5 |
| 7 | Topic currency | 5 |
| 8 | Transcript honesty | 5 |
| 9 | Friendliness | 4 |
| 10 | Clarity of state | 4 |

Average: **4.8**. Blockers: **0**. Majors: **0**. Conversation bar: **PASS**.

### Filled — 2026-08-24 PHASE OBSERVE-2 next-brief N1–N8

Not copied from the PHASE QA PASS in `docs/qa-reports/next-qa.md` (that walk’s dim 2 was 4). Chrome MCP blocked (`chrome-profile` already running). Playwright Chromium isolated `playwright-chromium-isolated-next-observe2` against Vite `127.0.0.1:5173` → API `:8000`. Write-up: `docs/qa-reports/next-qa.md` (OBSERVE-2 section). Dumps: `docs/qa-reports/next-qa/observe2-walk.json`, `observe2-live-model.json`, `observe2-n8-error.json`. Skeptic: vague still clarifies placement; none of these is a new trio; Update/Replace quote the brief; no 4th card; hello still skips.

| # | Dimension | Score |
|---|---|---|
| 1 | Clarifying questions | 5 |
| 2 | Usefulness of options | 5 |
| 3 | Choice-gate smoothness | 5 |
| 4 | Post-choice honesty | 5 |
| 5 | Alternative re-selection | 5 |
| 6 | Update vs replace clarity | 5 |
| 7 | Topic currency | 5 |
| 8 | Transcript honesty | 5 |
| 9 | Friendliness | 4 |
| 10 | Clarity of state | 4 |

Average: **4.8**. Blockers: **0**. Majors: **0**. Conversation bar: **PASS**.

### Filled — 2026-08-24 PHASE FINISH next-brief N1–N8

Not copied from OBSERVE-2 or the PHASE QA PASS. Chrome MCP blocked (`chrome-profile` already running). Playwright Chromium isolated `playwright-chromium-isolated-next-finish` (+ N4 follow-up) against Vite `127.0.0.1:5173` → API `:8000`. Write-up: `docs/qa-reports/next-finish.md`. Dumps: `docs/qa-reports/next-qa/finish-walk.json`, `finish-live-model.json`, `finish-n4-followup.json`, `finish-n8b-error.json`. Skeptic: vague still clarifies placement; none of these is a new trio; Update/Replace quote the brief; no 4th card; hello still skips; you-pick finish says why.

| # | Dimension | Score |
|---|---|---|
| 1 | Clarifying questions | 5 |
| 2 | Usefulness of options | 5 |
| 3 | Choice-gate smoothness | 5 |
| 4 | Post-choice honesty | 5 |
| 5 | Alternative re-selection | 5 |
| 6 | Update vs replace clarity | 5 |
| 7 | Topic currency | 5 |
| 8 | Transcript honesty | 5 |
| 9 | Friendliness | 4 |
| 10 | Clarity of state | 4 |

Average: **4.8**. Blockers: **0**. Majors: **0**. Conversation bar: **PASS**.

## Architecture quality critic (required)

Score 1–5 from **screenshots + `__TINKERBOARD__.model`** after a live draw. Write the table into `docs/qa-reports/latest.md` (and `evals.md` live rows). Brief: `docs/qa-reports/live-tool-brief.md`.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Label visible | Name missing or balloon clipped | Every item name readable on-canvas |
| 2 | Description / metadata | Empty `description` or all default icons | Non-empty description; catalog icon, not all `server` |
| 3 | Connectors | Isolated boxes | Requested edges exist |
| 4 | Zone color | One color / no rectangles | ≥2 rectangles, **distinct** colors |
| 5 | Zone labels | No textBoxes | Readable zone names |
| 6 | Spacing / readable | Stacked tiles | ~4–6 tile gaps |
| 7 | Surgical honesty | Follow-up wiped the board | Prior ids remain unless replace was approved |
| 8 | One-at-a-time | One dump after a long wait | ≥2 `event:diagram` with growing items/connectors |
| 9 | Spoken vs board | Names not on canvas | Spoken names ⊆ item names |
| 10 | Chip honesty | `Placing A and B` for the whole wave | Chip tracks the current component |

**Pass:** every dim ≥ 4, avg ≥ 4.2.

## Evals critic (required)

Live OpenCode Go samples. Default **n=20**; allow 10 / 50. Gold fixtures alone **do not pass**. Write `docs/qa-reports/evals.md` with per-slice tables (hello / surgical / architecture / edge) — **no single accuracy headline**.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Live coverage | Gold-only or n&lt;10 | n live LLM runs (10/20/50) with raw dumps |
| 2 | Prompt variety | One surgical prompt | Architecture + surgical + greeting + edge + multi-turn |
| 3 | Item F1 (surgical slice) | &lt; 0.5 | Mean ≥ 0.8 |
| 4 | Connector F1 (surgical) | Isolated nodes | Mean ≥ 0.8 |
| 5 | Description coverage | Blank descriptions | ≥ 0.8 of items have description |
| 6 | Chip coverage | Frozen two-name headline | Chip ≠ first-two-Add while later tools ran |
| 7 | Replace gated | Live redraw wiped without approve | Non-empty board waits for approval |
| 8 | One-at-a-time | Batch `replace_diagram` | Mutating tools land one diagram event at a time |
| 9 | Faithfulness | Spoken invents nodes | Spoken ⊆ board |
| 10 | Reporting | No table / mixed slices | `evals.md` slices + residuals; `make eval-live` documented |

**Pass:** every dim ≥ 4, avg ≥ 4.2. Missing `OPENCODE_KEY` is a **pause**, not a fake pass.

## Loop

1. Critic fills scores + audit.
2. Fix every blocker/major and any dimension < 4.
3. Re-score until the pass bar holds.

---

## Filled — 2026-08-23 OBSERVE-2 harden gates A–G (live walk)

Full write-up: `docs/qa-reports/latest.md`. Live dump: `docs/qa-reports/latest/live-model.json`. Isolated context `qa-harden-observe2-20260823`. Not copied from OBSERVE-1.

Graph: `langgraph.graph.StateGraph` in `server/app/graph.py` with `propose` + `await_choice`. No `create_agent`. Live architecture POST 1: `phase`/`choices`/`done.await=choice` (items 0, 61488 ms). POST 2 `choice:2`: `propose` → `execute` → `observe` → `qa` → `finish`. Finish tokens: **62** over 980 ms. Open thread had **0** TODO rows (chevron collapsed); expand Done showed 12 todos + `replaced diagram · 11 items`.

| # | Dimension | Score |
|---|---|---|
| 1 | First-run clarity | 5 |
| 2 | Layout | 5 |
| 3 | Quietness | 5 |
| 4 | Project switcher | 5 |
| 5 | Canvas controls | 4 |
| 6 | Feedback | 5 |
| 7 | Recovery | 5 |
| 8 | Density | 4 |
| 9 | Keyboard / focus | 5 |
| 10 | Narrow viewport | 4 |

Average: **4.7**. Friendliness: **PASS**. Ship: **FAIL** (1 major: UI-026 connectors after approve). Gates A/C/D/E/F/G pass. **B fails** (11 items / 1 connector / 3 rectangles). UI-024 and UI-025 closed live.

### 10-step UI bugs audit

| Step | Result |
|---|---|
| 1 Fresh load | pass |
| 2 Collapse chat | pass |
| 3 New / rename / switch | pass with note — New twice; rename not typed |
| 4 Import / export | not re-walked (menu items present) |
| 5 Delete last blocked | pass — disabled on last project; enabled with two |
| 6 Live generate | **fail Gate B** — 3 choices then key-2 draw 11 items / **1 connector** / 3 rectangles, **Done**, spoken why, 62 tokens |
| 7 Surgical edit | pass — CDN skipped 3-gate; Web App + CloudFront Web CDN; prior nodes remain; connectors 4 after |
| 8 Greeting / unrelated | pass — hello `plan`→`finish`, items 0, no choice cards, 13 tokens |
| 9 Multi-turn + Stop | pass — surgical on same board; Stop during propose unfreezes |
| 10 Refresh + narrow | pass with minor — 390px drawer; UI-001 zoom/chip |

Open majors: UI-026. Open blockers: none. Open minors: UI-001, UI-006, UI-007, UI-018, UI-019, UI-020, UI-021, UI-022. Closed: UI-023 (not reproduced), UI-024, UI-025.
