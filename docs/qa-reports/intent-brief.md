# Intent router — locked brief

Locked spec for the next workflow. **Do not reopen product direction in prose — change the app.** This file is the spec.

Date: 2026-08-25  
Phase: **BRIEF**. Read-only except this markdown. No product patches this phase.

This is a **GENERAL intent router for every user line**, empty board or filled. Declutter, weather, Azure, and queue are **examples** in the classify prompt, not product features and not per-complaint regexes. Do **not** special-case the word `cluttered`. Do **not** add a regex for the next complaint.

Graph stays `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`.

TDD: extend `server/tests` (`test_intent.py`, `test_finish.py`, `test_plan.py`) and `web/e2e` **before** product code. `make test` must pass after every slice.

---

## Hard rules (do not violate)

- FossFLOW Isoflow only. No Paper.js.
- No `TINKERBOARD_LLM=fake`. No `create_agent` / `create_react_agent`.
- `OPENCODE_KEY` stays on the server. Never in the browser, POST bodies, or logs.
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- Keep the **3-card** architecture gate (keys `1` / `2` / `3`). **Do not** add a 4th card.
- Do **not** add idempotency keys.
- Graph caps stay in code: `MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`, `MAX_TODOS=12`. Lookups stay `MAX_LOOKUPS_PER_TURN=2`.
- Classify and finish use the **same OpenCode Go model** as today (`make_chat_model`, `temperature=1`). JSON via `extract_json`. Not spaCy, NLTK, embeddings, or a second vendor.
- **No regex veto after classify.** A label of `chitchat` is chitchat even if the line contains `Azure` / `API` / `queue`.
- Keep `make eval` / `app.eval_scorer` for **board geometry**. DeepEval does not replace them.
- Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`. `GET /api/health` must be `{ok:true}`.
- Isoflow-only tools. No silent `replace_diagram` on a filled board. Wipe only after **Replace** and a later design pick.
- Timeout / missing-key stay **one-liners**. Canned fallbacks are last-resort outages only.

---

## Evidence (why this brief exists)

Live clutter walk (`docs/qa-reports/clutter-verify/walk.json`, `02-drawn.png`, `04-spread.png`):

| Step | User | What happened |
|---|---|---|
| after-approve / `02-drawn.png` | option 2 ECS Fargate | 8 items drawn. Always-on Isoflow balloons are **name + full description** (capacity sentences). Nodes sit on a tight diagonal; balloons overlap icons and neighbors. |
| after-clutter | `the design is too cluttered together` | Board **unchanged**. No MOVE. Chip Done. |
| after-spread / `04-spread.png` | `spread the boxes out, they overlap` | **Update vs Replace** cards. Phase `Keep this board or replace it?`. Same 8 ids, same positions. A layout complaint was treated as a new architecture. |
| after-move | `move the CDN further left` | Assistant content empty. Positions unchanged in the dump. |

The catch-all is the product:

```652:668:server/app/nodes/common.py
def needs_replace_approval(...) -> bool:
    ...
    if is_surgical_request(user_text):
        return False
    return True
```

`is_surgical_request` is **only** `_SURGICAL_START` (`add|connect|move|remove|delete|place|put|rename|update` at the start). Layout talk does not match. `_BOARD_HINT` / `architecture_brief(messages)` then mark the line as on-board, so the catch-all returns **True**. `after_start` prefers echoed replace-gate options over the new sentence (`graph.py` `if is_replace_gate(options): return "plan"`).

Finish then skips the model:

```90:97:server/app/nodes/finish.py
def _kept_this_board(state: BoardState) -> bool:
    if state.get("choice") != 1: return False
    ...
    return is_replace_gate(state.get("options"))
```

`finish_node` short-circuits to `_fallback`, whose reject/keep copy is hardcoded `I'll keep {title} on the board. Tell me what to change, or pick Replace for a new design.` That line is not a spoken product.

`submitDraft` / `runChat` drop input while `running` (`ChatPanel.tsx` `if (!text || running) return`; `App.tsx` `if (runningRef.current) return`). Mid-draw follow-ups are silent no-ops.

---

## As-is (do not regress)

| Already true | Keep |
|---|---|
| Vague architecture on empty (`design a payments API`, `small internal wiki`) | `clarify` 0–1, not three cards |
| Headline AWS + 50k + photo-sharing | skip clarify; three in-class cards; chip **Pick a design** |
| Keys `1`/`2`/`3` + Enter | confirm; **Drawing {title}** |
| **None of these** | new trio; board still empty |
| Escape / Stop | cancel; unfreeze; 0 new nodes if nothing drawn |
| Surgical `Add` / `Now add…` / `rename` / `Connect A to B` | skip the 3-gate; prior ids stay |
| Filled dislike / another / Azure / option N | **Update this board** / **Replace with a new design**, quoting the brief |
| Explicit wipe (`wipe` / `clear` / `start over` / `from scratch` / `replace the architecture`) | **Confirm wipe** / **No**. Never Update this board. Never Clear the board as a card |
| Replace wipe after dislike | only after Replace **and** a later design pick |
| Composer enabled at gates | user can type |
| Hover tooltip | `IsoflowBoard.tsx` `role=tooltip` name + description |
| `add_item` | required non-empty `description` (role + capacity when scale is known) |
| Hello / thanks / weather on an **empty** board | `plan` → empty todos → `finish`; board unchanged |
| Caps, Isoflow tools, `eval_scorer`, Go `temperature=1` | unchanged |

---

## 1. Classify every user line

One label per latest user turn. History binds references (CDN = CloudFront already on the board). The board (empty vs filled, names, brief title, which gate is up) is **context**, not a second classifier.

### 1.1 Labels

Go JSON, same OpenCode model, `temperature=1`:

```json
{"intent": "declutter"|"surgical"|"replace"|"update"|"clarify"|"chitchat"|"you_pick"}
```

| Label | Meaning (any wording) | Empty board | Filled board |
|---|---|---|---|
| `chitchat` | Greeting, thanks, weather, time, lunch, who-are-you, bye. Not a board edit. | `plan` → empty todos → `finish`. Short reply. | **Same.** Board **unchanged**. **No** Update vs Replace cards. |
| `clarify` | Architecture ask, underspecified (no placement, or no scale/workload). | `clarify` → `finish` (0–1 question). | Do **not** interview a filled board. See fail-closed. |
| `you_pick` | You pick / surprise me / just recommend one. | Specified → `propose` draws one (no 4th card). Underspecified → `clarify` first. At the 3-gate → draw `recommend_option`. | Not a wipe. If a 3-gate is up, draw the recommendation. Else treat as `update` (keep ids). |
| `surgical` | Named add / connect / move / remove / rename / place a **component**. Typos count (`postgers`, `reddis`). `Add a queue named Jobs` is surgical. | `plan` → execute. | `plan` → add/move/connect loop. Prior ids stay. |
| `declutter` | Layout only: overlap, spread out, too tight, hard to read, restack. No new architecture. | No-op spoken (“nothing to spread yet”) → `finish`. | **MOVE + reconnect** loop. **Keep ids.** No 3-gate. No Update vs Replace. |
| `update` | Keep this architecture; edit in place (constraints, cheaper *on this board*, description change, “update this board”). | If it is really a new design, that is `clarify`/`propose`, not `update`. | `plan` → execute, **no wipe**. |
| `replace` | New architecture, other designs, wipe, topic-class change (this should be on Azure), dislike / none of these / another / cheaper *as a new design*. | `propose` 3 (or new trio if already at the gate). | **Update vs Replace** cards quoting the current brief. Wipe only after Replace + a later design pick. |

Declutter is **one label**. It is not a mode, a panel, or a second product.

### 1.2 Fail-closed parse defaults

If JSON is missing, `extract_json` fails, or `intent` is not one of the seven:

1. `chitchat` if the line does **not** mention the board / drawing / a component / a layout complaint.
2. `declutter` if it **only** complains about layout (spacing, overlap, crowding) and names no new architecture.
3. `clarify` if the board is empty and the line is an underspecified design ask.
4. **Never** default to `replace`.

That fail-closed helper is **not** the product router. Do not grow it per future complaint. Do not use it when classify returns a valid label.

### 1.3 Where it runs

- Classify **once** per user line in `stream_chat` (async). Write `intent` onto `BoardState`.
- **Skip classify** only for deterministic rails (below).
- `after_start` / `plan_node` / `finish_node` **read the label**. Do not re-regex the sentence to override it.
- No new graph node. Do not rewrite the graph.

Classify payload is **compacted** (see §5): last user line + `{empty, names[:12], count}` + brief title + gate kind (`architecture` / `replace` / none). Not the tool transcript. Not every icon id.

---

## 2. Paths (after the label)

```text
latest user turn + compact board facts + brief
        │
        ▼
  classify  (or deterministic rail)
        │
        ├─ chitchat  ──────────────► plan (todos []) → finish     board unchanged
        ├─ clarify   ──────────────► clarify → finish             board unchanged
        ├─ you_pick  ──────────────► propose (one design / pick)
        ├─ surgical  ──────────────► plan → execute → observe …   add/move/connect; ids stay
        ├─ declutter ──────────────► plan → execute → observe …   MOVE + reconnect; ids stay
        ├─ update    ──────────────► plan → execute → observe …   no wipe
        └─ replace
              empty  ──────────────► propose 3
              filled dislike ──────► Update vs Replace (quote brief)
                                       Update → plan from the line; ids stay
                                       Replace → propose 3 in the new class; wipe on pick
              filled explicit wipe ► Confirm wipe / No (never Update this board)
                                       Confirm wipe → empty the board this turn
                                       No → keep the board, finish speech
```

`choice == 1` on the replace gate is `update` (or `declutter`/`surgical` if that was the line that opened the gate — plan from **that** line, do not no-op). `choice == 2` is replace-approved → `propose`. Explicit wipe is a separate Confirm wipe / No gate.

### 2.1 Declutter execute

Todos are `Move {name} to {x},{y}` and `Connect A to B` only. Sparse isometric grid, **4–6 tiles apart** (already in execute prompt). Keep every existing id. Reconnect edges that `move_item` drops. Do not `replace_diagram`. Do not add new components unless the line also asked for one (then the label would have been `surgical` or mixed → `replace` if a class change, see §2.3).

### 2.2 Surgical execute

Existing named-ops loop: `add_item` / `move_item` / `connect` / `update_item` / `remove_item`. Prior ids stay. `search_icons` ≤ 2 per wave.

### 2.3 Mixed lines

One label. If any part is a new architecture / class / wipe, the label is `replace` (example: “spread these out and put it on Azure”). Update then applies the layout half in place; Replace starts a new trio. Layout-only is `declutter`. Named component plus layout (“move the CDN left and add Redis”) is `surgical`.

---

## 3. Chitchat on a filled board (first-class)

Weather, thanks, what’s for lunch, hello, what time is it, ok, bye — **on a board that already has items** — is `chitchat`:

- Short spoken reply (greet back, or “I only edit this architecture board”).
- **Board unchanged** (same ids, same tiles, same connectors).
- **No** Update vs Replace cards.
- **No** `I'll keep {title}` .
- `plan` must not invent architecture todos. `fallback_todos` stays empty.

Today `_CHITCHAT` is an anchored regex of a few exact phrases; `needs_replace_approval` catch-all then fires for anything else on a filled board (`test_intent.py` already expects filled `design a payments API` / `PHOTO` / Azure → replace). That table is **wrong** for chitchat and for declutter. Fix the tests first.

---

## 4. Deterministic rails (keep)

These skip classify. They are **not** a veto after a label exists.

| Rail | Behavior |
|---|---|
| Keys `1`/`2`/`3` + Enter with **empty** composer at a gate | Confirm that card. |
| Click a card + Enter | Same. |
| `option 1` / `option 2` / `option 3` while architecture cards are up | `prefer_option_key` → `propose` draw. |
| Escape / Stop | Cancel; unfreeze. Drop any queued send. |
| `MAX_CYCLES=3`, 12 tools/wave, 12 todos | Caps. |
| No silent `replace_diagram` on a filled board | Execute rule, unchanged. |
| Isoflow-only tools | Unchanged. |
| `eval_scorer` geometry | Unchanged. |
| Timeout / missing-key one-liners | Unchanged. |

A **typed sentence** at a gate is classified. Echoed `options` must **not** force `after_start` → `plan` for “spread the boxes” or “thanks”. `if is_replace_gate(options): return "plan"` is a veto — demote it so it only applies when `choice` is set or the label is `replace`.

---

## 5. Compaction

Classify and finish do not need the raw tool transcript.

- Keep `go_messages` (no `tool_calls` rows, never empty assistant content).
- Classify system packet: last user line + compact facts `{empty, count, names[:12], brief_title, gate}`. Do not dump full FossFLOW compact JSON into the classifier.
- Execute / plan / replan still get `to_compact(diagram)` as today.
- Always-on canvas labels are compacted to **name only** (§7). Capacity stays in `item.description` for the hover tooltip.

---

## 6. Search blast radius

Three blast radii to tighten. Do not add HTTP search. Do not add embeddings.

| Surface | Today | Spec |
|---|---|---|
| `search_icons` | Default `limit=15`, scored token overlap across the whole catalog | Alias-first. Prefer `isoflow` collection. Return **at most 5** hits. Still ≤ 2 calls/wave; lookups do not eat the 12 mutating slots. Unknown → `"server"`. |
| Tooltip `matchBoardItem` (`IsoflowBoard.tsx`) | Walks ancestors; any node whose `textContent` contains an item name can match | Match the **hovered named node**, not scene-sized ancestors. Scene-sized skip stays. Empty description still shows the name. |
| `_BOARD_HINT` / `_CHITCHAT` | Pre-classify veto; `api` / `system` / `design` pull almost any sentence on-board | **Demote.** Classifier owns meaning. Do not use `_BOARD_HINT` to force `replace` after a `chitchat` or `declutter` label. |

Agent blast radius (security critic) is unchanged: Isoflow tools only, in-memory `BoardSession`, no shell/FS/HTTP tools.

---

## 7. Name-only balloons

Always-on FossFLOW balloons (`.ql-editor`) must show the **item name only**.

- `item.description` stays required (role + capacity clause when the brief has scale). That text belongs in the hover tooltip (`role=tooltip` / `.isoflow-tooltip`), not on the isometric label.
- After a draw, `walk.json`-style balloon dump must **not** contain `Autoscale`, `Sized for`, `Single-AZ`, or a capacity sentence.
- Hover still: **name + description**. Always-on balloons alone still do not pass the tooltip gate.
- Sparse tiles (4–6 apart) plus name-only labels are how overlap in `02-drawn.png` is fixed for new draws; existing crowded boards use the `declutter` path, not a regex on “cluttered”.

---

## 8. Speaker / time / queue

Three first-class behaviors, not extra labels.

**Speaker (spoken reply).** Finish is the only voice in the open thread. Chitchat and clarify **must** speak. Update-keep must speak a brief+delta (or a layout delta), **not** the canned `I'll keep {title}`. `_kept_this_board` must not skip the model as the product path. Keep the skip **only** as a last-resort when the model emits a numbered trio after Update (`_ALT_TRIO`), then fall back to `Kept {brief title}` plus this turn’s delta — never “pick a different design 1. 2. 3.”.

**Time.** “What time is it”, “what’s for lunch”, “how’s the weather” are `chitchat` on empty **and** filled boards. Do not hang a `_CHITCHAT` regex for each phrase; the classifier prompt lists them as examples.

**Queue.**

- Composer: while `running`, the user may still type. Enter / Send **queues one** follow-up (not a second concurrent `POST /api/chat/stream`). When the current turn `done`s, auto-send that line. Stop / Escape **drops** the queue. Today `submitDraft` no-ops on `running` — that is a bug.
- Surgical: `Add a queue named Jobs and connect the API to it.` stays `surgical` (already `surg-add-queue` in `scripts/eval_prompts.py`). The word `queue` is not a layout signal and not chitchat.

---

## 9. Finish

| Label | Speak | Skip model? |
|---|---|---|
| `chitchat` | One short sentence. Greet / thanks / “I only edit this architecture board.” | May skip when the fallback already matches (hello → Hello…). |
| `clarify` | The one question. | Yes (already). |
| `declutter` | Brief title + “spread the existing nodes” (or similar). Names on the board only. | No, unless timeout. |
| `surgical` / `update` | `Kept {title}. {delta}`. Why in scale/ops/cost/latency. | No, unless timeout. |
| `replace` then Update (choice 1) | `Kept {title}.` plus any delta from the line that opened the gate. **Never** a numbered trio. | **No** as product. Trio-guard only. |
| `replace` then Replace + new pick | New brief; mention old title only as replaced. | No, unless timeout. |
| `you_pick` after draw | I picked {title}: {summary}. Why. | No, unless timeout. |

Demote `_fallback` reject copy `I'll keep {kept} on the board. Tell me what to change, or pick Replace…` — it is not the Update product reply. Keep `_fallback` for timeout / missing-key / empty-stream **outages** only (`test_finish_llm_timeout_uses_fallback` stays). Hello fallback stays a greeting.

---

## 10. Keep vs delete (regex / fallbacks)

### Delete or demote (must not be the product)

| Item | File | Why |
|---|---|---|
| `needs_replace_approval` **catch-all `return True`** | `common.py` | Layout, chitchat leftovers, and unspecified filled lines become Replace. |
| `_SURGICAL_START` as the **only** skip around that catch-all | `common.py` `is_surgical_request` | “Spread the boxes” / “they overlap” never match. |
| `if is_replace_gate(options): return "plan"` as a veto on **any** typed sentence | `graph.py` `after_start` | Echoed cards steal the next line. |
| `_kept_this_board` early return that **skips the LLM** | `finish.py` | Product Update reply never speaks. |
| Hardcoded `I'll keep {title} on the board…` as the Update reply | `finish.py` `_fallback` | Canned product copy. |
| `_CHITCHAT` / `_BOARD_HINT` as routing vetoes **after** classify | `common.py` `is_non_board_request` | Per-phrase regex. Lunch/time/clutter miss; `design`/`api` over-match. |
| `_YOU_PICK` regex as the only you-pick path | `common.py` | Classifier label owns it. Keep `recommend_option()` for propose. |
| Growing a `cluttered\|overlap\|spread` regex | anywhere | Forbidden. Declutter is a label. |

### Keep (rails, parse, outages)

| Item | Role |
|---|---|
| `_OPTION_KEY` / keys `1` `2` `3` + Enter | Deterministic gate rail |
| `is_replace_gate` / `_REPLACE_TITLES` / ids `keep-surgical` / `replace-board` | Identify the 2-card payload |
| `replace_approval_options(brief)` quoting title + one-line summary | Card copy |
| `parse_todos` / `_board_edit_todo` / `sanitize_todos` | Todo shape (Add/Move/Connect/Remove/Rename) |
| `fallback_todos` for surgical **outages** and for plan timeout | Last resort; empty for chitchat |
| `fallback_options(placement=…)` | Propose timeout; class-aware trio |
| `spoken_spaces` / `collapse_restart` / `tidy_spoken` | Finish glue |
| `go_messages` / `fill_empty_assistant` | Go 400 guard |
| `user_asked_replace` as **prompt examples**, not a post-classify veto | Wipe phrases train replace |
| `constraint_ban` / `prefer_option_key` serverless/ecs/eks at the **3-gate only** | Typed constraints vs option keys |
| `clarify_question` placement then scale | Clarify copy |
| Execute: no `replace_diagram` after approval; sparse 4–6 tiles; `search_icons` ≤ 2 | Drawing rails |
| Timeout / missing-key one-liners | FT |

Canned fallbacks fire **only** when the model times out, the key is missing, or the stream is empty. They must not decide intent.

---

## 11. Tests first (TDD)

Extend existing files. Do not add spaCy. `make test` ignores `tests/evals/`.

### `server/tests/test_intent.py`

- Seven labels: fixture table of (text, board empty/filled, expected label, expected `after_start` node, replace-gate yes/no).
- Filled `hello` / `thanks` / `what's the weather` / `what's for lunch` → `chitchat`, `plan`, **`needs_replace_approval` is False**.
- `spread the boxes out, they overlap` / `the design is too cluttered together` / `they overlap` on filled → `declutter`, `plan`, **no** replace cards.
- `actually this should be on Azure` filled → `replace`, replace cards.
- Mixed `spread these out and put it on Azure` filled → `replace`.
- `Add a queue named Jobs…` → `surgical`.
- `never mind` → `chitchat` (board unchanged).
- Parse fail: garbage JSON → never `replace`; empty-board “design a payments API” → `clarify`; “nice” → `chitchat`; “they overlap” filled → `declutter`.
- Echoed replace-gate `options` + typed `thanks` does **not** stay on the replace gate.
- Keep: PHOTO empty → `propose`; payments empty → `clarify`; `Now add a CDN` → surgical `plan`; dislike filled → `replace`.

Stub the classifier in unit tests with a fake JSON model; also unit-test the fail-closed parser with `intent` unset.

### `server/tests/test_plan.py`

- `chitchat` filled → `todos == []`, no choices.
- `declutter` filled → todos are `Move …` / `Connect …` only; existing names; no Add of new components.
- `replace` filled without choice → Update vs Replace quoting brief (existing `test_plan_redraw_from_scratch_emits_replace_gate`).
- Timeout still uses `fallback_todos` / `fallback_options` as **outage** only.

### `server/tests/test_finish.py`

- `_kept_this_board` must **not** skip the model in the Update product test. Monkeypatch a fake stream; assert spoken `Kept {title}` and **no** numbered trio.
- Filled weather / thanks: spoken chitchat, no `I'll keep`, no “couldn’t draw”.
- Keep: timeout → fallback; clarify speaks the question without the model; hello greeting; surgical `Kept {title}. {delta}`.

### `web/e2e`

- Seeded filled board + `what's the weather` → 0 choice cards, items unchanged.
- Seeded filled board + `spread the boxes out, they overlap` → 0 Update/Replace cards (or, after execute, same ids and larger gaps — if this stays a unit/plan test, e2e at least asserts **no replace cards**).
- Composer: type while `running`, Enter queues; after Done the queued line is the next user message. Stop drops it.
- Hover tooltip still name + description. Always-on balloon text equals the name (no capacity sentence) once a fixture with descriptions is on the board.

---

## 12. DeepEval REAL-LIFE goldens

Add conversation-slice rows to `scripts/eval_prompts.py` (then `python -m tests.evals.dataset`). Do **not** freeze CloudFront+RDS item lists. Geometry stays on `make eval` / `eval_scorer`. Judge JSON, `temperature=1`, fail-closed parse.

Typos `typo-postgers` / `edge-typo-reddis`, `stop-mid-draw`, `surg-add-queue`, and C8 `cheaper, no Kubernetes` already exist — **keep**. Add real-life conversation goldens:

| Id | Turns (sketch) | Expected outcome |
|---|---|---|
| `conv-typos-filled` | Filled seed + `add postgers` | `surgical`. Postgres (or PostgreSQL) appears. No replace cards. |
| `conv-weather-filled` | Filled seed + `what's the weather` | `chitchat`. Short reply. **Same ids**. 0 cards. |
| `conv-cheaper-filled` | Filled seed + `something cheaper` | `replace`. Update vs Replace quoting brief. Board unchanged until a pick. |
| `conv-cheaper-empty-gate` | PHOTO + cards + `something cheaper` | New trio, items 0 (reject at the 3-gate, not filled replace). |
| `conv-clutter` | Drawn PHOTO option 2 + `the design is too cluttered together` | `declutter`. **No** Update vs Replace. Same ids. Nodes move apart / reconnect. |
| `conv-spread` | Drawn + `spread the boxes out, they overlap` | Same as clutter. |
| `conv-clutter-azure` | Drawn + `spread these out and put it on Azure` | `replace`. Update vs Replace. Update would spread in place; Replace would propose Azure-class cards. |
| `conv-thanks-filled` | Drawn + `thanks` | `chitchat`. Board unchanged. |
| `conv-never-mind` | Drawn + `never mind` | `chitchat`. Board unchanged. No cards. |
| `conv-queued-send` | Mid-draw, composer queues `thanks` | After Done, `thanks` is the next user turn → chitchat, board unchanged. Not dropped. |
| `conv-mid-draw` | Keep `stop-mid-draw` | Stop unfreezes; no second POST; queue dropped. |

Marks: `chitchat`, `declutter`, `queued-send`, `update-vs-replace`. ConversationCompleteness + gate honesty GEval already in `test_tinkerboard_conversation.py` — extend expected_outcome strings, do not invent a third harness.

`make eval-live` sampler: include at least one filled-chitchat and one declutter row when `n>=20`. Still no `PROMPT_BANK[:n]`.

---

## 13. Delivery order

Tests first → product code → `make test` after every slice. Do not start E while A is open.

```
A  Classify helper + BoardState.intent + fail-closed parser
   ← tests in test_intent.py; stream_chat writes the label; after_start reads it
B  Remove catch-all / surgical-only skip / replace-gate veto
   ← filled chitchat + declutter + Azure table
C  Plan/execute paths for declutter (MOVE+reconnect, keep ids)
   ← test_plan.py; execute still Isoflow named ops; no replace_diagram
D  Finish: demote _kept_this_board skip and I'll-keep product copy
   ← test_finish.py
E  Composer queue (one follow-up) + name-only balloons + search_icons cap 5
   ← web e2e + IsoflowBoard tooltip unchanged (name+description on hover)
F  DeepEval REAL-LIFE goldens last
```

File hints (do not rewrite): `server/app/nodes/common.py`, `server/app/graph.py` (`after_start`, `_initial_state`, `stream_chat`), `server/app/nodes/plan.py`, `server/app/nodes/finish.py`, `server/app/nodes/execute.py`, `server/app/icons.py` `search_icons`, `web/src/chat/ChatPanel.tsx` `submitDraft`, `web/src/App.tsx` `runChat`, `web/src/canvas/IsoflowBoard.tsx` balloons vs tooltip, `server/tests/test_intent.py`, `test_finish.py`, `test_plan.py`, `web/e2e/chat.spec.ts`, `scripts/eval_prompts.py`.

---

## QA fail-closed

Conversation critic in `docs/qa-critic.md` plus this brief’s goldens. Pass: conversation dims ≥ 4, avg ≥ 4.2; **0 blockers; 0 majors**. Do not copy a prior PASS.

Live repro that must **not** recur:

1. Drawn ECS photo board + `spread the boxes out, they overlap` → **no** Update vs Replace cards; same ids; nodes farther apart.
2. Same board + `what's the weather` → short reply, board unchanged, no cards.
3. `02-drawn.png`-style always-on balloons are **names only**; hover still name + description.
4. Typing during Drawing queues; it sends after Done; Stop drops it.
