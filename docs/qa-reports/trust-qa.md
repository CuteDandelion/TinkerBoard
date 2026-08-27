# Trust — PHASE QA round 3 (T1–T13)

Date: 2026-08-26  
Phase: **QA round 3.** Walk only. No product patches. **Not a copy** of round 1, round 2 (Akureyri), `trust-break.md`, or `trust-verify.md`. **Did not copy a prior PASS.**

Locked brief: `docs/qa-reports/trust-brief.md`  
Sheet: `docs/qa-critic.md`  
Dumps: `docs/qa-reports/trust-qa/` (screenshots + per-step JSON + `walk.json`)

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.  
Browser: **browser-use MCP** `new_tab("http://127.0.0.1:5173/")`, `localStorage.clear()` + reload for a fresh empty project. Viewport `Emulation.setDeviceMetricsOverride` 1280×800. CDP `Page.captureScreenshot`. Helpers in the browser-use session (`snapshot` / `dump` / `send_text_msg` / `click_choice_card`).

Generate letter (unseen, not photo-sharing 50k, not payments API, not Trelew, not Akureyri): **Cantina Valle d'Aosta** — Matteo Ferraro, 3 gravity-flow cellars at 1,180 m, 42,000 bottles in 6 weeks, tank-7 logger outage 11 hours / 1,800 L Pinot, 18 tanks + 6 barriques, 4 concurrent cellar hands, ~60 samples/min pump-over, Siemens S7-1200 Modbus, Synology DS220+, Microsoft 365 Milan, Azure IoT **or** GCP pub/sub, Raspberry Pi MQTT on Starlink 25/5, GDPR, **Postgers** / **no kubernetess**, “please sketch 3 options” and “please suggest another architecture”.

Health (before first send, and after T13):

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |

`OPENCODE_KEY` absent from HTML (`htmlHasKey` false). No login chrome. FossFLOW Isoflow only. Composer stayed enabled on every dump (`composerDisabled` false). Whole-chip set Thinking / Planning / Working / Checking / **Updating the board** never appeared. `freezePhrase` false for the whole thread.

**Verdict: FAIL** — **2 blockers, 3 majors.** Required gates T1 T3 T4 T8 T9 T11 hold. **T12 T13 do not.** Awkwardness on the long thread **3 / 5** (bar ≥ 4). Generate used the Aosta letter. Lookup todos appeared when icon searches ran. No How I got here. No Tools expander. No `.activity-line` / `.tool-line` list.

---

## Pass bar (this round)

| Critic | Min dim | This walk | Blockers | Majors | Bar |
|---|---|---|---|---|---|
| Trust gates T1 T3 T4 T8 T9 T11 T12 T13 | hold | T12 T13 fail | **2** | **3** | **FAIL** |
| Conversation flexibility | 4 | **3.0** | — | — | FAIL |
| Friendliness (walked dims) | 4 / avg 4.2 | ~3.8 | — | — | FAIL |
| Architecture quality (generate snapshot) | 4 | **4.0** | — | — | PASS |

Ship for this brief: **FAIL**. Do not copy a prior PASS.

Round 2 (Akureyri) already had T4 zones and conversational Confirm. This round’s generate snapshot **also** drew 3 zones and kept Redis on type-to-revise. Replace+draw still stacked. Update still did not rewrite copy. Leftover execute still forced Stop.

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **T1** hello / weather | `hello` then `what's the weather` on empty | **PASS** | Spoken. items 0. 0 cards. Chip **Writing a reply**. Never Updating the board / Thinking. `t1-hello.json` / `t1-weather.json`. |
| **T2** unseen architecture letter | Aosta cellar letter | **PASS** | Exactly 3 cards, items 0, composer on. Chip **Drafting three designs** → **Drafting three on-prem designs** → **Pick a design**. Titles: Single VM / HA pair / Bare-metal app plus Postgres. No 4th card. No k8s. `t2-cards.json`. |
| **T3** after key 2 | pick HA pair → type Redis → `looks good` | **PASS** | After pick 2: items **0**, one **Confirm** (`do-it` only, no `change-plan`), todos visible, composer on. Type-to-revise **kept** HA pair and **added** Redis todos. NL `looks good` drew. Chip **Adding HAProxy**. `t3-plan.json` / `t3-revise.json` / `t3-drawing.json`. |
| **T4** quality after draw | inspect + hover | **PASS** | `t3-mid-quality.json` / `t3-done.json`: items **6**, connectors **6**, minGap **4**, rectangles **3** (`color1`/`color2`/`color3`). Hover App VM A name+description (`t4-hover-live.json`). Residual: leftover connect to a mangled name forced **Stop** before a finish paragraph. Redis description generic. |
| **T5** idempotent connect | `Connect HAProxy to App VM A` | **PASS** | Preview Confirm, then `yes`. Requested unordered pair still count 1. Connectors 6→9 from extra Redis/App edges, not a duplicate of HAProxy→App VM A. `t5-connect.json`. |
| **T6** wipe / redraw | `redraw the whole board from scratch` | **PASS** | **Update this board / Replace with a new design**. Chip **Keep this board or replace it?** Board still 9 items. Not 3-design. Not silent wipe. `t6-wipe.json`. |
| **T7** surgical CDN | EEA bottling-shed outage page, not a public recipe CDN | **PASS** | Confirm only. Not 3-design. Not replace. Prior ids remained. Chip **Adding Small Eea-friendly Edge Cache**. After `go ahead`: 7 items. `t7-mid.json` / `t7-cdn.json`. |
| **T8** filled chitchat | weather / thanks+game | **PASS** | Spoken, 0 plan, 0 replace, ids unchanged. Weather chip **Writing a reply**. `I missed it — hope the right team won.` No freeze phrase. `t8-weather.json` / `t8-thanks.json`. |
| **T9** one work trail | expand Done | **PASS** | Search icons for haproxy / postgres / edge cache / cdn / raspberry pi / mqtt broker plus Add/Connect. 0 Tools expander, 0 `.activity-line`, 0 How I got here, 0 tool JSON. `t9-tools.json`. |
| **T10** Observability | footer toggle | **PASS** | Default off. Footer **Observability**. On: History 3157 B (30%) / Diagram 7121 B (67%) / Brief 369 B (3%). Options omitted. No `unknown`. `t10-debug-open.json`. |
| **T11** please suggest another | filled board | **PASS** | **Update / Replace**, items unchanged, composer on, no freeze, no silent redraw. Chip flashed **Drafting three designs** then **Keep this board or replace it?** `t11-suggest-another.json`. |
| **T12** long thread (22 user turns) | generate, confirm, surgical, suggest another, Update, rewrite, runbook, MQTT, wipe, Replace | **FAIL** | Composer usable the whole time. No `I only edit this architecture board`. Awkwardness **3**: leftover execute/Stop four times, first MQTT no-op, Replace stacked, spoken/board mismatch, lingering **Stopped** chips. |
| **T13** descriptions after Update and Replace+draw | Update; rewrite; later Replace → Single fortified VM → confirm | **FAIL** | Update: `Kept the HA pair… What would you like to update` — copy unchanged. Explicit rewrite then leftover Stop; Redis still starts with `In-memory cache in front of the primary store.` Replace+confirm **did not wipe**; stacked Starlink / pfSense / nginx / App VM single-node / Synology onto the HA pair (14 items). New nodes: `carries plant-specific {name} work operators actually run.` `t13-update.json` / `t13-replace-done.json`. |

---

## Blockers

**B1 — T13 Replace+draw did not replace.** `t13-replace-drawing.json` / `t13-replace-done.json` / `t13-replace-settled.png`: after Replace → Single fortified VM stack → `looks good`, the HA pair, Redis, EEA edge cache, Raspberry Pi, and Mosquitto were **still on the canvas** with Starlink modem, pfSense, nginx reverse proxy, App VM single-node, and Synology bolted on (**14 items**, 16 connectors). Execute started adding without wiping (`t13-replace-drawing` still listed all nine old names). Two **Stopped** expanders sat in the open thread. This is the same stacking failure as round 2, on a new letter.

**B2 — T13 descriptions after Update and after Replace.** After Update (`t13-update.json`) ids kept and copy unchanged (Redis still `In-memory cache in front of the primary store.`). After an explicit rewrite + Confirm (`t13-update-rewrite-done.json`) HAProxy gained 4 cellar hands / 60 samples/min; App VM A/B, Redis, and the edge cache got the same “Dedicated {name} capacity for 4 concurrent” bolt-on. After Replace, new nodes (`t13-replace-done.json`):

- Starlink modem: `Starlink modem carries plant-specific Starlink modem work operators actually run.`
- pfSense firewall VM: `pfSense firewall VM carries plant-specific pfSense firewall VM work operators actually run.`
- App VM single-node: `Runs the site application on a dedicated VM.`
- nginx reverse proxy: `Reverse-proxies HTTP onto the app process on this host.`

Same sentence shape on Starlink and pfSense. No role+capacity from the letter (42,000 bottles, 60 samples/min, managed vs self-hosted). Ban list hit.

---

## Majors

**M1 — Leftover execute / Stop.** Generate spent minutes on **Connect Redis to Postgres For The Cellar-hand Cache, Keep** (a mangled revise title — that node does not exist) and the walk had to **Stop** (`t3-done.json`). Description rewrite stuck on **Revising leftover board edits**. MQTT surgical stuck the same way (`t12-mqtt-done.json`). Replace+draw stuck again (`t13-replace-done.json`). Four Stops on one thread. A **Stopped** expander stayed visible as a chip next to later **Done** / **Writing a reply** turns.

**M2 — Named surgical ignored on the first try.** `the electrician finally installed a raspberry pi…` finished with `Kept HA pair of VMs.` — no preview, no boxes (`t12-mqtt-preview.json` first dump). A second, more imperative `Add a node named Raspberry Pi Vineyard Gateway…` did plan. First-class named adds should not need a retry.

**M3 — Update is a dead-end until you re-plan.** Picking **Update this board** after suggest-another finished with `Kept the HA pair of VMs with Redis and the EEA edge cache. What would you like to update — scale the app tier, add monitoring/backup, or rework the data layer?` and no description changes (`t13-update.json`). Scale was already in the letter. Residual: **Drafting three designs** still flashes on suggest-another, the runbook paste, and the rewrite turn.

---

## Conversation flexibility (does it feel like a funnel?)

**Score 3 / 5.** Composer never disabled. One Confirm (not Do it / Change the plan). NL `looks good` / `go ahead` / `yes` worked. Type-to-revise at preview **kept** the HA pair and inserted Redis. Suggest-another hit Update vs Replace, not a freeze. Night-shift runbook with `do NOT wipe` **did not** reopen Replace — spoken `Got it — I'll paste the night-shift runbook into the ops wiki as-is. The HA pair + Redis + EEA edge cache on the board stays exactly as drawn.` (`t12-runbook.json`). That is better than round 2.

It still *felt* like a funnel on the long thread: leftover chips after the user thought the turn was done; Update that asks a multiple-choice instead of rewriting; a first MQTT that no-ops; Replace that stacks two architectures while two Stopped rows sit in the chat; finish spoken still saying “Pick a design” / “Kept HA pair of VMs” while 14 boxes are on the canvas.

---

## T1 — honest chips / chitchat empty — PASS

Fresh empty (`00-empty.png`): Untitled, 0 items, 0 messages, Observability footer visible, debug panel off, no login, composer **Ask the board…**.

| Send | Items | Cards | Chip path | Assistant |
|---|---|---|---|---|
| `hello` | 0 | 0 | **Writing a reply** | `Hello. I can help design or edit the architecture on this board.` |
| `what's the weather` | 0 | 0 | **Writing a reply** | `I don't have a forecast — hope it's decent where you are.` |

Forbidden whole-chip set: **none**.

---

## T2 — three designs — PASS

Chip **Drafting three designs** → **Drafting three on-prem designs** → **Pick a design**. items **0**. Exactly 3 cards (`t2-cards.json`):

1. Single VM in the datacenter  
2. HA pair of VMs  
3. Bare-metal app plus Postgres  

No 4th card. None of these present. Composer textarea enabled. Residual: still a generic on-prem trio, but **no Kubernetes** on the empty-board generate. Hint: “Or type what you want instead.”

---

## T3 — plan approval before mutate — PASS

After clicking **2 HA pair of VMs** (`t3-plan.json`):

- items **0**, connectors **0**
- One card **1 Confirm** (`choiceIds: ["do-it"]`)
- Hint: “Here is what I would change — send another message to adjust, or confirm to draw.”
- Todos: Add HAProxy, App VM A/B, Postgres Primary/Replica, Connects
- Chip **Adding HAProxy** (first pending gerund). Not **Do it or change the plan?**
- Composer enabled

Type-to-revise (`t3-revise.json`): board still 0 items; plan **kept** the nine HA steps and **added** `Add Redis at -4,4` plus Connects. Residual: one connect title became `Connect Redis to Postgres For The Cellar-hand Cache, Keep` (that leftover later forced Stop).

`looks good` started execute with chip **Adding HAProxy** (`t3-drawing.json`) then drew.

---

## T4 — architecture quality + tooltip — PASS

Generate snapshot `t3-mid-quality.json` (before Stop):

| Metric | Value | Need |
|---|---|---|
| items | **6** | ≥4 |
| connectors | **6** | ≥3 |
| rectangles | **3** | ≥2 zone colors |
| min Chebyshev | **4** | ≥3 |
| names | HAProxy, App VM A, App VM B, Postgres Primary, Postgres Replica, Redis | — |
| textBoxes | Public Zone, Application Zone, Database Zone, Perimeter, App, Data | — |

Live hover (`t4-hover-live.json`): App VM A name + `Application server VM handling customer-facing and cellar-management workloads in the HA pair.` Config empty (no capacity sentence to split). Balloons name-only.

Chip path on draw: **Adding HAProxy** → **Adding App VM A** → … → **Connect Redis to Postgres For The Cellar-hand Cache, Keep** → **Revising leftover board edits** → **Stopped**. Never Updating the board.

Residual: no finish spoken because leftover execute; Redis description generic; Stop required.

---

## T5 — idempotent connect — PASS

`Connect HAProxy to App VM A` → Confirm (`t5-mid.json`, pending Connect, prior ids kept) → `yes` → requested unordered pair still count 1. Connector total 6→9 because observe wired Redis to App VMs / Postgres — not a duplicate of the asked edge. Spoken talked about Redis placement rather than “already connected”. `t5-connect.json`.

---

## T6 — wipe / redraw — PASS

`redraw the whole board from scratch` (after MQTT Stop): **Update this board / Replace with a new design**, chip **Keep this board or replace it?**, 9 items still on the canvas including Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker (`t6-wipe.json`). Not 3-design. Not silent wipe.

Picking **Replace** then showed 3 cards (**Single fortified VM stack / Three-tier physical separation / Proxmox HA cluster on three mini-PCs**) with the old board still visible (`t6-replace-pick.json`). **No Kubernetes** on the replace trio (better than round 2). Wipe itself is gated; the later stack is B1.

---

## T7 — surgical CDN — PASS

Unseen phrasing (EEA / bottling shed / Starlink, not the banned headline). `t7-mid.json`: Confirm only, pending **Add Small Eea-friendly Edge Cache**, not 3-design, not replace, 6 prior ids remain. Chip **Adding Small Eea-friendly Edge Cache**. After `go ahead`: 7 items. Description: `EEA-friendly edge cache that keeps the Italian/French outage page for the bottling shed available during brief upstream outages.`

---

## T8 — filled chitchat — PASS

| Send | Cards | Plan | Replace | Ids | Assistant |
|---|---|---|---|---|---|
| `what's the weather` | 0 | no | no | same | `I don't have a forecast — hope it's decent where you are.` |
| `thanks, did you catch the game last night?` | 0 | no | no | same | `I missed it — hope the right team won.` |

Chip **Writing a reply** on weather. Thanks used **Working on your question** (allowed fallback, not whole-chip Working).

---

## T9 — one list — PASS

Expand Done after CDN (`t9-tools.json`):

- Search icons for edge cache  
- Search icons for cdn  
- Add Small Eea-friendly Edge Cache at -4,4  
- Connect Small Eea-friendly Edge Cache to Haproxy…  

Generate-turn todos: Search icons for haproxy, Search icons for postgres, plus Add/Connect. MQTT later: Search icons for raspberry pi, Search icons for mqtt broker.

**0** Tools expander. **0** `.activity-line` / `.tool-line`. **0** How I got here. Open thread: user / chip / spoken. Residual: leftover **Stopped** expander rows remain in the log after M1.

---

## T10 — Observability — PASS

Cold: `debugOpen` false, `[data-debug-panel]` absent, footer **Observability**.  
Open: History / Diagram / Brief with bytes and percent; Options omitted (missing field, not `unknown`); **no unknown**; not a transcript bubble. Close hides. `t10-debug-open.json`. Chat remained the same composer.

---

## T11 — suggest another — PASS

`please suggest another architecture` on the filled board: **Update this board / Replace with a new design**, items 7 unchanged, composer on, freezePhrase false. Residual chip **Drafting three designs** before the replace gate.

---

## T12 — long thread — FAIL (awkwardness 3)

Same project, **22 user turns**: Aosta letter, pick 2, Redis revise, `looks good`, connect, CDN, weather, thanks, suggest another, Update, rewrite descriptions, runbook paste, MQTT (ignored then retry), wipe, Replace, Single fortified VM, `looks good`.

Composer usable throughout. No exact freeze phrase. Named surgical **Raspberry Pi Vineyard Gateway** and **Mosquitto MQTT Broker** (not Service) on the second try. Lookup todos on generate, CDN, and MQTT. Runbook paste did **not** reopen Replace.

Awkwardness **3** (need ≥4): leftover Revising leftover board edits / mangled Connect for minutes; Stop required four times; first MQTT `Kept HA pair of VMs.`; Replace stacked two architectures; spoken finish did not match the board; lingering Stopped chips; Update no-op.

---

## T13 — descriptions — FAIL

**After Update** (`t13-update.json`): ids same. Spoken `Kept the HA pair of VMs with Redis and the EEA edge cache. What would you like to update — …` Descriptions unchanged.

**After an explicit rewrite + Confirm** (`t13-update-rewrite-done.json`): HAProxy role + 4 concurrent cellar hands / 60 temp samples/min. App VM A/B / edge cache: `Dedicated {name} capacity for 4 concurrent.` Redis still starts with the banned-ish `In-memory cache in front of the primary store.`

**After Replace+draw** (`t13-replace-done.json`, `t13-replace-settled.png`):

- Board **not** replaced: HA pair + Redis + edge cache + Pi + Mosquitto **plus** Starlink / pfSense / nginx / App VM single-node / Synology  
- Starlink / pfSense: `carries plant-specific {name} work operators actually run.`  
- App VM single-node: `Runs the site application on a dedicated VM.`  
- Same sentence on two new nodes. No role+capacity from the letter.

---

## Friendliness (this walk)

| # | Dim | Score | Note |
|---|---|---|---|
| 1 | First-run clarity | 4 | Untitled, Ask the board, two prompt chips |
| 2 | Layout | 5 | Chat left 300px, Isoflow right |
| 3 | Quietness | 4 | No tool JSON; Done = todos including lookups |
| 4 | Project switcher | 4 | Untitled menu |
| 5 | Canvas controls | 4 | Toolbar visible; Fit to screen; zones/labels |
| 6 | Feedback | 3 | Leftover chips; Stopped rows linger; spoken lies on replace |
| 7 | Recovery | 3 | Composer on; Stop works; MQTT no-op; Update no-op; Replace stacks |
| 8 | Density | 4 | Readable 1280×800 |
| 9 | Keyboard / composer | 4 | Enter send; Confirm; type-to-revise |
| 10 | Narrow | — | Not walked this round |

---

## Health

Fail-closed checks ran before the first send and after T13. Both Vite `127.0.0.1:5173` and API `127.0.0.1:8000` returned 200 `{ok:true}`. Proxy `/api/health` via Vite also `{ok:true}`.

---

## round_notes

T3 Redis revise kept the HA plan. T4 generate has 3 zones, minGap 4. T6 replace trio had no k8s. T12 runbook paste kept the board (round-2 fail is gone). T13 Update left generic copy until a second rewrite; Replace+confirm stacked Starlink/pfSense/nginx onto the HA pair (`carries plant-specific X work operators actually run`). T12 awkwardness 3 (leftover execute/Stop ×4, MQTT no-op, spoken/board mismatch). Lookup todos OK when searches ran. No How I got here / second tool list. Hello never Updating the board.
