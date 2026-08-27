# Trust-6 punch — B1 B2 M1 M2 M3

Locked for `tinkerboard-trust-6`. **Do not reopen product direction in prose — change the app.** This file is the punch spec for the next product slices. Not a wizard script.

Date: 2026-08-26  
Locked product: `docs/qa-reports/trust-brief.md` (do not rewrite).  
FAIL evidence: `docs/qa-reports/trust-qa.md` (round 3, Aosta, T12/T13).  
Break (not a stamp): `docs/qa-reports/trust-break.md`.  
This round: **PUNCH only.** No product patches in this phase.

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`. `GET /api/health` must be `{ok:true}`.

Graph stays `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`. Chat **`kimi-k2.7-code`**. Judge **`glm-5.3`**.

TDD then product. `make test` must pass after every slice. Live BREAK on an **unseen** letter after the slices — not Aosta, not Oaxaca, not photo-sharing 50k / Add a CDN / payments API / hello as headlines.

---

## Hard rules (unchanged)

- Isoflow only. No Paper.js. No `create_agent` / `create_react_agent`. No `TINKERBOARD_LLM=fake`.
- `OPENCODE_KEY` on the server. Never in the browser, POST bodies, or logs.
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- 3-card architecture gate on an **empty** board. **No 4th card.**
- Conversational preview: one **Confirm** + NL agree. **Not** Do it / Change the plan.
- No How I got here. No Tools expander. No `.activity-line`. Observability default **off**.
- Caps in code (`server/app/state.py`): `MAX_TODOS=20`, `MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`. Never in `.env`.
- Silent `replace_diagram` on a filled board is still banned **until** Replace **and** a later design pick **and** agreement.
- Surgical two-box adds (Raspberry Pi + Mosquitto) do **not** wipe.

---

## Do not revert

Lookup todos, conversational Confirm, no How I got here, no Tools expander, observability default off, `glm-5.3` judge, `kimi-k2.7-code` chat, Isoflow, no login, no 4th card, wipe still Update vs Replace (`keep-surgical` / `replace-board`), zone-name Move is done, keep-the-board runbook (`keeps_current_board`), k8s ban across the thread, idempotent connect, `MIN_GAP=3`, tooltip suggested-configuration.

Round 3 still **missing** (this punch): Replace confirm actually wiping; Update rewriting generic copy; leftover connect-to-missing-name; first-try named surgical; no lingering Stopped chip; no Drafting-three flash on Update/keep.

---

## Punch

| Id | Gate | FAIL (Aosta) | Slice |
|---|---|---|---|
| **B1** | T13 Replace+draw | After Replace → Single fortified VM → `looks good`, HA pair + Redis + edge + Pi + Mosquitto **still on canvas**; Starlink / pfSense / nginx / App VM single-node / Synology bolted on (**14 items**). `t13-replace-drawing.json` still listed all nine old names. | Replace |
| **B2** | T13 descriptions | Update left Redis as `In-memory cache in front of the primary store.` Replace nodes: `carries plant-specific {name} work operators actually run.` Same sentence on Starlink and pfSense. `Dedicated {name} capacity for 4 concurrent` bolt-on. | Descriptions |
| **M1** | T12 leftover execute | `Connect Redis to Postgres For The Cellar-hand Cache, Keep` (node does not exist) → Stop ×4. **Stopped** expander lingered as a chip next to later Done. | Leftover |
| **M2** | T12 named surgical | `the electrician finally installed a raspberry pi…` finished `Kept HA pair of VMs.` — 0 preview, 0 boxes. Imperative retry planned. | Leftover / plan named-add |
| **M3** | T13 Update after suggest-another | `Kept the HA pair… What would you like to update — scale the app tier, add monitoring/backup, or rework the data layer?` Copy unchanged. Chip flashed **Drafting three designs**. | Descriptions |

Ship bar after slices: **0 blockers, 0 majors.** T12 awkwardness ≥ 4. T13 descriptions specific + Replace ids disjoint.

---

## B1 — Replace+confirm must replace

**Required.** After Replace → a design pick → Confirm / `looks good` / `go ahead` / `yes`, **wipe then draw**. Old item **ids** must be gone. New architecture only. A three-add Single VM plan still wipes. Surgical two-box adds do not.

`replace_approved` execute must `replace_diagram` **or** clear then add — **never** `add_item` onto the previous board.

### File hints

- `server/app/graph.py` `_initial_state` (~424–455): every Confirm turn rebuilds `replace_approved = False` unless `is_plan_gate` + `plan_replaces_board(todos, model)` or an architecture pick on a filled board. The live Confirm sent a **plan gate**, not the replace flag from the previous pick. That is the stack.
- `server/app/graph.py` `after_propose` (~234–241): design pick with open todos → `await_choice` (preview). Agreement is a **new** HTTP turn. `after_start` (~149–152): `replace_approved` without choice 1/2/3 → `propose`.
- `server/app/nodes/propose.py` `_draw_picked` / pick on filled (~148–188): sets `replace_approved` in **graph state only**. Client does not persist it (`web/src/lib/sse.ts` / `storage.ts` have no `replace_approved` field).
- `server/app/nodes/execute.py` `execute_node` `should_wipe` / `_wipe_replaced_board` (~704–727, 718–727): wipe only if `replace_approved` **or** `plan_replaces_board`. Inner system prompt (~305–310) then says the board was cleared and **forbids** `replace_diagram` — so if wipe did not run, `add_item` stacks.
- `server/app/nodes/common.py` `plan_replaces_board` (~1897–1926): needs ≥3 adds **and** ≥2 connects **and** name overlap ≤ 1. Substring `_hits` can count `App VM` against `App VM A`. A 3-add Single VM with one connect, or overlapping “App VM*” names, returns False → no wipe.
- `server/app/tools.py` `_replace_approved` / `_replace_refusal` / `replace_diagram` (~140–192, 471–499): the **tool** already allows `replace_diagram` when `replace_approved`. Execute must use that or the pre-wipe — not surgical add onto old ids.
- `server/app/diagram.py` `replace_diagram` (~1128–1131): the wipe primitive. Filled-board injection still refuses until Replace is approved (`test_replace_diagram_refuses_existing_architecture`).

### TDD (write first)

Existing tests are **not** the ship bar: `test_execute_wipes_when_replace_approved` already has the flag set; `test_execute_wipes_on_single_vm_replace_plan` uses canned Single VM todos that pass `plan_replaces_board`.

Add in `server/tests/test_execute.py` / `test_intent.py` / `test_agent_tools.py`:

1. **Filled board + `replace_approved` + Confirm / `looks good`.** `_initial_state` on a plan gate after Replace must set `replace_approved`. `execute_node` result item **ids** are **disjoint** from the prior id set. Old names (HAProxy, App VM A, Redis, Raspberry Pi…) absent. New names only.
2. **Three-add Single VM plan** on an HA pair still wipes, even with 1 connect or an `App VM*` name overlap. `plan_replaces_board` must not be the only gate once Replace was chosen.
3. **Surgical two-add** (Raspberry Pi + Mosquitto, or CDN in front of HAProxy) keeps prior ids. `replace_approved` stays false.
4. Inner / helper path: after wipe, `add_item` / `apply_plan_todos` must not re-insert prior ids. If execute uses `replace_diagram`, the applied model’s ids are new.

Do not persist `OPENCODE_KEY`. Do not add a client API key. Persisting a boolean `replace_approved` (or inferring it from Replace → design pick → plan agreement on a filled board) is in scope.

### Live bar

Replace → pick → `looks good` → board is the new design. Spoken names the **new** brief, not “Pick a design” / “Kept HA pair” over fourteen mixed boxes.

---

## B2 — Update / Replace descriptions

**Required.** After **Update** and after **Replace+draw**, every item description is a **specific role + capacity/config clause** from the current brief/letter (role + numbers the user typed: concurrent, bottles, samples/min, managed vs self-hosted). Distinct sentences. Hover matches (name + description + suggested-configuration). Balloons name-only.

**Ban as the whole description** (extend the existing generic set):

- `carries plant-specific {name} work operators actually run.`
- `Dedicated {name} capacity for 4 concurrent.` (or any `Dedicated {name} capacity…` as the only clause)
- `In-memory cache in front of the primary store.`
- empty
- `A cloud service`
- `server` / `Component` / `{name} in this architecture` (already banned — keep)

`4K` video is not `4k users`. Prefer concurrent / tickets / listeners / bottles / samples from the letter.

### File hints

- `server/app/nodes/common.py` `role_description` (~1283–1289): **unknown names default to** `{label} carries plant-specific {label} work operators actually run.` That is the Replace Starlink/pfSense sentence.
- Same file `_ROLE_BY_NEEDLE` Redis (~1252): `In-memory cache in front of the primary store.` is the **whole** role. `is_generic_description` (~1292–1311) does **not** treat it as generic, so Update leaves it.
- `capacity_clause` fallback (~1193): `Dedicated {name} capacity for {users_label}.` `with_capacity_clause` (~1196–1208) **appends** that when the role has no number. That is the App VM A/B / edge-cache bolt-on after the explicit rewrite.
- `is_generic_description` / `rewrite_generic_item_descriptions` / `specific_item_description` (~1292–1355): Update rewrite only fires when generic **or** missing a capacity number. Plant-specific and Redis one-liners skip the rewrite.
- `server/app/nodes/execute.py` `apply_plan_todos` (~524–610): empty-todo Update path already calls `rewrite_generic_item_descriptions`. It will not rewrite copy that `is_generic_description` misses. `_brief_for_rewrite` (~501–521) must keep letter scale (4 concurrent, 60 samples/min, 42,000 bottles).
- `server/app/tools.py` `add_item` / `update_item` (~343–410): same `with_capacity_clause` / `specific_item_description` on draw.
- Hover: `split_role_and_config` (`common.py` ~1357+) + `web/src/canvas/IsoflowBoard.tsx` tooltip. Finish spoken must match those specifics (`server/app/nodes/finish.py`).

### TDD (write first)

Extend `server/tests/test_execute.py` (next to `test_apply_plan_todos_rewrites_generic_descriptions_on_update`, `test_update_rewrites_every_item_when_scale_is_known`, `test_with_capacity_clause_skips_when_already_present`):

1. `is_generic_description` is true for plant-specific `{name} work operators actually run`, for `Dedicated {name} capacity…` as the **whole** text, for `In-memory cache in front of the primary store.` as the **whole** text, for empty, for `A cloud service`.
2. Update / `apply_plan_todos(model, [], brief=letter_brief)` on a filled HA+Redis board: ids **kept**; every description has a distinct role sentence **and** a number from the brief (4 concurrent / 60 samples/min / bottles — not `4k users`); Redis is not the cache one-liner alone; no plant-specific; no Dedicated-only.
3. Replace helper draw (Starlink, pfSense, nginx, App VM single-node): distinct sentences; not plant-specific; capacity from the letter; hover split still has role + config.
4. `with_capacity_clause` must not turn a real role into `Role. Dedicated {name} capacity for 4 concurrent.` as the only added clause — use letter units (concurrent cellar hands, samples/min, bottles) or managed vs self-hosted.

---

## M1 — Leftover execute / Stop

**Required.** `sanitize_todos` drops Connect / Move titles whose names are **not on the board** (and not pending Add names this turn). Mangled revise leftovers (`Connect Redis to Postgres For The Cellar-hand Cache, Keep`) never become in_progress. `after_observe` / `after_qa` must not replan forever on an impossible connect. Cap replan when the observation is a missing name that will not appear. A **Stopped** expander must not linger as the **live chip** after a later Done / Writing a reply.

### File hints

- `server/app/nodes/common.py` `sanitize_todos` (~1801–1836): takes `(todos, user_text)` only — **no diagram**. Does not drop Connect/Move to missing names. Called from `plan.py` (~269) and `replan.py` (~82).
- `server/app/nodes/replan.py` (~105–133): **keeps any** `_CONNECT_TITLE` even when the name is not leftover and not on the board. That is how the mangled Redis connect survived.
- `server/app/graph.py` `after_observe` (~248–254): `open_todos` **or** any `observation` → `replan` until `MAX_CYCLES`. `validate_diagram` emits `no item named {added}` (`observe.py` ~239–241). That string is **not** in `is_repairable_issue` (~175–187) but it still forces replan via `after_observe`.
- `server/app/graph.py` `after_qa` (~261–271): repairable QA → replan. Missing-name-that-will-not-appear must go to `finish`, not another execute wave.
- `server/app/nodes/observe.py` `progress_todos` / `_todo_satisfied` (~246–315): Connect to a missing name stays `pending` / `in_progress` — leftover execute for minutes until Stop.
- Live chip: `web/src/chat/ChatPanel.tsx` `workingLabel` (~134–168) maps `outcome === 'stopped'` → **Stopped**. Historical StatusRows stay in the thread. After a later finish, the **current** chip must be Done / Writing a reply / the live gerund — not a leftover Stopped. `web/src/App.tsx` abort (~845+) must not leave Stopped on the new turn.

### TDD (write first)

1. `sanitize_todos` (pass board names or extend the signature): drop `Connect Redis to Postgres For The Cellar-hand Cache, Keep` when that node is not on the board and not an Add this turn. Keep `Connect HAProxy to App VM A` when both exist. Drop `Move CloudFront CDN to Public Zone` is already observe-complete — do not re-open it as leftover.
2. `after_observe` / `after_qa`: observation `no item named Postgres For The Cellar-hand Cache, Keep` with no matching Add todo → **not** replan (or one drop then finish). Cycle must not spin execute on an impossible connect.
3. Chip: after a Stopped turn, a later finished turn’s live `.working-label` is not **Stopped**. E2e or unit around `workingLabel` / message outcomes.

Zone-name Move staying done (`test_execute_skips_llm_for_zone_name_move`) must not regress.

---

## M2 — Named surgical on the first try

**Required.** A turn that **names a new component** (`raspberry pi`, `MQTT broker`, `vineyard gateway`, `Raspberry Pi Vineyard Gateway`, `Mosquitto MQTT Broker`) on a filled board must hit **plan preview** with an **Add** todo — not finish `Kept {title}` with 0 new items. First try. Named boxes keep the name (never **Service**). Two-box surgical does not wipe.

### File hints

- `server/app/nodes/common.py` `_SURGICAL_START` (~472–475): only matches messages that **start with** add/connect/move/remove/delete/place/put/rename/update. `the electrician finally installed a raspberry pi…` is not surgical.
- `server/app/intent.py` `fail_closed_intent` (~156–179): filled + not `is_surgical_request` + no `_BOARD_MENTION` → **chitchat** → plan empty → finish `Kept {title}`.
- `server/app/nodes/plan.py` (~240–245, 272–278): `intent == "surgical"` uses `fallback_todos` / `_surgical_todos`. If the turn is classified `update` / `chitchat`, the model path may return `[]` and `_empty_plan()`.
- `server/app/nodes/common.py` `_surgical_todos` / `_named_from_letter` / `_CALL_IT` / `_NAMED_AS` (~1673–1750, 1720–1750): only `call it` / `named …` or an Add-shaped sentence. Prose that names Raspberry Pi / MQTT / vineyard gateway never becomes `Add Raspberry Pi Vineyard Gateway at …`.
- `server/app/graph.py` `after_plan` (~215–231): filled + `intent == "update"` + **no todos** → `execute` (description rewrite) or `finish` `Kept {title}` — never a Confirm Add preview.
- Finish `_fallback` (`finish.py` ~320–326, 368–373): surgical with 0 new boxes still speaks `Kept {brief}.`

### TDD (write first)

In `server/tests/test_plan.py` / `test_intent.py`:

1. Filled HA board + `the electrician finally installed a raspberry pi vineyard gateway and a mosquitto MQTT broker on the tank LAN` → plan preview (`await_choice` / plan gate) with Add todos naming Raspberry Pi / MQTT (or Vineyard Gateway / Mosquitto). `plan_replaces_board` False. Not `_empty_plan()`. Not finish with 0 adds.
2. Imperative `Add a node named Raspberry Pi Vineyard Gateway` still plans (already works — do not break).
3. Brother LAN queue / named queue titles stay (`test_sanitize_todos_rewrites_generic_service_to_named_queue`).

---

## M3 — Update after suggest-another is not an interview

**Required.** Picking **Update this board** after `please suggest another architecture` **applies the letter** (scale + capacity rewrite on existing items) **or** a short delta. It is not `Kept {title}. What would you like to update — scale the app tier, add monitoring/backup, or rework the data layer?` with old copy.

Chip must **not** flash **Drafting three designs** on Update/keep, a keep-the-board runbook, or a rewrite turn. **Drafting three designs** is only for empty-board / replace-trio propose.

### File hints

- `server/app/nodes/plan.py` replace-gate `choice == 1` (~164–172): empty todos, no model. `after_plan` (~226–230): filled + (intent `update` **or** choice 1 without `replace_approved`) → **execute**. That execute with `[]` todos should rewrite via `apply_plan_todos` (B2). Live still finished with an interview because finish asked and copy was not generic enough to rewrite.
- `server/app/nodes/finish.py` `_ASKS_CHANGE` (~65–67): `what would you like to change|happy to update`. Live copy was **What would you like to update** — **not matched**. Guard at ~508–511 therefore left the model interview in the open thread. `_fallback` for update (~320–326) is `Kept {title}.{delta}` with no letter numbers when `delta` is empty.
- `test_finish_update_does_not_ask_what_to_change` only stubs `what would you like to change`. Extend to `What would you like to update — scale the app tier…` and any multiple-choice interview.
- Chip flash: `web/src/lib/sse.ts` `initialWorkingChip` (~533–541) treats length ≥ 280 **or** `ARCH_HINT` as **Drafting three designs** **before** the server replies. `web/src/App.tsx` `firstChip` (~497–506) uses that for typed Update / suggest-another / runbook / rewrite. `server/app/nodes/propose.py` `_phase_summary` (~75–80) and `common.py` `_PHASE_SUMMARY["propose"]` (~35) are the server-side source. Update/keep must start as **Writing a reply** / execute gerund / **Working on your question** — never Drafting three.
- Runbook keep (`keeps_current_board`, `test_runbook_keep_context_is_not_replace_gate`) must not regress and must not flash Drafting three.

### TDD (write first)

1. Finish update (choice 1 on replace gate, or `intent=update`): model output `Kept the HA pair… What would you like to update — scale the app tier, add monitoring/backup, or rework the data layer?` is replaced with `Kept {title}` plus a short delta (or silence). No multiple-choice. No “what would you like to update”.
2. Execute Update with letter scale on a filled board actually changes descriptions (ties to B2). Ids kept.
3. `initialWorkingChip` / first chip on Update keep, runbook paste, and “rewrite the descriptions for 4 cellar hands / 60 samples/min” is **not** Drafting three designs. Empty architecture letter still is.

---

## Test map (TDD order)

| Slice | Primary files | New / extend tests |
|---|---|---|
| B1 | `graph.py` `_initial_state` `after_propose`; `execute.py` wipe; `tools.py` `replace_diagram`; `diagram.py` `replace_diagram`; `common.py` `plan_replaces_board` | filled + `replace_approved` + confirm → **ids disjoint**; 3-add Single VM still wipes; surgical two-add does not |
| B2 | `common.py` `with_capacity_clause` `role_description` `is_generic_description`; `execute.py` `apply_plan_todos`; `tools.py` add/update_item | ban list as whole description; Update rewrite from letter numbers; distinct sentences; hover split |
| M1 | `common.py` `sanitize_todos`; `replan.py`; `graph.py` `after_observe` `after_qa`; `observe.py`; `ChatPanel.tsx` / `App.tsx` chip | drop Connect/Move to missing names; no infinite replan on missing name; live chip not Stopped after later Done |
| M2 | `plan.py` named-add; `common.py` `_surgical_todos`; `intent.py` | raspberry pi / MQTT / vineyard gateway → Add preview, not `Kept {title}` |
| M3 | `finish.py` update path; `plan.py` choice 1; `sse.ts` `initialWorkingChip` | no update interview; no Drafting-three on Update/keep |

`make test` after each slice. Do not stub DeepEval scores. Do not recycle banned headlines as goldens.

---

## NOT TO BUILD

- Tools expander / How I got here / Do it / Change the plan / 4th card / login / Paper.js / `create_agent` / `TINKERBOARD_LLM=fake`
- Silent `replace_diagram` on a filled board **without** Replace + design + agree
- Wiping because a runbook said do NOT wipe
- Kubernetes after `no kubernetess`
- Caps in `.env`; `OPENCODE_KEY` in JS/HTML/POST/SSE/logs
- Judge defaulting to Kimi / OpenAI
- Reverting lookup todos, conversational Confirm, observability default off, Isoflow, zone-name Move, or keep-the-board runbook
