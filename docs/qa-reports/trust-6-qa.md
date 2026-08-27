# Trust-6 — PHASE QA round 2 (T12 T13 punch)

Date: 2026-08-26  
Phase: **QA round 2.** Live walk of punch B1 B2 M1 M2 M3. **Did not copy PASS** from `trust-qa.md` (Aosta FAIL), `trust-break.md` (Oaxaca), `trust-6-verify.md` (code-only), or round 1 `trust-6-qa.md` (Saariselkä FAIL on T13 copy). **Did not copy a prior PASS.**

Locked product: `docs/qa-reports/trust-brief.md`  
Punch: `docs/qa-reports/trust-6-brief.md`  
FAIL evidence (prior live): `docs/qa-reports/trust-qa.md` (round 3, Aosta, T12/T13)  
Dumps: `docs/qa-reports/trust-6-qa/` (screenshots + per-step JSON + `walk.json`)

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
Browser: **browser-use MCP** `new_tab("http://127.0.0.1:5173/")`, `localStorage.clear()` + reload. Viewport `Emulation.setDeviceMetricsOverride` / `set_viewport` 1280×800. CDP `Page.captureScreenshot`. Helpers in the browser-use session (`snapshot` / `dump_step` / `send_text_msg` / `click_choice_card`).

Generate letter (unseen, not Aosta, not Oaxaca, not Akureyri, not Saariselkä, not photo-sharing 50k / Add a CDN / payments API / hello as headlines): **Ura e Gurit olive mill, Gjirokastër** — Liridona Berisha, 18,000 litres in five weeks, mill-floor logger outage 11 hours / 1,400 L Koronëiki, 6 concurrent mill hands + 3 clerks, 28 samples/min probes, 9-minute Starlink blip, MikroTik, Synology DS220+, Zebra ZD420, Raspberry Pi MQTT for 11 tank probes, GDPR, **Postgers** / **no kubernetess**, “please sketch 3 options”.

Health (before first send, and after T13):

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |
| `make test` | **441 passed**, 2 warnings |

`OPENCODE_KEY` absent from HTML (`htmlHasKey` false). No login chrome. FossFLOW Isoflow only. Composer stayed enabled on every dump (`composerDisabled` false). Whole-chip set Thinking / Planning / Working / Checking / **Updating the board** never appeared. `freezePhrase` false for the whole thread. **Stop was never required** on the scored thread.

**Verdict: PASS** — **0 blockers, 0 majors.** B1 Replace wipe holds (ids disjoint). B2 descriptions are role + letter capacity after Update **and** after Replace. M1 leftover execute did not force Stop. M2 named surgical planned on the first try. M3 Update applied the letter in spoken copy and did not interview. T12 awkwardness **4 / 5** (bar ≥ 4). T13 holds.

---

## Pass bar (this round)

| Critic | Min dim | This walk | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Trust gates T12 T13 + punch B1 B2 M1 M2 M3 | T13 descriptions specific after Update **and** Replace; 0 blockers | T12 holds; T13 no stacking; T13 copy specific | **0** | **0** | **PASS** |
| Conversation flexibility | 4 | **4.0** | — | — | PASS |
| Leftover execute / Stop | none | **0 Stop** | — | — | PASS |
| Architecture quality (generate snapshot) | 4 | **4.0** | — | — | PASS |

Ship for this brief: **PASS**. Do not copy a prior PASS. `trust-6-verify.md` code checks are **not** this stamp.

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **T1** hello | `hello` on empty | **PASS** | Spoken. items 0. Chip **Writing a reply**. Never Updating the board / Thinking. `t1-hello.json`. |
| **T2** unseen architecture letter | Gjirokastër olive-mill letter | **PASS** | Exactly 3 cards, items 0, composer on. Chip **Drafting three designs** → **Drafting three on-prem designs** → **Pick a design**. Titles: Single VM / HA pair / Bare-metal app plus Postgres. No 4th card. No k8s as a design. `t2-cards.json`. |
| **T3** after key 2 | pick HA pair → `looks good` | **PASS** | After pick 2: items **0**, one **Confirm** (`do-it` only, no `change-plan`), todos visible, composer on. NL `looks good` drew. Chip **Adding HAProxy**. Finished without Stop. `t3-plan.json` / `t3-drawing.json` / `t3-done.json`. |
| **T4** quality after draw | inspect | **PASS** | `t3-done.json`: items **5**, connectors **4**, minGap **4**, rectangles **2** (`color1`/`color2`). Zones Public / Private. Generate copy already names **6 concurrent mill hands** and **28 samples/min**. |
| **M2 / named surgical** | electrician raspberry pi + mosquitto MQTT | **PASS** | First try: plan preview, Confirm only, Add **Raspberry Pi Vineyard Gateway** + **Mosquitto MQTT Broker**. Not `Kept {title}` with 0 boxes. Not wipe. `t12-mqtt-preview.json`. After `go ahead`: 7 items, prior ids kept. `t12-mqtt-done.json`. |
| **T11** please suggest another | filled board | **PASS** | **Update / Replace**, items 7 unchanged. Chip **Working on your question** → **Keep this board or replace it?** **No** Drafting three flash. `t11-suggest-another.json`. |
| **T12** long thread (11 user turns) | generate, confirm, surgical, suggest another, Update, wipe, Replace | **PASS** | Composer usable. No freeze. No Stop. Named surgical first try. Replace actually wiped. Awkwardness **4**. Residual: surgical spent a cycle on **Revising leftover board edits** then finished. |
| **T13** descriptions after Update and Replace+draw | Update; later Replace → Single VM → `looks good` | **PASS** | Update: ids kept, copy already letter-specific (6 concurrent mill hands / 28 samples/min), spoken `Updated descriptions for 6 concurrent mill hands, 28 samples/min.` Replace: **ids disjoint**, 3 new boxes only, each role + **6 concurrent mill hands**. Hover after Replace is name + description + config. `t13-update.json` / `t13-replace-done.json` / `t13-hover-*.json`. |
| **Lookups** | Done trail | **PASS** | Generate: Search icons for haproxy / postgres. Surgical: mqtt broker / mqtt. Replace: nginx. 0 Tools expander, 0 How I got here, 0 `.activity-line`. `t9-tools.json`. |

---

## Punch table (live)

| Id | Gate | Aosta FAIL | Round 1 (Saariselkä) | This walk |
|---|---|---|---|---|
| **B1** | T13 Replace+draw | HA pair + Redis + Pi still on canvas; Starlink/pfSense stacked (14 items) | Wipe + disjoint ids | **PASS** — Replace → Single VM → `looks good` wiped first (`t13-replace-drawing.json` items **0**), then drew Nginx / App Server / Postgres. Prior ids **disjoint**. Old names gone. Spoken names the new brief. |
| **B2** | T13 descriptions | Redis one-liner; plant-specific `{name}` work; Dedicated-only | banned strings gone, but no letter capacity | **PASS** — Update board already has 6 concurrent mill hands / 28 samples/min / 18,000 litres. Replace descriptions append **Self-hosted … for 6 concurrent mill hands.** Distinct sentences. Not plant-specific. Not Dedicated-only. Not `In-memory cache…`. |
| **M1** | leftover execute | mangled Connect → Stop ×4; Stopped chip lingered | 0 Stop | **PASS** — no Stop on this thread. Generate and Replace finished. Surgical revised leftover connects then **Writing a reply**. Live chips at settle: **Done**, not Stopped. |
| **M2** | named surgical | electrician pi finished `Kept HA pair` with 0 boxes | first-try Add | **PASS** — first try preview with Add Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker. |
| **M3** | Update after suggest-another | multiple-choice interview; Drafting three flash | no interview, but copy unchanged / “tell me what you'd like to add” | **PASS** — spoken `Updated descriptions for 6 concurrent mill hands, 28 samples/min.` No scale/monitoring/data-layer interview. No Drafting three on Update/keep/suggest-another. |

---

## Blockers

None.

---

## Majors

None.

Residual (not a major): generate already wrote letter numbers, so Update did not mutate hover strings — it kept them. Spoken still named the scale. After Update, hover config is empty because the LLM packed role+capacity into one sentence; after Replace the split is name + role + config.

---

## Conversation flexibility (does it feel like a funnel?)

**Score 4 / 5.** Composer never disabled. One Confirm (not Do it / Change the plan). NL `looks good` / `go ahead` drew. Suggest-another hit Update vs Replace. Named surgical planned on the first prose turn. Replace+confirm **wiped**, then drew, and spoken matched the new three boxes. Update finish named the letter scale instead of interviewing.

Awkwardness left: surgical flashed **Revising leftover board edits** for a cycle (then finished, no Stop); historical **Done** labels sit next to the live gerund while drawing (noisy chip sampling, not a lingering **Stopped**).

---

## T1 — hello — PASS

Fresh empty (`00-empty.png`): Untitled, 0 items, 0 messages, Observability footer visible, debug panel off, no login, composer **Ask the board…**.

| Send | Items | Cards | Chip path | Assistant |
|---|---|---|---|---|
| `hello` | 0 | 0 | **Writing a reply** | `Hello. I can help design or edit the architecture on this board.` |

Forbidden whole-chip set: **none**. `t1-hello.json`.

---

## T2 — three designs — PASS

Chip **Drafting three designs** → **Drafting three on-prem designs** → **Pick a design**. items **0**. Exactly 3 cards (`t2-cards.json`):

1. Single VM in the datacenter  
2. HA pair of VMs  
3. Bare-metal app plus Postgres  

No 4th card. Composer enabled. Residual: generic on-prem trio shape, but **no Kubernetes design**.

---

## T3 — plan approval before mutate — PASS

After clicking **2 HA pair of VMs** (`t3-plan.json`):

- items **0**, connectors **0**
- One card **1 Confirm** (`choiceIds: ["do-it"]`)
- Hint: “Here is what I would change — send another message to adjust, or confirm to draw.”
- Todos: Add HAProxy, App VM A/B, Postgres Primary/Replica, Connects
- Chip **Adding HAProxy**. Not **Do it or change the plan?**
- Composer enabled

`looks good` started execute (`t3-drawing.json`, chip **Adding HAProxy**) then drew to Done **without Stop**.

---

## T4 — architecture quality — PASS

Generate snapshot `t3-done.json`:

| Metric | Value | Need |
|---|---|---|
| items | **5** | ≥4 |
| connectors | **4** | ≥3 |
| rectangles | **2** | ≥2 zone colors |
| min Chebyshev | **4** | ≥3 |
| names | HAProxy, App VM A, App VM B, Postgres Primary, Postgres Replica | — |
| textBoxes | Public, Private, Perimeter, App | — |

Spoken: `Kept the HA pair of VMs. HAProxy, the two app VMs, and the Postgres primary-replica pair stay in place so your lot-sheet and temperature traffic can fail over if one VM goes down.` Chip path: Adding HAProxy → … → Reviewing the board → Writing a reply → Done. Never Updating the board.

Descriptions already cite **6 concurrent mill hands** and **28 samples/min** (HAProxy / App VM A/B) and **18,000 litres** (Postgres). Distinct sentences.

---

## M2 — named surgical first try — PASS

`the electrician finally installed a raspberry pi vineyard gateway and a mosquitto MQTT broker on the mill LAN…` (`t12-mqtt-preview.json`):

- items still **5**
- Confirm only (`do-it`)
- Todos: Add Raspberry Pi Vineyard Gateway, Add Mosquitto MQTT Broker, Connect
- Chip **Adding Raspberry Pi Vineyard Gateway**
- Not 3-design, not replace, not `Kept HA pair` with 0 adds

After `go ahead` (`t12-mqtt-done.json`): **7** items. Prior 5 ids kept. Names **Raspberry Pi Vineyard Gateway** and **Mosquitto MQTT Broker** (not Service). Lookup todos: Search icons for mqtt broker / mqtt. Residual: observe/replan **Revising leftover board edits** then extra Connect Mosquitto → App VM A/B; finished without Stop.

---

## T11 / M3 chip — PASS

`please suggest another architecture`: **Update this board / Replace with a new design**, items 7, composer on. Chip **Working on your question** then **Keep this board or replace it?** Sampled chips contain **no** Drafting three (`t11-suggest-another.json`). Same chip path on the later `redraw the whole board from scratch` (`t6-wipe.json`).

---

## T12 — long thread — PASS (awkwardness 4)

Same project, **11 user turns**: Gjirokastër letter, pick 2, `looks good`, electrician Pi/MQTT, `go ahead`, suggest another, Update, redraw from scratch, Replace, Single VM, `looks good`.

Composer usable throughout. No freeze phrase. No Stop. Lookup todos when searches ran. Replace spoken matched the new board.

Awkwardness **4** (need ≥ 4): leftover Revising on the surgical turn still happened, but it completed; Update kept already-specific copy; otherwise the thread felt like talking to the board.

---

## T13 — descriptions — PASS

**After Update** (`t13-update.json`): ids **same**. Copy already letter-specific (not generic, not banned whole-strings). Spoken `Kept HA pair of VMs. Updated descriptions for 6 concurrent mill hands, 28 samples/min.` Hover of HAProxy: name + that sentence with **6 concurrent mill hands** / **28 samples/min**. Not the Aosta multiple-choice.

**After Replace+draw** (`t13-replace-drawing.json` / `t13-replace-done.json` / `t13-replace-settled.json`):

| Check | Result |
|---|---|
| Wipe before draw | items **0** while chip **Adding Nginx** |
| After settle | items **3**, connectors **2**, rectangles **3**, minGap **6** |
| Names | Nginx, App Server, Postgres |
| Prior ids | `4c4f81f2…`, `6d23ece6…`, `0f091762…`, `caf3ddce…`, `f002a7f1…`, `fa978c2c…`, `21499d25…` |
| New ids | `5cf6b34d…`, `af150bd4…`, `a0bf2c83…` |
| Overlap | **[]** |
| Old names on canvas | **none** |
| Descriptions | Nginx / App Server / Postgres each have a distinct role sentence **and** `6 concurrent mill hands` |
| Hover | name + description + config (`Self-hosted HTTP front for 6 concurrent mill hands.` / `Self-hosted VM capacity for 6 concurrent mill hands.` / `Self-hosted Single-AZ, not autoscaled; size for 6 concurrent mill hands.`) |
| Spoken | `Single VM in the datacenter: One VM runs Nginx, the app, and Postgres…` |
| Stop | **no** |

B1 holds. Description specificity after Replace **holds**.

Replace Confirm used `do-it-replace` (`t13-replace-preview.json`) with the three-add Single VM plan (Nginx / App Server / Postgres + 2 connects). That is the punch “three-add Single VM still wipes” case.

Banned whole-strings **not** used: plant-specific `{name}` work, Dedicated `{name}` capacity as the whole text, `In-memory cache in front of the primary store.`, empty, `A cloud service`.

---

## T9 — one list — PASS

Done trail (`t9-tools.json` + message todos):

- Search icons for haproxy / postgres / mqtt broker / mqtt / nginx  
- Add / Connect rows for generate, surgical, and replace  

**0** Tools expander. **0** `.activity-line` / `.tool-line`. **0** How I got here. Open thread: user / chip / spoken.

---

## Friendliness (this walk)

| # | Dim | Score | Note |
|---|---|---|---|
| 1 | First-run clarity | 4 | Untitled, Ask the board |
| 2 | Layout | 5 | Chat left 300px, Isoflow right |
| 3 | Quietness | 4 | No tool JSON; Done = todos including lookups |
| 4 | Project switcher | 4 | Untitled menu |
| 5 | Canvas controls | 4 | Fit to screen; zones/labels |
| 6 | Feedback | 4 | Honest chips; Update spoken names the scale |
| 7 | Recovery | 4 | Composer on; no Stop needed |
| 8 | Density | 4 | Readable 1280×800 |
| 9 | Keyboard / composer | 4 | Enter send; Confirm; NL agree |
| 10 | Narrow | — | Not walked this round |

---

## Health

Fail-closed checks ran before the first send and after T13. Both Vite `127.0.0.1:5173` and API `127.0.0.1:8000` returned 200 `{ok:true}`. Proxy `/api/health` via Vite also `{ok:true}`.

`make test`: 441 passed (Gjirokastër letter-scale unit tests plus prior punch suite).

---

## round_notes

Unseen Gjirokastër / Liridona Berisha letter. Hello chip **Writing a reply**. Lookup todos on generate, MQTT surgical, and Replace. M2 first-try Add Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker. M1: **0 Stop**; live chip after later Done is not Stopped. B1: Replace → Single VM → `looks good` wiped (drawing dump items 0) then Nginx/App Server/Postgres; prior ids disjoint. T13 Update already had letter capacity (6 concurrent mill hands / 28 samples/min) and spoken named that scale; Replace descriptions are role + 6 concurrent mill hands; hover after Replace splits role/config. No Drafting three on Update/suggest-another. Awkwardness 4. No How I got here / Tools expander / 4th card / login.
