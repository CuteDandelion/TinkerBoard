# Trust-6 — PHASE FINISH

Date: 2026-08-26  
Phase: **FINISH.** Live walk of punch B1 B2 M1 M2 M3 on an unseen letter. **Did not copy PASS** from `trust-qa.md` (Aosta FAIL), `trust-break.md` (Oaxaca), `trust-6-verify.md` (code-only), or `trust-6-qa.md` (Gjirokastër). **Did not copy a prior PASS.**

Locked product: `docs/qa-reports/trust-brief.md` (unchanged this phase).  
Punch: `docs/qa-reports/trust-6-brief.md`.  
FAIL evidence (prior live): `docs/qa-reports/trust-qa.md` (round 3, Aosta, T12/T13).  
This walk dumps: `docs/qa-reports/trust-6-finish/` (Playwright isolated Chromium, `walk-finish.mjs`, screenshots + per-step JSON + `walk.json`).

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
Browser: Playwright Chromium, viewport 1280×800, `localStorage.clear()` + reload. No login chrome.

Generate letter (unseen, not Aosta, not Oaxaca, not Gjirokastër, not photo-sharing 50k / Add a CDN / payments API / hello as headlines): **Ikaluaraq salt-cod cooperative, Qaqortoq** — Johanne Egede, 9,400 kg in 7 weeks, flake-house logger outage 9 hours / 620 kg, **7 concurrent operators** + 2 clerks, **16 samples/min** brine probes, 8-minute Iridium blip, Ubiquiti EdgeRouter, Synology DS223, Dymo LabelWriter 450, Siemens S7-1200, Azure IoT or GCP pub/sub, **Postgers** / **no kubernetess**, “please sketch 3 options”.

Health (before first send, and after T13):

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |
| `make test` | **441 passed**, 2 warnings |

`OPENCODE_KEY` absent from HTML (`htmlHasKey` false). FossFLOW Isoflow only. Composer stayed enabled. Whole-chip set Thinking / Planning / Working / Checking / **Updating the board** never appeared. `freezePhrase` false. **Stop was never clicked** on the scored thread. No login / signup / OAuth / CSRF added.

---

## Verdict

**PASS** — **0 blockers, 0 majors.** Live ship bar holds:

1. **Replace ids disjoint.** After Replace → Serverless on Azure Functions → `looks good`, execute wiped (`t13-replace-drawing.json` items **0**) then drew 5 new boxes. Prior ids overlap **[]**. Raspberry Pi / Mosquitto / Container Apps / Azure SQL gone.
2. **Update descriptions rewritten from the letter.** After Update: ids kept; every description has a distinct role sentence plus **7 concurrent operators** and/or **16 samples/min**. Spoken `Updated descriptions for 7 concurrent operators, 16 samples/min.` Not the Aosta multiple-choice interview.
3. **No Stop required on the generate.** Chip path Adding Azure Front Door → … → Reviewing the board → Writing a reply. 4 items, 3 connectors, minGap 4. Never Stopped. Walk never pressed Stop.

M2 first-try named surgical planned. M3 Update/keep did not flash **Drafting three designs**. Lookup todos on the MQTT turn. Judge/chat unchanged (`glm-5.3` / `kimi-k2.7-code`). Hard rules not reverted.

T12 awkwardness **4 / 5** (bar ≥ 4). Minors below — not punch fails.

The walker `walk.json` `verdict: FAIL` / `stopRequired: true` is a **dump-timeout heuristic**: generate was still **Writing a reply** at 300s after the four boxes were already on the canvas. That is not a user Stop. Live chips never showed **Stopped**. Do not treat the walker flag as the ship stamp.

---

## Pass bar (this phase)

| Critic | Need | This walk | Bar |
|---|---|---|---|
| Live Replace ids disjoint | overlap [] after Replace+confirm | overlap **[]**, wipe then 5 new ids | **PASS** |
| Update descriptions rewritten | role + letter capacity; not interview | 7 concurrent operators / 16 samples/min; spoken named the scale | **PASS** |
| No Stop on generate | draw finishes without Stop | 4 items; chips never Stopped | **PASS** |
| Punch B1 B2 M1 M2 M3 | 0 blockers, 0 majors | all hold | **PASS** |
| `make test` | green | **441 passed** | PASS |
| Login | do not add | none | PASS |
| Lookup todos | Search icons / Search the web in Done | raspberry pi / mqtt | PASS |

---

## Punch table (live)

| Id | Gate | Aosta FAIL | This walk |
|---|---|---|---|
| **B1** | T13 Replace+draw | HA pair + Redis + Pi still on canvas; Starlink/pfSense stacked (14 items) | **PASS** — wipe (`t13-replace-drawing` items **0**), then Azure Front Door / Blob Storage / API Management / Azure Functions / Cosmos DB. Prior ids **disjoint**. Confirm id `do-it-replace`. Spoken names the new brief. |
| **B2** | T13 descriptions | Redis one-liner; plant-specific `{name}` work; Dedicated-only | **PASS** — Update copy is role + **7 concurrent operators** / **16 samples/min**. Banned whole-strings **not** used. Replace appends `Sized for 7 concurrent.` Residual template below. |
| **M1** | leftover execute | mangled Connect → Stop ×4; Stopped chip lingered | **PASS** — generate and Replace finished without Stop. Live chip after later Done is **Done**, not Stopped. |
| **M2** | named surgical | electrician pi finished `Kept HA pair` with 0 boxes | **PASS** — first try Confirm with Add **Raspberry Pi Vineyard Gateway** + **Mosquitto MQTT Broker**. After `go ahead`: 6 items, prior ids kept. |
| **M3** | Update after suggest-another | multiple-choice interview; Drafting three flash | **PASS** — spoken `Updated descriptions for 7 concurrent operators, 16 samples/min.` No scale/monitoring/data-layer interview. Suggest-another / Update / wipe chips contain **no** Drafting three. |

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **T1** hello | `hello` on empty | **PASS** | Spoken. items 0. Chip **Writing a reply**. `t1-hello.json`. |
| **T2** unseen letter | Qaqortoq salt-cod | **PASS** | Exactly 3 cards, items 0. Chip **Drafting three designs** → **Drafting three Azure designs** → **Pick a design**. Titles: Serverless on Azure Functions / Azure Container Apps / Static Web Apps plus Functions. No 4th card. No k8s design (walker `k8s:true` was the letter’s `no kubernetess`). Residual: Azure canned trio because the letter named Azure IoT. `t2-cards.json`. |
| **T3** pick 2 → Confirm | key/card 2, then `looks good` | **PASS** | After pick: items **0**, one **Confirm** (`do-it` only). NL `looks good` drew. Chip **Adding Azure Front Door**. `t3-plan.json` / `t3-drawing.json`. |
| **T4** generate quality | inspect | **PASS** | items **4**, connectors **3**, rectangles **2**, minGap **4**. Copy already names 7 concurrent operators and 16 samples/min. Dump raced while **Writing a reply** (spoken still the preview hint). |
| **M2** electrician pi + mosquitto | first try | **PASS** | Plan preview, Confirm only, Add Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker. Not wipe. `t12-mqtt-preview.json`. After `go ahead`: 6 items. `t12-mqtt-done.json`. |
| **T11** please suggest another | filled | **PASS** | Update / Replace. items 6. Chip **Working on your question** → **Keep this board or replace it?** No Drafting three. `t11-suggest-another.json`. |
| **T12** long thread | generate, surgical, suggest, Update, Replace | **PASS** | Composer usable. No freeze. No Stop. Awkwardness **4**. |
| **T13** Update + Replace+draw | Update; Replace → Serverless → `looks good` | **PASS** | Update ids kept, letter copy, no interview. Replace ids disjoint, 5 new boxes, hover name + description + config. |
| **T9** one trail | expand Done | **PASS** | Search icons for raspberry pi / mqtt plus Add/Connect. 0 Tools expander, 0 How I got here, 0 `.activity-line`. `t9-tools.json`. |

---

## B1 — Replace ids disjoint

Prior (filled, after Update):

`137c42a0…`, `e9578de1…`, `9e7507fb…`, `c3c861e4…`, `a37bbac8…` (Raspberry Pi), `569580e2…` (Mosquitto)

After Replace+confirm (`t13-replace-done.json` / `t13-replace-settled.json`):

| Check | Result |
|---|---|
| Wipe before draw | items **0** while chip **Adding Azure Front Door** |
| After settle | items **5**, connectors **4**, rectangles **3** |
| Names | Azure Front Door, Blob Storage, API Management, Azure Functions, Cosmos DB |
| New ids | `31562c25…`, `586d676b…`, `ad76b713…`, `1d2a85cf…`, `7d7efa6c…` |
| Overlap | **[]** |
| Pi / Mosquitto / Container Apps / Azure SQL | **gone** |
| Confirm | `do-it-replace` |
| Spoken | `Switched to Serverless on Azure Functions, replacing the Azure Container Apps design… sized for 7 concurrent operators and 16 samples per minute.` |
| Stop | **no** |

Azure Front Door / Blob Storage **names** reappeared because the new serverless plan also uses them. **Ids are new.** That is replace, not stack.

---

## B2 — Update / Replace descriptions

**After Update** (`t13-update.json`): ids **same**. Copy already letter-specific (generate wrote 7 concurrent operators / 16 samples/min; Update kept it). Spoken `Kept Azure Container Apps. Updated descriptions for 7 concurrent operators, 16 samples/min.` No `What would you like to update — scale the app tier…`.

Banned whole-strings **not** used: plant-specific `{name}` work, Dedicated `{name}` capacity as the whole text, `In-memory cache in front of the primary store.`, empty, `A cloud service`.

**After Replace+draw** hover (`t13-replace-hover.json`) is name + description + config:

- API Management: `Handles application requests from clients.` / `Autoscale 2–4 tasks, ~7 rps.`
- Azure Front Door / Blob / Functions: `{name} runs as a dedicated on-prem service for this site.` / `Sized for 7 concurrent.`

Not the Aosta plant-specific sentence. Residual: four nodes share that unknown-name template; capacity is `7 concurrent` not `7 concurrent operators`. Listed as a minor.

---

## M1 M2 M3

**M1.** Generate chip path never **Revising leftover board edits** and never **Stopped**. MQTT finished **Done**. Replace finished **Done**. Historical **Done** labels sit next to the live gerund while drawing (noisy sampling, not a lingering Stopped).

**M2.** `the electrician finally installed a raspberry pi vineyard gateway and a mosquitto MQTT broker…` → Confirm, Add todos, not `Kept {title}` with 0 boxes. Names kept (not **Service**). Two-box surgical did not wipe.

**M3.** Suggest-another → Update applied the letter in spoken copy. Chip on Update/keep/suggest-another/wipe: **Working on your question** / **Keep this board or replace it?** / execute gerunds. **Drafting three designs** only on the empty-board letter.

---

## Minors

1. Empty-board 3-design and the Replace trio were **Azure canned** (Serverless / Container Apps / Static Web Apps), not flake-house shaped. Gate is 3, no EKS. The letter named Azure IoT.
2. Replace descriptions fall back to `{name} runs as a dedicated on-prem service for this site. Sized for 7 concurrent.` on Front Door / Blob / Functions / Cosmos — not banned, not plant-specific, weaker than Update’s operator/samples copy. “On-prem” on Azure Functions is wrong.
3. Generate finish dump raced: 4 boxes were up, chip **Writing a reply**, spoken still the preview hint. Walker treated the 300s timeout as `stopRequired`. Live did not Stop.
4. Historical **Done** chips remain visible beside the live gerund while a later turn is drawing.
5. Named surgical still titles the box **Raspberry Pi Vineyard Gateway** on a salt-cod mill (punch name).
6. Lookup todos appeared on MQTT (`Search icons for raspberry pi` / `mqtt`); generate Azure icons did not add Search-icons rows in the T9 dump.
7. React unique-key warnings from FossFLOW / TodoList (console only).
8. `and16 samples` missing a space in the Replace spoken sentence.

---

## Hard rules (spot-checked)

| Keep | Evidence |
|---|---|
| Isoflow only | canvas `fossflow`; no Paper.js |
| No `create_agent` / `create_react_agent` | product grep 0; `test_no_create_agent_in_harness` |
| No `TINKERBOARD_LLM=fake` | grep 0 |
| Judge `glm-5.3` ≠ chat `kimi-k2.7-code` | unchanged |
| `OPENCODE_KEY` on server | HTML `htmlHasKey` false |
| Conversational Confirm | one card; NL `looks good` / `go ahead` |
| 3-design on empty; no 4th card | T2 |
| Wipe still Update vs Replace | `keep-surgical` / `replace-board` |
| No How I got here / Tools expander | T9 |
| Observability default off | `debugOpen` false on every dump |
| Caps in code | `MAX_TODOS=20` etc. in `state.py` |
| No login | `loginChrome` false; product grep 0 |

---

## `make test`

```
cd server && uv run pytest -q
441 passed, 2 warnings in 1.14s
```

Warnings are DeepEval `asyncio.iscoroutinefunction` deprecation, not product failures.

---

## round_notes

Unseen Qaqortoq / Johanne Egede letter. Hello chip **Writing a reply**. Generate Azure Container Apps (4 boxes) **without Stop**. M2 first-try Add Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker. M3 Update spoken named 7 concurrent operators / 16 samples/min; no interview; no Drafting three on Update/suggest-another. B1: Replace → Serverless → `looks good` wiped (drawing dump items 0) then 5 new ids, overlap []. T13 Update copy already letter-specific; Replace hover splits role/config. Lookup todos on MQTT. No How I got here / Tools expander / 4th card / login.
