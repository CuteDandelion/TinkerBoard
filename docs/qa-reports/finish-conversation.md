# TinkerBoard — PHASE FINISH (conversation critic)

Date: 2026-08-24  
Source: **new** Playwright Chromium isolated walk `playwright-chromium-isolated-finish-conversation` plus C4 follow-up `playwright-chromium-isolated-finish-c4`. Not a copy of OBSERVE-2 scores.  
Spec: `docs/qa-reports/conversation.md` (five confirmed claims, routing table, proposed flow, C1–C10).  
Locked brief: `docs/qa-reports/conversation-brief.md`  
Sheet: `docs/qa-critic.md` conversation critic  

Chrome MCP `list_pages` / `new_page` blocked (`chrome-profile` already running). UI walk: Playwright Chromium **isolated context**, viewport 1280×800, against Vite `http://127.0.0.1:5173/` proxying `/api` to `http://127.0.0.1:8000`.  

Health: `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**.  

Dumps: `docs/qa-reports/conversation/finish-live.json`, `finish-c4.json`.  
Screenshots: `docs/qa-reports/conversation/finish-c1-payments.png` … `finish-c10-escape.png`.  

Every intercepted `POST /api/chat/stream` had `requestHasKey: false` (n=30 on the main dump; C4 reject POST body keys `messages`+`diagram`+`options`). Chat column `--chat-width: 300px`. FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`. Graph is `StateGraph`; tests ban `create_agent` / `create_react_agent`.

**Verdict: PASS** the conversation bar. Every dim ≥ 4, average **4.8**, **0 blockers**, **0 majors**. C1–C5 have live screenshots + SSE. C6–C10 also walked. Do not inflate: dims 9 and 10 stay **4** (faint assistant copy, stacked Stopped rows, cards overflow the 300px pane).

---

## Pass bar

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Conversation | **4** | **4.8** | **0** | **0** | **PASS** |

Original claims in `conversation.md` (no clarify, dislike as chitchat, Drafting after approve, no Update vs Replace) are **not reproduced** on this walk.

---

## C1–C10 live gates

Fresh empty project except where noted (C1→C10 hello→C9 reused one context after `localStorage.clear`+reload failed to wipe the C1 thread; C5–C8 used a surgical filled seed).

| Gate | Result |
|---|---|
| **C1** Vague `design a payments API` | **PASS.** SSE `clarify` / **Asking one question**. Spoken “Which cloud should this run on — AWS, GCP, or Azure?”. `choices []`, items **0**, composer **enabled**, no 3 cards (`finish-c1-payments.png`). Residual: spoken line is very light on the pane. |
| **C2** Photo-sharing AWS 50k | **PASS.** SSE `propose` **Drafting three AWS designs** then **Pick a design** (~70s). Cards: **Serverless on AWS** / **Containers on ECS** / **Kubernetes on EKS**. Tradeoffs + Public edge · App · Data. Chip **Pick a design**, items **0**, composer enabled, **None of these** (`finish-c2-pick-a-design.png`). Parallel trio on a second context: Serverless photo sharing / Container microservices on ECS / Amplify plus AppSync rapid launch (`finish-c2b-pick-a-design.png`). |
| **C3** Key `2` then Enter | **PASS.** Transcript `Use option 2: Container microservices on ECS`. Approve POST `{ choice: 2, options: 3 }` titles echoed. First SSE phase on that POST **Drawing Container microservices on ECS** (not Drafting). First UI chip **Drawing Container microservices on ECS**, then **Adding CloudFront** (`finish-c3-drawing.png`). `running` true, items **0**, `EXPLORABLE_READONLY`. Later 5 items (CloudFront, S3, ALB, ECS Fargate, RDS PostgreSQL), chip **Done**, tools restored (`finish-c3-done.png`). |
| **C4** None of these | **PASS** (follow-up dump). Prior trio Serverless on AWS / Containers on ECS / Kubernetes on EKS. Reject POST `none of these` + echoed `options`. New cards **AWS Amplify Full-Stack Photo App** / **Event-Driven Serverless Microservices** / **Managed EC2 Auto-Scaling Tier**. `titlesChanged: true`, items **0**, chip **Pick a design**, None of these still present (`finish-c4-none-of-these.png`, `finish-c4.json`). First C4 screenshot only caught **Drafting three AWS designs** mid-reject — not used as pass evidence. |
| **C5** After draw, dislike | **PASS** on a filled surgical board (Web App / API / Postgres). “I don't like this, show me other architectures” → cards **Update this board** / **Replace with a new design**, phase **Keep this board or replace it?**, no None of these, ids unchanged, not “I only edit this architecture board” (`finish-c5-dislike.png`). C5 on the C3 ECS board was **not** captured: walker `mouse.click(640,400)` left an Isoflow **Add Node** menu that ate the composer click. |
| **C6** Surgical CDN | **PASS.** Filled “Add a CDN in front of the web app.” did **not** open 3 architecture cards. Prior Web App / API / Postgres ids **remained**; **CloudFront CDN** added (4 items). Chip **Connect CloudFront CDN to Web App**. `openedThree: false` (`finish-c6-cdn.png`). |
| **C7** `the serverless one instead` | **PASS.** Filled board: Update vs Replace in **271ms**, does not silently draw Lambda. POST last user line is the serverless phrase. Prior ids stayed (`finish-c7-serverless.png`). |
| **C8** `actually this should be on Azure` | **PASS.** Latest topic wins. Same 2 replace cards; **no** extra Azure box (`extraAzureBox: false`). Names still Web App / API / Postgres / CloudFront CDN (`finish-c8-azure.png`). |
| **C9** Empty items `Now add a CDN…` | **PASS (routing).** Same chat as C1+hello (items still 0). `plan` **Drafting board edits** → Adding CloudFront CDN → **Connect CloudFront CDN to Web App**. 0 choices; snapshot items **1** (CloudFront CDN). Not 3 architecture cards (`finish-c9-now-cdn.png`). |
| **C10** hello + Escape at cards | **PASS.** Hello POST `plan` → spoken “Hello! I’m here to help design architectures on this board.”, items **0**, no cards (`finish-c10-hello.png`; thread still showed C1 because the shared context did not wipe). Escape on the C4 new trio → **Stopped**, items **0**, Select/Pan/Add restored, composer enabled (`finish-c10-escape.png`). |

---

## Conversation scores (1–5)

Score from this walk’s screenshots + SSE, not from OBSERVE-2.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Clarifying questions | 5 | C1: one cloud question, 0 cards, items 0. C2 headline (AWS + 50k + photo-sharing) skipped clarify and opened 3 cards. Vague still clarifies. | PASS |
| 2 | Usefulness of options | 5 | C2 three distinct **AWS** designs with tradeoffs + zones. C4 replacement trio is a different shape (Amplify / event-driven / EC2 ASG), not a reshuffle of titles. | PASS |
| 3 | Choice-gate smoothness | 5 | Chip **Pick a design** once cards are up (not Drafting). Composer enabled. **None of these** yields a new trio. Keys `2`+Enter confirm. Escape/Stop cancels with 0 nodes. | PASS |
| 4 | Post-choice honesty | 5 | Approve POST first phase **Drawing Container microservices on ECS**, then **Adding CloudFront**. No `Drafting three…` as the first chip after confirm. Options echoed with todos so propose is not re-drafted. | PASS |
| 5 | Alternative re-selection | 5 | Empty-board **None of these** → 3 new cards, items 0. Filled “I don't like this, show me other architectures” → Update vs Replace, not chitchat. | PASS |
| 6 | Update vs replace clarity | 5 | C5/C7/C8: titles **Update this board** / **Replace with a new design**, phase **Keep this board or replace it?**, no None of these, board names unchanged until a replace design is picked. Composer enabled. | PASS |
| 7 | Topic currency | 5 | C9 “Now add…” is surgical, not 3 cards. C7 “the serverless one instead” and C8 Azure are the latest turn (replace gate), not a leftover AWS propose and not a random extra box. | PASS |
| 8 | Transcript honesty | 5 | Assistant listings `Pick a design:` + three titles persist. Approve appends `Use option 2: Container microservices on ECS`. Reject POST sends `none of these` plus prior `options`. C7/C8 POSTs still see those lines. | PASS |
| 9 | Friendliness | 4 | Clarify / hello / dislike never say “I only edit this architecture board”. C3 spoken names CloudFront / S3 / ALB / ECS Fargate / RDS and a why. Residual: C1/hello assistant copy is very light; C3 hedges “the board is still incomplete for a true microservices split”; leftover **Stopped** rows sit above later turns. Not a 5. | PASS |
| 10 | Clarity of state | 4 | Drafting only while proposing; cards **Pick a design** / **Keep this board or replace it?**; confirm **Drawing {title}** / **Adding CloudFront**; Done / Stopped. Composer enabled at gates. Drawing freezes edit tools (`EXPLORABLE_READONLY`); Done/Stop/await restore `EDITABLE`. Residual: C5/C7 screenshots keep leftover **Stopped** rows above the live chip; 3 cards overflow the 300px pane so card 1 is off-screen; C9 still connecting at the snapshot. | PASS |

Average: **4.8** (48 / 10). Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

---

## Residuals (not ship fails)

| Id | Severity | Note |
|---|---|---|
| CONV-FINISH-1 | Minor | Assistant / Stopped text is very light (C1, C10 hello, C10 Stopped). Clarify is easy to miss at a glance even though the dump has the sentence. |
| CONV-FINISH-2 | Minor | Stopped status rows stack and stay in the thread above the next live chip (C5, C6, C7). Same class of leftover as OBSERVE-2 C5. |
| CONV-FINISH-3 | Minor | Three design cards overflow the 300px chat; C2/C4 screenshots show only the lower cards. Dump still has all three titles. |
| CONV-FINISH-4 | Walk | C5 after the ECS draw was blocked by an Isoflow **Add Node / Add Rectangle** popover from the walker’s canvas click. Product C5 is evidenced on the surgical filled board instead. |

---

## Hard rules (this walk)

- Chat left **300px**.
- `EXPLORABLE_READONLY` while drawing (C3); `EDITABLE` on Done / Stop / await-choice / clarify.
- SSE choices include options; second POST sent `choice` + `options`.
- Wipe only after replace **and** a design pick — not observed as a silent wipe.
- OpenCode key never in HTML or chat POST bodies.
