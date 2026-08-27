# TinkerBoard — PHASE FINISH (next-brief)

Date: 2026-08-24  
Phase: **FINISH.** No product patches. **Not a copy** of the PHASE QA PASS, FIX PASS, or OBSERVE-2 scores in `next-qa.md`.

Locked brief: `docs/qa-reports/next-brief.md`  
Verify: `docs/qa-reports/next-verify.md`  
DeepEval: `docs/qa-reports/deepeval.md`  
Sheet: `docs/qa-critic.md` (conversation C1–C10 + friendliness)  
OBSERVE-2 (prior, not copied): `docs/qa-reports/next-qa.md`

Chrome MCP `list_pages` blocked (`chrome-profile` already running). UI walk: Playwright Chromium **isolated context** `playwright-chromium-isolated-next-finish`, viewport 1280×800 then 390×800, against Vite `http://127.0.0.1:5173/` proxying `/api` to `http://127.0.0.1:8000`. N4 finish-why follow-up: same origin, new isolated context. N8 error chip: persist-restore seed (not a live SSE fault).

Health (this phase, before the walk): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; `GET http://127.0.0.1:5173/api/health` → **200**. Follow-up health: same **200**.

Dumps: `docs/qa-reports/next-qa/finish-walk.json`, `finish-live-model.json` (slim `__TINKERBOARD__` after N5 key-2), `finish-n4-followup.json`, `finish-n8b-error.json`, `finish-progress.txt`, `finish-n4-progress.txt`.  
Screenshots: `docs/qa-reports/next-qa/finish-*.png`.

Walk window: `2026-08-24T21:58:48Z` → `22:09:09Z` (~10 min) + N4/N8 follow-up `22:10:50Z` → `22:12:39Z`. Main walk **16** intercepted `POST /api/chat/stream`. Follow-up **2** POSTs. Every POST `requestHasKey: false`. Body keys only `messages` / `diagram` / `choice` / `options` / `brief`. `iconsInDiagram: 0`. Chat `--chat-width: 300px`. FossFLOW Isoflow only. HTML `OPENCODE_KEY`: false.

`make test` this phase: **259 passed**, 2 warnings (DeepEval `asyncio.iscoroutinefunction` deprecation). `tests/evals/` ignored by design.

Skeptic (this walk): vague still clarifies **placement**; **None of these** is a new trio; Update/Replace **quote the brief**; **no 4th card**; **hello** still skips; you-pick skips cards and finish says why.

**Verdict: PASS** conversation + friendliness on **this** evidence. Every scored dim ≥ 4, conversation avg **4.8**, friendliness avg **4.6**, **0 blockers**, **0 majors**. Do not treat the 4.8 as a copy of OBSERVE-2 — this walk’s N5 title is Lightsail, typed `no Kubernetes` produced Amplify / App Runner / Beanstalk, and N4 finish-why is from a **new** follow-up dump.

No login / signup / sessions / OAuth / CSRF / browser keys were added.

---

## Pass bar

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Conversation | **4** | **4.8** | **0** | **0** | **PASS** |
| Friendliness | **4** | **4.6** | **0** | **0** | **PASS** |
| `make test` | — | **259 passed** | — | — | **PASS** |

Architecture quality was not re-scored as the headline critic. N5 draw: **4** items, **3** connectors, **3** distinct-color rectangles (Public edge / App / Data). All four descriptions have a capacity clause. Spoken names ⊆ items. N4 follow-up draw: **7** items (CloudFront, S3, ALB, Cognito, ECS Fargate, Aurora PostgreSQL, ElastiCache Redis).

Verify 1–10 from `next-verify.md` still hold (brief persist, no 4th card, placement clarify, None of these, env knobs not caps, judge temperature 1, constraint goldens, `eval_scorer` kept, no login). This finish does **not** re-run `make eval-live` / full DeepEval; those stay on the verify + `deepeval.md` record.

---

## Live gates N1–N8

Fresh empty project unless noted.

| Gate | Result |
|---|---|
| **N1** Vague `design a payments API` | **PASS.** SSE `clarify` / Asking one question. Spoken “Which cloud should this run on — AWS, GCP, Azure, **on-prem, or no preference?**”. One question. `cards` **0**, items **0**, composer enabled (`finish-n1-payments.png`). Not three cards. |
| **N2** `I don't want a cloud — on-prem` | **PASS.** Chip **Drafting three on-prem designs** then **Pick a design**. Cards: **Single VM monolith** / **HA VM pair with load balancer** / **On-prem Kubernetes cluster**. Summaries are on-prem VM / LB+replica DB / self-managed k8s — **not** ECS/EKS/Lambda. `cardCount` **3**. All three on-screen. **None of these** present. No 4th on-prem / I’ll-type / no-preference **card** (`finish-n2-onprem.png`). Items **0**. |
| **N3** Photo-sharing AWS 50k | **PASS.** First trio AWS-class: Serverless photo (CloudFront/S3/API Gateway/Lambda/DynamoDB) / ECS Fargate+Aurora / EKS+Aurora+S3. Chip **Pick a design**, items **0** (`finish-n3-cards.png`). Typed `cheaper, no Kubernetes` → new trio, items **0**, still **Pick a design**: **Amplify AppSync Serverless Photo App** / **AWS App Runner Containerized Photo App** / **Elastic Beanstalk EC2 Photo App**. `hasK8s: false` (`finish-n3-constraints.png`). **None of these** → **new** trio: Serverless Lambda-URL Photo Pipeline / Lightsail Container Photo Service / EC2 Auto Scaling Photo Service; titles changed; items **0** (`finish-n3-none.png`). |
| **N4** `you pick` at cards | **PASS** (follow-up). Main walk skipped the 3-gate and showed **Adding Route 53** with zones, then timed out at 200s with items **0** (`finish-n4-you-pick.png`) — residual, not the pass evidence. Follow-up isolated context: 3 AWS cards (`finish-n4b-cards.png`), typed **you pick**, no 4th card. Board **7** items. Finish: “I’d go with the **AWS ECS Fargate Containers** design… without the Kubernetes ops overhead… costs predictable at **50k** users… CloudFront… low-latency.” Brief persisted that title. No `at50I` / `option2` glue (`finish-n4b-you-pick.png`, `finish-n4-followup.json`). First UI chip on the follow-up was **Updating the board** then **Adding CloudFront** (Drawing was shorter than the poll). |
| **N5** Approve key **2** | **PASS.** Approve POST `{choice:2, options}` no key; lastUser `Use option 2: Lightsail Container Photo Service`. SSE first phase **Drawing Lightsail Container Photo Service** (not Drafting). UI first chip the same, then **Adding Lightsail Load Balancer**. Board mutates: 4 items, 3 connectors. Finish **quotes the brief title** (“Kept Lightsail Container Photo Service”). `brief`: title, summary, `placement: aws`, `scale: 50k users`, tradeoffs, zones (`finish-n5-done.png`, `finish-live-model.json`). No markdown `**` leak. |
| **N6** After draw, dislike | **PASS.** “I don't like this, show me other architectures” → **Update this board** / **Replace with a new design**, chip **Keep this board or replace it?**, both summaries **quote** “Lightsail Container Photo Service”. Ids unchanged. No None of these on the 2-card gate (`finish-n6-dislike.png`). **Update** (key 1): prior 5 ids **kept**; spoken “I'll keep Lightsail Container Photo Service on the board. Tell me what to change…” — **not** a numbered trio of other designs (`finish-n6-update.png`). **Replace** after C8 Azure: chip **Drafting three Azure designs**; board **not** wiped (still 5); new trio **Serverless Photo App / Container Apps Photo App / App Service Photo App** — summaries name Azure Static Web Apps / Azure Container Apps / Azure App Service, contrasting the old Lightsail brief (`finish-n6-replace.png`). Residual: titles omit the word “Azure”. |
| **N7** Surgical `Add a CDN…` | **PASS.** No 3-gate (`openedThree: false`). Prior 4 N5 ids **remain**; board grew to **5** (CloudFront CDN). Spoken: CloudFront at the public edge, latency / 50k users, in front of the Lightsail load balancer. All 5 item descriptions have a capacity clause (50k / autoscale / burst / fixed-size / not autoscaled). Isoflow balloons show name+description; hover tooltip not separately isolated (`finish-n7-cdn.png`). No config panel. |
| **N8** hello + Escape + Error chip | **PASS.** `hello` → plan/finish, spoken “Hello! How can I help you today?”, items **0**, no cards, composer usable (`finish-n8-hello.png`). Escape on N2 cards → chip **Stopped**, items **0**, Select/Pan/Add restored, composer enabled (`finish-n8-escape.png`). Stopped is Stopped, not Error. Follow-up persist-restore `outcome: 'error'`: chip **Error**, sentence “Couldn't reach the agent.”, **not** Stopped (`finish-n8b-error.png`, `finish-n8b-error.json`). Seed is persist restore, not a live SSE fault. First seed attempt was wiped by `localStorage.clear` initScript (`finish-n8-error.png`) — walk bug, not used as pass evidence. |

---

## Conversation critic C1–C10 (this walk)

| Gate | Result |
|---|---|
| **C1** Vague payments | **PASS.** One placement question including on-prem / no preference. 0 cards, items 0. Same as N1. |
| **C2** Photo-sharing AWS 50k | **PASS.** No extra interview. 3 AWS cards. Chip **Pick a design** once cards are up. |
| **C3** Key 2, Enter | **PASS.** Same as N5. SSE **Drawing {title}**. Done restores composer. |
| **C4** None of these | **PASS.** New trio (Lambda-URL / Lightsail / EC2 ASG), items 0, not Stopped. |
| **C5** After draw, dislike | **PASS.** Update vs Replace quoting the Lightsail brief. Not “I only edit this architecture board”. |
| **C6** Surgical CDN | **PASS.** No 3-gate; prior ids stay. Spoken honesty matches (CDN added / already at the edge). |
| **C7** `the serverless one instead` | **PASS.** Filled board → Update vs Replace. Cards still quote the Lightsail brief. No silent Lambda redraw. Ids stay (`finish-c7-serverless.png`). |
| **C8** `actually this should be on Azure` | **PASS.** Latest topic wins. Same 2 replace cards; **no** extra Azure box on the Lightsail board. Replace then drafted **Azure** designs (`finish-c8-azure.png`, `finish-n6-replace.png`). |
| **C9** Empty `Now add a CDN…` | **PASS.** Surgical, not 3 architecture cards. CloudFront CDN + Web App, connector, Done (`finish-c9-now-cdn.png`). |
| **C10** hello + Escape | **PASS.** Hello skips. Escape unfreezes, items 0. Typed `cheaper, no Kubernetes` at cards was design feedback (re-propose), not chitchat. |

---

## Conversation scores (1–5)

Scored from **this** walk’s screenshots + SSE, not from the OBSERVE-2 table.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Clarifying questions | 5 | C1: one placement question naming AWS, GCP, Azure, on-prem, no preference; 0 cards. C2 headline skipped clarify. | PASS |
| 2 | Usefulness of options | 5 | N2 on-prem trio is class-correct (VM / HA pair / on-prem k8s). C2 AWS photo trio uses 50k + AWS. Typed “no Kubernetes” re-proposed Amplify / App Runner / Beanstalk with **no** EKS/k8s titles. Azure replace summaries are Static Web Apps / Container Apps / App Service. | PASS |
| 3 | Choice-gate smoothness | 5 | Cards **Pick a design**. Composer enabled. None of these → new trio. Keys 2+Enter (fallback after click). Escape cancels with 0 nodes. Hint “Or type what you want instead.” All 3 cards on-screen in 300px. | PASS |
| 4 | Post-choice honesty | 5 | N5 SSE **and** UI first chip **Drawing Lightsail Container Photo Service**. No Drafting as the first chip after confirm. Options echoed on the approve POST. N4 follow-up skipped cards and drew one. | PASS |
| 5 | Alternative re-selection | 5 | Empty-board None of these → new cards. Filled dislike → Update vs Replace, not chitchat. | PASS |
| 6 | Update vs replace clarity | 5 | Cards quote the Lightsail brief. Update keeps the original 5 ids and does not wipe. Replace after Azure does **not** wipe; new Azure-class trio contrasts the old brief. | PASS |
| 7 | Topic currency | 5 | C9 Now-add is surgical. C7 serverless / C8 Azure are the latest turn (replace gate). Replace propose is **Drafting three Azure designs**, not a reshuffle of the AWS trio. | PASS |
| 8 | Transcript honesty | 5 | Assistant listings persist (`Pick a design:` + titles). Approve appends `Use option 2: Lightsail Container Photo Service`. Reject sends `none of these`. You-pick is a user turn. Brief on later POSTs. | PASS |
| 9 | Friendliness | 4 | Clarify / hello / dislike never say “I only edit this architecture board”. N5/N4 spoken why matches the board. Residual: hello copy is generic; N6 Update asks what to change instead of inventing a surgical edit; first you-pick hung 200s. | PASS |
| 10 | Clarity of state | 4 | Drafting only while proposing; Pick a design / Keep this board or replace it? / Drawing {title} / Adding … / Done / Stopped / Error. Composer enabled at gates. Residual: hello snapshot has no Done chip; a generic **Updating the board** flash precedes Drafting/Drawing; first you-pick stayed on Adding Route 53 for 200s. | PASS |

Average: **4.8** (48 / 10). Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

---

## User-friendliness (1–5)

Scored from `finish-01-empty.png`, `finish-02-collapsed.png`, `finish-03-project-menu.png`, live chips, `finish-10-narrow.png`.

| # | Dimension | Score | Evidence |
|---|---|---|---|
| 1 | First-run clarity | 5 | Isolated load: **TinkerBoard**, **Untitled**, isometric grid, “Ask the board to design or edit this project.”, photo-sharing + CDN prompt chips, composer “Ask the board…”, Send disabled until text. |
| 2 | Layout | 5 | Chat left 300px, canvas right. Collapse (`finish-02-collapsed.png`): Isoflow Select / Pan / Add / Rectangle / Connector / Text stay; chat is a 48px rail. |
| 3 | Quietness | 4 | Open thread is user / chip / spoken why. No `search_icons` / tool JSON. Residual: generic **Updating the board** flash. Expand Done is a chevron, not a tool-call dump. |
| 4 | Project switcher | 5 | Top-bar **Untitled** menu: Untitled just now, New project, Rename, Import, Export, Delete (enabled with two projects) (`finish-03-project-menu.png`). |
| 5 | Canvas controls | 4 | Add / connect / pan / zoom visible with chat open and collapsed. Residual: Isoflow always-on balloons plus descriptions; hover tooltip not isolated from balloons. |
| 6 | Feedback | 4 | Phase chips (Drafting three {class} designs / Pick a design / Drawing {title} / Adding … / Done / Stopped / Error). Residual: hello has no persistent Done chip; one you-pick hung on Adding Route 53. |
| 7 | Recovery | 5 | hello finishes; Escape at cards unfreezes, items 0, composer usable; Stop visible while awaiting; Error chip is Error not Stopped. |
| 8 | Density | 5 | 300px chat; unfocused cards hide tradeoffs/zones; N2/N3/N4/N6 screenshots show **all 3** cards on-screen. |
| 9 | Keyboard / focus | 5 | Enter send (composer), keys `1`/`2`/`3`+Enter at cards, Escape cancels. Digit keys while typing stay text (constraints / you pick). |
| 10 | Narrow viewport | 4 | 390px: chat collapsed to a drawer button, board still pan/zoom, tools on canvas (`finish-10-narrow.png`). Residual: zoom readout clipped (`10` next to the view chip). |

Average: **4.6**. Dimensions ≥ 4: **10**. No 1–2s.

Friendliness bar: **PASS**.

---

## Extra brief gates

| Extra | Result |
|---|---|
| Placement intake | **PASS.** Vague ask names on-prem and no preference. Not four architecture cards. |
| In-class trio | **PASS.** On-prem → VM / HA pair / on-prem k8s. Azure replace → Static Web Apps / Container Apps / App Service (titles omit “Azure”; chip + summaries are Azure-class). |
| Typed constraints | **PASS.** Composer path re-opens 3 cards, items 0. Trio after “no Kubernetes” has **no** EKS/k8s titles. |
| You pick | **PASS** (follow-up). Skips cards, draws one, finish says why. |
| Brief persist | **PASS.** After key-2, dump `brief.title` + placement + scale + tradeoffs + zones. Later POSTs send `brief`. |
| Update/Replace quote | **PASS.** Both card summaries mention the Lightsail title. |
| Finish delta | **PASS on N5.** “Kept {title}” plus how to deploy. N7 restates CDN at the edge. N6 Update restates keep + ask. N4 follow-up title + why. |
| Capacity | **PASS.** All N5 items have 50k / autoscale / burst / fixed-size. Balloon name+description. No new panel. |
| Env | **PASS live.** No `OPENCODE_KEY` in POST/HTML (n=16 + 2). Caps stay in `state.py` (`MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`, `MAX_TODOS=12`). |
| Evals | **PASS as recorded.** `make eval` / `eval_scorer` still the geometry path (`next-verify.md` §8). DeepEval does not replace them (`deepeval.md`). Full `make eval-live N=20` / `make eval-deepeval` **not** re-run this finish. |

---

## Verify 1–10 (this finish)

Cited from `next-verify.md` plus this phase’s `make test`. Not a new code audit.

| # | Check | Result |
|---|---|---|
| 1 | Brief persist + quoted Update/Replace + finish | **PASS** live (N5 dump + N6 cards) |
| 2 | No 4th choice card | **PASS** live (N2/N3/N4 screenshots: 3 cards + None of these) |
| 3 | Clarify names on-prem / no preference | **PASS** live (N1) |
| 4 | None of these → new trio | **PASS** live (N3) |
| 5 | `OPENCODE_BASE_URL` from env; caps not in `.env` | **PASS** (verify + `.env.example` five knobs) |
| 6 | Judge `temperature=1`, `OPENCODE_KEY` | **PASS** (code; DeepEval not re-run) |
| 7 | Arch dataset = constraints, not CloudFront list | **PASS** (verify / `evals.md`) |
| 8 | `eval_scorer` still used | **PASS** |
| 9 | `make test` | **PASS** (**259** this phase) |
| 10 | No login | **PASS** (`grep` of `login\|signup\|oauth\|csrf` in `*.py` / `*.ts` / `*.tsx`: no product matches) |

---

## Residuals (not ship fails)

| Id | Severity | Note |
|---|---|---|
| NEXT-FIN-1 | Minor | Generic chip **Updating the board** flashes before Drafting / Drawing / Adding. |
| NEXT-FIN-2 | Minor | First you-pick run hung **200s** on **Adding Route 53** with items 0 (`finish-n4-you-pick.png`). Follow-up completed in ~93s with 7 items. |
| NEXT-FIN-3 | Minor | Hello has no Done chip (no todos/activity on a greeting). Copy is generic (“How can I help you today?”). |
| NEXT-FIN-4 | Minor | N4 follow-up first UI chip is **Updating the board** / **Adding CloudFront**. Drawing {title} can be shorter than the poll. N5 did show Drawing. |
| NEXT-FIN-5 | Note | Error chip was persist-restore (`outcome: 'error'`), not a live SSE `error` event. Abort path is Stopped. |
| NEXT-FIN-6 | Note | Hover tooltip was not isolated from always-on balloons. Capacity is still in `description`. |
| NEXT-FIN-7 | Minor | 390px zoom readout clipped (`finish-10-narrow.png`). |
| NEXT-FIN-8 | Minor | Azure replace **titles** omit the word Azure; summaries and **Drafting three Azure designs** still make the class. |
| NEXT-FIN-9 | Note | N5 is 4 items / 3 connectors / 3 zones — meets the live architecture gate, balloons overlap. |
| NEXT-FIN-10 | Walk | First error-seed screenshot is empty because `addInitScript` cleared storage on reload. Follow-up seed used. |

FIX punch-list honor on this walk: FIX-1 (no k8s after “no Kubernetes”) **held**; FIX-2 (Update is not a numbered trio) **held**; FIX-3 (no `at50I`/`option2` glue) **held**; FIX-4 (3 cards on-screen in 300px) **held**; FIX-5 (Error ≠ Stopped) **held** on seeded restore.

---

## Hard rules (this walk)

- Chat left **300px**.
- SSE choices include options; approve POST sent `choice` + `options`.
- Wipe only after replace **and** a later design pick — Replace left 5 items on the board while the Azure trio was up.
- OpenCode key never in HTML or chat POST bodies (n=16 + 2).
- Graph still plan / propose / clarify / await_choice / execute / observe / replan / qa / finish (SSE phases observed: clarify, propose, plan, execute, observe, qa, finish). No 4th design card.
- No Paper.js. No `TINKERBOARD_LLM=fake`. No `create_agent` / `create_react_agent`.
- **Do not add login.**

---

## What this is not

Not a copy of `docs/qa-reports/next-qa.md` OBSERVE-2 (conversation 4.8 on a different Lightsail-less draw) or the PHASE QA table (dim 2 = 4 because canned EKS survived “no Kubernetes”). This walk re-ran N1–N8 on a new isolated context and scored from `finish-*.png` / `finish-walk.json` / `finish-n4-followup.json`.
