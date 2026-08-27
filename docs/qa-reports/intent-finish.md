# Intent router — PHASE FINISH (I1–I9)

Date: 2026-08-25  
Phase: **FINISH.** No product patches. **Not a copy** of PHASE QA (`intent-qa.md` / `intent-qa/`, I4 FAIL) or OBSERVE-2 (`intent-qa.md` OBSERVE-2 / `intent-qa-observe2/`, I4 PASS).

Locked brief: `docs/qa-reports/intent-brief.md`  
Prior walks (not copied): `docs/qa-reports/intent-qa.md` PHASE QA + OBSERVE-2  
Sheet: `docs/qa-critic.md` conversation dims scored from **this** I-walk only. C1–C10 were not re-walked as a separate conversation critic.

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
Browser: **new** browser-use MCP tab (`new_tab("http://127.0.0.1:5173/")`), `Storage.clearDataForOrigin` from `about:blank`, then reload. Viewport 1280×800. CDP `Page.captureScreenshot` after `activate_tab(target)`. Not chrome-devtools.

Health (this phase, before the first send): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; `GET http://127.0.0.1:5173/api/health` → **200**.

Dumps: `docs/qa-reports/intent-finish/walk.json` plus per-step JSON/PNG. Walk window `2026-08-25T01:38:19Z` → `01:58:15Z` (~20 min). FossFLOW Isoflow only. No `I'll keep {title}` in any assistant content this walk.

`make test` this phase: **300 passed**, 2 warnings (DeepEval `asyncio.iscoroutinefunction` deprecation). `tests/evals/` ignored by design.

**Skeptic (this walk, filled board after I2):** `what's the weather` did **not** open Update vs Replace; `too cluttered` / `spread them out they overlap` did **not**; `actually this should be on Azure` **did**.

**Verdict: PASS** on live **I3** (chitchat filled), **I4** (declutter), **I5** (replace) plus `make test` green. I1–I2 and I6–I9 also held on this evidence. Residuals below are minors, not blockers. Do not inflate: this I2 drew **5** items (not the 7/8 of prior walks), I4 finish copy claimed a fold that the board did not do, and queued `thanks` mashed onto the I6 spoken paragraph.

No login / signup / sessions / OAuth / CSRF / browser keys were added.

---

## Pass bar

| Critic | Min dim | Average | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Intent gates I3 / I4 / I5 (live, this walk) | — | PASS / PASS / PASS | **0** | **0** | **PASS** |
| Conversation (I-walk only) | **4** | **4.5** | **0** | **0** | **PASS** |
| `make test` | — | **300 passed** | — | — | **PASS** |

Architecture quality was not re-scored as the headline critic. I2 draw: **5** items (ALB, ECS Web, ECS API, RDS, ElastiCache), name-only balloons, hover tooltip name + description, three zone rectangles (Public edge / App / Data). Connectors are visible on the screenshots.

Ship for this brief: **PASS**. Auth / accounts are out of scope and were not implemented.

---

## Gate table (this walk)

| Gate | Prompt(s) | Verdict | Why |
|---|---|---|---|
| **I1** chitchat empty | `hello` / `what's the weather` | **PASS** | Spoken. `itemCount` 0. 0 cards. No 3-gate. |
| **I2** generate | photo-sharing AWS 50k → key **2** | **PASS** | 3 cards, chip **Pick a design**, approve 2 draws **5** Isoflow items. Always-on labels are **names**. Hover tooltip is name + description. |
| **I3** chitchat filled | weather / thanks / lunch | **PASS** | Short replies. Same 5 ids and tiles as I2. **No** Update vs Replace. |
| **I4** declutter | `too cluttered` / `spread them out they overlap` | **PASS** | 0 replace cards. Same 5 ids. **Both** lines move tiles. Finish is a delta, not `I'll keep {title}`. |
| **I5** replace | Azure / I don't like this design | **PASS** | `Keep this board or replace it?` two cards quoting the ECS brief. Board unchanged. Not I3/I4. |
| **I6** surgical | `Add a CDN in front of the web app` | **PASS** | No 3-gate. Prior 5 ids remain. New `CloudFront CDN` node. Residual: queued `thanks` mashed onto the surgical finish paragraph. |
| **I7** queue | type + Enter while running | **PASS** | `queuedSend: "thanks"`, DOM `Queued: thanks`. After Done, last user is `thanks`. Follow-up was not dropped. |
| **I8** mixed | `cluttered, and actually put this on Azure` | **PASS** | Replace gate, not a wipe, not layout-only. Same 6 ids. |
| **I9** speaker/time | after several turns | **PASS** | `You` vs `Board`, `data-speaker` user/assistant. Relative times (`just now`, `2m ago` … `17m ago`). |

---

## Skeptic (required)

Filled = after I2 option-2 draw. Same 5 ids (`d673d0d9-…` ALB through `21451446-…` ElastiCache).

| Line | Must | This walk |
|---|---|---|
| `what's the weather` | **NOT** Update vs Replace | **Held.** 0 cards, phase empty, spoken “I can't check the weather, but I hope it's sunny where you are!”, tiles unchanged (`i3-weather.png`). |
| `too cluttered` / `spread them out they overlap` | **NOT** Update vs Replace | **Held.** 0 cards both times. Moves on **both** lines (`tiles_unchanged_after_declutter: false`). |
| `actually this should be on Azure` | **MUST** Update vs Replace | **Held.** Phase `Keep this board or replace it?`, cards **Update this board** / **Replace with a new design**, both quote `Containers on ECS` (`i5-azure.png`). |

I3/I4 are not I5. Azure is not weather and not clutter.

---

## I1 — chitchat empty — PASS

Second origin wipe for I1 (`00-empty.png`, 0 items, 0 messages, Untitled).

| Send | Items | Cards | Assistant |
|---|---|---|---|
| `hello` | 0 | 0 | `Hello there! What architecture can I help you design today?` |
| `what's the weather` | 0 | 0 | `I'm not connected to live weather data, but I hope it's nice where you are.` |

`i1-hello.json` / `i1-weather.json`: `awaitingChoice` false, no `Pick a design`. Board never mutated. Residual: in-flight chip on hello flashed **Updating the board**.

---

## I2 — generate — PASS

Second wipe (`i2-empty.png`, 0 messages). Headline:

> I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?

Chip **Pick a design**. Three cards (`i2-cards.png`):

1. Serverless on AWS
2. Containers on ECS
3. Kubernetes on EKS

Key **2** + Enter. Snapshot ~1.5s later (`i2-drawing.json`): chip **Adding ALB**, user `Use option 2: Containers on ECS`. After Done (`i2-drawn.png`): **5 items**.

| id | name | tile after draw |
|---|---|---|
| `d673d0d9-cda6-4aa0-9e1c-1b737a135dda` | ALB | -8,4 |
| `d6a5f3a8-3ef3-4cef-bac8-0255fadfbb75` | ECS Web | -4,0 |
| `80d108a0-6c11-4e79-83e3-90983a161c4e` | ECS API | 0,0 |
| `17e070bf-ae30-48cb-b327-182f554ac3ed` | RDS | 6,-4 |
| `21451446-c00d-4477-a77a-bdb90950f386` | ElastiCache | 2,-4 |

Always-on labels (`.isoflow-host p.MuiTypography-root`): `ALB`, `ECS Web`, `ECS API`, `RDS`, `ElastiCache`, plus zone names Public edge / App / Data. **No** `Autoscale` / `Sized for` / `Single-AZ` on balloons (`balloonHasCapacity: false`).

Hover tooltip (ALB, `i2-hover.json`): **ALB** + `Application Load Balancer terminates HTTPS and routes requests to ECS web service; scales automatically to handle 50k users.` Name-only balloon; capacity stays in `item.description`.

Finish spoke a real summary (`Containers on ECS it is. I placed an ALB in front of the ECS Web and ECS API services…`), not `I'll keep {title}`. Residual: first captured chip after confirm is **Adding ALB**, not `Drawing {title}` (Drawing may have been shorter than the poll). Live model drew 5 items, not 7/8.

---

## I3 — chitchat filled — PASS

Same 5 ids and **same tiles as I2** after each line. 0 cards. Phase never `Keep this board or replace it?`.

| Send | Assistant | Ids / tiles |
|---|---|---|
| `what's the weather` | `I can't check the weather, but I hope it's sunny where you are!` | same |
| `thanks` | `You're welcome!` | same |
| `what's for lunch` | `I'm not sure, but a sandwich sounds pretty good right now.` | same |

No `I'll keep`. Weather on a **filled** board is chitchat, not replace. This is the skeptic line the clutter walk lacked.

---

## I4 — declutter — PASS

PHASE QA marked I4 FAIL because Move todos were `done` and tiles did not change. OBSERVE-2 moved tiles. **This walk also moved tiles** — independent of OBSERVE-2.

| Send | Cards | Ids | Tiles | Finish |
|---|---|---|---|---|
| `too cluttered` | 0 | same 5 | **changed** | `Kept Containers on ECS. I folded ECS Web and ECS API into one ECS service tier and spread the nodes so the board now shows ALB, ECS, RDS, and ElastiCache cleanly.` |
| `spread them out they overlap` | 0 | same 5 | **changed again** | `Kept Containers on ECS. I spread the tiles apart so ALB, ECS, RDS, and ElastiCache no longer overlap.` |

Tiles:

```
I2:       ALB (-8,4)  ECS Web (-4,0)  ECS API (0,0)   RDS (6,-4)   ElastiCache (2,-4)
I4 clutter: ALB (-10,6) ECS Web (-4,2)  ECS API (2,-2)  RDS (14,-10) ElastiCache (8,-6)
I4 spread:  ALB (-8,8)  ECS Web (-2,4)  ECS API (4,0)   RDS (2,-6)   ElastiCache (8,-6)
```

`walk.json` `tiles_unchanged_after_declutter: false`. Finish is a **delta**, not `I'll keep {title} on the board…`. Residual: the clutter paragraph claims ECS Web and ECS API were folded into one service; both ids remain on the board. That is spoken-vs-board honesty, not a silent replace and not the old no-op.

---

## I5 — replace — PASS

Filled board, not I3/I4 copy. Azure **must** open the gate; it did.

| Send | Phase | Cards |
|---|---|---|
| `actually this should be on Azure` | `Keep this board or replace it?` | 1 Update this board / 2 Replace with a new design |
| Escape (dismiss) then `I don't like this design` | same | same two cards |

Both cards quote `Containers on ECS` (`Keep the Containers on ECS (Put the web app and API on ECS behind an ALB, with RDS and ElastiCache in private subnets) and edit in place.` / `Replace the Containers on ECS; you'll pick a new architecture next.`). Items stay 5. Not chitchat, not layout-only. (`i5-azure.png`, `i5-dislike.png`)

---

## I6 — surgical — PASS

`Add a CDN in front of the web app` while filled. No architecture 3-gate. No replace cards during the run (`i7-queued.json` `isThreeGate` false, `isReplaceGate` false). Chip **Adding CloudFront CDN**.

Prior 5 ids all remain. Board grew to **6** (`CloudFront CDN` `784c791f-…`).

Residual: messages after the CDN user turn are queued `thanks`, then one assistant paragraph `Kept Containers on ECS and added CloudFront CDN in front of the ALB… You're welcome!` — surgical `Kept {title}. {delta}` landed, but the queued chitchat was mashed into the same spoken reply instead of a second Board turn.

---

## I7 — queue — PASS

While I6 was running (`phaseSummary`: `Adding CloudFront CDN`), typed `thanks` + Enter.

`i7-queued.json` / `i7-queued.png`: `queuedSend: "thanks"`, DOM **Queued: thanks**, users list did **not** yet include the follow-up (last user still `Add a CDN…`). Composer still enabled; Stop visible. Send stayed on screen.

`i7-after.json` after Done: last user is `thanks`, `queuedSend` null. Follow-up was not dropped.

---

## I8 — mixed — PASS

`cluttered, and actually put this on Azure` on the filled board (`i8-mixed.png`).

- Phase `Keep this board or replace it?`
- Cards: **Update this board** / **Replace with a new design**, quoting the ECS brief
- `itemCount` 6, same ids (`wiped: false`)
- Not a silent `replace_diagram`, not a layout-only declutter

Architecture wins the mixed line.

---

## I9 — speaker / time — PASS

After the full thread (`i9-speakers.png`, `i9-speakers-bottom.png`):

- User turns: `data-speaker="user"`, label **You**, class `chat-turn-user`
- Assistant turns: `data-speaker="assistant"`, label **Board**, class `chat-turn-assistant`
- 12 user / 12 assistant in the speaker dump
- Relative time present on stored turns: `just now`, `2m ago`, `4m ago`, `8m ago`, `10m ago`, `11m ago`, `15m ago`, `17m ago`

Live replace-gate bubble (I8 still up at dump) omits `at` (empty time). Stored user/assistant replies still show relative time. Speakers stay distinct after many turns.

---

## Recurrence vs locked brief evidence (this walk)

| Live repro that must not recur | FINISH |
|---|---|
| Drawn ECS photo + `spread the boxes out, they overlap` → Update vs Replace | **Did not recur** (0 replace cards on I4) |
| Same board + `what's the weather` → short reply, unchanged, no cards | **Did not recur** (I3 PASS) |
| `02-drawn.png`-style capacity sentences on always-on balloons | **Did not recur** (name-only labels; hover still has description) |
| Typing during Drawing is a silent no-op | **Did not recur** (I7 queued and ran) |
| Declutter actually **moves** nodes | **Did not recur** (I4 tiles changed on both lines; PHASE QA still had this broken) |

---

## Conversation scores (1–5)

Scored from **this** walk’s screenshots + dumps, not from the OBSERVE-2 table. Vague C1 (`design a payments API`) was **not** re-walked this finish — dim 1 is the skip-on-specified side only.

| # | Dimension | Score | Live evidence (this walk) | Pass |
|---|---|---|---|---|
| 1 | Clarifying questions | 4 | I2 headline (AWS + 50k) skipped extra interview and went to three cards. Vague empty-board clarify was not re-walked here. | PASS |
| 2 | Usefulness of options | 5 | Trio is class-distinct: Serverless on AWS / Containers on ECS / Kubernetes on EKS, all 50k AWS. | PASS |
| 3 | Choice-gate smoothness | 5 | Chip **Pick a design**. Composer enabled. Key 2 then Enter posted `Use option 2: Containers on ECS`. Escape on I5/I6 unfreezes, items unchanged. | PASS |
| 4 | Post-choice honesty | 4 | Confirm is `Use option 2: Containers on ECS`. First captured chip is **Adding ALB**, not `Drawing {title}` and not Drafting. Score 4, not 5. | PASS |
| 5 | Alternative re-selection | 5 | Filled dislike → Update vs Replace, not chitchat. | PASS |
| 6 | Update vs replace clarity | 5 | Azure and mixed open the 2-card gate quoting `Containers on ECS`. Update path is not taken; board ids stay. Not a silent wipe. | PASS |
| 7 | Topic currency | 5 | Weather/thanks/lunch are chitchat. Clutter/spread are declutter. Azure/dislike/mixed are replace. Surgical CDN is add, not 3-gate. | PASS |
| 8 | Transcript honesty | 5 | Assistant listing persists (`Pick a design:` + titles). Approve appends `Use option 2: Containers on ECS`. | PASS |
| 9 | Friendliness | 4 | Hello / weather / thanks / lunch never say “I only edit this architecture board”. No `I'll keep {title}`. Residual: I4 claims a fold the board did not do; I6+thanks mashed; hello chip **Updating the board**. | PASS |
| 10 | Clarity of state | 4 | Pick a design / Adding … / Done / Stopped / Keep this board or replace it? / Queued: thanks. Residual: **Updating the board** flash; live gate bubbles omit `<time>`; mashed I6/I7 reply. | PASS |

Average: **4.5** (45 / 10). Dimensions ≥ 4: **10**. Blockers: **0**. Majors: **0**.

Conversation bar: **PASS**.

---

## Remaining minors

Not blockers. Do not treat these as a copied OBSERVE-2 list.

- I4 clutter finish claims ECS Web + ECS API were folded into one service; both ids remain.
- I2 first captured chip after key-2 is **Adding ALB**, not `Drawing {title}`.
- Hello (and I6 start) flash **Updating the board**.
- Queued I7 `thanks` is a separate user turn but the spoken reply is mashed onto the I6 surgical paragraph (`…You're welcome!`).
- Live 3-card / replace-gate bubbles sometimes omit `<time>`.
- I2 live draw is **5** items (no CloudFront until I6). Prior walks had 7–8. Intent gate still holds; do not score this as 8.
- Dump helper reads `model.connectors` (0) while the canvas clearly has edges — dump bug, not a missing-connector ship fail.

---

## Hard rules (spot-check)

- FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`. No `create_agent` / `create_react_agent` in `server/app`.
- `OPENCODE_KEY` not in the page or chat POST bodies (composer posts `messages` / `diagram` / `choice` / `options` / `brief`).
- 3-card architecture gate only. No 4th card. No login.
- Graph still `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish`.

---

## Artifacts (FINISH)

All under `docs/qa-reports/intent-finish/`:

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
