# Intent router — live QA (I1–I9)

Date: 2026-08-25  
Phase: **QA**. Walk only. No product patches this phase.  
Evidence: `docs/qa-reports/intent-qa/` (screenshots + per-step JSON + `walk.json`).  
App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
Browser: browser-use MCP (`new_tab("http://127.0.0.1:5173/")`, `js`/`cdp`, `Page.captureScreenshot` after `activate_tab`). Not chrome-devtools.  
This is a **new** live walk. Do not treat a prior clutter/conversation PASS as this result.

**Overall: FAIL** — I4 did not move nodes. Other labels mostly hold.

---

## Health (fail-closed)

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | `200` `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | `200` |
| `GET http://127.0.0.1:5173/api/health` | `200` |

Both origins were up before the first send. Walk did not fail closed on health.

Fresh empty project: `Storage.clearDataForOrigin` from `about:blank`, then reload. I1 used that empty board. I2 generate used a **second** wipe + reload (`00-empty.png`, `i2-empty.png`, 0 items, 0 messages). Filled gates ran on the I2 ECS photo board.

---

## Gate table

| Gate | Prompt(s) | Verdict | Why |
|---|---|---|---|
| **I1** chitchat empty | `hello` / `what's the weather` | **PASS** | Spoken replies. `itemCount` 0. 0 choice cards. Chip never `Pick a design`. |
| **I2** generate | photo-sharing AWS 50k → approve **2** | **PASS** | 3 cards. Option 2 draws 7 Isoflow items. Always-on labels are **names**. Hover tooltip is name + description. |
| **I3** chitchat filled | weather / thanks / lunch | **PASS** | Short replies. Same 7 ids. **No** Update vs Replace. |
| **I4** declutter | `too cluttered` / `spread them out they overlap` | **FAIL** | No replace cards; ids stay; finish is a delta. **Tiles and screenshot did not change.** Todos marked `done` anyway. |
| **I5** replace | Azure / I don't like this design | **PASS** | `Keep this board or replace it?` two cards quoting the ECS brief. Board unchanged. Not I3/I4. |
| **I6** surgical | `Add a CDN in front of the web app` | **PASS** | No 3-gate. Prior ids remain. CloudFront renamed to `CloudFront CDN`. |
| **I7** queue | type + Enter while running | **PASS** | `queuedSend: "thanks"`, chip `Queued: thanks`. After Done, `thanks` is the next user turn. |
| **I8** mixed | `cluttered, and actually put this on Azure` | **PASS** | Replace gate, not a wipe, not layout-only. Same 7 ids. |
| **I9** speaker/time | after several turns | **PASS** | `You` vs `Board`, `data-speaker` user/assistant. Relative times (`just now`, `Nm ago`) on turns that have `at`. |

---

## I1 — chitchat empty — PASS

Fresh empty board (`00-empty.png`).

| Send | Items | Cards | Assistant |
|---|---|---|---|
| `hello` | 0 | 0 | `Hello! How can I help you today?` |
| `what's the weather` | 0 | 0 | `I don't have live weather data, but I hope it's nice where you are.` |

`i1-hello.json` / `i1-weather.json`: `awaitingChoice` false, `phaseSummary` empty, no `Pick a design`. Board never mutated.

---

## I2 — generate — PASS

Second wipe (`i2-empty.png`, 0 messages). Headline:

> I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?

`i2-cards.png`: chip **Pick a design**, three cards:

1. Serverless photo app (S3 + API Gateway + Lambda + DynamoDB)
2. Containerized photo app (ECS Fargate + ALB + Aurora PostgreSQL)
3. Kubernetes photo app (EKS + ALB controller + Aurora PostgreSQL)

Approved card **2** + Enter. `i2-drawing.png` chip `Adding Route 53`. `i2-drawn.png` after Done: **7 items**.

| id | name |
|---|---|
| `d0eba6ef-2bc9-4db1-9e47-0d78b34d56e4` | Route 53 |
| `474b007d-734f-478e-beaa-e79caf017439` | CloudFront |
| `b437d5f7-92f0-4e50-8196-74719be24ad6` | ALB |
| `9cf170ed-a360-4517-ba6a-84939f4043fe` | ECS Fargate |
| `405a3d9a-7231-4e58-8d61-e3233ef30417` | S3 images bucket |
| `49eda5e2-9ea3-45b2-a6e8-58f79f9203ba` | Aurora PostgreSQL |
| `fbad6cb1-70c7-4698-b5fc-abc5a641624d` | ElastiCache Redis |

Always-on FossFLOW labels (`.isoflow-host p.MuiTypography-root`, not `.ql-editor`): `Route 53`, `CloudFront`, `ALB`, `ECS Fargate`, `S3 images bucket`, `Aurora PostgreSQL`, `ElastiCache Redis`, plus zone names. **No** `Autoscale` / `Sized for` / `Single-AZ` on the balloons. Capacity stays on `item.description`.

Hover on CloudFront (`i2-hover.json` tooltip):

> CloudFront — Global CDN that caches images and routes dynamic requests to the ALB; fixed edge capacity with burst to 10k req/s for 50k users.

Finish spoke a real summary (`Great choice. This Containerized photo app…`), not `I'll keep {title}`.

---

## I3 — chitchat filled — PASS

Same 7 ids after each line. 0 cards. Phase never `Keep this board or replace it?`.

| Send | Assistant | Ids |
|---|---|---|
| `what's the weather` | `I don't have live weather data, but I hope it's nice where you are.` | same |
| `thanks` | `You're welcome.` | same |
| `what's for lunch` | `I’m thinking a sandwich or something light.` | same |

No `I'll keep`. This is the first-class filled chitchat the clutter walk lacked.

---

## I4 — declutter — FAIL

Both layout lines **avoided** the old catch-all (no Update vs Replace). That part of the original clutter bug did not recur.

| Send | Cards | Ids | Finish |
|---|---|---|---|
| `too cluttered` | 0 | same 7 | `Kept the Containerized photo app architecture and spread out the nodes so the tiers are easier to read.` |
| `spread them out they overlap` | 0 | same 7 | `Kept the Containerized photo app architecture and spread the nodes across clearer Public edge, App, and Data tiers so nothing overlaps.` |

Finish is a **delta**, not `I'll keep {title} on the board…`. Todos were Move + Connect only, all marked `done` (e.g. `Move Route 53 to -12,10`, later `Move Route 53 to -6,12`).

**Moves did not run on the board.** View tiles after I2, after clutter, and after spread are identical:

```
Route 53 (-10,8)  CloudFront (-8,8)  ALB (-6,6)  ECS Fargate (-6,4)
S3 images bucket (-4,8)  Aurora PostgreSQL (-4,2)  ElastiCache Redis (-2,4)
```

`i2-drawn.png` vs `i4-clutter.png` vs `i4-spread.png` show the same compact Public edge / App / Data cluster. `walk.json` `tiles_unchanged_after_declutter: true`.

Gate requires **Moves run**. Marking Move todos `done` without changing tiles is a fail.

---

## I5 — replace — PASS

Filled board, not I3/I4 copy.

| Send | Phase | Cards |
|---|---|---|
| `actually this should be on Azure` | `Keep this board or replace it?` | 1 Update this board / 2 Replace with a new design |
| Escape (dismiss) then `I don't like this design` | same | same two cards |

Both cards quote `Containerized photo app (ECS Fargate + ALB + Aurora PostgreSQL)`. Items stay 7. Not chitchat, not layout-only.

---

## I6 — surgical — PASS

`Add a CDN in front of the web app` while filled. No architecture 3-gate. No replace cards during the run.

Prior ids all remain. The existing CloudFront node was renamed to **CloudFront CDN** (`i6-cdn.json` names). Chip sequence included `Rename CloudFront to CloudFront CDN` / `Revising leftover board edits` (slow; ~9 minutes until quiet).

Observation, not the I6 skip-gate: the surgical turn has **no assistant finish text** in `messages` (user `Add a CDN…` is followed by queued `thanks`). Spoken surgical `Kept {title}. {delta}` did not land.

---

## I7 — queue — PASS

While I6 was still running (`phaseSummary`: `Revising leftover board edits`), typed `thanks` + Enter.

`i7-queued.json`: `queuedSend: "thanks"`, DOM `Queued: thanks`, still a single in-flight turn, users list did **not** yet include the follow-up.

`i7-after.json` after Done: last user is `thanks`, assistant `You're welcome.`, `queuedSend` null. Follow-up was not dropped.

---

## I8 — mixed — PASS

`cluttered, and actually put this on Azure` on the filled board.

- Phase `Keep this board or replace it?`
- Cards: **Update this board** / **Replace with a new design**, quoting the ECS brief
- `itemCount` 7, same ids (`wiped: false`)
- Not a silent `replace_diagram`, not a layout-only declutter

Architecture wins the mixed line.

---

## I9 — speaker / time — PASS

After the full thread (`i9-speakers.png`, `i9-speakers-bottom.png`):

- User turns: `data-speaker="user"`, label **You**, class `chat-turn-user`
- Assistant turns: `data-speaker="assistant"`, label **Board**, class `chat-turn-assistant`
- Relative time present on stored turns: `just now`, `1m ago`, `10m ago`, `19m ago` (`<time class="chat-time">`)

Live / gate rows sometimes omit `at` (empty time on the 3-card listing and on the live replace-gate bubble). Stored user/assistant replies still show relative time. Speakers stay distinct after many turns.

---

## Recurrence vs locked brief evidence

| Live repro that must not recur | This walk |
|---|---|
| Drawn ECS photo + `spread the boxes out, they overlap` → Update vs Replace | **Did not recur** (0 replace cards on I4) |
| Same board + `what's the weather` → short reply, unchanged, no cards | **Did not recur** (I3 PASS) |
| `02-drawn.png`-style capacity sentences on always-on balloons | **Did not recur** (name-only labels; hover still has description) |
| Typing during Drawing is a silent no-op | **Did not recur** (I7 queued and ran) |
| Declutter actually **moves** nodes | **Still broken** (I4 FAIL) |

---

## Artifacts

All under `docs/qa-reports/intent-qa/`:

- `walk.json` — compacted per-step dump + gate verdicts
- `00-empty.png` / `.json`
- `i1-hello`, `i1-weather`
- `i2-empty`, `i2-cards`, `i2-drawing`, `i2-drawn`, `i2-hover`
- `i3-weather`, `i3-thanks`, `i3-lunch`
- `i4-clutter`, `i4-spread`
- `i5-azure`, `i5-dislike`
- `i6-cdn`
- `i7-queued`, `i7-after`
- `i8-mixed`
- `i9-speakers`, `i9-speakers-bottom`

---

# PHASE OBSERVE-2 — I1–I9 re-walk

Date: 2026-08-25  
Phase: **OBSERVE-2 only.** No product patches. **Not a copy** of the PHASE QA table above (`intent-qa/` walk, I4 FAIL) or `intent-qa-fix/walk.json`.

Locked brief: `docs/qa-reports/intent-brief.md`. Sheet: `docs/qa-critic.md` conversation dims are out of scope here — this walk is the **intent labels** I1–I9.

Browser: **new** browser-use MCP tab (`new_tab("http://127.0.0.1:5173/")`), `Storage.clearDataForOrigin` from `about:blank`, then reload. Viewport 1280×800. CDP `Page.captureScreenshot` after `activate_tab`. Not chrome-devtools.

Health (this phase, before the first send): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; `GET http://127.0.0.1:5173/api/health` → **200**.

Dumps: `docs/qa-reports/intent-qa-observe2/walk.json` plus per-step JSON/PNG. Walk window `2026-08-25T01:10:09Z` → `01:33:17Z` (~23 min). FossFLOW Isoflow only. No `I'll keep {title}` in any assistant content this walk.

**Skeptic (this walk, filled board after I2):** `what's the weather` did **not** open Update vs Replace; `too cluttered` / `spread them out they overlap` did **not**; `actually this should be on Azure` **did**.

**Verdict: PASS** on I1–I9 for this evidence. I4 tiles **moved** (the PHASE QA walk’s I4 fail). Residuals below are not blockers for the intent router.

---

## Gate table (this walk)

| Gate | Prompt(s) | Verdict | Why |
|---|---|---|---|
| **I1** chitchat empty | `hello` / `what's the weather` | **PASS** | Spoken. `itemCount` 0. 0 cards. No 3-gate. |
| **I2** generate | photo-sharing AWS 50k → key **2** | **PASS** | 3 cards, chip **Pick a design**, approve 2 draws **8** Isoflow items. Always-on labels are **names**. Hover tooltip is name + description. |
| **I3** chitchat filled | weather / thanks / lunch | **PASS** | Short replies. Same 8 ids and tiles. **No** Update vs Replace. |
| **I4** declutter | `too cluttered` / `spread them out they overlap` | **PASS** | 0 replace cards. Same 8 ids. First line **moves** tiles (2-apart cluster → 6-apart lanes). Finish is a delta, not `I'll keep {title}`. |
| **I5** replace | Azure / I don't like this design | **PASS** | `Keep this board or replace it?` two cards quoting the ECS brief. Board unchanged. Not I3/I4. |
| **I6** surgical | `Add a CDN in front of the web app` | **PASS** | No 3-gate. Prior 8 ids remain. CloudFront already on the board; no second CDN node. Residual: no spoken surgical finish (queued `thanks` is the next user turn). |
| **I7** queue | type + Enter while running | **PASS** | `queuedSend: "thanks"`, DOM `Queued: thanks`. After Done, last user is `thanks`, assistant `You're welcome!`. |
| **I8** mixed | `cluttered, and actually put this on Azure` | **PASS** | Replace gate, not a wipe, not layout-only. Same 8 ids. |
| **I9** speaker/time | after several turns | **PASS** | `You` vs `Board`, `data-speaker` user/assistant. Relative times (`just now`, `8m ago` … `22m ago`). |

---

## Skeptic (required)

Filled = after I2 option-2 draw. Same 8 ids (`50915bc1-…` CloudFront through `857a895a-…` ElastiCache).

| Line | Must | This walk |
|---|---|---|
| `what's the weather` | **NOT** Update vs Replace | **Held.** 0 cards, phase empty, spoken “I’m not sure about your local forecast…”, tiles unchanged (`i3-weather.png`). |
| `too cluttered` / `spread them out they overlap` | **NOT** Update vs Replace | **Held.** 0 cards both times. Moves on the first line (`tiles_unchanged_after_declutter: false`). |
| `actually this should be on Azure` | **MUST** Update vs Replace | **Held.** Phase `Keep this board or replace it?`, cards **Update this board** / **Replace with a new design**, both quote `Containerized API on ECS Fargate behind ALB and CloudFront` (`i5-azure.png`). |

I3/I4 are not I5. Azure is not weather and not clutter.

---

## I1 — chitchat empty — PASS

Second origin wipe for I1 (`00-empty.png`, 0 items, 0 messages, Untitled).

| Send | Items | Cards | Assistant |
|---|---|---|---|
| `hello` | 0 | 0 | `Hello! How can I help you with your architecture board today?` |
| `what's the weather` | 0 | 0 | `I don't have live weather data, but I hope it's pleasant wherever you are.` |

`i1-hello.json` / `i1-weather.json`: `awaitingChoice` false, no `Pick a design`. Board never mutated.

---

## I2 — generate — PASS

Second wipe (`i2-empty.png`, 0 messages). Headline:

> I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?

Chip **Drafting three AWS designs** then **Pick a design**. Three cards (`i2-cards.png`):

1. Serverless photo app on CloudFront + S3 + API Gateway + Lambda + DynamoDB
2. Containerized API on ECS Fargate behind ALB and CloudFront
3. Kubernetes photo platform on EKS with ALB Ingress Controller

Key **2** + Enter. First chip **Drawing Containerized API on ECS Fargate behind ALB and CloudFront** (`i2-drawing.json`), then **Adding CloudFront**. After Done (`i2-drawn.png`): **8 items**.

| id | name | tile after draw |
|---|---|---|
| `50915bc1-61da-4214-b971-628bbd3276b5` | CloudFront | -8,4 |
| `8c83d9b5-2f76-48c3-afec-e878a1c54aac` | ALB | -6,4 |
| `b3943521-b38a-4fd5-8c41-7cb9f01df2f0` | S3 | -4,4 |
| `e2281b16-cda9-48f5-831f-e2c91873ee1e` | Cognito | -8,2 |
| `b066b764-5aa3-4896-9745-8d5e22866c9d` | ECS | -6,2 |
| `c261d0c2-ce92-44a1-874e-7dd3ea197a1b` | ECR | -4,2 |
| `534730be-9608-44cd-883c-8eb794e3115f` | Aurora | -2,2 |
| `857a895a-104e-4fd0-b6b9-21eabc0f0d55` | ElastiCache | -2,4 |

Always-on labels (`.isoflow-host p.MuiTypography-root`): `CloudFront`, `ALB`, `S3`, `Cognito`, `ECS`, `ECR`, `Aurora`, `ElastiCache`, plus zone names Public edge / App / Data. **No** `Autoscale` / `Sized for` / `Single-AZ` on balloons (`balloonHasCapacity: false`).

Hover tooltip (CloudFront, `i2-hover` + later screenshots): **CloudFront** + `Global CDN edge cache that terminates HTTPS… Absorbs read burst at 50k users.` Name-only balloon; capacity stays in `item.description`.

Finish spoke a real summary (`I kept the containerized API design on ECS Fargate… At 50k users, CloudFront and ElastiCache keep latency low…`), not `I'll keep {title}`. Residual: the paragraph also says the board still needs ECS wired to S3/Aurora/ElastiCache — honesty, not an intent fail.

---

## I3 — chitchat filled — PASS

Same 8 ids and **same tiles as I2** after each line. 0 cards. Phase never `Keep this board or replace it?`.

| Send | Assistant | Ids / tiles |
|---|---|---|
| `what's the weather` | `I’m not sure about your local forecast, but I hope it’s pleasant where you are.` | same |
| `thanks` | `You're welcome.` | same |
| `what's for lunch` | `I’m not eating today, but I hope you have something tasty lined up.` | same |

No `I'll keep`. Weather on a **filled** board is chitchat, not replace. This is the skeptic line the clutter walk lacked.

---

## I4 — declutter — PASS

PHASE QA marked I4 FAIL because Move todos were `done` and tiles did not change. **This walk moved tiles.**

| Send | Cards | Ids | Tiles | Finish |
|---|---|---|---|---|
| `too cluttered` | 0 | same 8 | **changed** | `I spread the tiles into three clear lanes—public edge, app, and data—and added the missing connections so the flow is easier to read.` |
| `spread them out they overlap` | 0 | same 8 | unchanged vs clutter (already 6 apart) | `Kept the containerized API on ECS Fargate behind ALB and CloudFront. I widened the lane spacing and moved the front-lane tiles apart so they no longer overlap.` |

After clutter (`i4-clutter.png` vs `i2-drawn.png`):

```
I2:  CloudFront (-8,4) ALB (-6,4) S3 (-4,4) Cognito (-8,2) ECS (-6,2) ECR (-4,2) Aurora (-2,2) ElastiCache (-2,4)
I4:  CloudFront (-8,4) ALB (-2,4) S3 (4,4)  Cognito (10,4) ECS (16,4) ECR (22,4) Aurora (-8,-2) ElastiCache (-2,-2)
```

Chip sequence included `Move ALB to -2,4` / `Move S3 to 4,4` / `Move Cognito to 10,4` / `Move ECS to 16,4`. `walk.json` `tiles_unchanged_after_declutter: false`.

Finish is a **delta**, not `I'll keep {title} on the board…`. Second spread did not move further (lanes already 6 tiles apart) — residual copy, not a silent replace and not the old no-op.

---

## I5 — replace — PASS

Filled board, not I3/I4 copy. Azure **must** open the gate; it did.

| Send | Phase | Cards |
|---|---|---|
| `actually this should be on Azure` | `Keep this board or replace it?` | 1 Update this board / 2 Replace with a new design |
| Escape (dismiss) then `I don't like this design` | same | same two cards |

Both cards quote `Containerized API on ECS Fargate behind ALB and CloudFront`. Items stay 8. Not chitchat, not layout-only. (`i5-azure.png`, `i5-dislike.png`)

---

## I6 — surgical — PASS

`Add a CDN in front of the web app` while filled. No architecture 3-gate. No replace cards during the run (`i7-queued.json` `isThreeGate` false, `isReplaceGate` false).

Prior 8 ids all remain. Names still CloudFront / ALB / S3 / Cognito / ECS / ECR / Aurora / ElastiCache — CloudFront was already the CDN, so no extra node. Chip `Revising leftover board edits` (~7 min until quiet).

Residual, not the I6 skip-gate: messages after the CDN user turn are the queued `thanks` then `You're welcome!`. Spoken surgical `Kept {title}. {delta}` did not land. Same class of leftover as PHASE QA I6.

---

## I7 — queue — PASS

While I6 was running (`phaseSummary`: `Revising leftover board edits`), typed `thanks` + Enter.

`i7-queued.json` / `i7-queued.png`: `queuedSend: "thanks"`, DOM **Queued: thanks**, users list did **not** yet include the follow-up (last user still `Add a CDN…`). Composer still enabled; Stop visible.

`i7-after.json` after Done: last user is `thanks`, assistant `You're welcome!`, `queuedSend` null. Follow-up was not dropped.

---

## I8 — mixed — PASS

`cluttered, and actually put this on Azure` on the filled board (`i8-mixed.png`).

- Phase `Keep this board or replace it?`
- Cards: **Update this board** / **Replace with a new design**, quoting the ECS brief
- `itemCount` 8, same ids (`wiped: false`)
- Not a silent `replace_diagram`, not a layout-only declutter

Architecture wins the mixed line.

---

## I9 — speaker / time — PASS

After the full thread (`i9-speakers.png`, `i9-speakers-bottom.png`):

- User turns: `data-speaker="user"`, label **You**, class `chat-turn-user`
- Assistant turns: `data-speaker="assistant"`, label **Board**, class `chat-turn-assistant`
- 12 user / 12 assistant in the speaker dump
- Relative time present on stored turns: `just now`, `8m ago`, `9m ago`, `11m ago`, `14m ago`, `15m ago`, `16m ago`, `20m ago`, `22m ago`

Live replace-gate bubble (I8 still up at dump) omits `at` (empty time). Stored user/assistant replies still show relative time. Speakers stay distinct after many turns.

---

## Recurrence vs locked brief evidence (this walk)

| Live repro that must not recur | OBSERVE-2 |
|---|---|
| Drawn ECS photo + `spread the boxes out, they overlap` → Update vs Replace | **Did not recur** (0 replace cards on I4) |
| Same board + `what's the weather` → short reply, unchanged, no cards | **Did not recur** (I3 PASS) |
| `02-drawn.png`-style capacity sentences on always-on balloons | **Did not recur** (name-only labels; hover still has description) |
| Typing during Drawing is a silent no-op | **Did not recur** (I7 queued and ran) |
| Declutter actually **moves** nodes | **Did not recur** (I4 tiles changed; PHASE QA still had this broken) |

---

## Residuals (not intent-router fails)

- I6 spoken finish missing when a follow-up is queued mid-run.
- Second I4 line claimed further widening with no additional tile delta (already 6 apart).
- I2 finish notes missing ECS→S3/Aurora/ElastiCache wires.
- Live 3-card / replace-gate bubbles sometimes omit `<time>`.

---

## Artifacts (OBSERVE-2)

All under `docs/qa-reports/intent-qa-observe2/`:

- `walk.json` — compacted per-step dump + skeptic + verdicts
- `00-empty.png` / `.json`
- `i1-hello`, `i1-weather`
- `i2-empty`, `i2-cards`, `i2-drawing`, `i2-drawn`, `i2-hover`
- `i3-weather`, `i3-thanks`, `i3-lunch`
- `i4-clutter`, `i4-spread`
- `i5-azure`, `i5-dislike`
- `i6-cdn`
- `i7-queued`, `i7-after`
- `i8-mixed`
- `i9-speakers`, `i9-speakers-bottom`
