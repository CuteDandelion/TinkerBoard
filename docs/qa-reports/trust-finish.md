# Trust — PHASE FINISH

Date: 2026-08-26  
Phase: **FINISH.** No product patches. **Not a copy** of BREAK, VERIFY, or QA. **Did not copy a prior PASS.**

Locked brief: `docs/qa-reports/trust-brief.md` (rewritten this phase as a product Brief — not a Do-it wizard, not How I got here).  
Verify (code, pytest, DeepEval — **did not re-walk live T-gates**): `docs/qa-reports/trust-verify.md`  
Break (Oaxaca / earlier live, **not** this ship stamp): `docs/qa-reports/trust-break.md`  
DeepEval policy: `docs/qa-reports/deepeval.md`  
Live critic (QA round 3, Aosta, 22 user turns): `docs/qa-reports/trust-qa.md` + `docs/qa-reports/trust-qa/walk.json`  
Gate close: `docs/qa-reports/trust-gate.md` (tinkerboard-trust-5 → follow-up tinkerboard-trust-6)

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
This FINISH re-checked health, `make test`, and `make eval-deepeval`. It **did not** re-walk T1–T13 in a new browser session. Product was not patched after QA round 3 failed T12/T13. Live T-gate evidence is that Aosta walk (unseen letter, not photo-sharing 50k, not payments API).

Health (this phase, before writing):

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` |
| Vite `http://127.0.0.1:5173/` | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |

`make test` this phase: **406 passed**, 2 warnings (DeepEval `asyncio.iscoroutinefunction` deprecation), 1.09s.  
`make eval-deepeval` this phase: **47 passed**, 5 warnings, 72.19s. Evaluation model **`glm-5.3`**. Conversation Completeness **1.0**, Brief persistence **1.0**. Not stubbed. Not skip-on-missing-params. Judge ≠ `kimi-k2.7-code`. `.env` has `OPENCODE_MODEL=kimi-k2.7-code` and **no** `OPENCODE_JUDGE_MODEL`.

No login / signup / sessions / OAuth / CSRF / browser keys were added.

---

## Verdict

**FAIL.** Required live gates **T1 T3 T9 T11 hold. T12 T13 do not.** Lookup todos appeared when icon searches ran. Update/Replace descriptions are **not** specific after both paths on the live board. Judge is glm-5.3 (not Kimi). `make test` green. `make eval-deepeval` passed (not skip-only). Goldens are unseen letters, not clones of photo-sharing / CDN / payments.

Awkwardness on the long thread **3 / 5** (bar ≥ 4). Friendliness walked dims ~**3.8**. Architecture generate snapshot **4.0**. Conversation flexibility **3 / 5**.

Ship for this brief: **FAIL**. Do not inflate VERIFY’s 14 code checks or BREAK’s Oaxaca long-thread PASS over the later Aosta live fail.

---

## Pass bar (this phase)

| Critic | Need | This phase | Bar |
|---|---|---|---|
| Live T1 T3 T9 T11 T12 T13 (unseen long letter) | all hold | T12 T13 **FAIL** | **FAIL** |
| Lookup todos on Done | Search icons / Search the web in the one todo list | **held** (T9) | PASS |
| Specific descriptions after Update **and** Replace+draw | role + capacity, distinct sentences, no generic defaults | **FAIL** (T13) | **FAIL** |
| Judge ≠ Kimi | default `glm-5.3` or `deepseek-v4-flash` | **glm-5.3**, chat `kimi-k2.7-code` | PASS |
| `make test` | green | **406 passed** | PASS |
| `make eval-deepeval` | pass or skip-only, never stub | **47 passed**, glm-5.3, not skip | PASS |
| Goldens | not photo-sharing / CDN / payments / hello / weather / web-api-postgres | banned headlines asserted absent | PASS |
| Login | do not add | none added | PASS |

Blockers **2**. Majors **3**. Minors below. Auth / accounts out of scope.

---

## Gate table (live = QA round 3 Aosta)

Letter: Matteo Ferraro / Cantina Valle d'Aosta / 42,000 bottles / 4 concurrent cellar hands / ~60 samples/min / **Postgers** / **no kubernetess** / please sketch 3 / please suggest another. Dumps under `docs/qa-reports/trust-qa/`. `walk.json` `passed: false`.

| Gate | Verdict | Why |
|---|---|---|
| **T1** hello / weather | **PASS** | Spoken. items 0. 0 cards. Chip **Writing a reply**. Never Updating the board / Thinking. `t1-hello.json` / `t1-weather.json`. |
| **T2** unseen architecture letter | **PASS** (not a ship-required gate this phase) | Exactly 3 cards, items 0, composer on. No 4th card. No k8s. `t2-cards.json`. |
| **T3** after key 2 | **PASS** | items **0**. One **Confirm** (`do-it` only, no `change-plan`). Todos visible. Composer on. Type Redis kept HA pair and added Redis todos. NL `looks good` drew. Chip **Adding HAProxy**. `t3-plan.json` / `t3-revise.json`. |
| **T4** quality after draw | **PASS** (residual Stop) | items 6, connectors 6, minGap 4, 3 zone colors. Hover name+description. Leftover connect-to-missing-name forced **Stop**. |
| **T5** idempotent connect | **PASS** | Requested unordered pair still count 1. |
| **T6** wipe / redraw | **PASS** | Update vs Replace. Board not wiped until confirm. Later Replace+draw is T13/B1. |
| **T7** surgical edge cache | **PASS** | Confirm only. Prior ids remained. Not the banned CDN headline. |
| **T8** filled chitchat | **PASS** | Spoken, 0 preview, 0 replace, ids unchanged. |
| **T9** one work trail | **PASS** | Done = todos including `Search icons for haproxy` / `postgres` / `edge cache` / `cdn` / `raspberry pi` / `mqtt broker` plus Add/Connect. **0** Tools expander. **0** `.activity-line` / `.tool-line`. **0** How I got here. **0** tool JSON. `t9-tools.json`. `walk.json`: `howIGotHere: false`, `toolsExpander: false`, `activityLineCount: 0`. |
| **T10** Observability | **PASS** | Default off. Footer Observability. On: History/Diagram/Brief bytes+percent. No `unknown`. |
| **T11** please suggest another | **PASS** | Filled board → **Update / Replace**. items 7 unchanged. Composer on. `freezePhrase` false. Residual: chip flashed **Drafting three designs**. `t11-suggest-another.json`. |
| **T12** long thread (22 turns) | **FAIL** | Composer usable. No `I only edit this architecture board`. Awkwardness **3**: leftover execute/Stop ×4, first MQTT no-op, Replace stacked, spoken/board mismatch, lingering **Stopped** chips. |
| **T13** descriptions after Update and Replace+draw | **FAIL** | Update: `Kept the HA pair… What would you like to update` — copy unchanged. Replace+confirm **did not wipe**; 14 items (HA pair + Redis + edge + Pi + Mosquitto **plus** Starlink / pfSense / nginx / App VM single-node / Synology). New copy: `carries plant-specific {name} work operators actually run.` Redis still `In-memory cache in front of the primary store.` Finish spoken still listed the three designs. `t13-update.json` / `t13-replace-done.json` / `walk.json` `final_items: 14`. |

---

## Why ship is FAIL (do not paper over)

**B1 — T13 Replace+draw stacked.** After Replace → Single fortified VM → `looks good`, execute started **Adding Starlink modem** with the old nine names still on the canvas (`t13-replace-drawing.json`). Settled board: **14** items. Spoken: `Pick a design: 1. Single fortified VM stack…` while two architectures sat together.

**B2 — T13 descriptions generic after both paths.** After Update (`t13-update.json`) Redis remained `In-memory cache in front of the primary store.` After Replace, Starlink/pfSense used the banned plant-specific template; App VM single-node `Runs the site application on a dedicated VM.`; same sentence shape on two new nodes. Letter numbers (42,000 bottles, 60 samples/min, managed vs self-hosted) did not land on the new boxes.

Pytest for description rewrite **passes** (`trust-verify.md` check 11). Live hover after both paths **does not**. Goldens are not a substitute.

**T12 awkwardness 3** is the same thread: leftover **Connect Redis to Postgres For The Cellar-hand Cache, Keep** forced Stop; named Raspberry Pi / Mosquitto ignored on the first try (`Kept HA pair of VMs.`); Update asked a multiple-choice instead of rewriting; two **Stopped** expanders lingered next to later Done.

BREAK’s Oaxaca 11-turn walk (`trust-break.md`) is **not** this stamp. That walk passed a long thread on a different letter before round 3. QA round 3 is later and failed. VERIFY explicitly did not re-walk live T-gates.

---

## What did hold (not a green stamp)

- **T1** honest chips / empty chitchat. Chip **Writing a reply**. Never Updating the board / Thinking.
- **T3** conversational preview. One Confirm. Board empty until `looks good`. Type-to-revise added Redis instead of drawing.
- **T9** one list. Lookups are todos. No Tools expander. No How I got here.
- **T11** suggest another is Update vs Replace, not freeze, not silent redraw.
- Runbook paste with `do NOT wipe` **did not** reopen Replace (`t12-runbook.json`).
- 3-design on empty. Composer on the whole thread. Isoflow only. `htmlHasKey` false.
- Idempotent connect, `MIN_GAP=3`, wipe **gate** (not the later wipe itself), Observability default off.

---

## DeepEval + goldens (this phase)

| Check | Result |
|---|---|
| Judge id | `glm-5.3` (`DEFAULT_JUDGE_MODEL`). Never `OPENCODE_MODEL`. Fallback `deepseek-v4-flash`. Temperature 1. |
| Chat | `kimi-k2.7-code` |
| This run | 47 passed. GEval scores 1.0 / 1.0, reason text from glm-5.3, `error=None`. |
| Residual | Live glm-5.3 GEval is canned GAME chitchat (`test_chitchat_game_glm_judge`). Long letters are constraint-scored in the same 47, not GEval’d one-by-one. Does not fail the eval command. |
| Goldens | `server/tests/evals/live_break_goldens.py`. Helsinki vet, Accra radio, dark kitchen, cycling federation, Oaxaca mezcal, Ulaanbaatar, Hobart, Reykjavík greenhouse, … Outcomes = gate / mutated? / named box / no k8s. **No** `expected_items` CloudFront+RDS. |
| Banned headlines | Asserted absent from dataset blob (`server/tests/test_eval_dataset.py`). No `arch-aws-photo` / `surg-web-api-postgres` / `conv-c2-photo`. |
| Residual | `scripts/eval_prompts.py` still holds the old overfit bank for `make eval-live`. That is **not** `make eval-deepeval`. |

---

## Blockers / majors / minors

### Blockers (2)

| id | Gate | Note |
|---|---|---|
| B1 | T13 | Replace+confirm stacked a second architecture onto the HA pair (14 items). |
| B2 | T13 | Update left generic copy. Replace+draw used banned/template sentences. |

### Majors (3)

| id | Note |
|---|---|
| M1 | Leftover execute / Stop ×4 on one thread. Connect to a mangled missing name. **Stopped** expander lingered as a chip. |
| M2 | Named surgical (`Raspberry Pi Vineyard Gateway` / `Mosquitto MQTT Broker`) ignored on the first try. |
| M3 | Update is a dead-end (`Kept {title}. What would you like to update — …`) until the user re-plans. **Drafting three designs** still flashes on suggest-another / runbook / rewrite. |

### Minors

| id | Where | Note |
|---|---|---|
| m1 | `web/src/styles/app.css` `.activity-line` | Dead CSS. Not rendered. |
| m2 | `finish.py` / `storage.ts` `rationale` | SSE still emits rationale. UI does not show How I got here. |
| m3 | `sse.ts` `formatToolLine` | Unused alias. No ToolsExpander consumer. |
| m4 | `main.py` `done_payload` `"unknown"` default | Landmine if a debug key is present without a value. Panel did not print `unknown` live. |
| m5 | `role_description` fallback | `is a dedicated {name} node in this design` + capacity. Not the banned whole-string list. Same-shape leftover. |
| m6 | `scripts/eval_prompts.py` | Old photo-sharing / CDN / payments bank. DeepEval goldens do not use it. |
| m7 | DeepEval GEval coverage | glm-5.3 grades canned chitchat, not the 2–4 paragraph letters. |
| m8 | Preview Send button | Hidden when `awaitingChoice && !draft.trim()`. Textarea stays enabled. Type-to-revise still works. |
| m9 | `isPlanGate` / `change-plan` | Client still recognizes a sibling card the server no longer emits. |
| m10 | T2 trio quality | Generic on-prem titles (Single VM / HA pair / Bare-metal). Gate is 3, no k8s. |
| m11 | T4 hover config | App VM A hover had name+description; config clause empty on generate snapshot. |
| m12 | T8 thanks chip | **Working on your question** (allowed fallback), not Writing a reply. |
| m13 | T11 chip flash | **Drafting three designs** before Keep this board or replace it? |
| m14 | T5 spoken | Talked about Redis placement rather than “already connected”. Pair count still 1. |
| m15 | Unused Stopped rows | After M1, extra Stopped expanders remain in the open thread (also a T12 feel issue). |

None of the minors would pass T12/T13.

---

## Already shipped (spot-checked, do not revert)

Idempotent `connect`. Chebyshev `MIN_GAP=3`. Honest chips (no Updating the board / Thinking). Wipe still **asks** Update vs Replace. Observe stacked + sparse. QA timeout + QA may replan. Tooltip config clause. One todo trail including lookups. No Tools expander. No How I got here. Observability default off. Conversational one-Confirm preview. Isoflow. No login. 3-design on empty. Judge default `glm-5.3`. Keep-the-board runbook. k8s ban across the thread.

---

## Do not restore

- Tools expander / `.activity-line` beside todos
- How I got here / rationale UI
- 2-card **Do it / Change the plan** as the confirm path
- Debug rows that print `unknown`
- Judge defaulting to Kimi / `OPENCODE_MODEL`
- Login

Follow-up is **tinkerboard-trust-6**: Replace must wipe then draw; Update must rewrite generic copy; drop connect-to-missing-name leftovers; first-try named surgical; no lingering Stopped chip. Re-walk T12/T13 on a **new** unseen long letter. Do not stamp this file PASS.
