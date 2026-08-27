# Speech window, usage mix, drafting thought — PHASE QA

Date: 2026-08-27  
Phase: **QA**. Live walk of **C1–C6** from the locked plan. **Did not implement features.** Did **not** copy a prior PASS from `speech-memory-qa.md`, `speech-memory-finish.md`, `intent-qa.md`, `trust-6-qa.md`, or `conversation.md`.

Locked spec: `docs/qa-reports/speech-window-brief.md`  
Evidence: `docs/qa-reports/speech-window-qa/` (screenshots + per-step JSON + hop dumps + `walk.json`)

App: Vite `http://127.0.0.1:5173/` (started this walk: `cd web && npm run dev -- --host 127.0.0.1 --port 5173`; prior Vite was `[::1]:5173` only). Proxies `/api` to FastAPI `http://127.0.0.1:8000`.  
Browser: **browser-use MCP** `new_tab("http://127.0.0.1:5173/")`, isolated `localStorage.clear()` + reload, viewport CDP `Emulation.setDeviceMetricsOverride` **1280×800**. Inspector opened **before** the first send. Fetch interceptor on `POST /api/chat/stream` recorded `thought` / `token` / `debug` / `phase` SSE.

LLM: live OpenCode Go `kimi-k2.7-code` (no `TINKERBOARD_LLM` env on the uvicorn worker). `htmlHasKey` **false** on every dump. No `OPENCODE_KEY` string in any file under `speech-window-qa/`. FossFLOW Isoflow. No login chrome. No 4th design card. No Paper.js.

Walk window: `2026-08-27T15:16:51Z` → `15:22:28Z`. Two isolated projects: C1–C5 (payments), then a second `localStorage.clear` for C6.

**Overall: PASS** — fail-closed checks from this walk all held. Residual (not fail-closed): inspector mix rows are History + Diagram only; their token sum does not equal `tokens_in`. Timeout / context-length SSE paths were **not** hit live.

---

## Health (fail-closed)

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` before first send and after C6 |
| Vite origin `http://127.0.0.1:5173/` | **200** (rebound this walk to `127.0.0.1`, not localhost-only) |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |

Empty project after clear: `00-empty.json` — items **0**, messages **0**, inspector open, `htmlHasKey` false.

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **C1** vague | `design a payments API` | **PASS** | SSE phase **Asking one question**. items **0**, cards **0**. Spoken is one placement question (AWS, GCP, Azure, on-prem, or no preference). No `<thought>` in the bubble. Token states are prefix deltas, not `Which / Which cloud / Which cloud or`. Thought pane is CoT, not the spoken question. `cotInChatCount` **0**. |
| **C2** drafting thought | `AWS, about 50k users` | **PASS** | Chip **Drafting three designs** → **Drafting three AWS designs**. Thought SSE count climbed **0 → 10 → 150 → … → 719** while cards still **0**. `firstThoughtIdx` 2, `firstChoicesIdx` 723. Token SSE **0** (JSON not in the bubble). |
| **C3** Pick a design | settle of C2 | **PASS** | Exactly **3** cards (Serverless / ECS Fargate / EKS). Thought pane still the propose CoT. Chat has `Pick a design:` listing, not a JSON options essay. items **0**. No 4th card. |
| **C4** Confirm hop | click card **1** | **PASS** | Confirm (`do-it`) gate. Chip **Adding Amazon CloudFront**. This hop: thought SSE **0**, token SSE **0**. Previous propose thought remains. Events: phase / todos / brief / choices / trace / debug / done — no `thought`, no `token`. |
| **C5** Context pane | after clarify (C1) and after finish (C6 weather) | **PASS** | Headline **`106 / 128000`** (clarify) and **`732 / 128000`** (finish). `tokens out` under it. Mix % sum **100**. `est` only on hops with no usage (propose / confirm). No bytes, no Compact soon, no `unknown`, no `OPENCODE_KEY`. |
| **C6** empty chitchat | fresh empty: `hello` then `what's the weather` | **PASS** | Spoken LLM sentences. Thought present both turns. items **0**, cards **0**. Not canned `Hello. I can help design`. |

Fail-closed (this walk, not a prior file):

| Fail-closed | This walk |
|---|---|
| C1 leaks `<thought>` tags or restart ladder | **No** — `hasThoughtTag` false; spokenStates are cumulative prefixes (` Where` → ` Where should` → …). Persisted line has no leading-space stutter. |
| C2 has 0 thought SSE during drafting | **No** — **719** thought events before `choices`. |
| C4 emits new thought | **No** — hop thoughtCount **0**, `hasThoughtEvent` false. |
| C5 has no `/ 128000` line | **No** — `106 / 128000` after clarify; `732 / 128000` after finish. |
| `OPENCODE_KEY` appears | **No** — `htmlHasKey` false on every dump; rg of the dump dir is empty. |

---

## C1 — vague payments API — PASS

Fresh empty, inspector open (`00-empty.png`). Send exactly `design a payments API`.

| Field | This walk |
|---|---|
| Chip (SSE) | `{"phase": "clarify", "summary": "Asking one question"}` (`c1-hop.json`) |
| Items / cards | **0** / **0** |
| Spoken | `Where should this payments API be deployed—AWS, GCP, Azure, on-prem, or do you have no preference?` |
| Thought | CoT about missing placement / one clarifying question (`c1-payments.png` Thought pane) |
| Tags in bubble | **none** |
| Restart ladder | **none**. 25 token SSE deltas: `' '`, `'Where'`, `' should'`, … `' preference?'`. Joined spoken states never rewind. |
| `cotInChatCount` | **0** |
| `htmlHasKey` | false |

Token stream starts with a leading space; persisted assistant line is the **final** spoken string without concatenated stutter.

Evidence: `c1-payments.png`, `c1-payments.json`, `c1-hop.json`.

---

## C2 — drafting thought SSE live — PASS

Same thread. Send `AWS, about 50k users`.

`c2-progress.json` samples while `running`:

| t (s) | Chip | thought SSE | token SSE | cards |
|---:|---|---:|---:|---:|
| 0–21 | Drafting three designs | 0 | 0 | 0 |
| 24.0 | Drafting three AWS designs | 0 | 0 | 0 |
| 24.4 | Drafting three AWS designs | **10** | 0 | 0 |
| 27.3 | Drafting three AWS designs | **150** | 0 | 0 |
| 36.2 | Drafting three AWS designs | **581** | 0 | 0 |
| 56.2 | Pick a design | **719** | 0 | **3** |

Thought events arrive **during** Drafting, before Pick a design — not one dump after `ainvoke`. Token count stays **0** (JSON stays off the chat bubble).

Hop (`c2-hop.json`): `firstThought` 2, `firstChoices` 723, `tokenCount` 0, `requestHasKey` false. POST body keys `messages` / `diagram` / `thoughts` (`thoughtsPosted` true, len 1).

---

## C3 — Pick a design, 3 cards — PASS

| Field | This walk |
|---|---|
| Chip | Pick a design |
| Cards | **3**: Serverless payments stack / ECS Fargate payments service / EKS payments platform (`serverless` / `ecs-fargate` / `eks`) |
| Items | **0** |
| 4th design card | **none** (None of these is the reject control) |
| Spoken | persisted listing `Pick a design:\n1. Serverless payments stack\n2. ECS Fargate payments service\n3. EKS payments platform` — not a JSON options payload |
| Thought | same propose CoT (`Need JSON only, no markdown…`) |
| Trace | `propose` / `GoChatOpenAI` / `await_choice` |

Evidence: `c3-cards.png`, `c3-cards.json`.

---

## C4 — Confirm hop, 0 new thought — PASS

Click card **1** (Serverless). Hops before click: **2**. New hop: **3**.

| Field | This hop |
|---|---|
| Chip | Adding Amazon CloudFront |
| Cards | **1** `do-it` Confirm |
| Items | **0** |
| thought SSE | **0** (`hasThoughtEvent` false) |
| token SSE | **0** (`hasTokenEvent` false) |
| Previous thought | unchanged (`The user wants AWS placement and ~50k users…`) |
| SSE events | `phase`, `todos`, `brief`, `choices`, `trace`, `debug`, `done` |
| `requestHasKey` | false |

Settled in **0s** (no LLM). Trace after hop: `propose` + `await_choice` only.

Evidence: `c4-confirm.png`, `c4-confirm.json`, `c4-hop.json`, `c4-progress.json`.

---

## C5 — Context pane `/ 128000` — PASS

Scored after LLM turns that return usage (not after the no-LLM Confirm hop).

**After clarify (C1):**

```
106 / 128000
tokens out: 220
History: 14 tokens (41%)
Diagram: 20 tokens (59%)
```

No `est` once usage exists. Mix 41+59=**100**. `c5-after-clarify.png` / `c5-after-clarify.json`.

**After finish (C6 weather):**

```
732 / 128000
tokens out: 54
History: 39 tokens (66%)
Diagram: 20 tokens (34%)
```

`c5-after-finish.png` / `c6-weather.json`. Mix 66+34=**100**.

**est only when usage missing:** after propose/C4 (no `tokensIn`): `est 81 / 128000` then `est 134 / 128000` (`c3-cards.json`, `c5-context.png`). That matches “est ONLY if usage truly missing.”

Forbidden strings: no `unknown`, no `Compact soon`, no `bytes`, no `OPENCODE_KEY` in Context text or HTML.

Residual vs locked brief mix contract (not fail-closed here): panes show **History + Diagram** only. Clarify mix tokens 14+20=**34** vs `tokens_in` **106**; finish mix 39+20=**59** vs `tokens_in` **732**. No System / Thought / board-compact slice rows. Mix % still sums to 100 of the slices that are shown.

---

## C6 — fresh empty hello / weather — PASS

Second `localStorage.clear` + reload (`c6-empty.json`, items 0, messages 0). Inspector reopened. SSE interceptor re-injected.

| Send | Spoken | Thought | Items | Cards |
|---|---|---|---:|---:|
| `hello` | `Hello! Good to hear from you.` | greeting/chitchat CoT | 0 | 0 |
| `what's the weather` | `I don't have live weather data, but hope it's pleasant where you are.` | weather/chitchat CoT | 0 | 0 |

Not canned `Hello. I can help design or edit the architecture on this board.`  
Chip both turns: **Writing a reply**. Thought SSE 53 then 35. Tags none. `cotInChatCount` 0.

Evidence: `c6-hello.png`, `c6-hello.json`, `c6-weather.png`, `c6-weather.json`.

---

## Not exercised live

| Brief item | This walk |
|---|---|
| 70s timeout → specific `public_error`, no `fallback_options` / `fallback_todos` | No hop hit 70s or context-length. Not scored. |
| Empty spoken → SSE error | No empty spoken turn. |

---

## Residuals (not fail-closed)

- Inspector mix is History + Diagram; `tokens_in` is larger (system / reasoning not in mix rows).
- C4 screenshot still shows **Stop** while `running` is already false at Confirm.
- C1 chip **Asking one question** is in SSE; the post-settle screenshot no longer shows the live chip.

---

## Verdict

Ship bar for this QA walk: **PASS**. Do not stamp from `speech-memory-qa.md`. Timeout / context-length remain untested live.

---

# PHASE OBSERVE-2 — C1–C6 re-walk

Date: 2026-08-27  
Phase: **OBSERVE-2 only.** No product patches. **Not a copy** of the PHASE QA table above (`speech-window-qa/walk.json`, overall PASS). Spoken lines, card titles, hop counts, and window numbers below are from this isolated tab.

Locked spec: `docs/qa-reports/speech-window-brief.md`  
Evidence: `docs/qa-reports/speech-window-qa/observe2-*.png/json` + `observe2-walk.json`

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`.  
Browser: **new** browser-use MCP tab `new_tab("http://127.0.0.1:5173/")` (`CB33DED41D5D4D54462735CB78A3F387`), isolated from the PHASE QA tab (`3E166AA5…` / `A5BCA710…`). `localStorage.clear()` + `goto_url`, viewport CDP `Emulation.setDeviceMetricsOverride` **1280×800**. Inspector opened **before** the first send. Fetch interceptor on `POST /api/chat/stream` recorded `thought` / `token` / `debug` / `phase` SSE.

LLM: live OpenCode Go `kimi-k2.7-code` (no `TINKERBOARD_LLM=fake`). `htmlHasKey` **false** on every dump. `rg OPENCODE_KEY` over `observe2-*` is empty. FossFLOW Isoflow. No login chrome. No 4th design card. No Paper.js.

Walk window: `2026-08-27T15:30:36Z` → `15:33:34Z`. Two isolated projects: C1–C5 (payments), then a second `localStorage.clear` for C6.

Health (this phase, before first send **and** after C6): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; proxy `GET http://127.0.0.1:5173/api/health` → **200** `{"ok":true}`. Walk did not fail closed on health.

**Skeptic (required, this walk):** C1 must be **one placement question** without CoT in chat; C2 thought SSE must climb **while Drafting** (cards still 0); C4 Confirm hop thought SSE **0**; C5 Context **`n / 128000`**; C6 `hello` / `what's the weather` still **LLM spoken**, not canned.

**Verdict: PASS** — fail-closed checks from **this** walk all held. Residual (not fail-closed): inspector mix rows are History + Diagram only; their token sum does not equal `tokens_in`. Timeout / context-length SSE paths were **not** hit live.

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **C1** vague | `design a payments API` | **PASS** | SSE phase **Asking one question**. items **0**, cards **0**. Spoken is one placement question (AWS, GCP, Azure, on-prem, or no preference). No `<thought>` in the bubble. Token states are prefix deltas (` Where` → ` Where do` → …), not `Which / Which cloud / Which cloud or`. Thought pane is CoT about missing placement, not the spoken question. `cotInChatCount` **0**. |
| **C2** drafting thought | `AWS, about 50k users` | **PASS** | Chip **Drafting three designs** → **Drafting three AWS designs**. At send: thought SSE **0**. While cards still **0**: thought count **36 → 815**. `firstThoughtIdx` 2, `firstChoicesIdx` 828, `thoughtBeforeChoices` **824**. Token SSE **0** (JSON not in the bubble). |
| **C3** Pick a design | settle of C2 | **PASS** | Exactly **3** cards (Serverless Payments API / ECS Fargate Payments API / EKS Payments API). Thought pane still the propose CoT. Chat listing `Pick a design:` not a JSON options essay. items **0**. None of these is the reject control, not a 4th design. |
| **C4** Confirm hop | click card **1** | **PASS** | Confirm (`do-it`) gate. Chip **Adding WAF**. This hop: thought SSE **0**, token SSE **0**. Previous propose thought remains. Events: phase / todos / brief / choices / trace / debug / done — no `thought`, no `token`. Settled in **0.3s** (no LLM). |
| **C5** Context pane | after clarify (C1) and after finish (C6 weather) | **PASS** | Headline **`106 / 128000`** (clarify) and **`708 / 128000`** (finish). `tokens out` under it. Mix % sum **100**. `est` only on hops with no usage (propose `est 79 / 128000`, confirm `est 129 / 128000`). No bytes, no Compact soon, no `unknown`, no `OPENCODE_KEY`. |
| **C6** empty chitchat | fresh empty: `hello` then `what's the weather` | **PASS** | Spoken LLM sentences. Thought present both turns. items **0**, cards **0**. Not canned `Hello. I can help design`. |

Fail-closed (this walk, not a prior file):

| Fail-closed | This walk |
|---|---|
| C1 leaks `<thought>` tags or restart ladder | **No** — `hasThoughtTag` false; spokenStates are cumulative prefixes. Persisted line has no concatenated stutter. |
| C2 has 0 thought SSE during drafting | **No** — **815** thought events while cards still 0; **824** before `choices`. |
| C4 emits new thought | **No** — hop thoughtCount **0**, `hasThoughtEvent` false, `firstThought` **-1**. |
| C5 has no `/ 128000` line | **No** — `106 / 128000` after clarify; `708 / 128000` after finish. |
| `OPENCODE_KEY` appears | **No** — `htmlHasKey` false on every dump; `rg` of `observe2-*` is empty. |
| C6 hello/weather canned or empty Error | **No** — LLM greet + weather hedge. Thought SSE 28 then 46. |

---

## Skeptic (required)

| Line | Must | This walk |
|---|---|---|
| C1 `design a payments API` | **One** placement question; CoT **not** in the chat bubble | **Held.** Spoken *Where do you want this payments API deployed — AWS, GCP, Azure, on-prem, or no preference?* items 0, cards 0. Thought pane: *The user wants to design a payments API. I need to ask exactly one clarifying question…* `cotInChatCount` **0**. (`observe2-c1-payments.png`) |
| C2 Drafting | live CoT **before** Pick a design | **Held.** Send-time thoughtCount **0**. `observe2-c2-progress.json`: t=0.0s chip **Drafting three AWS designs**, thought **36**, cards **0**; t=18.66s thought **815**, cards **0**; t=36.48s **Pick a design**, thought **824**, cards **3**. Token count stayed **0**. |
| C4 click card 1 | Confirm hop **0** thought SSE; previous thought remains | **Held.** `observe2-c4-hop.json`: `eventNames` phase/todos/brief/choices/trace/debug/done; `hasThoughtEvent` false; `thoughtCount` 0; `tokenCount` 0. Thought pane still the C2 propose CoT. Card id `do-it` title **Confirm**. (`observe2-c4-confirm.png`) |
| C5 Context | `tokens_in / 128000` (est only if usage missing) | **Held.** After clarify: **106 / 128000**, tokens out 89, mix 41+59=100, no `est`. After finish: **708 / 128000**, tokens out 65, mix 68+32=100. After propose/confirm (no usage): **est 79 / 128000** and **est 129 / 128000**. |
| C6 hello / weather | LLM spoken, not canned *Hello. I can help design* | **Held.** *Hello there! What are we building today?* then *I'm not sure about your local weather, but hope it's nice!* Thought present both. items 0, 0 cards. (`observe2-c6-hello.png`, `observe2-c6-weather.png`) |

Do not stamp these rows from the PHASE QA table. QA C1 spoke *Where should this payments API be deployed—… do you have no preference?*; this walk spoke *Where do you want… or no preference?*. QA C3 titles were *Serverless payments stack / ECS Fargate payments service / EKS payments platform*; this walk *Serverless Payments API / ECS Fargate Payments API / EKS Payments API*. QA C4 chip *Adding Amazon CloudFront*; this walk *Adding WAF*. QA C6 *Hello! Good to hear from you.* / *I don't have live weather data…*; this walk different LLM sentences.

---

## C1 — vague payments API — PASS

Fresh empty, inspector open (`observe2-00-empty.png`). Send exactly `design a payments API`.

| Field | This walk |
|---|---|
| Chip (SSE) | `{"phase": "clarify", "summary": "Asking one question"}` (`observe2-c1-hop.json`) |
| Items / cards | **0** / **0** |
| Spoken | `Where do you want this payments API deployed — AWS, GCP, Azure, on-prem, or no preference?` |
| Thought | CoT about missing placement / one clarifying question (`observe2-c1-payments.png` Thought pane) |
| Tags in bubble | **none** |
| Restart ladder | **none**. 23 token SSE deltas: `' '`, `'Where'`, `' do'`, … `'?'`. Joined spoken states never rewind. |
| `cotInChatCount` | **0** |
| `htmlHasKey` | false |
| Window after hop | **106 / 128000** |

Token stream starts with a leading space; persisted assistant line is the **final** spoken string without concatenated stutter.

Evidence: `observe2-c1-payments.png`, `observe2-c1-payments.json`, `observe2-c1-hop.json`.

---

## C2 — drafting thought SSE live — PASS

Same thread. Send `AWS, about 50k users`.

`observe2-c2-progress.json` samples while `running` (plus send-time snapshot thoughtCount 0):

| t (s) | Chip | thought SSE | token SSE | cards |
|---:|---|---:|---:|---:|
| send | Drafting three designs | 0 | 0 | 0 |
| 0.0 | Drafting three AWS designs | **36** | 0 | 0 |
| 2.5 | Drafting three AWS designs | **145** | 0 | 0 |
| 7.1 | Drafting three AWS designs | **333** | 0 | 0 |
| 11.8 | Drafting three AWS designs | **532** | 0 | 0 |
| 18.7 | Drafting three AWS designs | **815** | 0 | 0 |
| 36.5 | Pick a design | **824** | 0 | **3** |

Thought events arrive **during** Drafting, before Pick a design — not one dump after `ainvoke`. Token count stays **0** (JSON stays off the chat bubble).

Hop (`observe2-c2-hop.json`): `firstThought` 2, `firstChoices` 828, `tokenCount` 0, `requestHasKey` false. POST body keys `messages` / `diagram` / `thoughts` (`thoughtsPosted` true, len 1).

---

## C3 — Pick a design, 3 cards — PASS

| Field | This walk |
|---|---|
| Chip | Pick a design |
| Cards | **3**: Serverless Payments API / ECS Fargate Payments API / EKS Payments API (`serverless` / `ecs` / `eks`) |
| Items | **0** |
| 4th design card | **none** (None of these is the reject control) |
| Spoken | persisted listing `Pick a design:\n1. Serverless Payments API\n2. ECS Fargate Payments API\n3. EKS Payments API` — not a JSON options payload |
| Thought | same propose CoT (`The user wants AWS architecture for a payments API for about50k users…`) |
| Trace | `propose` / `GoChatOpenAI` / `await_choice` |
| Context | `est 79 / 128000` (no `tokensIn` on this hop) |

Evidence: `observe2-c3-cards.png`, `observe2-c3-cards.json`.

---

## C4 — Confirm hop, 0 new thought — PASS

Click card **1** (Serverless Payments API). Hops before click: **2**. New hop: **3**.

| Field | This hop |
|---|---|
| Chip | Adding WAF |
| Cards | **1** `do-it` Confirm |
| Items | **0** |
| thought SSE | **0** (`hasThoughtEvent` false, `firstThought` -1) |
| token SSE | **0** (`hasTokenEvent` false) |
| Previous thought | unchanged (propose CoT from C2) |
| SSE events | `phase`, `todos`, `brief`, `choices`, `trace`, `debug`, `done` |
| User line | `Use option 1: Serverless Payments API` |
| `requestHasKey` | false |

Settled in **0.3s** (no LLM). Trace after hop: `propose` + `await_choice` only.

Evidence: `observe2-c4-confirm.png`, `observe2-c4-confirm.json`, `observe2-c4-hop.json`, `observe2-c4-progress.json`.

---

## C5 — Context pane `/ 128000` — PASS

Scored after LLM turns that return usage (not after the no-LLM Confirm hop).

**After clarify (C1):**

```
106 / 128000
tokens out: 89
History: 14 tokens (41%)
Diagram: 20 tokens (59%)
```

No `est` once usage exists. Mix 41+59=**100**. `observe2-c5-after-clarify.png` / `observe2-c5-after-clarify.json`.

**After finish (C6 weather):**

```
708 / 128000
tokens out: 65
History: 42 tokens (68%)
Diagram: 20 tokens (32%)
```

`observe2-c5-after-finish.png` / `observe2-c6-weather.json`. Mix 68+32=**100**.

**est only when usage missing:** after propose/C4 (no `tokensIn`): `est 79 / 128000` then `est 129 / 128000` (`observe2-c3-cards.json`, `observe2-c5-context.png`). That matches “est ONLY if usage truly missing.”

Forbidden strings: no `unknown`, no `Compact soon`, no `bytes`, no `OPENCODE_KEY` in Context text or HTML.

Residual vs locked brief mix contract (not fail-closed here): panes show **History + Diagram** only. Clarify mix tokens 14+20=**34** vs `tokens_in` **106**; finish mix 42+20=**62** vs `tokens_in` **708**. No System / Thought / board-compact slice rows. Mix % still sums to 100 of the slices that are shown.

---

## C6 — fresh empty hello / weather — PASS

Second `localStorage.clear` + reload (`observe2-c6-empty.json`, items 0, messages 0). Inspector reopened. SSE interceptor re-injected.

| Send | Spoken | Thought | Items | Cards |
|---|---|---|---:|---:|
| `hello` | `Hello there! What are we building today?` | greeting/chitchat CoT | 0 | 0 |
| `what's the weather` | `I'm not sure about your local weather, but hope it's nice!` | weather/chitchat CoT | 0 | 0 |

Not canned `Hello. I can help design or edit the architecture on this board.`  
Chip both turns: **Writing a reply**. Thought SSE 28 then 46. Tags none. `cotInChatCount` 0. Token states prefix-grow; no restart ladder.

Evidence: `observe2-c6-hello.png`, `observe2-c6-hello.json`, `observe2-c6-weather.png`, `observe2-c6-weather.json`.

---

## Not exercised live

| Brief item | This walk |
|---|---|
| 70s timeout → specific `public_error`, no `fallback_options` / `fallback_todos` | No hop hit 70s or context-length. Not scored. |
| Empty spoken → SSE error | No empty spoken turn. |

---

## Residuals (not fail-closed)

- Inspector mix is History + Diagram; `tokens_in` is larger (system / reasoning not in mix rows).
- C4 screenshot still shows **Stop** while `running` is already false at Confirm.
- C1 chip **Asking one question** is in SSE; the post-settle screenshot no longer shows the live chip.

---

## Dumps (OBSERVE-2)

`docs/qa-reports/speech-window-qa/observe2-00-empty.{png,json}`, `observe2-c1-payments.{png,json}`, `observe2-c1-hop.json`, `observe2-c2-progress.json`, `observe2-c2-hop.json`, `observe2-c3-cards.{png,json}`, `observe2-c4-confirm.{png,json}`, `observe2-c4-hop.json`, `observe2-c4-progress.json`, `observe2-c5-after-clarify.{png,json}`, `observe2-c5-after-finish.{png,json}`, `observe2-c5-context.{png,json}`, `observe2-c6-empty.{png,json}`, `observe2-c6-hello.{png,json}`, `observe2-c6-hello-hop.json`, `observe2-c6-hello-progress.json`, `observe2-c6-weather.{png,json}`, `observe2-c6-weather-hop.json`, `observe2-c6-weather-progress.json`, `observe2-walk.json`.

---

## Verdict (OBSERVE-2)

Ship bar for this isolated re-walk: **PASS**. Do not stamp from the PHASE QA table above. Timeout / context-length remain untested live.

---

# PHASE PATCH-2 — no-op

Date: 2026-08-27  
Phase: **PATCH-2**. Read OBSERVE-2 C1–C6. **No product patches.** Did **not** churn code, tests, or inspector copy.

| Gate | OBSERVE-2 | PATCH-2 |
|---|---|---|
| C1 | **PASS** | no fix |
| C2 | **PASS** | no fix |
| C3 | **PASS** | no fix |
| C4 | **PASS** | no fix |
| C5 | **PASS** | no fix |
| C6 | **PASS** | no fix |

Fail-closed rows in OBSERVE-2 all held (no tags, live drafting thought SSE, Confirm hop thought count 0, `n / 128000`, no `OPENCODE_KEY`). Residuals (History+Diagram mix vs `tokens_in`, Stop chip in C4 screenshot, C1 chip gone after settle) are **not** fail-closed and were **not** patched.

`make test` not re-run: no implementation delta.

Evidence: this section; `docs/qa-reports/speech-window-qa/patch2-noop.json`.
