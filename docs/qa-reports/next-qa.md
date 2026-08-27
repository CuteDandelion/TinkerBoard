# TinkerBoard — PHASE QA (next-brief live walk)

Date: 2026-08-24  
Phase: **QA only.** No product patches. Not a copy of `finish-conversation.md` / OBSERVE-2 scores.  
Locked brief: `docs/qa-reports/next-brief.md`  
Sheet: `docs/qa-critic.md` (conversation C1–C10 + friendliness)

Chrome MCP `list_pages` / `new_page` blocked (`chrome-profile` already running). UI walk: Playwright Chromium **isolated context** `playwright-chromium-isolated-next-qa`, viewport 1280×800 then 390×800, against Vite `http://127.0.0.1:5173/` proxying `/api` to `http://127.0.0.1:8000`.

Health (this phase, before the walk): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; `GET http://127.0.0.1:5173/api/health` → **200**.

Dumps: `docs/qa-reports/next-qa/live-model.json` (`__TINKERBOARD__` after N5 key-2 draw), `docs/qa-reports/next-qa/walk.json`.  
Screenshots: `docs/qa-reports/next-qa/*.png`.

Walk window: `2026-08-24T20:40:36Z` → `20:56:09Z` (~16 min). 16 intercepted `POST /api/chat/stream`. Every POST `requestHasKey: false`. Body keys only `messages` / `diagram` / `choice` / `options` / `brief`. `iconsInDiagram: 0`. Chat `--chat-width: 300px`. FossFLOW Isoflow only.

**Verdict: PASS** conversation + friendliness bars. Every scored dim ≥ 4, conversation avg **4.7**, friendliness avg **4.6**, **0 blockers**, **0 majors**. Do not treat this as a copy of the prior 4.8 conversation PASS — placement class, brief persist, you-pick, and Update/Replace quoting the brief were evidenced on **this** walk.

---

## Pass bar

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Conversation | **4** | **4.7** | **0** | **0** | **PASS** |
| Friendliness | **4** | **4.6** | **0** | **0** | **PASS** |

Architecture quality was not the headline critic this phase. N5 draw still: **4** items, **3** connectors, **3** distinct-color rectangles, labeled Public edge / App / Data. Spoken names ⊆ board.

---

## Live gates N1–N8

Fresh empty project unless noted.

| Gate | Result |
|---|---|
| **N1** Vague `design a payments API` | **PASS.** SSE `clarify` / Asking one question. Spoken “Which cloud should this run on — AWS, GCP, Azure, **on-prem, or no preference?**”. `choices []`, items **0**, no 3 cards, composer enabled (`n1-c1-payments.png`). Not the old AWS/GCP/Azure-only line. |
| **N2** `I don't want a cloud — on-prem` | **PASS.** Chip **Drafting three on-prem designs** then **Pick a design**. Cards: **Single-VM monolith** / **HA pair with active-passive DB** / **On-prem Kubernetes cluster**. Summaries are NGINX+Postgres / HAProxy / self-managed k8s — **not** ECS/EKS/Lambda. `cardCount` **3**. **None of these** present. No 4th on-prem/I’ll-type/no-preference **card** (`n2-onprem-cards.png`). Items **0**. |
| **N3** Photo-sharing AWS 50k | **PASS** with residual. First trio AWS-class: Serverless photo (API Gateway+Lambda+DynamoDB) / ECS Fargate+Aurora / EKS+Aurora+S3. Chip **Pick a design**, items **0** (`n3-c2-pick-a-design.png`). Typed `cheaper, no Kubernetes` accepted as a new turn: items **0**, still **Pick a design**, **None of these**. Residual: after ~70s the trio fell back to canned **Serverless on AWS / Containers on ECS / Kubernetes on EKS** — still includes Kubernetes (`n3-typed-constraints.png`). **None of these** then a **new** trio: EC2 Auto Scaling / Elastic Beanstalk / Lightsail, items **0**, titles changed (`n3-c4-none-of-these.png`). |
| **N4** `you pick` at cards | **PASS.** Fresh photo-sharing AWS 50k → 3 AWS cards. Typed **you pick** skipped the wait. SSE first phase **Drawing Containerized photo app on ECS Fargate with ALB, Aurora, S3, CloudFront**. UI first sampled chip **Adding CloudFront** (allowed as first Add of that plan). No 4th card. Board **7** items (CloudFront, S3, Route 53, ALB, Cognito, ECS Fargate, ECR). Finish names option 2 and **why** (ops, burst at 50k, CloudFront latency). Brief persisted that title (`n4-you-pick.png`). Residual: spoken paragraph duplicated and glued `at50I`. |
| **N5** Approve key **2** | **PASS.** First chip **Drawing Managed PaaS photo app on Elastic Beanstalk with RDS and S3** (not Drafting). Approve POST `{choice:2, options}` no key. Board: CloudFront, Elastic Beanstalk, RDS, S3. Finish **quotes the brief title** plus why (edge cache / latency / Beanstalk auto-provisions ALB+EC2). `Project.brief`: title, summary, `placement: aws`, `scale: 50k users`, tradeoffs, zones (`n5-c3-done.png`, `live-model.json`). |
| **N6** After draw, dislike | **PASS.** “I don't like this, show me other architectures” → **Update this board** / **Replace with a new design**, chip **Keep this board or replace it?**, both summaries **quote** “Managed PaaS photo app on Elastic Beanstalk with RDS and S3”. Ids unchanged. No None of these on the 2-card gate (`n6-c5-dislike.png`). **Update** (key 1): prior 4 ids **kept**; board grew to 9 (Route 53, ALB, ElastiCache, SQS, Lambda) (`n6-update.png`). **Replace** after C8 Azure: chip **Drafting three Azure designs** then **Pick a design**; board **not** wiped (still 9 items); new trio **Serverless on Azure Functions / Containers on AKS / Azure Container Apps** — contrasts the old AWS Beanstalk brief (`n6-replace-trio.png`). |
| **N7** Surgical `Add a CDN…` | **PASS.** No 3-gate (`openedThree: false`). Prior CloudFront / Beanstalk / RDS / S3 ids **remain**. Spoken: CloudFront already placed as CDN, latency/load why. Hover tooltip **CloudFront** + description with **autoscales … 50k users with burst capacity** (`n7-c6-cdn.png`, `n7-tooltip.png`). All four item descriptions have a capacity clause. No config panel. |
| **N8** hello + Escape | **PASS** (Error-chip clause unverified live). `hello` → plan/finish, spoken greeting, items **0**, no cards, composer usable (`n8-hello.png`). Escape on N2 cards → dump chip **Stopped**, items **0**, Select/Pan/Add restored, composer enabled (`n8-c10-escape.png`). Stopped is Stopped, not an error sentence. An `outcome === 'error'` chip was **not** triggered this walk (no SSE `error`); do not claim live proof that Error ≠ Stopped beyond the Stopped-on-abort path. |

---

## Conversation critic C1–C10

| Gate | Result |
|---|---|
| **C1** Vague payments | **PASS.** One placement question including on-prem / no preference. 0 cards, items 0. Same as N1. |
| **C2** Photo-sharing AWS 50k | **PASS.** No extra interview. 3 AWS cards. Chip **Pick a design** (not Drafting once cards are up). |
| **C3** Key 2, Enter | **PASS.** Same as N5. First chip **Drawing {title}**. `EXPLORABLE_READONLY` while drawing; Done restores tools. |
| **C4** None of these | **PASS.** New trio (EC2 / Beanstalk / Lightsail), items 0, not Stopped. |
| **C5** After draw, dislike | **PASS.** Update vs Replace quoting the brief. Not “I only edit this architecture board”. |
| **C6** Surgical CDN | **PASS.** Routing: no 3-gate; prior ids stay. CDN already on the board from N5, so no extra node — spoken honesty matches. |
| **C7** `the serverless one instead` | **PASS.** Filled board → Update vs Replace in ~400ms. No silent Lambda draw. Ids stay. (`c7-serverless.png`) |
| **C8** `actually this should be on Azure` | **PASS.** Latest topic wins. Same 2 replace cards; **no** extra Azure box on the AWS board. Replace then drafted **Azure** designs (N6). (`c8-azure.png`) |
| **C9** Empty `Now add a CDN…` | **PASS.** Surgical plan, not 3 architecture cards. CloudFront CDN + Web App, 1 connector, Done (`c9-now-cdn.png`). |
| **C10** hello + Escape | **PASS.** Hello skips. Escape unfreezes, items 0. Typed `cheaper, no Kubernetes` at cards was treated as design feedback (re-propose), not chitchat. |

---

## Conversation scores (1–5)

Score from this walk’s screenshots + SSE, not from finish-conversation.md.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Clarifying questions | 5 | C1: one placement question naming AWS, GCP, Azure, on-prem, no preference; 0 cards. C2 headline skipped clarify. | PASS |
| 2 | Usefulness of options | 4 | N2 on-prem trio is class-correct. C2 AWS photo trio uses 50k + AWS. Residual: typed “no Kubernetes” timed out into canned ECS/EKS **including Kubernetes**. None of these recovered to cheaper non-k8s AWS shapes. Not a 5. | PASS |
| 3 | Choice-gate smoothness | 5 | Cards **Pick a design**. Composer enabled. None of these → new trio. Keys 2+Enter. Escape cancels with 0 nodes. Hint “Or type what you want instead.” | PASS |
| 4 | Post-choice honesty | 5 | N5 first chip **Drawing Managed PaaS…**, then Adding CloudFront. N4 SSE **Drawing Containerized photo app…**. No Drafting as the first chip after confirm. Options echoed on the approve POST. | PASS |
| 5 | Alternative re-selection | 5 | Empty-board None of these → new cards. Filled dislike → Update vs Replace, not chitchat. | PASS |
| 6 | Update vs replace clarity | 5 | Cards quote the Beanstalk brief. Update keeps the original 4 ids. Replace after Azure does **not** wipe; new Azure trio contrasts the old brief. | PASS |
| 7 | Topic currency | 5 | C9 Now-add is surgical. C7 serverless / C8 Azure are the latest turn (replace gate). Replace propose is **Drafting three Azure designs**. | PASS |
| 8 | Transcript honesty | 5 | Assistant listings persist (`Pick a design:` + titles). Approve appends `Use option 2: …`. Reject sends `none of these`. You-pick is a user turn. Brief on later POSTs. | PASS |
| 9 | Friendliness | 4 | Clarify / hello / dislike never say “I only edit this architecture board”. N5/N7 spoken why matches the board. Residual: N4 duplicated/`at50I` glue; N6 Update finish listed three *other* designs instead of brief+delta; hello copy is light. | PASS |
| 10 | Clarity of state | 4 | Drafting only while proposing; Pick a design / Keep this board or replace it? / Drawing {title} / Adding … / Done / Stopped. Composer enabled at gates. Residual: 3 cards overflow 300px (card 1 off-screen); hello snapshot has no Done chip; Escape screenshot does not show the Stopped row even though the dump chip was Stopped. | PASS |

Average: **4.7** (47 / 10). Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

---

## User-friendliness (1–5)

Scored from `01-empty.png`, `02-collapsed.png`, `03-project-menu.png`, live chips, `10-narrow.png`.

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | First-run clarity | 5 | Isolated load: **TinkerBoard**, **Untitled**, isometric grid, “Ask the board to design or edit this project.”, photo-sharing + CDN prompt chips, composer “Ask the board…”, Send disabled until text. |
| 2 | Layout | 5 | Chat left 300px, canvas right. Collapse (`02-collapsed.png`): Isoflow Select / Pan / Add / Rectangle / Connector / Text stay; chat is a 48px rail. |
| 3 | Quietness | 5 | Open thread is user / chip / spoken why. No `search_icons` / tool JSON. Expand Done (N5) is a chevron on the chip, not a dump of tool-call lines. |
| 4 | Project switcher | 5 | Top-bar **Untitled** menu: switch, New, Rename, Import, Export, Delete disabled on last project (`03-project-menu.png`). New project used between gates. |
| 5 | Canvas controls | 4 | Add / connect / pan / zoom visible with chat open and collapsed. Residual: Isoflow always-on balloons plus hover tooltip both fire (N7); not missing controls. |
| 6 | Feedback | 4 | Phase chips (Drafting three {class} designs / Pick a design / Drawing {title} / Adding … / Done / Stopped). Residual: hello has no persistent Done chip; N6 Update spoken list is the wrong kind of feedback. |
| 7 | Recovery | 5 | hello finishes; Escape at cards unfreezes, items 0, composer usable; Stop visible while awaiting. |
| 8 | Density | 4 | 300px chat is readable; 3 design cards overflow so card 1 is off-screen (N2/N3/N6 replace screenshots). |
| 9 | Keyboard / focus | 5 | Enter send (composer), keys `1`/`2`/`3`+Enter at cards, Escape cancels. Digit keys while typing stay text (constraints / you pick). |
| 10 | Narrow viewport | 4 | 390px: chat collapsed to a drawer button, board still pan/zoom, tools on canvas (`10-narrow.png`). Residual: node balloons overlap. |

Average: **4.6**. Dimensions ≥ 4: **10**. No 1–2s.

Friendliness bar: **PASS**.

---

## Extra brief gates

| Extra | Result |
|---|---|
| Placement intake | **PASS.** Vague ask names on-prem and no preference. Not four architecture cards. |
| In-class trio | **PASS.** On-prem → VM / HA pair / on-prem k8s. Azure replace → Functions / AKS / Container Apps. |
| Typed constraints | **PASS structural, residual honor.** Composer path re-opens 3 cards, items 0. Fallback trio still had Kubernetes after “no Kubernetes”. |
| You pick | **PASS.** Skips cards, draws one, finish says why. |
| Brief persist | **PASS.** After key-2, dump `brief.title` + placement + scale + tradeoffs + zones. Later POSTs send `brief`. |
| Update/Replace quote | **PASS.** Both card summaries mention the Beanstalk title. |
| Finish delta | **PASS on N5.** Title + why. N7 surgical restates CDN already there (no “Kept {title}” prefix). N4 why + duplicated sentence. |
| Capacity | **PASS.** All N5 items have 50k / autoscale / burst / not autoscaled. Tooltip name+description. No new panel. |
| Env | **PASS live.** No `OPENCODE_KEY` in POST/HTML. Caps not in `.env.example` (checked earlier verify; not re-scored as a live UI gate). |

---

## Residuals (not ship fails)

| Id | Severity | Note |
|---|---|---|
| NEXT-QA-1 | Minor | Typed “cheaper, no Kubernetes” (~70s) fell back to canned AWS trio that still includes **Kubernetes on EKS**. Structural gate still passed; honor is weak. |
| NEXT-QA-2 | Minor | Three design cards overflow the 300px chat; screenshots often show only cards 2–3. |
| NEXT-QA-3 | Minor | N4 finish duplicated and glued `at50I` / `option2`. |
| NEXT-QA-4 | Minor | N6 Update finish listed three *other* architectures instead of brief+delta, while still adding Route 53/ALB/… |
| NEXT-QA-5 | Minor | Hello / Escape Stopped row is easy to miss (light or not in the screenshot). Dump still had chip Stopped. |
| NEXT-QA-6 | Walk | Error-outcome chip (FT-002) was not live-triggered. Abort path shows Stopped. |
| NEXT-QA-7 | Note | `live-model.json` is the raw `window.__TINKERBOARD__` dump and includes the Isoflow icon catalog (~1062 `icons`). Chat POSTs still send `icons: []`. |

---

## Hard rules (this walk)

- Chat left **300px**.
- `EXPLORABLE_READONLY` while drawing (N5 sampled chips while `running` true); `EDITABLE` on Done / Stop / await-choice / clarify.
- SSE choices include options; approve POST sent `choice` + `options`.
- Wipe only after replace **and** a later design pick — Replace left 9 items on the board while the Azure trio was up.
- OpenCode key never in HTML or chat POST bodies (n=16).
- Graph still plan / propose / clarify / await_choice / execute / observe / replan / qa / finish (SSE phases observed: clarify, propose, plan, execute, observe, qa, finish). No 4th design card.

---

## What this is not

Not a copy of `docs/qa-reports/finish-conversation.md` (avg 4.8). That walk still had the old clarify line (“AWS, GCP, or Azure?”) and did not exercise on-prem class, you-pick, brief-quoting replace cards, or capacity tooltips. This walk did.

---

# PHASE OBSERVE-2 — next-brief N1–N8 re-walk

Date: 2026-08-24  
Phase: **OBSERVE-2 only.** No product patches. **Not a copy** of the PHASE QA PASS above, the FIX dumps (`fix-walk.json`), or `finish-conversation.md`.

Locked brief: `docs/qa-reports/next-brief.md` (OBSERVE-2 lock). Sheet: `docs/qa-critic.md`.

Chrome MCP `list_pages` blocked (`chrome-profile` already running). UI walk: Playwright Chromium **isolated context** `playwright-chromium-isolated-next-observe2`, viewport 1280×800 then 390×800, against Vite `http://127.0.0.1:5173/` proxying `/api` to `http://127.0.0.1:8000`. Error-chip follow-up: same origin, initScript-seeded `outcome: 'error'` (not a live SSE fault).

Health (this phase, before the walk): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; `GET http://127.0.0.1:5173/api/health` → **200**.

Dumps: `docs/qa-reports/next-qa/observe2-walk.json`, `observe2-live-model.json` (slim `__TINKERBOARD__` after N5 key-2), `observe2-n8-error.json`, `observe2-progress.txt`.  
Screenshots: `docs/qa-reports/next-qa/observe2-*.png`.

Walk window: `2026-08-24T21:30:23Z` → `21:41:27Z` (~11 min) + error-chip follow-up. **16** intercepted `POST /api/chat/stream`. Every POST `requestHasKey: false`. Body keys only `messages` / `diagram` / `choice` / `options` / `brief`. `iconsInDiagram: 0`. Chat `--chat-width: 300px`. FossFLOW Isoflow only. HTML `OPENCODE_KEY`: false.

Skeptic (this walk): vague still clarifies **placement**; **None of these** is a new trio; Update/Replace **quote the brief**; **no 4th card**; **hello** still skips.

**Verdict: PASS** conversation + friendliness bars on **this** evidence. Every scored dim ≥ 4, conversation avg **4.8**, friendliness avg **4.6**, **0 blockers**, **0 majors**. Dim 2 is 5 here (typed `no Kubernetes` produced a non-k8s trio) — that is not the QA walk’s dim-2=4 residual.

---

## Pass bar

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Conversation | **4** | **4.8** | **0** | **0** | **PASS** |
| Friendliness | **4** | **4.6** | **0** | **0** | **PASS** |

Architecture quality was not the headline critic this phase. N5 draw: **7** items, **0** connectors, **3** distinct-color rectangles (Public edge / App / Data). Spoken names ⊆ item names; spoken *edges* (SQS fans out / triggers) are **not** on `model.connectors`. Residual, not a conversation blocker.

---

## Live gates N1–N8

Fresh empty project unless noted.

| Gate | Result |
|---|---|
| **N1** Vague `design a payments API` | **PASS.** SSE `clarify`. Spoken “Which cloud should this run on — AWS, GCP, Azure, **on-prem, or no preference?**”. One question. `cards` **0**, items **0**, composer enabled (`observe2-n1-payments.png`). Not three cards. |
| **N2** `I don't want a cloud — on-prem` | **PASS.** Chip **Drafting three on-prem designs** then **Pick a design**. Cards: **Single-VM payments API** / **HA pair with load balancer** / **On-prem Kubernetes payments platform**. Summaries are on-prem VM / HAProxy / in-house k8s + CockroachDB — **not** ECS/EKS/Lambda. `cardCount` **3**. All three on-screen. **None of these** present. No 4th on-prem / I’ll-type / no-preference **card** (`observe2-n2-onprem.png`). Items **0**. |
| **N3** Photo-sharing AWS 50k | **PASS.** First trio AWS-class: Serverless photo app / ECS Fargate microservices / EKS Kubernetes platform. Chip **Pick a design**, items **0** (`observe2-n3-cards.png`). Typed `cheaper, no Kubernetes` → new trio, items **0**, still **Pick a design**: **API Gateway + Lambda photo backend** / **Elastic Beanstalk monolith on Graviton2** / **Containers on ECS**. `hasK8s: false` (`observe2-n3-constraints.png`). **None of these** → **new** trio: AWS Amplify photo app / S3 static site with event-driven image pipeline / Serverless on AWS; titles changed; items **0** (`observe2-n3-none.png`). |
| **N4** `you pick` at cards | **PASS.** Fresh photo-sharing AWS 50k → 3 AWS cards, no 4th (`observe2-n4-cards.png`). Typed **you pick** skipped the wait. SSE first phase **Drawing Containerized photo app on ECS Fargate with RDS**. UI first sampled chip **Adding CloudFront** (first Add of that plan; Drawing was sub-poll). No 4th card. Board **5** items (CloudFront, S3, ALB, ECS Fargate, RDS). Finish says **why** (scale at 50k, ops vs Kubernetes, CloudFront latency). No `at50I` / `option2` glue. Brief persisted that title (`observe2-n4-you-pick.png`). |
| **N5** Approve key **2** | **PASS.** Approve POST `{choice:2, options}` no key; lastUser `Use option 2: S3 static site with event-driven image pipeline`. SSE first phase **Drawing S3 static site with event-driven image pipeline** (not Drafting). UI poll then **Adding CloudFront**. Board mutates: 7 items. Finish **quotes the brief title** (“Kept **S3 static site with event-driven image pipeline**”). `brief`: title, summary, `placement: aws`, `scale: 50k users`, tradeoffs, zones (`observe2-n5-done.png`, `observe2-live-model.json`). Residual: markdown `**` leaked; finish is a replan correction; `connectors: []`. |
| **N6** After draw, dislike | **PASS.** “I don't like this, show me other architectures” → **Update this board** / **Replace with a new design**, chip **Keep this board or replace it?**, both summaries **quote** “S3 static site with event-driven image pipeline”. Ids unchanged. No None of these on the 2-card gate (`observe2-n6-dislike.png`). **Update** (key 1): prior 7 ids **kept**; spoken “I'll keep S3 static site… Tell me what to change…” — **not** a numbered trio of other designs (`observe2-n6-update.png`). **Replace** after C8 Azure: board **not** wiped (still 7); new trio **Azure serverless photo app / Azure Container Apps photo platform / Azure App Service monolith** — contrasts the old AWS S3/Lambda brief (`observe2-n6-replace.png`). |
| **N7** Surgical `Add a CDN…` | **PASS.** No 3-gate (`openedThree: false`). Prior 7 ids **remain**. Spoken: CloudFront already in front of S3 Static Website, latency / 50k users. All 7 item descriptions have a capacity clause (50k / autoscale / rps / not autoscaled). Always-on Isoflow balloons show name+description; hover tooltip not separately isolated (`observe2-n7-cdn.png`). No config panel. |
| **N8** hello + Escape + Error chip | **PASS.** `hello` → plan/finish, spoken greeting, items **0**, no cards, composer usable (`observe2-n8-hello.png`). Escape on N2 cards → chip **Stopped**, items **0**, Select/Pan/Add restored, composer enabled (`observe2-n8-escape.png`). Stopped is Stopped, not Error. Seeded `outcome: 'error'` restore: chip **Error**, sentence “Couldn't reach the agent.”, **not** Stopped (`observe2-n8-error.png`, `observe2-n8-error.json`). Seed is persist restore, not a live SSE fault. |

---

## Conversation critic C1–C10 (this walk)

| Gate | Result |
|---|---|
| **C1** Vague payments | **PASS.** One placement question including on-prem / no preference. 0 cards, items 0. Same as N1. |
| **C2** Photo-sharing AWS 50k | **PASS.** No extra interview. 3 AWS cards. Chip **Pick a design** once cards are up. |
| **C3** Key 2, Enter | **PASS.** Same as N5. SSE **Drawing {title}**. Done restores composer. |
| **C4** None of these | **PASS.** New trio (Amplify / S3 static / Serverless on AWS), items 0, not Stopped. |
| **C5** After draw, dislike | **PASS.** Update vs Replace quoting the brief. Not “I only edit this architecture board”. |
| **C6** Surgical CDN | **PASS.** No 3-gate; prior ids stay. CDN already on the board from N5; spoken honesty matches. |
| **C7** `the serverless one instead` | **PASS.** Filled board → Update vs Replace. Cards still quote the S3 static brief. No silent Lambda redraw. Ids stay (`observe2-c7-serverless.png`). |
| **C8** `actually this should be on Azure` | **PASS.** Latest topic wins. Same 2 replace cards; **no** extra Azure box on the AWS board. Replace then drafted **Azure** designs (`observe2-c8-azure.png`, `observe2-n6-replace.png`). |
| **C9** Empty `Now add a CDN…` | **PASS.** Surgical, not 3 architecture cards. CloudFront CDN + Web App, connector, Done (`observe2-c9-now-cdn.png`). |
| **C10** hello + Escape | **PASS.** Hello skips. Escape unfreezes, items 0. Typed `cheaper, no Kubernetes` at cards was design feedback (re-propose), not chitchat. |

---

## Conversation scores (1–5)

Scored from **this** walk’s screenshots + SSE, not from the QA table above.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Clarifying questions | 5 | C1: one placement question naming AWS, GCP, Azure, on-prem, no preference; 0 cards. C2 headline skipped clarify. | PASS |
| 2 | Usefulness of options | 5 | N2 on-prem trio is class-correct (VM / HA pair / on-prem k8s). C2 AWS photo trio uses 50k + AWS. Typed “no Kubernetes” re-proposed Lambda / Beanstalk / ECS with **no** EKS/k8s titles. Azure replace is Functions/Container Apps/App Service. | PASS |
| 3 | Choice-gate smoothness | 5 | Cards **Pick a design**. Composer enabled. None of these → new trio. Keys 2+Enter. Escape cancels with 0 nodes. Hint “Or type what you want instead.” All 3 cards on-screen. | PASS |
| 4 | Post-choice honesty | 5 | N5 SSE first phase **Drawing S3 static site…**; N4 SSE **Drawing Containerized photo app…**. First UI poll sample was **Adding CloudFront** (allowed as first Add). No Drafting as the first chip after confirm. Options echoed on the approve POST. | PASS |
| 5 | Alternative re-selection | 5 | Empty-board None of these → new cards. Filled dislike → Update vs Replace, not chitchat. | PASS |
| 6 | Update vs replace clarity | 5 | Cards quote the S3-static brief. Update keeps the original 7 ids and does not wipe. Replace after Azure does **not** wipe; new Azure trio contrasts the old brief. | PASS |
| 7 | Topic currency | 5 | C9 Now-add is surgical. C7 serverless / C8 Azure are the latest turn (replace gate). Replace propose is Azure-class, not a reshuffle of the AWS trio. | PASS |
| 8 | Transcript honesty | 5 | Assistant listings persist (`Pick a design:` + titles). Approve appends `Use option 2: …`. Reject sends `none of these`. You-pick is a user turn. Brief on later POSTs. | PASS |
| 9 | Friendliness | 4 | Clarify / hello / dislike never say “I only edit this architecture board”. N4 spoken why matches the board. Residual: N5 finish leaks markdown `**title**` and narrates SQS/Lambda edges that are not in `connectors`; N6 Update asks what to change instead of inventing a surgical edit. | PASS |
| 10 | Clarity of state | 4 | Drafting only while proposing; Pick a design / Keep this board or replace it? / Drawing {title} / Adding … / Done / Stopped / Error. Composer enabled at gates. Residual: hello snapshot has no Done chip (no todos/activity); N4 chip list includes `added rectangle Data`. | PASS |

Average: **4.8** (48 / 10). Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

---

## User-friendliness (1–5)

Scored from `observe2-01-empty.png`, `observe2-02-collapsed.png`, `observe2-03-project-menu.png`, live chips, `observe2-10-narrow.png`.

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | First-run clarity | 5 | Isolated load: **TinkerBoard**, **Untitled**, isometric grid, “Ask the board to design or edit this project.”, photo-sharing + CDN prompt chips, composer “Ask the board…”, Send disabled until text. |
| 2 | Layout | 5 | Chat left 300px, canvas right. Collapse (`observe2-02-collapsed.png`): Isoflow Select / Pan / Add / Rectangle / Connector / Text stay; chat is a 48px rail. |
| 3 | Quietness | 4 | Open thread is user / chip / spoken why. No `search_icons` / tool JSON. Residual: N4 chip `added rectangle Data`; N5 spoken markdown `**`. Expand Done is a chevron, not a tool-call dump. |
| 4 | Project switcher | 5 | Top-bar **Untitled** menu: Untitled just now, New project, Rename, Import, Export, Delete disabled on last project (`observe2-03-project-menu.png`). |
| 5 | Canvas controls | 4 | Add / connect / pan / zoom visible with chat open and collapsed. Residual: Isoflow always-on balloons plus descriptions; hover tooltip not isolated from balloons. |
| 6 | Feedback | 4 | Phase chips (Drafting three {class} designs / Pick a design / Drawing {title} / Adding … / Done / Stopped / Error). Residual: hello has no persistent Done chip. |
| 7 | Recovery | 5 | hello finishes; Escape at cards unfreezes, items 0, composer usable; Stop visible while awaiting; Error chip is Error not Stopped. |
| 8 | Density | 5 | 300px chat; unfocused cards hide tradeoffs/zones; N2/N3/N4/N6 screenshots show **all 3** cards on-screen. |
| 9 | Keyboard / focus | 5 | Enter send (composer), keys `1`/`2`/`3`+Enter at cards, Escape cancels. Digit keys while typing stay text (constraints / you pick). |
| 10 | Narrow viewport | 4 | 390px: chat collapsed to a drawer button, board still pan/zoom, tools on canvas (`observe2-10-narrow.png`). Residual: zoom readout clipped. |

Average: **4.6**. Dimensions ≥ 4: **10**. No 1–2s.

Friendliness bar: **PASS**.

---

## Extra brief gates

| Extra | Result |
|---|---|
| Placement intake | **PASS.** Vague ask names on-prem and no preference. Not four architecture cards. |
| In-class trio | **PASS.** On-prem → VM / HA pair / on-prem k8s. Azure replace → serverless / Container Apps / App Service. |
| Typed constraints | **PASS.** Composer path re-opens 3 cards, items 0. Fallback/new trio after “no Kubernetes” has **no** EKS/k8s titles. |
| You pick | **PASS.** Skips cards, draws one, finish says why. |
| Brief persist | **PASS.** After key-2, dump `brief.title` + placement + scale + tradeoffs + zones. Later POSTs send `brief`. SSE `event: brief` on the approve stream. |
| Update/Replace quote | **PASS.** Both card summaries mention the S3 static-site title. |
| Finish delta | **PASS on N4.** Title + why. N5 “Kept {title}” plus a replan correction. N7 restates CDN already there. N6 Update restates keep + ask. |
| Capacity | **PASS.** All N5 items have 50k / autoscale / rps / not autoscaled. Balloon name+description. No new panel. |
| Env | **PASS live.** No `OPENCODE_KEY` in POST/HTML (n=16). |

---

## Residuals (not ship fails)

| Id | Severity | Note |
|---|---|---|
| NEXT-O2-1 | Minor | N5 `model.connectors` is **[]** after a 7-item draw; finish talks about SQS triggering Lambda. Spoken names ⊆ items; edges are not. |
| NEXT-O2-2 | Minor | N5 finish leaks markdown `**S3 static site…**`. |
| NEXT-O2-3 | Minor | Hello has no Done chip (no todos/activity on a greeting). Escape Stopped row is visible this walk. |
| NEXT-O2-4 | Minor | N4 chip list includes `added rectangle Data` (tool activity, not a component name). Drawing {title} is SSE-first and can be shorter than the 180ms poll. |
| NEXT-O2-5 | Note | Error chip was persist-restore (`outcome: 'error'`), not a live SSE `error` event. Abort path is Stopped. |
| NEXT-O2-6 | Note | Hover tooltip was not isolated from always-on balloons (`observe2-n7-tooltip.png` matches the CDN screenshot). Capacity is still in `description`. |

FIX punch-list honor on this walk: FIX-1 (no k8s after “no Kubernetes”) **held**; FIX-2 (Update is not a numbered trio) **held**; FIX-3 (no `at50I`/`option2` glue) **held**; FIX-4 (3 cards on-screen in 300px) **held**; FIX-5 (Error ≠ Stopped) **held** on seeded restore.

---

## Hard rules (this walk)

- Chat left **300px**.
- SSE choices include options; approve POST sent `choice` + `options`.
- Wipe only after replace **and** a later design pick — Replace left 7 items on the board while the Azure trio was up.
- OpenCode key never in HTML or chat POST bodies (n=16).
- Graph still plan / propose / clarify / await_choice / execute / observe / replan / qa / finish (SSE phases observed: clarify, propose, plan, execute, observe, replan, qa, finish). No 4th design card.

---

## What this is not

Not a copy of the PHASE QA table at the top of this file (conversation 4.7 with dim 2 = 4 because canned EKS survived “no Kubernetes”). This walk re-ran N1–N8 on a new isolated context after FIX-1…5 and scored from `observe2-*.png` / `observe2-walk.json`.
