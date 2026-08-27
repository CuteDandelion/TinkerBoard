# Live-per-tool honesty, surgical draw, live evals (locked)

Approved 2026-08-24 (rev 2). v1 stays a single-machine app: **no accounts, no login**.

Rev 1 shipped a current-tool chip, gold-only evals, and “prefer named ops.” This revision is the remaining product + measurement bar.

## In scope

1. **One component at a time.** Each model step may emit **at most one mutating tool**. The board, label, and description appear as that component lands — not after a batched think.
2. **Surgical over replace.** `add_item` / `connect` / `add_rectangle` / `update_item` are the default. `replace_diagram` on a non-empty board is **destructive** and must **not** apply until the user approves (reuse the choices/await-choice gate: Keep surgical vs Replace board). Empty-board architecture still uses the 3-design gate; drawing after approve is still surgical, one item at a time.
3. **Labels + metadata.** Every item has a visible name, a non-empty description, and an icon. Trust zones have distinct colors and readable textBox labels.
4. **Done chevron is not redundant.** Expand **Done** shows the **plan (todos) only**. Do not also list tool-call lines — those already drove the live chip. Open thread stays user / current-tool chip / spoken why.
5. **Live evals.** Real OpenCode Go runs, not gold-only. Default **20** samples; `args.n` may be **10**, **20**, or **50**. Prompt bank covers architecture, surgical, greetings, multi-turn, and edge cases. Score **correctness and architectural quality**. Write `docs/qa-reports/evals.md`.

## Out of scope

- Login, sessions, OAuth, CSRF, browser API keys.
- Replacing Isoflow, `create_agent`, `TINKERBOARD_LLM=fake`.
- Opening the chevron by default.
- Hosted RAGAS. Local scorer + live traces.

## Status contract

| Surface | Rule |
|---------|------|
| Running chip | Latest **single** mutating tool sentence (`Adding Postgres`, `added Postgres · 6,0`, `Connecting API to Postgres`). Lookups do not steal the chip. Never `Placing X and Y`. Never Planning / Working / Checking. |
| Expand while running | Todos only (pending / in progress / done). At most one `in_progress`. |
| Expand **Done** | Todos only. **No** `.activity-line` tool list. |
| After Done collapsed | **Done** + spoken why. |

## Surgical / replace contract

- `_filter_tool_calls`: keep ≤1 mutating call per model step (lookups still capped at 2/wave, and must not count as the mutating slot).
- `add_item` **requires** `description` (one sentence: role of the component). Empty description is a tool fail, not a silent blank.
- Execute prompt: one component, then stop that step so SSE can paint it.
- `replace_diagram` with existing items: do not mutate; emit an approval (2 options is enough). User-asked “replace/redraw the board” may skip straight to replace after that confirm, not before.
- Existing-board surgical follow-ups never `replace_diagram` away prior ids.

## Architecture quality (live critic)

Score 1–5 from **screenshots + `__TINKERBOARD__.model`**, not from reading prompts.

| # | Dimension | 1 | 5 |
|---|---|---|---|
| 1 | Label visible | Name missing or balloon clipped | Every item name readable on-canvas |
| 2 | Description / metadata | Empty `description` or default-only icons | Non-empty description; icon is a real catalog id, not all `server` |
| 3 | Connectors | Isolated boxes | Requested edges exist; no mystery dangling lines |
| 4 | Zone color | One color / no rectangles | ≥2 rectangles, **distinct** colors, public vs data (or equivalent) |
| 5 | Zone labels | Rectangles with no textBoxes | Readable zone names, not overlapping the chip |
| 6 | Spacing / readable | Stacked tiles | ~4–6 tile gaps; labels not covering neighbors |
| 7 | Surgical honesty | Follow-up wiped the board | Prior item ids remain unless the user approved replace |
| 8 | One-at-a-time | One `replace_diagram` dump | ≥2 `event:diagram` with increasing items or connectors before finish |
| 9 | Spoken vs board | Names not on canvas | Spoken names ⊆ item names |
| 10 | Chip honesty | `Placing A and B` for the whole wave | Chip tracks the current component |

**Pass:** every dim ≥ 4, avg ≥ 4.2.

## Live eval harness

`make eval` = gold scorer (unit). `make eval-live N=20` = real LLM.

Prompt bank (implement ≥50 entries, run the first **n**):

- Architecture: AWS photo-share 50k; GCP video; Azure IoT; “design a payments API”; “small internal wiki”.
- Surgical: add web+API+Postgres connected; CDN in front of web; Redis in front of Postgres; “rename the API to BFF”; “move Postgres to 8,0”.
- Greeting / off-topic: hello; “what’s the weather”; empty-ish “hi”.
- Edge: “redraw the whole board from scratch” (must **gate** replace); “delete everything”; typo “postgers”; connect two names that do not exist yet; second-turn surgical on a live architecture; Stop mid-draw (at least one of the n, or a dedicated FT check).
- Wrong cloud / mixed: “put this on Kubernetes on AWS with Cloud SQL” (correctness: do not invent Azure-only icons for AWS ask).

Each live row records: prompt, slice, SSE tools, diagram snapshots over time, chips, todos, spoken, item names, descriptions, icons, connectors, rectangle colors, textBoxes, duration_ms, `replace_diagram` used?, awaitingChoice for replace.

### Correctness metrics

Item P/R/F1, connector F1, rectangle hit, tool extras/missing, chip coverage, spoken faithfulness, **description coverage** (items with non-empty description / items), **icon non-default rate**.

### Quality metrics

label_visible, zone_color_distinct, zone_labeled, spacing_ok (min tile chebyshev ≥ 3 when ≥2 items), surgical_preserved (prior ids if follow-up), one_at_a_time (≥2 diagram events or 0 mutations for hello).

Report **slices separately**. No single accuracy headline. n=10 is a smoke live set; n=20 is the default ship set; n=50 is the full bank.

If `OPENCODE_KEY` is missing, `make eval-live` exits **2** and the workflow **pauses** — do not stub live rows.

Gate K: live surgical mean item F1 ≥ 0.8 and connector F1 ≥ 0.8 on the live surgical slice (n≥3 surgical prompts). Architecture live connector F1 is reported even if < 0.8 (Gate B residual). Description coverage ≥ 0.8 on mutating slices.

## Live gates (H–N)

Keep harden A–C, E–G. Done chevron is todos-only (replaces dual list).

| Gate | Pass |
|------|------|
| **H Current tool** | Surgical three-tier. Chip tracks the current component, not `Placing Web App and API`. |
| **I One-at-a-time canvas** | ≥2 `event:diagram` with increasing items or connectors **before** finish. Nodes visible before observe. |
| **J Incremental todos** | After first `add_item`, that todo is `done`; others not all `in_progress`. |
| **K Live evals** | `make eval-live` with n from args (default 20) writes `evals.md` + raw dumps. Surgical live F1 bar above. |
| **L Done not redundant** | Expand Done: `.todo-item` ≥ 1 and `.activity-line` **0**. |
| **M Replace gated** | Prompt “redraw the whole board from scratch” on a non-empty board does **not** wipe items until approve. |
| **N Metadata** | After a 3-item surgical, every item has name + non-empty description; hover tooltip still name+description. Zones (if any) have distinct colors + labels. |

## File hints

- One mutating call/step: `server/app/nodes/execute.py` `_filter_tool_calls`
- Replace refuse/gate: `server/app/tools.py` `_replace_refusal` + propose/choices path
- Description required: `add_item` in `tools.py` / `diagram.py`
- Done list: `web/src/chat/ChatPanel.tsx` `StatusRow` — todos only when `!running`
- Chip: `workingLabel` / `latestMutatingActivity`
- Live evals: `scripts/eval_report.py`, new `scripts/eval_live.py`, `server/app/eval_scorer.py`
- Makefile: `eval`, `eval-live`
- Critic sheet: `docs/qa-critic.md` (add architecture-quality + evals sections if missing)

## Pass bar

Friendliness ≥ 4 every dim, avg ≥ 4.2. Architecture quality same. **0 blockers, 0 majors.** Gates **H–N** evidenced. Fail closed without live LLM rows (unless key missing → pause).

Hard rules: fossflow Isoflow; no Paper.js; no `create_agent`; `OPENCODE_KEY` never in the browser or logs; Vite `127.0.0.1:5173`. Chrome isolated; if MCP profile is locked, `npx chrome-devtools start --isolated`.
