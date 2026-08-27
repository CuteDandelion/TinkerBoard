# Choices, wait ring, trust boundaries

Locked brief for the `tinkerboard-choices` workflow. Do not reopen product direction in prose — change the app.

## Flow

Empty-board architecture question (photo-sharing / AWS / “best architecture”):

1. Propose **exactly 3** alternative designs. Each has a short title, 1–2 sentence summary, **tradeoffs** (cost, ops, scale, lock-in — at least two bullets), and named **trust zones** (e.g. Public edge, App, Data).
2. Stream **pauses for approval**. Do not mutate the Isoflow model until the user picks one.
3. User approves with click or keyboard. Then ReACT execute draws that design, including trust-boundary rectangles.
4. Surgical “Add a CDN…” and greetings skip the gate.

Do not keep the first SSE open while waiting. First `POST /api/chat/stream` ends with `event: choices` then `event: done` `{ "await": "choice" }`. Second POST includes `choice: 1|2|3` (and the same messages + diagram). Invalid/missing choice on a waiting turn → 400 one-sentence error.

## SSE

- `phase` `{ phase, summary }` — `summary` is a task line (“Drafting three AWS designs”, “Placing CloudFront and RDS”), never the words Planning / Working / Checking.
- `choices` `{ options: [{ id, key, title, summary, tradeoffs, zones }] }` `key` is 1, 2, 3.
- `todos`, `tool`, `diagram`, `token`, `error`, `done` as today. Tools stay collapsed in the UI.
- `done.await` is `"choice"` or omitted.

ChatRequest grows optional `choice: int | null`.

Graph: StateGraph only. New `propose` node **or** plan emits choices and `after_plan` goes to a `await_choice` finish when options exist and `choice` is unset. `hello` still `plan → finish` with empty todos. Ban `create_agent`.

## UI (chat 300px)

- Waiting row: task `summary` inside a **shimmering rainbow conic ring** (light → dark). Chlorite/paper tokens otherwise. `prefers-reduced-motion: reduce` disables the animation; keep a 1px chlorite ring.
- Approval: three stacked cards. Focused card has the shimmer ring. Keys `1`/`2`/`3` select, Enter confirms, Escape cancels (Stopped, 0 items). Announce the shortcuts in copy (`1` `2` `3` / Enter).
- Tool-call activity only under the existing collapsed chevron. TODOs and the phase summary stay in the open thread.
- Empty-state prompts unchanged (architecture question + surgical CDN).

## Trust boundaries

FossFLOW rectangle: `{ id, from: {x,y}, to: {x,y}, color? }` — **no label**. Add `textBoxes` `{ id, tile, content }` for zone names. Colors from the model palette. At least two rectangles after a chosen architecture (public vs data at minimum). `replace_diagram` / a small `add_rectangle` tool must land them. Tests in `server/tests/test_diagram.py`.

## QA fail-closed

See `docs/qa-critic.md` live gates: three designs, approval keys, phase copy, tools quiet, trust zones, plus existing hello / surgical / Stop / refresh / 390px.
