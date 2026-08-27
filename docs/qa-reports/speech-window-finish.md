# Speech window, usage mix, drafting thought — PHASE FINISH

Date: 2026-08-27  
Phase: **FINISH.** Verdict on locked-plan gates C1–C6. **Did not implement features.** **Did not copy** a PASS from `speech-memory-qa.md` / `speech-memory-finish.md`. **Did not copy** the PHASE QA table as the ship stamp. PATCH-2 was a **no-op** (`speech-window-qa.md` PHASE PATCH-2; `speech-window-qa/patch2-noop.json`). No third live C1–C6 walk this phase: numbers below are OBSERVE-2 dumps, re-read, plus `make test` and health run now.

Locked spec: `docs/qa-reports/speech-window-brief.md`  
Live evidence: `docs/qa-reports/speech-window-qa.md` PHASE OBSERVE-2 (`observe2-*.png/json`, `observe2-walk.json`)  
Patch: PHASE PATCH-2 — no product patches

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`.  
OBSERVE-2 browser: browser-use MCP `new_tab("http://127.0.0.1:5173/")` (`CB33DED41D5D4D54462735CB78A3F387`), isolated `localStorage.clear` + reload, viewport **1280×800**. Inspector open before first send.

LLM: live OpenCode Go `kimi-k2.7-code` (no `TINKERBOARD_LLM=fake`). `htmlHasKey` **false** on every OBSERVE-2 dump. FossFLOW Isoflow. No login. No 4th design card. No Paper.js. No `create_agent`. No `thread_id` / checkpointer.

**Skeptic (required):** C1 tag/stutter gone; C2 live drafting thought SSE before Pick a design; C4 Confirm hop thought SSE **0**; C5 Context `n / 128000`; C6 hello/weather still LLM, not canned; `make test` green; talk not compacted.

---

## Health (fail-closed)

| Check | OBSERVE-2 (before first send + after C6) | This finish |
|---|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` | **200** `{"ok":true}` |
| `make test` | (PATCH-2 did not re-run; no delta) | **573 passed**, 2 warnings (1.38s) |

Walk did not fail closed on health. Event loop did not wedge.

---

## Verdict

**PASS** — OBSERVE-2 C1 did **not** fail. Ship bar holds. Do not inflate mix or untested timeout into extra PASSes.

| Punch | Need | This phase |
|---|---|---|
| C1 tag/stutter gone | no `<thought>` in bubble; no `Which / Which cloud / Which cloud or` | **Holds** — one placement question; prefix token states; `hasThoughtTag` false; `cotInChatCount` 0 |
| C2 live drafting thought | thought SSE climbs while Drafting, cards still 0 | **Holds** — 36 → 815 while cards 0; 824 before `choices`; token SSE 0 |
| C4 silent Confirm | this hop thought SSE 0, token SSE 0; previous thought remains | **Holds** — `hasThoughtEvent` false; events phase/todos/brief/choices/trace/debug/done |
| C5 shows `x / 128000` | headline after LLM turn; est only if usage missing | **Holds** — `106 / 128000` after clarify; `708 / 128000` after finish |
| C6 chitchat still LLM | hello then weather; not canned greeting | **Holds** — distinct LLM sentences; thought present; items 0; 0 cards |
| `make test` | green | **573 passed** |
| talk not compacted | no 160/240/2000-char trim of the spoken thread | **Holds** — `compact_go_messages` keeps full `go_messages`; `test_compact_go_messages_keeps_full_spoken_thread` still locked |

---

## Gate table (OBSERVE-2, not PHASE QA)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **C1** vague | `design a payments API` | **PASS** | SSE **Asking one question**. items **0**, cards **0**. Spoken *Where do you want this payments API deployed — AWS, GCP, Azure, on-prem, or no preference?* No `<thought>` in the bubble. Token states prefix-grow (` Where` → ` Where do` → …), not a restart ladder. Thought pane is placement CoT, not the spoken question. `cotInChatCount` **0**. |
| **C2** drafting thought | `AWS, about 50k users` | **PASS** | Chip **Drafting three designs** → **Drafting three AWS designs**. Thought SSE **0** at send; while cards still **0**: **36 → 815**. `firstThoughtIdx` 2, `firstChoicesIdx` 828, `thoughtBeforeChoices` **824**. Token SSE **0** (JSON off the bubble). |
| **C3** Pick a design | settle of C2 | **PASS** | Exactly **3** cards: Serverless Payments API / ECS Fargate Payments API / EKS Payments API. items **0**. None of these is the reject control, not a 4th design. Chat listing `Pick a design:`, not a JSON options essay. Thought still the propose CoT. |
| **C4** Confirm hop | click card **1** | **PASS** | Confirm (`do-it`). Chip **Adding WAF**. This hop: thought SSE **0**, token SSE **0**. Previous propose thought remains. Settled in **0.3s** (no LLM). Trace `propose` + `await_choice` only. |
| **C5** Context pane | after clarify (C1) and after finish (C6 weather) | **PASS** | Headline **`106 / 128000`** (clarify) and **`708 / 128000`** (finish). `tokens out` under it. Mix % of shown slices sum **100**. `est` only when usage missing (propose `est 79 / 128000`, confirm `est 129 / 128000`). No bytes, no Compact soon, no `unknown`, no `OPENCODE_KEY`. |
| **C6** empty chitchat | fresh empty: `hello` then `what's the weather` | **PASS** | *Hello there! What are we building today?* then *I'm not sure about your local weather, but hope it's nice!* Thought present both. items **0**, cards **0**. Not canned `Hello. I can help design`. |

Fail-closed (OBSERVE-2, not a prior file):

| Fail-closed | This phase |
|---|---|
| C1 leaks `<thought>` tags or restart ladder | **No** — `hasThoughtTag` false; spokenStates are cumulative prefixes; persisted line is the final spoken string |
| C2 has 0 thought SSE during drafting | **No** — **815** thought events while cards still 0 |
| C4 emits new thought | **No** — hop `thoughtCount` **0**, `firstThought` **-1** |
| C5 has no `/ 128000` line | **No** — `106 / 128000` and `708 / 128000` |
| `OPENCODE_KEY` appears | **No** — `htmlHasKey` false; rg of `observe2-*` empty |
| C6 hello/weather canned or empty Error | **No** — LLM greet + weather hedge; thought SSE 28 then 46 |
| Talk compacted (160/240/2000) | **No** — `compact_go_messages` docstring and body prepend board facts + optional `Prior thought:` then extend full `go_messages`. `summarize_trio_listing` (240) is unused. `tool_result_notes` 160 clips **tool** notes, not talk. |
| OBSERVE-2 C1 failed | **No** — C1 **PASS** |

Do not stamp these rows from PHASE QA. QA C1 spoke *Where should this payments API be deployed—… do you have no preference?*; OBSERVE-2 spoke *Where do you want… or no preference?*. QA C3 titles were *Serverless payments stack / ECS Fargate payments service / EKS payments platform*; OBSERVE-2 *Serverless Payments API / ECS Fargate Payments API / EKS Payments API*. QA C4 chip *Adding Amazon CloudFront*; OBSERVE-2 *Adding WAF*. QA C6 *Hello! Good to hear from you.* / *I don't have live weather data…*; OBSERVE-2 different LLM sentences.

---

## C1 — tag / stutter gone

Fresh empty, inspector open (`observe2-00-empty.png`). Send exactly `design a payments API`.

| Field | OBSERVE-2 |
|---|---|
| Chip (SSE) | `{"phase": "clarify", "summary": "Asking one question"}` |
| Items / cards | **0** / **0** |
| Spoken | `Where do you want this payments API deployed — AWS, GCP, Azure, on-prem, or no preference?` |
| Thought | *The user wants to design a payments API. I need to ask exactly one clarifying question…* |
| Tags in bubble | **none** |
| Restart ladder | **none**. 23 token deltas: `' '`, `'Where'`, `' do'`, … `'?'`. Joined states never rewind. |
| `cotInChatCount` | **0** |
| Prompts | `Start with <thought>` absent from `FINISH_PROMPT` / `CLARIFY_PROMPT` (locked by `test_finish.py`) |

Token stream starts with a leading space; persisted assistant line is the **final** spoken string, not concatenated stutter.

Evidence: `observe2-c1-payments.png`, `observe2-c1-payments.json`, `observe2-c1-hop.json`.

---

## C2 — live drafting thought

Same thread. Send `AWS, about 50k users`.

`observe2-c2-progress.json` while `running`:

| t (s) | Chip | thought SSE | token SSE | cards |
|---:|---|---:|---:|---:|
| send | Drafting three designs | 0 | 0 | 0 |
| 0.0 | Drafting three AWS designs | **36** | 0 | 0 |
| 2.5 | Drafting three AWS designs | **145** | 0 | 0 |
| 7.1 | Drafting three AWS designs | **333** | 0 | 0 |
| 11.8 | Drafting three AWS designs | **532** | 0 | 0 |
| 18.7 | Drafting three AWS designs | **815** | 0 | 0 |
| 36.5 | Pick a design | **824** | 0 | **3** |

Thought events arrive **during** Drafting, before Pick a design — not one dump after `ainvoke`. JSON stays off the chat bubble.

Hop (`observe2-c2-hop.json`): POST keys `messages` / `diagram` / `thoughts` (`thoughtsPosted` true, len 1). `requestHasKey` false.

---

## C4 — silent Confirm

Click card **1** (Serverless Payments API). New hop **3**.

| Field | This hop |
|---|---|
| Chip | Adding WAF |
| Cards | **1** `do-it` Confirm |
| Items | **0** |
| thought SSE | **0** (`hasThoughtEvent` false) |
| token SSE | **0** |
| Previous thought | unchanged (propose CoT from C2) |
| SSE events | `phase`, `todos`, `brief`, `choices`, `trace`, `debug`, `done` |
| User line | `Use option 1: Serverless Payments API` |

Settled in **0.3s**. Trace after hop: `propose` + `await_choice` only — no finish LLM.

Evidence: `observe2-c4-confirm.png`, `observe2-c4-confirm.json`, `observe2-c4-hop.json`, `observe2-c4-progress.json`.

---

## C5 — `x / 128000`

Scored after LLM turns that return usage (not after the no-LLM Confirm hop).

**After clarify (C1):**

```
106 / 128000
tokens out: 89
History: 14 tokens (41%)
Diagram: 20 tokens (59%)
```

**After finish (C6 weather):**

```
708 / 128000
tokens out: 65
History: 42 tokens (68%)
Diagram: 20 tokens (32%)
```

`est` only when usage missing: propose `est 79 / 128000`, confirm `est 129 / 128000`.

Headline is `tokens_in / 128000`. Mix % of the **shown** slices sums to 100. That is **not** the full LLM payload (system + board compact + transcript + injected thoughts). Clarify mix 14+20=**34** vs `tokens_in` **106**; finish mix 42+20=**62** vs `tokens_in` **708**. No System / Thought / board-compact rows on the live pane. Code can emit those slices (`mix_from_llm_messages`); this walk did not show them. Residual, not a C5 headline fail.

Forbidden strings: no `unknown`, no `Compact soon`, no `bytes`, no `OPENCODE_KEY`.

---

## C6 — chitchat still LLM

Second `localStorage.clear` (`observe2-c6-empty.json`). Inspector reopened.

| Send | Spoken | Thought | Items | Cards |
|---|---|---|---:|---:|
| `hello` | `Hello there! What are we building today?` | greeting CoT | 0 | 0 |
| `what's the weather` | `I'm not sure about your local weather, but hope it's nice!` | weather CoT | 0 | 0 |

Not canned `Hello. I can help design or edit the architecture on this board.`  
Chip both turns: **Writing a reply**. Thought SSE 28 then 46. Tags none. `cotInChatCount` 0.

Evidence: `observe2-c6-hello.png`, `observe2-c6-weather.png`.

---

## Talk not compacted

`compact_go_messages` (`server/app/nodes/common.py:304-325`) prepends `Board context:` + optional `Prior thought:` rows, then `out.extend(rows)` from `go_messages`. It does **not** slice user/assistant content to 160 / 240 / 2000 chars. `test_compact_go_messages_keeps_full_spoken_thread` still asserts the photo-sharing letter, trio listing filler, pick, and latest user line stay in the blob.

Client POSTs `thoughts` (`ChatRequest.thoughts`; C2/C4 hops `thoughtsPosted` true). First hop of a fresh project correctly posts none.

No new `thread_id`. No checkpointer.

---

## Not exercised live

| Brief item | Status |
|---|---|
| 70s timeout → specific `public_error`, no `fallback_options` / `fallback_todos` | Unit: `test_propose_llm_timeout_errors_not_fallback`, `test_plan_llm_timeout_errors_not_fallback`. `public_error` maps context-length → *The request is too long for the model's context window.* and timeout → *The agent timed out.* **No live hop hit 70s or the window.** Not scored live. |
| Empty spoken → SSE error | No empty spoken turn live. Unit still locks the error. |

---

## Remaining minors (not fail-closed)

1. **Inspector mix vs `tokens_in`.** Live Context after LLM turns shows **History + Diagram** only. Mix token sum does not equal `tokens_in`. System / Thought / board-compact slice rows stay empty on the pane even though `_debug_payload` and `mix_from_llm_messages` exist. Headline `n / 128000` still holds.
2. **Stop leftover.** OBSERVE-2 C3 (`Pick a design`) and C4 (`Confirm`) screenshots still show a **Stop** button while `running` is already false (`observe2-c4-confirm.json` `running: false`, hop 0.3s).
3. **C1 chip gone after settle.** SSE has **Asking one question**; the post-settle screenshot no longer shows the live chip.
4. **Leading space on token SSE.** First clarify token is `' '`; persisted spoken is trimmed. Not a restart ladder.
5. **Timeout / context-length untested live.** Unit inverted the canned-card / canned-todo fallbacks; no 70s or window hop in OBSERVE-2.
6. **Propose CoT is JSON-instruction text.** Thought pane during C2/C3 is *Need JSON only… / propose exactly 3 alternative designs…* — live, as required, but it is drafting-instruction CoT, not a user-facing essay. JSON still off the bubble.

Do not treat these as C1–C6 fails.

---

## Dumps

OBSERVE-2: `docs/qa-reports/speech-window-qa/observe2-00-empty.{png,json}`, `observe2-c1-payments.{png,json}`, `observe2-c1-hop.json`, `observe2-c2-progress.json`, `observe2-c2-hop.json`, `observe2-c3-cards.{png,json}`, `observe2-c4-confirm.{png,json}`, `observe2-c4-hop.json`, `observe2-c4-progress.json`, `observe2-c5-after-clarify.{png,json}`, `observe2-c5-after-finish.{png,json}`, `observe2-c5-context.{png,json}`, `observe2-c6-empty.{png,json}`, `observe2-c6-hello.{png,json}`, `observe2-c6-weather.{png,json}`, `observe2-walk.json`.

PATCH-2: `docs/qa-reports/speech-window-qa/patch2-noop.json`.

This file: `docs/qa-reports/speech-window-finish.md`.

---

## Ship bar

**PASS.** C1 tag/stutter gone, C2 live drafting thought, C4 silent Confirm, C5 `x / 128000`, C6 chitchat still LLM, `make test` **573 passed**, talk not compacted. OBSERVE-2 C1 was **PASS** — allowed to stamp. Mix completeness and live timeout paths remain minors.
