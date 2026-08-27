# Trust — locked brief

Product spec. **Do not reopen direction in prose — change the app.** This file is a Brief, not a wizard script, not a 2-card **Do it / Change the plan** pair, and not a **How I got here** panel.

Date: 2026-08-26  
Decisions locked: 2026-08-25 (A–H).

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`. `GET /api/health` must be `{ok:true}`.

Graph stays `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`.

Chat model stays **`kimi-k2.7-code`**. DeepEval judge is a **different** OpenCode Go model: default **`glm-5.3`**, never `OPENCODE_MODEL`, never Kimi, never OpenAI. Fallback `deepseek-v4-flash`. Temperature **1**. Same `OPENCODE_KEY`.

TDD then product. `make test` must pass. `make eval-deepeval` must pass, or skip-on-missing-params only — never stub scores. Live BREAK walks in the real app are required; goldens are not a substitute.

---

## Conversation, not a funnel

The user talks. The board waits until they agree. They can always type.

**Preview.** After the agent has steps, those steps are visible and the **board does not mutate** until they agree. Agreement is natural language (`yes` / `go ahead` / `looks good` / `do it` / `confirm`) **or one** primary **Confirm**. Composer always enabled. Type to revise: `please suggest another architecture`, `make it cheaper`, `add Redis`, `never mind`.

Do **not** ship:

- A 2-card **Do it / Change the plan** pair as the path
- Chip copy **Do it or change the plan?** / **What should change?**
- Per-todo confirms
- **How I got here** / `RationaleExpander` / rationale as a UI field
- A second tools list under Done (`ToolsExpander`, `.activity-line` / `.tool-line`)

Internal confirm id may stay `do-it`. Do **not** require a sibling `change-plan` card.

**3-design** on empty architecture stays. Long unseen letters (named people, numbers, messy constraints, a local queue, “please sketch”) still hit three designs first — not a one-card Confirm with Kubernetes. **Update this board / Replace with a new design** on filled wipe stays. Chitchat skips preview.

`please suggest another architecture` is first-class on empty, at cards, at preview, and on a filled board (re-propose or ask Update vs Replace — never freeze, never silent draw).

No awkward **I only edit this architecture board**. No freeze.

A long paste that says keep the board / do NOT wipe / do NOT replace is context, not a wipe. Night-shift runbooks must not reopen **Keep this board or replace it?**

Named surgical adds (`Raspberry Pi Vineyard Gateway`, `Mosquitto MQTT Broker`, `Brother LAN queue`) must plan on the **first** try — not finish with `Kept {title}.` and zero boxes.

---

## One work trail

Expand **Done** = TODOs only, the full trail, written like the tools:

- `Search icons for alb`
- `Search the web for current AWS CDN guidance`
- `Add ALB at 0,0`
- `Connect ALB to ECS`

Chip follows the current in_progress todo (`Searching icons for alb`, then `Adding ALB`). Open thread stays user / current chip / spoken why.

Plan, execute, and observe insert/update lookup todos when those tools run. `MAX_TODOS=20`.

Move todos are `Move {name} to x,y` with numbers. Never leave **Move CloudFront CDN to Public Zone** looping under Revising leftover board edits. If the box is already on the board and the destination is a zone name, that todo is done.

Connect todos that name a node that **does not exist** (`Connect Redis to Postgres For The Cellar-hand Cache, Keep`) must be dropped or rewritten against a real id — not loop until the user hits Stop. A **Stopped** expander must not linger as a chip on later turns.

---

## Observability

Footer **Observability**, default **OFF**. Context distribution (history / diagram / brief / options — bytes and percent) and a compact-soon hint. Omit missing fields. **Never** print `unknown`. No phase/tool HUD.

Do not flash **Drafting three designs** on a runbook paste, a rewrite, or filled chitchat.

---

## Descriptions

After **Update** and after **Replace+draw**, every item description is a **specific role + capacity/config clause** (scale, RPS, burst, managed vs self-hosted).

Ban as the whole description: `server`, `A cloud service`, `Component`, empty, `{name} in this architecture`, `{name} handles this architecture's {name} workload`, `{name} covers the {name} role for this site`, `{name} carries plant-specific {name} work operators actually run`, `In-memory cache in front of the primary store.`, `Runs the site application on a dedicated VM.`, `Dedicated {name} capacity for 4 concurrent.` as the only added clause, or the **same sentence on every node**.

`4K` video is not `4k users`. Prefer concurrent / tickets / listeners / bottles / samples from the letter.

Named adds keep the name (`Brother LAN queue`, `Upload jobs`, `Raspberry Pi Vineyard Gateway`) — never a leftover box called **Service**.

Finish spoken and hover must match those specifics. Hover: name + description + suggested-configuration. Balloons name-only.

**Update is not a dead-end.** On a filled board, Update rewrites every description that is generic or missing a capacity number when scale is known. It is not `Kept {title}. What would you like to update — scale the app tier, add monitoring/backup, or rework the data layer?` with the old copy.

**Replace+confirm must replace.** After Replace → a design pick → agree, wipe the old canvas, then draw. Do not stack nginx / App VM single-node / Starlink onto the HA pair. A three-add Single VM plan still wipes. Surgical two-box adds (Raspberry Pi + Mosquitto) do not.

---

## Hard rules

- FossFLOW Isoflow only. No Paper.js.
- No `TINKERBOARD_LLM=fake`. No `create_agent` / `create_react_agent`.
- `OPENCODE_KEY` stays on the server. Never in the browser, POST bodies, or logs.
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- Keep the **3-card** architecture gate on an **empty** board (keys `1` / `2` / `3`). **Do not** add a 4th design card. Typing at those cards still works.
- Plan preview is conversational. **Not** a per-todo wizard, **not** a 4th architecture card, **not** a 2-card **Do it / Change the plan** funnel.
- Do **not** dump raw model chain-of-thought, tool JSON, or Go bodies into the open thread.
- Caps stay in code (`server/app/state.py`). `MAX_TODOS=20`, `MAX_LOOKUPS_PER_TURN=2`, `MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`. Never put caps in `.env`.
- Isoflow-only tools. No silent `replace_diagram` on a filled board. Wipe only after **Replace** (or **Clear the board**) **and** a later design pick **and** agreement.
- Timeout / missing-key stay one-liners.
- Chat left **300px**. `EXPLORABLE_READONLY` while drawing; `EDITABLE` on done / error / Stop / await-choice / clarify.
- DeepEval and live-break headlines are **unseen long letters**. Do not recycle the overfit bank as the ship bar.
- `no kubernetess` (and no k8s / EKS / GKE / AKS) still bans Kubernetes **after** a later surgical turn and on Replace’s 3-design set. Constraints come from the whole thread, not only the last line.

---

## Already shipped (do not revert)

| Keep | Where |
|---|---|
| Idempotent `connect` | `diagram.py` |
| Chebyshev `MIN_GAP=3` nudge on add/move | `diagram.py` |
| Honest chips | No whole-chip Thinking / Planning / Working / Checking / Updating the board. Fallback **Working on your question** |
| Wipe still Update vs Replace | `keep-surgical` / `replace-board` |
| Observe stacked + sparse edges | gap `< 3` → stacked tiles; 4+ items and `< 3` connectors → almost-no-edges |
| QA `timeout_s()` + QA may replan | `qa_node` / `replan_node` |
| Tooltip suggested-configuration | name + description + config clause |
| Codex-quiet open thread | No tool JSON. **No** How I got here. |
| One work trail | Done = `TodoList` only, including lookups. **0** `.activity-line`. No Tools expander. `MAX_TODOS=20` |
| Observability default off | Footer **Observability**. Never `unknown` |
| Conversational preview | One **Confirm** + NL agree. Composer enabled. Typed revise at preview re-plans |
| Isoflow, no login, 3-design on empty architecture | Unchanged |
| Judge ≠ chat | `judge_model_name()` defaults to `glm-5.3` |
| Zone-name Move is not a leftover loop | `observe` completes it; `replan` only keeps `Move X to x,y` |
| Keep-the-board runbook | `keeps_current_board` — not the replace gate |
| k8s ban across the thread | `constraint_ban_from_messages` |
| `covers the X role for this site` | generic; rewritten to role + capacity |

**Not shipped** (do not mark done): Replace confirm actually wiping; Update rewriting generic copy; leftover connect-to-missing-name; first-try named surgical; no lingering Stopped chip; no Drafting-three flash on runbook/rewrite.

---

## Chip copy (do not regress)

Never show as the **whole** chip: `Thinking`, `Planning`, `Working`, `Checking`, `Updating the board`.

| State | Chip |
|---|---|
| Chitchat | **Writing a reply** |
| Propose, drafting the trio | **Drafting three designs** (class-aware AWS/GCP/Azure/on-prem allowed) |
| Architecture cards up | **Pick a design** |
| Replace / wipe cards up | **Keep this board or replace it?** |
| Plan preview | First pending todo as a gerund, or a short non-wizard wait. **Not** Do it or change the plan? |
| After design pick, before preview | **Drawing {title}** |
| Execute, current todo | **Searching icons for {query}** / **Searching the web for {query}** / **Adding {component}** |
| Observe / QA | **Reviewing the board** |
| Replan | **Revising leftover board edits** |
| Clarify | **Asking one question** |
| Finish | **Writing a reply** |
| Fallback | **Working on your question** |
| Abort | **Stopped** |
| SSE `error` | **Error** |

Do not flash **Drafting board edits** or **Drafting three designs** on chitchat, a keep-the-board runbook, or an architecture letter that already has cards.

---

## Wipe / redraw (keep)

Filled wipe still hits **Update this board / Replace with a new design**. Not 3-design first. Not silent wipe. Injection `replace_diagram` on a filled board must ask, not empty the canvas. Surgical named add and declutter skip this gate and hit conversational preview.

After the user picks **Replace** and then a design and agrees, execute **wipes**, then draws. Spoken finish must match the new board — not “Pick a design” while fourteen boxes from two architectures sit on the canvas.

---

## Tests + live

`make test` ignores `tests/evals/`. Keep geometry, wipe vs surgical, honest chips, qa timeout, stacked/sparse, lookup-title sanitize, judge ≠ chat, description specificity, named-queue titles, Single VM replace wipe, zone-name Move, runbook keep, k8s ban after surgical.

DeepEval goldens live in `server/tests/evals/live_break_goldens.py` (from BREAK dumps plus new unseen letters). Architecture rows use **constraints** (gate, mutated?, placement, no k8s, description specificity) — not `expected_items` CloudFront+RDS.

Live BREAK is mandatory. Score awkwardness 1–5 (5 = natural). Convert dumps to goldens **after** the walk, not before.

---

## NOT TO BUILD

- Tools expander / `.activity-line` beside todos
- How I got here / rationale UI
- Debug `unknown` rows / decorative Observability / phase HUD
- 2-card Do it / Change the plan; chip **Do it or change the plan?**
- Per-todo confirm wizard
- Raw CoT in the open thread
- Tool JSON in the open thread
- Thinking (or Planning / Working / Checking / Updating the board) as a universal spinner
- Login, 4th design card, YAML inspector, Paper.js, `create_agent`, `TINKERBOARD_LLM=fake`
- Silent `replace_diagram` on a filled board
- Caps in `.env`
- `OPENCODE_KEY` in JS / HTML / POST / SSE / logs
- Judge defaulting to `OPENCODE_MODEL` / Kimi. OpenAI judge. Stubbed DeepEval scores
- Banned overfit headlines as DeepEval goldens or live headlines
- Generic item descriptions after Update or Replace+draw
- Stacking a new architecture onto the old one after Replace+confirm
- Replacing the board because a runbook said do NOT wipe
- Kubernetes after the letter said no kubernetess
- Reverting idempotent connect, `MIN_GAP=3`, wipe Update vs Replace, observe stacked/sparse, qa timeout, tooltip config clause, Isoflow, no login, 3-design on empty architecture, Codex-quiet open thread, or conversational Confirm
