# Intent router phase evals

Constraint outcomes (intent label + board changed or not), not exact node lists.
Geometry stays on `make eval` / `app.eval_scorer`. DeepEval judge is OpenCode Go
`temperature=1`. Do not run `n=50` live.

## Prompt-bank strata

Counts from `scripts/eval_prompts.py` `PROMPT_BANK` (sampled by slice, never
`PROMPT_BANK[:n]`).

| Slice | Count (approx) | Notes |
|---|---|---|
| hello | 6–8 | empty-board greetings; weather/thanks also exist here |
| surgical | 12–15 | named add/move/connect; `surg-add-queue`; two seeds |
| architecture | 10–12 | placement mix aws/gcp/azure/on-prem/none; mixed auto_choice 1/2/3 |
| conversation | 18–30 | C1–C10 plus real-life filled-board goldens |
| edge | remaining | typos, stop-mid-draw, wipe phrases |
| multi-turn | remaining | follow-up rows |

`sample_prompt_bank(n)` quotas:

| n | hello | surgical | architecture | conversation | edge |
|---|---|---|---|---|---|
| 10 | 2 | 3 | 3 | 2 | — |
| 20 | 3 | 6 | 5 | 6 | — |
| 50 | 8 | 14 | 12 | 12 | 4 |

When `n>=20` the sampler **pins** at least one conversation row marked
`chitchat` (filled weather/thanks) and one marked `declutter` (spread/clutter)
before filling the rest of the quotas. Still not a prefix of the bank.

## Real-life conversation goldens

Keep C1–C10. Added messy-English rows (constraint outcomes):

| Id | Marks | Expected outcome |
|---|---|---|
| `conv-typos-filled` | surgical-filled | `surgical`. Postgres appears. No replace cards. |
| `conv-weather-filled` | chitchat | `chitchat`. Short reply. Same ids. 0 cards. |
| `conv-cheaper-filled` | update-vs-replace | `replace`. Update vs Replace quoting brief. |
| `conv-cheaper-empty-gate` | type | New trio, items 0 (3-gate, not filled replace). |
| `conv-clutter` | declutter | `declutter`. No Update vs Replace. Same ids. |
| `conv-spread` | declutter | same as clutter |
| `conv-clutter-azure` | update-vs-replace | `replace`. Mixed layout + Azure class change. |
| `conv-thanks-filled` | chitchat | `chitchat`. Board unchanged. |
| `conv-never-mind` | chitchat | `chitchat`. Board unchanged. No cards. |
| `conv-queued-send` | chitchat, queued-send | After Done, `thanks` is the next user turn. |
| `conv-mid-draw` | queued-send | Keep `stop-mid-draw`. Stop drops the queue. |

Existing keep: `typo-postgers`, `edge-typo-reddis`, `stop-mid-draw`,
`surg-add-queue`, C8 `cheaper, no Kubernetes`.

Marks used: `chitchat`, `declutter`, `queued-send`, `update-vs-replace`, plus
the C-walk marks (`clarify`, `none-of-these`, `type`, `you-pick`, …).

Harness: ConversationCompleteness + gate-honesty GEval in
`test_tinkerboard_conversation.py`. Expected-outcome strings carry the
constraint. Do not invent a third harness.

## Judge / geometry split

- Board geometry: `make eval` / `eval_scorer` (item/connector F1, sparse tiles).
- Conversation: DeepEval GEval, OpenCode Go, `temperature=1`, fail-closed parse.
- Architecture rows still use placement/zone/forbidden-cloud constraints, not a
  frozen CloudFront+RDS item list.
