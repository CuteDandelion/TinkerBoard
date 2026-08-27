# Conversation flow — locked brief

Locked brief for the `tinkerboard-conversation` workflow. Do not reopen product direction in prose — change the app.

Spec and scores: `docs/qa-reports/conversation.md`. QA sheet: `docs/qa-critic.md` (conversation critic).

## Intent (latest user turn wins; history binds references)

| Latest turn | Empty board | Board has items |
|---|---|---|
| Greeting / off-topic (`hello`, weather) | `plan` → empty todos → `finish` | same |
| Surgical (`Add` / `Connect` / `Now add…`) | `plan` surgical | `plan` surgical; prior ids stay |
| Architecture, **specified** (cloud + scale or cloud + workload) | `propose` 3 designs | Update vs Replace cards |
| Architecture, **underspecified** | `clarify` one question → `finish` | Update vs Replace cards |
| Clarify answer (`AWS`, `50k users`) | `propose` 3 (brief = original + answers) | Update vs Replace |
| Reject / another / none of these / cheaper | `propose` 3 new | Update vs Replace, then 3 if they replace |
| Prefer option N / “the serverless one” | Draw that option if cards (or options) exist | Update vs Replace |
| Redraw / from scratch / replace the architecture | — | Update vs Replace (same 2 cards) |

Specified means the thread names a **cloud** (AWS / Azure / GCP) **and** either a **scale** (50k users, 100k viewers) or a **workload** (photo-sharing, IoT, video, wiki, payments). Headline photo-sharing AWS 50k skips clarify.

Underspecified examples that **must** ask one question, not three designs: `design a payments API`, `small internal wiki`.

Never classify reject / “option 1” / “the serverless one” / “none of these” as chitchat.

## Clarify

- At most **one** question per turn (cloud if missing, else scale).
- Phase: `clarify` / `Asking one question`. Spoken question, composer **enabled**, board unchanged.
- Next user answer is **not** a new task; it completes the brief.

## Three designs (propose)

- Empty-board (or replace-approved) architecture still pauses on **exactly 3** cards with tradeoffs + zones. Board stays empty until a **design** is picked.
- Phase while the model drafts: `Drafting three AWS designs` / `Drafting three architecture options`.
- Phase once cards are up (last `phase` before `done.await=choice`): **`Pick a design`**.
- After confirm: **`Drawing {title}`**. Do **not** emit Drafting again. Do **not** re-call the model if the client echoed `options` (with todos).
- SSE `choices` includes `todos` so the second POST can draw the same plan.
- Second POST: `{ messages, diagram, choice, options }`. `choice` still 1|2|3.

## Update vs Replace (filled board)

Two cards, not three architectures:

1. **Update this board** — surgical from the latest turn; prior ids stay.
2. **Replace with a new design** — do not wipe yet; next step is `propose` 3 new designs; wipe only when a design is approved.

Ids stay `keep-surgical` / `replace-board` so tools keep working. Copy is the titles above. Phase while those cards are up: **`Keep this board or replace it?`**.

## Transcript

The next POST must see: the three titles (or the two replace titles) and which key was chosen or rejected. Approve may add `Use option {n}: {title}` as a user line. Choice is not the only memory.

## UI

- Wait chip matches the state machine (`Pick a design` / `Keep this board or replace it?` / `Drawing {title}` / `Asking one question`). Never leave **Drafting…** on screen after cards appear or after confirm.
- Composer **enabled** at the architecture gate so the user can type `none of these` / `something cheaper`. Keys `1` `2` `3` + Enter still confirm when the composer is empty. Escape/Stop still cancels with 0 new nodes.
- **None of these** control on 3-design cards sends `none of these`.
- `hello` and surgical still skip the 3-gate.

## Graph

StateGraph only. New `clarify` node is allowed. Ban `create_agent`. pytest covers routing phrases from `conversation.md`.

## QA fail-closed

Conversation critic in `docs/qa-critic.md` + walk C1–C10 in `docs/qa-reports/conversation.md`. Pass: every conversation dim ≥ 4, avg ≥ 4.2. Existing hello / surgical / Stop / 390px / trust-zone gates still hold.
