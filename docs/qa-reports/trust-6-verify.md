# Trust-6 VERIFY — punch B1 B2 M1 M2 M3

Date: 2026-08-26  
Phase: **VERIFY.** Skeptic. Read of locked brief + punch spec + product files. **Did not implement.** **Did not copy PASS** from `trust-verify.md`, `trust-break.md` (Oaxaca), or `trust-finish.md`. **Did not re-walk** live T1–T13.

Locked product: `docs/qa-reports/trust-brief.md` (unchanged this phase).  
Punch spec: `docs/qa-reports/trust-6-brief.md`.  
FAIL evidence (prior live, not this stamp): `docs/qa-reports/trust-qa.md` (round 3, Aosta, T12/T13).  
Break (not a stamp): `docs/qa-reports/trust-break.md`.

App: Vite `http://127.0.0.1:5173/` → FastAPI `http://127.0.0.1:8000`.

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |
| `make test` | **430 passed**, 2 warnings (DeepEval `asyncio.iscoroutinefunction` deprecation), 1.15s |
| HTML / `web/` `*.ts` `*.tsx` `*.html` | `OPENCODE_KEY` **absent**. Vite index has **0** `OPENCODE_KEY` / `sk-or` hits. |

Graph nodes remain the locked nine (`server/app/graph.py:69-79`). Caps stay in `server/app/state.py:9-13` (`MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`, `MAX_TODOS=20`) plus `server/app/nodes/execute.py:97` (`MAX_LOOKUPS_PER_TURN=2`). Not in `.env`. Chat `.env` `OPENCODE_MODEL=kimi-k2.7-code`, **no** `OPENCODE_JUDGE_MODEL` → `judge_model_name()` default `glm-5.3`. No `create_agent` / `create_react_agent` in product (`test_no_create_agent_in_harness`). No `TINKERBOARD_LLM=fake`. Canvas `fossflow` Isoflow (`web/src/canvas/IsoflowBoard.tsx:12`). No Paper.js in product sources.

This VERIFY is **code + pytest**. Live Aosta T12/T13 remains prior FAIL until a new BREAK on an unseen letter. Do not treat Oaxaca as this punch’s live bar.

---

## Verdict

**Punch code checks PASS** (B1 B2 M1 M2 M3 + no login + lookup todos still legal). `make test` green. Hard rules not reverted.

**Live T12/T13 not re-walked.** Do not ship from this sheet alone. Awkwardness / hover after Update and Replace+draw still need a new unseen letter.

Ship bar from the punch spec (0 blockers, 0 majors, T12 awkwardness ≥ 4, T13 ids disjoint **on the live canvas**) is **not claimed**.

---

## Punch table

| Id | Gate | Aosta FAIL | This VERIFY (code/pytest) |
|---|---|---|---|
| **B1** | T13 Replace+draw | HA pair + Redis + Pi still on canvas; Starlink/pfSense/nginx bolted on (14 items) | **PASS** — Confirm after Replace sets `replace_approved`; execute wipes then draws; prior ids disjoint |
| **B2** | T13 descriptions | Redis `In-memory cache…`; plant-specific `{name}` work; Dedicated-only capacity | **PASS** — ban list as whole description; Update rewrite from letter scale; distinct sentences |
| **M1** | T12 leftover execute | `Connect Redis to Postgres For The Cellar-hand Cache, Keep` → Stop ×4; Stopped chip lingered | **PASS** — sanitize drops missing-name Connect/Move; after_observe/qa do not replan; live chip not Stopped after later Done |
| **M2** | T12 named surgical | electrician raspberry pi finished `Kept HA pair` with 0 boxes | **PASS** — prose names plan preview with Add todos; surgical two-add does not wipe |
| **M3** | T13 Update after suggest-another | interview multiple-choice; copy unchanged; chip **Drafting three designs** | **PASS** — Update executes rewrite; finish strips interview; filled/Update/runbook first chip is not Drafting three |

---

## Checks

### 1. Replace clears prior ids — **PASS** (B1)

Aosta stacked because Confirm was a **plan gate** and `_initial_state` rebuilt `replace_approved = False`. Product now infers Replace across the Confirm turn:

```480:490:server/app/graph.py
        if plan_approved and (
            is_replace_plan_gate(parsed)
            or plan_replaces_board(todos, model)
            or (
                bool(model.get("items") or [])
                and replace_pending_in_thread(history)
            )
        ):
            replace_approved = True
    if is_architecture_options(parsed) and picked in (1, 2, 3) and (model.get("items") or []):
        replace_approved = True
```

`replace_pending_in_thread` (`common.py:1011-1026`) is true when a user line matched Replace and the **last** user line is Confirm / `looks good` / `go ahead` / `yes`. Propose on a filled board emits Confirm as `do-it-replace` (`propose.py:110`, `186-200`; `test_propose_replace_pick_sets_previous_brief`).

Execute **wipes then draws**. Never `add_item` onto the previous ids when Replace is in force:

```716:727:server/app/nodes/execute.py
def start_diagram_for_execute(state: BoardState) -> tuple[dict[str, Any], bool]:
    """Empty the board when Replace was approved, then the caller draws."""
    ...
    should_wipe = bool(state.get("replace_approved")) or plan_replaces_board(
        todos, diagram
    )
    if not should_wipe and (diagram.get("items") or []):
        should_wipe = replace_pending_in_thread(state.get("messages"))
    if should_wipe and (diagram.get("items") or []):
        return _wipe_replaced_board(diagram), True
```

`plan_replaces_board` is **not** the only gate. A 3-add Single VM with one connect still wipes once Replace was chosen, even when name overlap (`App VM*`) makes `plan_replaces_board` False.

Tests (`server/tests/test_execute.py`):

- `test_initial_state_plan_gate_after_replace_sets_replace_approved` — plan gate + filled HA + Replace thread + Confirm → `replace_approved` True even though `plan_replaces_board(_FORTIFIED_TODOS, model) is False`.
- `test_replace_approved_execute_helper_ids_disjoint` — wipe then `apply_plan_todos`; prior ids disjoint; HAProxy / App VM A / Raspberry Pi gone; Starlink / pfSense present; descriptions not plant-specific.
- `test_three_add_single_vm_replace_wipes_despite_overlap` — 3-add + 1 connect still wipes through `execute_node`.
- `test_surgical_two_add_keeps_prior_ids` — Raspberry Pi + Mosquitto **keeps** prior ids. `replace_approved` stays false.
- Existing `test_execute_wipes_when_replace_approved` / `test_execute_keeps_items_without_replace_approved` / `test_execute_surgical_cdn_does_not_wipe` still hold.

`replace_diagram` on a filled board still refuses until approved (`test_replace_diagram_refuses_existing_architecture`). Silent wipe without Replace + design + agree is still banned.

Residual: client still does not persist a `replace_approved` field; the server infers it. Inner execute prompt still says “board was cleared / do not call `replace_diagram`” (`execute.py:306-310`) — stacking only returns if wipe did not run. Tests cover that wipe.

### 2. Update rewrites descriptions — **PASS** (B2)

Ban list as the **whole** description now includes the Aosta strings:

```1361:1389:server/app/nodes/common.py
_GENERIC_WHOLE = frozenset({
    "server",
    "a cloud service",
    ...
    "in-memory cache in front of the primary store",
})
_PLANT_SPECIFIC = re.compile(r"(?i)carries plant-specific .+ work operators actually run")
_DEDICATED_CAPACITY_WHOLE = re.compile(r"(?i)^dedicated .+ capacity for .+\.?$")
_RUNS_SITE_VM = re.compile(r"(?i)^runs the site application on a dedicated vm\.?$")
```

`is_generic_description` (`1459-1486`) treats those as generic. Redis role is no longer the cache one-liner:

```1419:1419:server/app/nodes/common.py
    ("redis", "Caches cellar-hand lookups and burst reads so the primary store is not stampeded."),
```

Unknown names default to `{label} runs as a dedicated on-prem service for this site.` — **not** plant-specific (`role_description` `1450-1457`). `with_capacity_clause` rewrites generic copy first, then appends letter units (concurrent cellar hands / samples/min / bottles), not `Dedicated {name} capacity…` as the only added clause (`1343-1358`, `capacity_clause` `1290-1340`).

Update with empty todos still lands the rewrite: `after_plan` filled + `intent==update` or choice 1 without replace → `execute` (`graph.py:229-233`). `execute_node` with no open todos calls `apply_plan_todos`, which always runs `rewrite_generic_item_descriptions` (`execute.py:599`). Ids kept.

Hover split remains `split_role_and_config` (`1532+`). Tests require role + config after Update and after Replace helper draw.

Tests (`test_execute.py`):

- `test_generic_ban_list_is_whole_description`
- `test_update_rewrites_letter_scale_and_banned_copy` — ids kept; distinct sentences; Redis not the cache one-liner; letter numbers (cellar / sample / bottle); no `4k users`
- `test_execute_update_empty_todos_rewrites_letter_descriptions` — choice 1 on replace gate
- `test_with_capacity_clause_uses_letter_units_not_dedicated_only`
- `test_replace_approved_helper_draw_descriptions_distinct`

Residual: canned nginx role `Reverse-proxies HTTP onto the app process on this host.` is **not** on the banned whole-string list; capacity is appended. Unknown-name fallback is still a template (different sentence from plant-specific). Live hover after both paths **not re-run**.

### 3. Impossible connect todos dropped — **PASS** (M1)

`sanitize_todos` now takes `diagram` and drops Connect/Move whose names are not on the board and not pending Adds this turn (`common.py:2064-2128`). Plan and replan pass the diagram (`plan.py:109-113`, `276-280`; `replan.py:83-88`, `129-133`).

Mangled `Connect Redis to Postgres For The Cellar-hand Cache, Keep` is dropped when that node is not an Add this turn. `Connect HAProxy to App VM A` is kept when both exist. Connect to a pending Add is kept (`test_sanitize_todos_keeps_connect_to_pending_add`). Lookup titles still pass (`test_sanitize_todos_keeps_lookup_titles`).

Execute marks leftover impossible Connects **done** so they never stay `in_progress` (`observe.py:progress_todos` `327-329`). `after_observe` strips `no item named …` when no matching Add will appear, and ignores those todos in `live_open` (`graph.py:251-274`). `after_qa` same (`281-299`). Observation of a missing name that will not appear → **qa / finish**, not another execute wave.

Tests (`test_plan.py` / `test_observe.py`):

- `test_sanitize_todos_drops_connect_to_missing_name`
- `test_sanitize_todos_drops_mangled_connect_on_empty_board_plan`
- `test_after_observe_missing_name_does_not_replan` — `after_observe` → `qa`; `after_qa` → `finish`
- `test_observe_todos_marks_impossible_connect_done`
- `test_progress_todos_drops_impossible_connect`
- Zone-name Move still done: `test_execute_skips_llm_for_zone_name_move`, `test_progress_todos_completes_zone_name_move_when_item_exists`

Live chip: `workingLabel` maps `outcome==='stopped'` to **Stopped** only when `isLatest` (`ChatPanel.tsx:144-151`). Historical Stopped after a later user/Done turn is **not** the live chip (`isLatest` `569-575`). E2e: `later Done reply does not leave a live Stopped chip`; wipe Stop then surgical Confirm shows **0** Stopped chips (`chat.spec.ts:331-369`, `1121-1129`).

Residual: execute **marks** impossible Connects done rather than deleting the todo row. Historical Stopped expanders relabel to **Done** (not Stopped). That meets “must not linger as the **live** chip.”

### 4. Named add plans — **PASS** (M2)

`the electrician finally installed a raspberry pi…` is surgical on a filled board:

```549:566:server/app/nodes/common.py
def names_new_component(user_text: str) -> bool:
    return bool(_NAMED_COMPONENT.search(user_text or ""))

def is_surgical_request(user_text: str) -> bool:
    ...
    if names_new_component(text):
        return True
    return bool(_SURGICAL_START.match(text))
```

`fail_closed_intent` uses `is_surgical_request` → `surgical` (`intent.py:178-179`). `plan_node` uses `fallback_todos` / `_surgical_todos` without the model (`plan.py:249-252`). Prose extracts Raspberry Pi Vineyard Gateway + Mosquitto MQTT Broker Adds (`_named_components_from_prose` `1901-1941`). Preview is conversational Confirm (`do-it`, **not** `do-it-replace`). `plan_replaces_board` False. No `_empty_plan()`. No `Add Service`.

Tests (`test_plan.py`):

- `test_plan_named_component_prose_is_surgical_preview`
- `test_plan_imperative_named_add_still_plans`
- `test_plan_named_component_still_surgical_when_intent_is_update`
- `test_sanitize_todos_rewrites_generic_service_to_named_queue` still holds

Residual: `_NAMED_COMPONENT` is the punch names only (raspberry pi / vineyard gateway / mosquitto / mqtt broker). A different unnamed box in prose can still classify as chitchat. Brother LAN queue still uses `call it` / `named …`.

### 5. Update chip not Drafting three — **PASS** (M3)

Update after suggest-another is **not** an interview. Plan choice 1 on the replace gate emits empty todos and `Working on your question` (`plan.py:172-181`). `after_plan` → `execute`. Empty-todo execute rewrites copy (check 2). Finish strips `What would you like to update — scale the app tier…`:

```66:68:server/app/nodes/finish.py
_ASKS_CHANGE = re.compile(
    r"(?i)what would you like to (?:change|update)|happy to update|"
    r"scale the app tier|add monitoring/?backup|rework the data layer"
)
```

Guard at `515-518` replaces that with `_fallback`. Update fallback is `Kept {title}. Updated descriptions for {scale}.` (`_delta_sentence` `251-255`). Tests: `test_finish_update_does_not_ask_what_to_change`, `test_finish_update_does_not_ask_what_to_update` (the live Aosta sentence).

Chip: `initialWorkingChip` on filled / replace gate / plan gate is **Working on your question**, not Drafting three (`sse.ts:536-551`). `App.tsx` firstChip uses that for typed Update / suggest-another / runbook / rewrite (`497-506`). Empty architecture letter (`length >= 280` or `ARCH_HINT`, board empty) still **Drafting three designs**. Server propose remains the only `Drafting three designs` phase (`common.py:35`, `propose.py:79-80`). Plan Update keep does not emit it (`test_plan_update_keep_does_not_emit_drafting_three`). Filled `please suggest another architecture` still hits Update vs Replace (`test_plan_preview_another_architecture_filled_asks_replace`). Runbook keep is still not the replace gate (`test_runbook_keep_context_is_not_replace_gate`).

Residual: no JS unit test of `initialWorkingChip`. Code path is explicit.

### 6. No login — **PASS**

Grep of `login|signup|oauth|csrf|SessionMiddleware` in `*.py` / `*.ts` / `*.tsx` / `*.html`: **no product matches**. `ChatRequest` is `messages`, `diagram`, `choice`, `options`, `brief` (`main.py:39-44`). CORS is Vite-origin. `BoardSession` is the Isoflow lock, not a user session. Vite HTML has no login chrome.

### 7. Lookup todos still legal — **PASS**

Lookups remain first-class todo titles:

- `is_lookup_todo_title` / `lookup_todo_title` → `Search icons for {q}` / `Search the web for {q}` (`common.py:1714-1727`)
- `upsert_lookup_todo` (`1788+`); `MAX_TODOS=20`
- `sanitize_todos` **keeps** them (`test_sanitize_todos_keeps_lookup_titles`, `test_sanitize_todos_fits_lookups_and_mutations_at_max`)
- Execute upserts on live tool (`test_on_live_tool_upserts_search_icons_todo`, `test_on_live_tool_upserts_search_web_todo`)
- Done trail e2e: Search icons / Add / Connect; **0** Tools button; **0** How I got here; **0** `.activity-line` / `.tool-line` (`chat.spec.ts:1274-1287`)

Conversational Confirm still one card (`PLAN_CONFIRM_TITLE = "Confirm"`, `plan_approval_options` returns a single `do-it` / `do-it-replace`). No `change-plan` sibling emitted. Composer not disabled in product. No 4th design card (`ChatPanel` None-of-these only when `options.length >= 3` and not plan/replace). Observability default `debugOpen: false` (`storage.ts:126`).

---

## Hard rules (spot-checked, do not revert)

| Keep | Evidence |
|---|---|
| Isoflow only | `IsoflowBoard.tsx:12` `fossflow`. No Paper.js in product sources. |
| No `create_agent` / `create_react_agent` | `test_graph.py:27-38` |
| No `TINKERBOARD_LLM=fake` | grep 0 |
| Judge `glm-5.3` ≠ chat `kimi-k2.7-code` | `llm.py:20-22`, `57-62`. `.env` has no `OPENCODE_JUDGE_MODEL`. |
| `OPENCODE_KEY` on server | absent from `web/` and Vite HTML |
| Caps in code, not `.env` | `state.py:9-13` |
| Conversational Confirm | one card; NL `looks good` / `go ahead` / `yes` |
| 3-design on empty; no 4th card | propose; keys 1/2/3 |
| Wipe still Update vs Replace | `keep-surgical` / `replace-board` |
| Idempotent connect | `diagram.py` unordered pair |
| `MIN_GAP=3` | `diagram.py` |
| Zone-name Move is done | `test_execute_skips_llm_for_zone_name_move` |
| Keep-the-board runbook | `keeps_current_board` / `test_runbook_keep_context_is_not_replace_gate` |
| Observability default off | `debugOpen: false` |
| No How I got here / Tools expander | e2e count 0 |
| Chat left 300px | `--chat-width: 300px` (`tokens.css:22`) |

---

## `make test`

```
cd server && uv run pytest -q
430 passed, 2 warnings in 1.15s
```

`[tool.pytest.ini_options] addopts = "--ignore=tests/evals"`. Warnings are DeepEval venv deprecation, not product failures. Count moved from finish-phase 406 — punch tests for replace wipe, description bans, sanitize missing-name, named surgical, finish interview.

This VERIFY **did not** run `make eval-deepeval` (not in the punch verify list). Prior finish: 47 passed, glm-5.3, not stubbed.

---

## Residuals (not punch fails)

| id | Where | Note |
|---|---|---|
| R1 live T12/T13 | (not run) | Aosta FAIL still the last live walk. Need an unseen letter BREAK. |
| R2 named-add regex | `common.py` `_NAMED_COMPONENT` | Raspberry / MQTT / vineyard / Mosquitto only. Other prose names can still no-op. |
| R3 unknown-name template | `role_description` fallback | `runs as a dedicated on-prem service` — not plant-specific. |
| R4 no JS chip unit | `sse.ts` `initialWorkingChip` | Filled/Update/runbook path is Working on your question. No vitest. |
| R5 historical Stopped | `ChatPanel.tsx` `isLatest` | Old Stopped rows relabel to Done. Live chip is not Stopped. |
| R6 `replace_approved` not in client storage | `sse.ts` / `storage.ts` | Inferred from thread + `do-it-replace` + filled pick. In spec. |
| R7 nginx canned role | `_ROLE_BY_NEEDLE` | Not a banned whole string; capacity appended. |
| R8 rationale SSE | `finish.py` / `graph.py` | Field still emitted. UI does not render How I got here. |
| R9 GEval / goldens | not this phase | Do not recycle photo-sharing 50k / Add a CDN / payments API / hello as headlines. |

---

## Not this phase

- Live BREAK on a new unseen letter
- `make eval-deepeval`
- Product patches
- Reopening locked brief direction
