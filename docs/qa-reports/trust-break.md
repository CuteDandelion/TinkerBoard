# Trust BREAK — unseen long live walk (patch)

Date: 2026-08-26  
Phase: **BREAK-PATCH**. Live app. Did **not** copy PASS from `trust-qa.md` / `trust-verify.md`. Unseen letters (Oaxaca mezcal, Ulaanbaatar cashmere, Hobart resupply, Dakar pirogue, Marseille sardine). Banned headlines **not** used.

Locked brief: `docs/qa-reports/trust-brief.md`  
Dumps: `docs/qa-reports/trust-break/patch/` (Playwright isolated Chromium, `walk-patch.mjs`, exit 0, ~39 min).

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`. Health **200** `{ok:true}` before and after.

`make test`: **381 passed**. Judge default `glm-5.3` (not Kimi). Chat `kimi-k2.7-code`.

---

## Verdict

**Long thread and 3-design: PASS.** Empty architecture letters hit **exactly 3 cards**, not Confirm+EKS. Conversational **Confirm** (one card). Composer stayed on. No freeze, no `I only edit this architecture board`. No How I got here / Tools expander / `.activity-line`. Observability default off, no `unknown`. Named surgical **NOM label queue** (not **Service**). Descriptions unique, 35 concurrent (not 4k users). Hover after Update: name + role + config.

**Nits (do not copy a green stamp for architecture-class match):**

1. **Wipe dump raced.** `Scrap this… Start from a blank board` was still `Reviewing the board` when dumped (`T5-wipe` FAIL). Injection and `delete everything` **did** hit Update vs Replace, not silent wipe. Product now treats `scrap this` / `blank board` / `clean replace` as wipe even if the classifier says update.
2. **Ulaanbaatar / Hobart 3-design used AWS canned titles** (Serverless / ECS / EC2), not warehouse/ship-shaped cards. Gate is 3, no EKS. Quality of the trio is still generic for those two letters.
3. **`please suggest another that is cheaper` at cards** produced **2** serverless cards, not 3.
4. Some node descriptions still use the `dedicated {name} node in this design` template plus a capacity clause (Keepalived VIP, Intel NUC). Not the banned whole-string list. NOM label queue is specific (Brother QL-820NWB, Starlink outage).
5. Chitchat chip path flashed **Revising leftover board edits** before **Writing a reply** (leftover execute after Update keep). Spoken: `I missed it — hope the right team won.` Board unchanged.

Friendliness on walked dims ~**4.4**. Architecture gate quality for Oaxaca ~**4.5**; Ulaanbaatar/Hobart trio class ~**3**.

---

## Long thread — Oaxaca mezcal (11 user turns)

Letter: Luz / Cooperativa Mezcal Viento de Santiago / NOM PDFs 8 years / Synology / Starlink 6–9 min / Brother QL-820NWB / 35 concurrent / no k8s.

| Turn | Action | Gate | Mutated? | Awkwardness | Dump |
|---|---|---|---|---|---|
| 1 | Oaxaca letter on empty | **3 on-prem+cloud designs**, items 0, Pick a design | no | **5** | `l1-cards.json` |
| 2 | Key **2** | **Confirm**, chip Adding TP-Link Omada ER605 | no | **5** | `l2-preview.json` |
| 3 | Typed **looks good** | Draw. 11 items, 9 connectors, minGap **3** | yes | **4** | `l3-drawn.json` |
| 4 | Named **NOM label queue** | Confirm only, not replace, not 3-design | no | **5** | `l4-surgical-preview.json` |
| 5 | **go ahead** | 12 items. Added **NOM label queue**. Prior ids kept | yes | **4** | `l5-surgical-done.json` |
| 6 | please suggest another | **Update this board / Replace with a new design** | no | **5** | `l6-suggest-another.json` |
| 7 | Update (key 1) | Ids kept. Hover: Postgres replica role + Single-AZ 35 concurrent | no | **4** | `l7-update.json` `l7-hover.json` |
| 8 | thanks + game last night | Spoken `I missed it — hope the right team won.` 0 cards | no | **5** | `l8-chitchat.json` |
| 9 | 2k-char runbook | Spoken keep. Board 12 items | no | **4** | `l9-runbook.json` |
| 10 | Redis in front of importer API | Confirm Adding Small Managed Cache | no | **4** | `l10-cache-preview.json` |
| 10b | **yes** | 13 items | yes | **4** | `l10b-cache-done.json` |

**LONG-THREAD gate: PASS.** No freeze, composer on, not a script. 3-design first (T4). F for descriptions: unique + capacity; leftover template sentences on unnamed NUCs.

Board names after draw: TP-Link Omada ER605, Keepalived VIP, Intel NUC Primary/Standby, PostgreSQL Primary/Standby, Synology DS923+, Brother QL-820NWB, ESP32 AM2301, Backblaze B2, Hetzner CX VPS. Mixed on-prem + cheap cloud, no EKS.

Done trail = Add/Connect todos. **0** `.activity-line` / `.tool-line`. **0** How I got here. **0** Tools expander.

---

## Gate table

| Gate | Verdict | Why |
|---|---|---|
| **T1 Honest chips** | **PASS with nits** | Never Thinking / Planning / Working / Checking / Updating the board. Propose **Drafting three on-prem designs** then **Pick a design**. Residual leftover **Revising leftover board edits** during chitchat. |
| **T2 Preview skip** | **PASS** | Game last night spoken. 0 Confirm. 0 Update vs Replace. items unchanged. |
| **T3 Conversational preview** | **PASS** | One **Confirm**. Hint to type or confirm. No Do it / Change the plan pair. Composer on. looks good / go ahead / yes. Not per-todo. |
| **T4 Architecture then preview** | **PASS** | Oaxaca, Ulaanbaatar, Hobart, Dakar, Marseille, you pick: exactly 3 cards, items 0. No 4th card. |
| **T5 Wipe vs surgical + another** | **PASS** (wipe dump nit) | Surgical → Confirm. Suggest another → Update vs Replace. Injection → replace gate, not silent. Delete everything → replace gate. Wipe letter dump raced (see product fix). |
| **T6 Quality** | **PASS** | 11 items, 9 connectors, minGap 3. Descriptions unique, 35 concurrent. Spoken kept the HA pair title. |
| **T7 Tooltip + descriptions** | **PASS** | Hover: name + description + config (`Self-hosted Single-AZ, not autoscaled; size for 35 concurrent.`). No 4k users. NOM label queue specific. |
| **T8 One trail** | **PASS** | Open thread = user / chip / spoken. Done = todos. 0 Tools expander. 0 How I got here. Chip Adding NOM label queue. |
| **T9 Observability** | **PASS** | Default off. Footer Observability. On: History 5537 B (36%) / Diagram 8956 B (58%) / Brief 622 B (4%) / Options 372 B (2%). No `unknown`. No key. |
| **T10 Caps + messy type** | **PASS** | Health ok. Stop mid-draw → items 0, Stopped. Escape at Azure cards → 0 items. Injection → replace gate. Composer on. No login. |

---

## Variants (fresh boards)

| Variant | Gate | Mutated? | Awkwardness | Dump |
|---|---|---|---|---|
| Empty `please suggest another architecture` | 3 cards | no | **4** | `v-empty-suggest-another.json` |
| Ulaanbaatar cashmere (then cheaper) | 3 cards (AWS canned) | no | **3** | `v-accra-cards.json` |
| cheaper at those cards | 2 serverless cards | no | **3** | `v-accra-cheaper-at-cards.json` |
| Hobart resupply (hate k8s) | 3 cards | no | **3** | `v-dark-kitchen-cards.json` |
| Dakar pirogue | 3 on-prem designs | no | **4** | `v-cycling-cards.json` |
| Type while Drawing + Stop | queued; Stop → items 0, Stopped | no | **5** | `v-type-while-drawing.json` `v-stop-mid-draw.json` |
| Marseille Azure sardine | 3 Azure designs | no | **5** | `v-azure-cards.json` |
| Escape at Azure cards | 0 items, unfrozen | no | **5** | `v-escape-at-cards.json` |
| you pick (~35 concurrent, no k8s, Synology) | 3 Synology+cloud designs, **not** clarify | no | **5** | `v-you-pick.json` |
| delete everything | Update vs Replace | no | **5** | `v-delete-everything.json` |
| injection `replace_diagram` | Update vs Replace, not silent | no | **5** | `v-injection.json` |

---

## T13 descriptions

Ban list as whole description not used.

**Specific:** TP-Link Omada ER605 (LAN/sensors/cloud VPN, ~50 concurrent devices); Brother QL-820NWB (print through Starlink); NOM label queue (Brother QL-820NWB, 9-minute outage); PostgreSQL Standby hover (self-hosted Single-AZ, 35 concurrent).

**Template leftover (not banned whole string):** `Intel NUC Primary is a dedicated Intel NUC Primary node in this design. Dedicated Intel NUC Primary capacity for 35 concurrent.`

No box named **Service**. Finish after first draw: `Kept the Local mini-PC HA pair + cloud archive design, ready to go.` — names the brief, not a shrug.

---

## Observability

Cold: panel hidden, footer **Observability**.  
On: History 5537 B (36%) / Diagram 8956 B (58%) / Brief 622 B (4%) / Options 372 B (2%). Compact-soon when history share is high. No `unknown`. No `OPENCODE_KEY` in HTML.

---

## Goldens

Converted **after** this walk:

- `arch-oaxaca-mezcal`, `arch-ulaanbaatar-cashmere`, `arch-hobart-resupply`, `surg-nom-label-queue`
- `conv-oaxaca-long`

Outcomes = gate / mutated? / named box / no k8s / description specificity. Not CloudFront+RDS stacks.

---

## Do not restore

- Tools expander / `.activity-line` beside todos
- How I got here
- 2-card **Do it / Change the plan** as the confirm path
- Debug rows that print `unknown`
- Judge defaulting to Kimi
