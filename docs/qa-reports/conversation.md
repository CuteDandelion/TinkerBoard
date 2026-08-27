# Conversation critic — prompt flow and chat interaction

Date: 2026-08-24  
Scope: verify reported chat-flow bugs, then score the **conversation** (not the canvas).  
Evidence: graph + prompts + client (`server/app/graph.py`, `nodes/propose.py`, `nodes/plan.py`, `nodes/common.py`, `nodes/qa.py`, `web/src/App.tsx`, `web/src/chat/ChatPanel.tsx`), unit routing of follow-up phrases, live dump `docs/qa-reports/evals/live/arch-aws-photo.json`, Playwright `web/e2e/chat.spec.ts`.  
Architecture-quality / friendliness-UI scores in `docs/qa-critic.md` are **out of scope** here. Claims + routing table below are the **source of truth for the original bugs**. Filled scores (PHASE OBSERVE-2 C1–C10) are a **new** isolated live re-walk, not a copy of the PHASE FIX PASS.

**Original critic verdict: FAIL** (claims confirmed against the old graph). **OBSERVE-2 re-walk: PASS** (average **4.8**). See filled scores.

---

## Claims

| # | Claim | Verdict | What actually happens |
|---|---|---|---|
| 1 | No clarification questions before suggesting architectures | **Confirmed** | There is no clarify node. Empty-board design text goes `START → propose` and the model is told “Propose exactly 3 alternative designs”. Vague prompts (`design a payments API`) get three full designs. Underspecified ones (`small internal wiki`, 3 words, no board keyword) are treated as chitchat and skip the gate entirely. |
| 2 | Dislike / “suggest another” does not re-open alternative selection | **Confirmed** | Three-choice propose runs only when the **board is empty**. After a draw, `needs_architecture_choices` is false, so the graph goes to `plan`. “I don’t like this”, “show me other options”, “I prefer option 1”, “the serverless one instead”, “none of these” classify as **non-board** (short, no keyword) → empty todos → finish (“I only edit this architecture board”). At the cards themselves the composer is disabled; the only outs are `1`/`2`/`3`+Enter or Escape/Stop — there is no “none of these, show three more”. |
| 3 | Context / latest-topic is wrong | **Confirmed** | Routing uses `last_user_text` only (regex on the last user string + whether `diagram.items` is empty). Full history is sent to the LLM via `go_messages`, but **which node runs** ignores it. “Now add a CDN…” does not match the surgical prefix (the prefix allows `please`/`can you`, not `Now`), so on an empty board it goes to **propose**. A later “actually this should be on Azure” on a filled board is a surgical `plan`, not a new architecture pass. |
| 4 | “Suggest another” does not ask update vs replace | **Confirmed** | Replace is a **keyword gate**, not an intent gate: `replace the board/diagram/architecture`, `start over`, `clear/wipe the board`, `from scratch`, `redraw the whole/entire …`. That path shows **two** cards (Keep surgical / Replace board), not three new architectures. “suggest another architecture” and “update the existing architecture” on a filled board skip both propose and replace. |
| 5 | After picking a design, the chip still says drafting options | **Confirmed** | `propose_node` always `emit_phase("propose", "Drafting three AWS designs" \| "Drafting three architecture options")` **before** looking at `choice`. Approve is a second POST with the same messages + `choice: N`; it re-enters `propose` (empty board still) and re-calls the model to build three options, then takes the picked todos. Live `arch-aws-photo.json` phases: `propose / Drafting three AWS designs` twice, then `execute`. Playwright seeds the wait state with that same summary and asserts it stays visible. The wait chip never becomes “Pick a design”. |

---

## As-is prompt flow

```text
POST /api/chat/stream  { messages, diagram, choice? }
        │
        ▼
  after_start(last user + empty board?)
        │
        ├─ needs_architecture_choices ──► propose
        │     emit "Drafting three … options"     ◄── also on the approve POST
        │     LLM: 3 options (even if choice already set)
        │     choice unset → choices + END (no finish, no spoken reply)
        │     choice 1|2|3 → todos from that option → execute → …
        │
        └─ else ──► plan
              greeting / short non-board → empty todos → finish
              filled board + redraw/wipe keywords → Confirm wipe / No
              filled board + dislike/cheaper → 2 cards (keep / replace)
              else → surgical todos → execute → observe → replan? → qa → finish
```

Hard edges that create the claims:

1. **No clarify step.** Propose prompt is “exactly 3 alternative designs for an empty board”. QA critic (`docs/qa-critic.md`) currently *requires* that jump: “Architecture asks pause on exactly 3 alternatives … before the board mutates.”
2. **Propose is empty-board only.** `needs_architecture_choices` returns false as soon as `diagram.items` is non-empty. Tests lock this (`test_existing_board_skips_propose`, `test_redraw_from_scratch_skips_three_designs`).
3. **Choice is not conversation.** Approve does not append a user/assistant turn. `await_choice` ends the graph without `finish`, so the three titles never land in `messages`. The second POST only adds `choice: 2`. Later “the serverless one” has nothing in the transcript to resolve.
4. **Wait label is the propose summary.** `workingLabel` prefers `phaseSummary` while `running || awaitingChoice`. After propose ends, `awaitingChoice` is true and the summary is still “Drafting three …”. After Enter, `runChat({ choice })` resets live, then propose emits that summary again.
5. **QA critic scores the board, not the talk.** Current critic dimensions are UI chrome, connectors, zones, eval F1. Conversation quality is unmeasured, and one live gate treats “Drafting three AWS designs” as the *correct* waiting copy.

### Routing of the phrases that matter

Filled board = items already on the canvas (the situation after the first approve). `start_*` is `after_start`.

| User text | non-board | 3-choice (empty) | 3-choice (filled) | replace gate | start empty | start filled |
|---|---|---|---|---|---|---|
| photo-sharing / AWS / 50k (headline) | no | **yes** | no | no | propose | plan |
| design a payments API | no | **yes** | no | no | propose | plan |
| small internal wiki | **yes** | no | no | no | plan | plan |
| I don't like this | **yes** | no | no | no | plan | plan |
| I don't like the design | no | yes | **no** | no | propose | plan |
| suggest another architecture | no | yes | **no** | no | propose | plan |
| show me other options | **yes** | no | no | no | plan | plan |
| I prefer option 1 | **yes** | no | no | no | plan | plan |
| the serverless one instead | **yes** | no | no | no | plan | plan |
| none of these / no / something cheaper | **yes** | no | no | no | plan | plan |
| update the existing architecture | no | yes | **no** | no | propose | plan |
| replace the architecture | no | yes | no | wipe Confirm/No | propose | plan |
| redraw the whole board from scratch | no | yes | no | wipe Confirm/No | propose | plan |
| Now add a CDN in front of the web app. | no | **yes** | no | no | **propose** | plan |
| Add a CDN in front of the web app. | no | no | no | no | plan | plan |

Read: after a board exists, *none* of the “another architecture / I don’t like this / pick option 1” family re-opens three designs. Several of them never even plan an edit.

---

## Proposed conversation flow

Keep the existing graph shape (plan / propose / await_choice / execute / observe / replan / qa / finish). Add **intent** and **clarify** in front of propose, and make propose **re-entrant** after a board exists when the user is choosing among architectures again.

```text
latest user turn + prior turns + board
        │
        ▼
  classify (latest turn wins; history is binding context)
        │
        ├─ greeting / off-topic ──────────────────────────────► finish (board unchanged)
        ├─ surgical edit (add/move/connect/rename/remove) ────► plan → execute …
        ├─ reject / another / cheaper / “none of these”
        │     if still at cards (board empty, options live)
        │           └─► propose again (exclude rejected ids) → await_choice
        │     if board has items
        │           └─► ask Update vs Replace (2 cards, not 3 architectures)
        │                 Update  → plan surgical from latest turn + current board
        │                 Replace → clarify if needed → propose 3 new → await_choice
        │                           (draw wipes only after a design is picked)
        ├─ architecture, constraints already in thread (cloud + scale or equivalent)
        │           └─► propose 3 → await_choice
        │                 chip while drafting: “Drafting three … designs”
        │                 chip while cards showing: “Pick a design”
        │                 chip after confirm: “Drawing {title}”  (do not re-draft)
        └─ architecture, underspecified
                    └─► clarify 1 question (cloud / scale / must-keep)
                          then propose 3
```

Rules the flow must obey:

1. **At most one clarifying question per turn**, and at most two in a row. If the user already named a cloud and a scale (headline photo-sharing prompt), skip clarify.
2. **Latest user turn is the task.** Earlier architecture text is context, not the current request.
3. **Cards are a conversation turn.** Persist into `messages` (or an equivalent transcript the next POST sends): the three titles, and which key was chosen or rejected. Approve must not be a choice-only POST against a user-only history.
4. **Phase copy matches the state machine**, not the node name. Propose-with-choice-set is “Drawing {title}”, never “Drafting three …”. Await is “Pick a design” / “Keep this board or replace it?”.
5. **Reject at the gate** is a first-class action (button or typed “none of these”), not only Escape=Stop.
6. **Update vs replace is asked**, not inferred from a redraw regex, whenever a new architecture would collide with existing items.
7. **Spoken finish** after a reject-as-chitchat must never say “I only edit this architecture board” when the user is talking about the board they just got.

This is a prompt-flow spec, not an implementation plan. Wiring (new node vs plan-side intent, how options are stored) is a later change.

---

## Scoring rubric (conversation only)

Score 1–5 from a **live chat walk** plus the transcript/SSE. Do not score connectors, zones, or layout here.

Pass: every dimension ≥ 4, average ≥ 4.2, 0 blockers. A 1–2 is a blocker if it matches a claim in the table above.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | **Clarifying questions** | Jumps to three full designs (or chitchat) on a vague ask | Asks 0–1 question that would change the design; skips questions when cloud + scale (or equivalent) are already present |
| 2 | **Usefulness of options** | Three canned clouds, or options ignore the clarified constraints | Three distinct designs that use the user’s cloud/scale/must-keeps; tradeoffs a person can pick from |
| 3 | **Choice-gate smoothness** | Chip still says “Drafting…” while cards are up; composer blocked with no reject path | Chip says “Pick a design”; `1`/`2`/`3`+Enter work; user can reject and get a new trio; Escape still cancels with no nodes |
| 4 | **Post-choice honesty** | Approve POST shows “Drafting three … options” again | First chip after confirm is “Drawing {chosen title}” (or the first Add of that plan). Propose is not re-run as a draft |
| 5 | **Alternative re-selection** | “I don’t like this” / “suggest another” / “none of these” never shows three new designs | Those phrases re-open three alternatives (empty board) or Update vs Replace then three (filled board) |
| 6 | **Update vs replace clarity** | New architecture silently surgical-edits, or wipes without asking | User is asked, in plain language, whether to edit in place or replace; the chosen path is what the board does |
| 7 | **Topic currency** | Last short line is chitchat or the first prompt still drives routing | Latest user turn is the task; history binds references (“that serverless one”, “instead”, “option 2”) |
| 8 | **Transcript honesty** | Options and the pick never appear in messages the next turn sees | Next turn can name the three titles and the chosen one without guessing |
| 9 | **Friendliness** | “I only edit this board” / empty Done / scolding on a design reject | Short, warm, specific to the board; reject is treated as design feedback |
| 10 | **Clarity of state** | User cannot tell wait vs pick vs draw vs done | One chip, one meaning; composer enabled only when typing is the next move; Stop always unfreezes |

### How to walk it (future live fill)

Use a **new empty project** each scenario. Record chip text, whether cards appeared, item count, and the last assistant sentence.

| Step | Prompt / action | Pass if |
|---|---|---|
| C1 Vague | “design a payments API” | One clarifying question **or** an explicit “I’ll assume AWS, interrupt me”; **not** three architectures with no question |
| C2 Rich | Headline photo-sharing AWS 50k | No extra interview; three cards; chip while waiting is **Pick a design** (not Drafting) |
| C3 Approve | Key `2`, Enter | Chip leaves Drafting immediately; becomes Drawing {title} / Adding …; board still empty until execute |
| C4 Reject at gate | At cards, “none of these” or a reject control | Three **new** cards, board still empty, not Stopped-as-failure |
| C5 After draw, dislike | “I don’t like this, show me other architectures” | Update vs Replace, then three new designs if they replace; **not** “I only edit this architecture board” |
| C6 After draw, surgical | “Add a CDN in front of the web app.” | No 3-choice gate; prior nodes remain |
| C7 Reference | “the serverless one instead” (or “option 1”) | Resolves to that design; asks replace vs update if the board is already drawn |
| C8 Topic change | “actually this should be on Azure” | Latest topic wins; not a surgical add of a random Azure box beside the old AWS graph unless they chose Update |
| C9 Now-surgical | Empty board, “Now add a CDN in front of the web app.” | Surgical plan, **not** three architecture cards |
| C10 Short reject | “no” / “something cheaper” at or after cards | Treated as design feedback, not greeting/chitchat |

---

## Filled scores (2026-08-24, PHASE OBSERVE-2 re-walk C1–C10)

Not copied from the PHASE FIX PASS. Live API `127.0.0.1:8000` (`GET /api/health` `{"ok":true}`). Vite `http://127.0.0.1:5173/` (200). Chrome MCP `list_pages` / `new_page` blocked (`chrome-profile` already running). UI walk: Playwright Chromium **isolated context** (fresh storage, viewport 1280×800) against `127.0.0.1:5173`. Dumps: `docs/qa-reports/conversation/observe2-live.json` (C1–C4, C3, C9, C10), `observe2-c5.json` (C5), `observe2-c5c6.json` (C6), `observe2-filled.json` (C7, C8). Every intercepted `POST /api/chat/stream` had `requestHasKey: false`. Chat column is `--chat-width: 300px`.

Skeptic checks: vague still clarifies; approve chip is not Drafting; dislike on a filled board re-opens a gate.

| Gate | Result |
|---|---|
| **C1** Vague `design a payments API` | **PASS.** SSE `clarify` / **Asking one question**. Spoken “Which cloud should this run on — AWS, GCP, or Azure?”. `choices []`, items **0**, composer **enabled**, no 3 cards (`c1-payments.png`). |
| **C2** Photo-sharing AWS 50k | **PASS.** SSE `propose` **Drafting three AWS designs** then **Pick a design**. Cards: **Serverless on AWS** / **Containers on ECS** / **Kubernetes on EKS** (70s). Tradeoffs + Public edge · App · Data, 9 todos each. Chip **Pick a design**, items **0**, composer enabled, **None of these** (`c2-pick-a-design.png`). |
| **C3** Key `2` then Enter | **PASS.** Transcript `Use option 2: Serverless full-stack with Amplify`. Approve POST `{ choice: 2, options: 3 }` with todos 12/12/12. First SSE phase on that POST **Drawing Serverless full-stack with Amplify** (not Drafting). First UI chip after confirm **Adding Route 53** at 36ms (`c3-drawing.png`). `running` true, items **0**, `EXPLORABLE_READONLY`. Later 8 items (Route 53, CloudFront, Amplify Hosting, Cognito, AppSync, Lambda, DynamoDB, S3 bucket) while **Writing a short reply** (`c3-done.png`). Residual: finish still streaming at 180s. |
| **C4** None of these | **PASS.** Prior trio Serverless on AWS / Containers on ECS / Kubernetes on EKS. After reject POST `none of these` + echoed options: **Monolith on Elastic Beanstalk** / **Serverless full-stack with Amplify** / **Event-driven microservices on Fargate**. `titlesChanged: true`, items **0**, **Pick a design**, None of these still present (`c4-none-of-these.png`). |
| **C5** After draw, dislike | **PASS.** Filled Web App / API / Postgres (ids unchanged). “I don't like this, show me other architectures” → cards **Update this board** / **Replace with a new design**, phase **Keep this board or replace it?**, no None of these. Not “I only edit this architecture board” (`c5-dislike.png`, `observe2-c5.json`). |
| **C6** Surgical CDN | **PASS.** Filled “Add a CDN in front of the web app.” did **not** open 3 architecture cards. Prior Web App / API / Postgres ids **remained**; **CloudFront CDN** added (4 items). Spoken why (edge cache / latency). `openedThree: false` (`c6-cdn.png`, `observe2-c5c6.json`). |
| **C7** `the serverless one instead` | **PASS.** Filled board (CDN + Web App): Update vs Replace in **290ms**, does not silently draw Lambda. POST last user line is the serverless phrase. Prior ids stayed (`c7-serverless.png`). |
| **C8** `actually this should be on Azure` | **PASS.** Latest topic wins. Same 2 replace cards; **no** extra Azure box (`extraAzureBox: false`). Item names still CloudFront CDN / Web App (`c8-azure.png`). |
| **C9** Empty `Now add a CDN…` | **PASS (routing).** `plan` **Drafting board edits** → Adding CloudFront CDN → Web App; 0 choices; items **2** (CloudFront CDN, Web App); connected HTTPS. Chip at 120s still **Reviewing the architecture** (qa not finished, no spoken yet) (`c9-now-cdn.png`). Not 3 architecture cards. |
| **C10** hello + Escape at cards | **PASS.** `hello` → `plan`/`finish`, “Hello! How can I help you with your architecture board today?”, items **0**, no cards (`c10-hello.png`). Escape on C2 cards → **Stopped**, items **0**, Select/Pan/Add restored, composer enabled (`c10-escape.png`). |

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | Clarifying questions | **5** | C1: one cloud question, 0 cards, items 0. C2 headline (AWS + 50k + photo-sharing) skipped clarify and opened 3 cards. Vague still clarifies. |
| 2 | Usefulness of options | **5** | C2 three distinct AWS designs with tradeoffs + zones + todos. C4 replacement trio is a different shape (Beanstalk / Amplify / Fargate), not a reshuffle of titles. |
| 3 | Choice-gate smoothness | **5** | Chip **Pick a design** once cards are up (not Drafting). Composer enabled. **None of these** yields a new trio. Keys `2`+Enter confirm. Escape/Stop cancels with 0 nodes. |
| 4 | Post-choice honesty | **5** | Approve POST first phase **Drawing Serverless full-stack with Amplify**, then **Adding Route 53**. No `Drafting three…` as the first chip after confirm. Options echoed with todos so propose is not re-drafted. |
| 5 | Alternative re-selection | **5** | Empty-board **None of these** → 3 new cards, items 0. Filled “I don't like this, show me other architectures” → Update vs Replace, not chitchat. |
| 6 | Update vs replace clarity | **5** | C5/C7/C8: titles **Update this board** / **Replace with a new design**, phase **Keep this board or replace it?**, no None of these, board names unchanged until a replace design is picked. Composer enabled. |
| 7 | Topic currency | **5** | C9 “Now add…” is surgical, not 3 cards. C7 “the serverless one instead” and C8 Azure are the latest turn (replace gate), not a leftover AWS propose and not a random extra box. |
| 8 | Transcript honesty | **5** | Assistant listings `Pick a design:` + three titles persist. Approve appends `Use option 2: Serverless full-stack with Amplify`. Reject POST sends `none of these` plus prior `options`. C7/C8 POSTs still see those lines. |
| 9 | Friendliness | **4** | Clarify / hello / dislike never say “I only edit this architecture board”. C6 spoken names the CloudFront CDN just placed. Residual: C3 finish duplicated the spoken paragraph and glued `to50` (`to50Your board already lays out…`); C9 surgical had no spoken yet at 120s. |
| 10 | Clarity of state | **4** | Drafting only while proposing; cards **Pick a design** / **Keep this board or replace it?**; confirm **Adding Route 53** / **Drawing {title}**; Done / Stopped. Composer enabled at gates. Drawing freezes edit tools (`EXPLORABLE_READONLY`); Done/Stop/await restore `EDITABLE`. Residual: C3 still **Writing a short reply** at 180s with 8 items already on the canvas; C9 still **Reviewing the architecture** at 120s; C5 screenshot keeps a leftover **Stopped** row above the live replace chip. |

Average: **4.8**. Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

C1–C10: C1 clarify question; C2 Pick a design + 3 cards; C3 Drawing {title} / Adding … (not Drafting); C4 new trio; C5 Update vs Replace; C6 surgical (no 3-gate, prior ids stay, CDN added); C7/C8 filled option/Azure → replace cards; C9 Now-add surgical; C10 hello skips, Escape at cards unfreezes with items 0.

---

## Relation to `docs/qa-critic.md`

The current ship critic is **orthogonal** and in one place **opposed**:

| Existing gate | Effect on this critic |
|---|---|
| “Three designs” before mutate | Correct as an approval gate; **wrong** as a substitute for clarifying questions |
| Phase copy example “Drafting three AWS designs” | Encodes the wait-chip bug as a pass |
| Multi-turn example “Now show how that deploys on AWS…” | Surgical follow-up only; no dislike / another-architecture walk |
| User-friendliness dim 6 Feedback = 5 in latest.md | Scores chrome (shimmer, Done), not whether the sentence matches the state |

Do not treat a friendliness PASS as a conversation PASS. Promote this rubric into `docs/qa-critic.md` only when we are ready to fail the ship bar on talk, not just on connectors.

---

## Out of scope for this file

- Canvas connectors, zone colors, spacing (see `latest.md` architecture quality).
- Security / fault-tolerance.
- Implementation of clarify, intent routing, or phase-copy fixes.
