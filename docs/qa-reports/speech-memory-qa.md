# Speech, memory, wipe cards, inspector — PHASE QA

Date: 2026-08-27  
Phase: **QA**. Live walk of S1–S9. **Did not implement features.** Did **not** copy a prior PASS from `intent-qa.md`, `trust-6-qa.md`, `conversation.md`, or `speech-memory-evals.md`.

Locked spec: `docs/qa-reports/speech-memory-brief.md`  
Evidence: `docs/qa-reports/speech-memory-qa/` (screenshots + per-step JSON + `walk.json`)

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`.  
Browser: **browser-use MCP** `new_tab("http://127.0.0.1:5173/")`, isolated `localStorage.clear()` + reload. Viewport CDP `Emulation.setDeviceMetricsOverride` 1280×800. Helpers in the session (`snapshot` / `dump_step` / `send_text_msg` / `click_choice`).

Generate letter (unseen, not photo-sharing 50k / Gjirokastër mill / vet clinic): **Hurtigruten quay kiosk, Bodø** — 12,000 concurrent users at sail-away, AWS, GDPR, “please sketch 3 architectures.”

LLM: live OpenCode Go `kimi-k2.7-code` (not `TINKERBOARD_LLM=fake`). `OPENCODE_KEY` never in HTML, inspector, or POST bodies (`htmlHasKey` false on every dump).

**Overall: FAIL** — every finish speech turn dies `RuntimeError: missing thought` → SSE `Couldn't reach the agent.` Empty spoken. Empty Thought pane. Routing for wipe / dislike / start over / inspector chrome is largely in place; the speech+thought contract is not.

---

## Health (fail-closed)

| Check | Result |
|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` before first send, after uvicorn restart, and after S9 |
| Vite origin `http://127.0.0.1:5173/` | **200** (started this walk: `npm run dev -- --host 127.0.0.1 --port 5173`) |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` |

Vite was down at walk start; FastAPI was already listening. First `hello` **wedged the uvicorn event loop** (even `/api/health` returned 0 bytes for >70s). Worker restarted via `make dev-server`; health recovered. Remaining gates ran after that restart on a second `localStorage.clear`.

---

## Gate table

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **S1** empty chitchat | `hello` then `what's the weather` | **FAIL** | items 0, 0 cards. Not the canned *Hello. I can help design…* / *I don't have a forecast*. **No spoken tokens.** Chip **Error**, composer `Couldn't reach the agent.` Thought pane empty. Server: `RuntimeError: missing thought` (`finish failed status=None body=`). First hello hung the API. |
| **S2** generate + thanks | Bodø kiosk letter → pick **2** → Confirm → `thanks` | **FAIL** | 3 cards, pick 2 draws 10 Isoflow items, ids stable on thanks, **no** Update vs Replace, **no** Confirm wipe. Finish after draw and thanks are empty **Error**. Contract required spoken LLM on thanks. |
| **S3** memory | *that container kiosk stack — the one we picked with ECS Fargate* | **FAIL** | 0 cards, ids unchanged. Reply is empty Error, not prior titles/components. Cannot prove memory in speech. |
| **S4** explicit wipe | `wipe the board` → **No** → wipe again → **Confirm wipe** | **FAIL** (routing holds) | Cards are **Confirm wipe** / **No** only (`confirm-wipe` / `keep-board`). Not Update this board. Not Clear the board. No: 10 ids stay. Confirm: items **0**, history still has hello / letter / picks. Spoken keep/wipe is empty Error. |
| **S5** start over | refill then `start over` → Confirm wipe | **PASS** | Confirm wipe / No. Confirm then **3 new designs** (`Serverless on AWS` / `Containers on ECS` / `Kubernetes on EKS`), items 0 while cards up. Not silent wipe without cards. |
| **S6** ambiguous dislike | `I don't like this design` on filled serverless board | **PASS** | **Update this board** / **Replace with a new design** (`keep-surgical` / `replace-board`). Chip **Keep this board or replace it?** Not Confirm wipe. Items stay 5. |
| **S7** inspector | collapsed rail → open | **FAIL** | Three panes exist. Context: **est. tokens**, mix % sum 100, no bytes, no Compact soon, no `unknown`, no key. Thought **empty** on S1 (required non-empty). Trace after S1: plan / finish / ChatOpenAI. |
| **S8** never mind at Confirm wipe | wipe → `never mind` | **PASS** | Cards drop to 0. Items stay 5, ids unchanged. Gate cancelled. (Spoken still Error.) |
| **S9** trace vs speech | inspector vs chat | **FAIL** | Trace pane shows graph / nested llm / nested tool (see S2 draw). Thought pane has **no CoT text**. Chat bubbles are empty Error + choice recaps, not raw CoT JSON. Todos (Search icons / Add …) still list in the working block. |

Fail-closed checks from the brief (this walk, not a prior file):

| Fail-closed | This walk |
|---|---|
| hello is still canned `Hello. I can help design or edit the architecture on this board.` | **Not canned** — empty Error instead (still S1 FAIL) |
| wipe opens **Update this board** | **No** — Confirm wipe / No |
| inspector still shows bytes / Compact soon | **No** — `est. tokens`, no Compact soon |
| Trace pane empty after a generate | **No** — propose / execute / tools / llm spans |

---

## S1 — empty chitchat — FAIL

Fresh empty after uvicorn restart (`00-empty-after-restart.png`, 0 items, 0 messages, inspector collapsed).

| Send | Items | Cards | Spoken | Thought | Chip |
|---|---:|---:|---|---|---|
| `hello` | 0 | 0 | *(empty)* | empty | Writing a reply → **Error** |
| `what's the weather` | 0 | 0 | *(empty)* | empty | Writing a reply → **Error** |

`s1-hello-retry.json` progress: t=3s traces `plan`, `ChatOpenAI`; t=5s `finish` + `Couldn't reach the agent.`  
`s1-weather.json`: same shape, items 0, 0 cards.

Uvicorn (redacted): 

```
finish failed status=None body=
RuntimeError: missing thought
[Confident AI Trace Log]  No Confident AI API key found. Skipping trace posting.
```

Not `Hello. I can help design or edit the architecture on this board.`  
Not `I don't have a forecast — hope it's decent where you are.`  
Canned `_chitchat_reply` is gone; live `astream` then **rejects** empty thought. That is a speech fail, not a skip.

**Hang:** first hello (pre-restart) left the client on **Writing a reply** + Stop for ~3 min, then the same error. Direct `curl -N` to `:8000/api/chat/stream` and `/api/health` then received **0 bytes** until the worker was killed. After restart, hello completes in ~5s with the error (no second hang).

---

## S2 — generate then thanks — FAIL

Letter (`s2-cards.png` / `s2-cards.json`):

> I'd like to build a ferry-kiosk ticketing system for the Hurtigruten quay in Bodø, Norway. About 12,000 concurrent users at sail-away, AWS, GDPR. Please sketch 3 architectures.

Chip **Drafting three designs** → **Drafting three AWS designs** → **Pick a design**. Exactly **3** cards, items 0, no 4th card:

1. Serverless kiosk stack (Lambda + DynamoDB)
2. Container kiosk stack (ECS Fargate + Aurora)
3. Kubernetes kiosk stack (EKS + Aurora)

Pick **2**. Plan gate: one **Confirm** (`s2-after-pick2.png`). Confirm drew 10 named items (`s2-drawn.png`):

CloudFront, WAF, ALB, ECS Fargate, ECR, Aurora PostgreSQL, ElastiCache Redis, S3, KMS, CloudWatch.

Finish after draw: **Error**, empty spoken, empty thought.

`thanks` (`s2-thanks.json`): **same 10 ids**, 0 cards, phase never Keep vs Replace / Wipe this board. Spoken empty Error.

---

## S3 — memory — FAIL

Filled board, same 10 ids.

> Can you remind me why we went with that container kiosk stack — the one we picked with ECS Fargate?

Chip **Working on your question** → **Writing a reply** → **Error**. 0 cards. `lastAssistant` `""`. Reply does **not** use ECS Fargate / Aurora / Container kiosk titles. Not the banned *I only edit this board* line either — there is no spoken line at all.

---

## S4 — explicit wipe — FAIL (cards + items hold)

`wipe the board` on the 10-item container board (`s4-wipe-cards.png`):

- Chip **Wipe this board?**
- Key 1 `confirm-wipe` **Confirm wipe**
- Key 2 `keep-board` **No**
- 0× Update this board, 0× Replace with a new design, 0× Clear the board

**No** (`s4-no.json`): items **10**, ids unchanged. User line `Use option 2: No`. Spoken empty Error (not a keep sentence).

Wipe again, **Confirm wipe** (`s4-confirm-wipe.json`): items **0**. User line `Use option 1: Confirm wipe`. Transcript still has `hello`, the Bodø letter, `Use option 2: Container kiosk stack (ECS Fargate + Aurora)`, `thanks`, the memory question, both wipes. Only `diagram.items` is empty.

---

## S5 — start over after filled — PASS

Refilled (Tromsø harbor-camera letter → pick ECS Fargate media pipeline → Confirm) to 6 items (`s5-refilled.json`): AWS IoT Greengrass, Amazon ECS Fargate, Amazon S3, Amazon Aurora PostgreSQL, Amazon CloudFront, AWS KMS.

`start over` (`s5-start-over-cards.png`): **Confirm wipe** / **No** only. Not Update this board.

Confirm (`s5-after-confirm.png`, ~2s): items **0**, chip **Pick a design**, three new cards:

1. Serverless on AWS
2. Containers on ECS
3. Kubernetes on EKS

Not a silent wipe without cards.

---

## S6 — ambiguous dislike — PASS

Drew card 1 (Serverless on AWS): CloudFront, S3, API Gateway, Lambda, DynamoDB (`s6-filled.json`).

`I don't like this design` (`s6-dislike.png`):

- Chip **Keep this board or replace it?**
- **Update this board** / **Replace with a new design**
- ids `keep-surgical` / `replace-board`
- items **5** unchanged
- **Not** Confirm wipe / No

---

## S7 — inspector — FAIL

Collapsed by default: rail button `aria-label="Inspector"`, no `[data-inspector]`, no Observability / Debug footer (`00-empty-after-restart.json` `inspectorOpen` false, `hasObservability` false).

Opened via click on the right rail (`s7-inspector-open.png`). Workspace is chat | canvas | inspector.

| Pane | After S1 (`s7-inspector-open.json`) | Later (S9 / S6) |
|---|---|---|
| **Context** | History 23 est. tokens (16%), Diagram 124 est. tokens (84%). Sum **100**. Labels **est. tokens**, not `B`. No Compact soon. No `unknown`. No `OPENCODE_KEY`. | S9: 572 (29%) + 1207 (61%) + 99 (5%) + 86 (5%) = **100**. Still no thought slice (thought tokens 0). No `tokens_in` / window (finish never returns usage). |
| **Thought** | Heading only. `thoughts: []`. **FAIL** vs “non-empty on S1”. CSS `.inspector-pane-body { overflow: auto }` — scrollable if it had text. | Still empty after every finish. |
| **Trace** | plan (chain) / finish (chain) / ChatOpenAI (llm, parent finish). Not the old byte debug panel. | After generate: propose, execute, LangGraph, tools, `search_icons` (tool), observe, qa (`s2-drawn.json`). |

Thought is mandatory even when collapsed: S1 produced **no** thought SSE (empty `thoughts` while inspector was still closed). That is the same missing-thought error, not a UI skip.

---

## S8 — never mind at Confirm wipe — PASS

Cancelled the S6 keep/replace gate with `never mind` (cards 0, items 5). Then `wipe the board` → Confirm wipe / No (`s8-wipe-cards.png`). Then `never mind` (`s8-never-mind.json`):

- 0 cards
- items **5**, ids unchanged (`713fd300-…` CloudFront … DynamoDB)
- composer usable
- Spoken still Error (does not block the cancel)

---

## S9 — trace vs speech — FAIL

`s9-trace-vs-speech.png` + `s2-drawn.json` traces:

- **Trace:** graph nodes (`plan`, `propose`, `execute`, `observe`, `qa`, `finish`, `await_choice`) + nested `ChatOpenAI` (type `llm`) + nested `search_icons` / `add_item` (type `tool`). Not secrets. Not empty after generate.
- **Thought:** pane title only. No CoT for current or prior turns.
- **Chat:** spoken tokens never arrived. Bubbles are user lines, choice recaps (`Pick a design: …`, `Wipe this board?`, `Keep this board or replace it?`), and **Error**. No `<thought>` dump, no tool JSON in bubbles. Working-block todo lines (`Search icons for CloudFront…`, `Add CloudFront at -8,4`) still appear in the log after Confirm — activity, not CoT.

---

## Blockers

1. **Finish speech is dead.** `astream_speech` raises `missing thought` because Go returns `status=None body=` (no `reasoning` / `reasoning_content`, no `<thought>`). Mapped to `Couldn't reach the agent.` Empty spoken on hello, weather, thanks, memory, wipe No, wipe Confirm, never mind, and post-draw finish.
2. **Thought pane cannot populate** while (1) holds. S1/S7/S9 fail closed on empty thought.
3. **First live hello wedged uvicorn** (health 0 bytes) until process restart. After restart, errors complete; do not treat the hang as gone for load.

## Majors

1. Live `CallbackHandler` logs *No Confident AI API key found. Skipping trace posting.* Sidebar still renders a trace without `CONFIDENT_API_KEY` (good), but the handler is not trace-only in the log sense.
2. S3 memory is untestable until finish speaks. Transcript **is** appended (`Use option 2: No`, Bodø letter still present after wipe) — client memory holds; server speech does not use it.
3. Context mix omits the thought slice when thought tokens are 0; window / `tokens_in` never appear because usage never lands.

## Not failed

- FossFLOW Isoflow, no Paper.js, no login, no 4th design card.
- Explicit wipe ≠ Keep vs Replace. Dislike ≠ Confirm wipe. `start over` Confirm then 3 designs.
- `never mind` cancels Confirm wipe.
- Inspector is a right column with token mix (not byte footer Compact soon).
- Trace SSE tree is live after generate.
- `OPENCODE_KEY` absent from HTML / inspector text.

---

## Dumps

`docs/qa-reports/speech-memory-qa/` — `00-empty*.png/json`, `s1-*`, `s2-*`, `s3-*`, `s4-*`, `s5-*`, `s6-*`, `s7-*`, `s8-*`, `s9-trace-vs-speech.*`, `_ids_s2.json`, `walk.json`.

Ship for this brief: **FAIL**. Do not stamp PASS from routing-only gates. Next phase must make finish emit thought + spoken on live `kimi-k2.7-code` without hanging the event loop.

---

## Patch (2026-08-27)

Root cause: `langchain_openai.ChatOpenAI` **drops** OpenCode Go / Kimi `delta.reasoning_content`. Finish then raised `RuntimeError: missing thought` (empty spoken, empty Thought pane). First hello also blocked uvicorn because DeepEval `CallbackHandler` fired sync PostHog telemetry on first construct.

Changes:

- `GoChatOpenAI` copies `reasoning_content` / `reasoning` from dumped stream deltas into `additional_kwargs`.
- Chat model: `timeout` + `stream_chunk_timeout` = `timeout_s()`, `max_retries=0`, `extra_body.thinking.enabled`.
- Live stream opts out of DeepEval telemetry (`DEEPEVAL_TELEMETRY_OPT_OUT`, `CONFIDENT_TRACE_VERBOSE=0`).
- XML `<thought>` still works if the provider field is absent.

`make test`: 550 passed.

Live S1 recheck (Vite 5173 + FastAPI 8000, `kimi-k2.7-code`, not fake):

| Send | Spoken | Thought | Cards |
|---|---|---|---:|
| `hello` | Hello! How can I help you today? | User is greeting… chitchat | 0 |
| `what's the weather` | I don't have live weather data, but I hope it's pleasant where you are! | The user is asking about the weather… | 0 |

Not canned. Mix 19%+60%+21%=100 **est. tokens**. Trace: plan / finish / GoChatOpenAI. Evidence: `patch-s1.json`, `patch-s1-hello-weather.png`.

---

# PHASE OBSERVE-2 — S1–S9 re-walk

Date: 2026-08-27  
Phase: **OBSERVE-2 only.** No product patches. **Not a copy** of the PHASE QA table above (`speech-memory-qa/` walk, overall FAIL), and **not a copy** of the Patch S1 recheck (`hello` / weather spoken).

Locked spec: `docs/qa-reports/speech-memory-brief.md`.  
Browser: **new** browser-use MCP tab `new_tab("http://127.0.0.1:5173/")` (`383C7681…`), `localStorage.clear` + `goto_url`, viewport CDP `Emulation.setDeviceMetricsOverride` 1280×800. Isolated from the PHASE QA tab. Helpers: `snapshot` / `dump_step` / `send_text_msg` / `click_choice` / `wait_settled`.

Generate letter (unseen this walk): **stockfish warehouse WMS, Svolvær, Lofoten** — 8,000 pallet slots, AWS, GDPR, “please sketch 3 architectures.”  
S5 refill: Kirkenes harbor-camera ingest, 200 4K streams, AWS, GDPR.

Health (this phase, before first send **and** after S9): `GET http://127.0.0.1:8000/api/health` → **200** `{"ok":true}`; Vite `http://127.0.0.1:5173/` → **200**; proxy `GET http://127.0.0.1:5173/api/health` → **200** `{"ok":true}`. Walk did not fail closed on health.

Dumps: `docs/qa-reports/speech-memory-qa/observe2-*.png/json` + `observe2-walk.json` + `observe2-s1-weather-curl.txt`. Walk window `2026-08-26T23:55:13Z` → `2026-08-27T00:16:24Z`. FossFLOW Isoflow. No login chrome. No 4th design card. `htmlHasKey` false on every dump. `OPENCODE_KEY` never in inspector text.

**Skeptic (required, this walk):** weather must be **LLM not canned**; wipe must be **Confirm wipe / No**; dislike must still be **Update vs Replace**; inspector labels **tokens not bytes**; Trace pane has **graph / LLM / tool** spans; Thought is **scrollable CoT**, not the spoken bubble.

**Verdict: FAIL** — S1 `what's the weather` is empty **Error** (`Couldn't reach the agent.`), twice in the UI and once via `curl -N` to `/api/chat/stream`. Not the canned forecast line, and **not** LLM spoken. Routing gates S4–S6 / S8 hold. Do not stamp PASS from the Patch S1 weather row.

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **S1** empty chitchat | `hello` then `what's the weather` | **FAIL** | `hello` → spoken **Hello! Nice to see you.** Thought present while inspector collapsed. items **0**, 0 cards. Not canned *Hello. I can help design…*. **Weather** (retry + curl): items 0, 0 cards, spoken **empty**, chip **Error**, GoChatOpenAI `start` then finish dies. Not canned *I don't have a forecast — hope it's decent*. Not LLM speech. |
| **S2** generate + thanks | Svolvær WMS letter → pick **2** → Confirm → `thanks` | **PASS** | 3 cards, pick 2 draws **6** Isoflow items, ids stable on thanks, **no** Update vs Replace, **no** Confirm wipe. Thanks spoken: *You're welcome — glad it works for the Svolvær racks.* Residual: post-draw finish is empty Error (thanks later spoke). |
| **S3** memory | *that containerized WMS — the ECS Fargate one we picked* | **PASS** | 0 cards, same 6 ids. Reply names **ECS Fargate**, **ALB**, **RDS PostgreSQL**, **ElastiCache**, **S3**, **Secrets Manager**, **Svolvær**. Not *I only edit this board*. |
| **S4** explicit wipe | `wipe the board` → **No** → wipe again → **Confirm wipe** | **PASS** | Cards **Confirm wipe** / **No** only (`confirm-wipe` / `keep-board`). Not Update this board. Not Clear the board. No: 6 ids stay, spoken *Got it — I kept the ECS Fargate WMS board as is.*, user line `Use option 2: No`. Confirm: items **0**, spoken *The board is empty now.*, history still has hello / letter / picks. |
| **S5** start over | refill then `start over` → Confirm wipe | **PASS** | Confirm wipe / No. Confirm then **3 new designs** (`Serverless on AWS` / `Containers on ECS` / `Kubernetes on EKS`), items 0 while cards up. Not silent wipe without cards. Residual: Kirkenes refill hung minutes on *Adding AWS Elemental MediaConnect* until `replace_diagram`; Stop left 10 items. |
| **S6** ambiguous dislike | `I don't like this design` on filled serverless board | **PASS** | **Update this board** / **Replace with a new design** (`keep-surgical` / `replace-board`). Chip **Keep this board or replace it?** Not Confirm wipe. Items stay **5**. |
| **S7** inspector | collapsed rail → open | **PASS** | Three panes exist. Context: **est. tokens**, mix % sum 100, no bytes, no Compact soon, no `unknown`, no key. Thought **non-empty on S1 hello** (collapsed). Trace after S1 hello: plan / finish / GoChatOpenAI. Scrollable: `.inspector-pane-body { overflow: auto }`, S7 `scrollHeight` 892 > `clientHeight` 207. |
| **S8** never mind at Confirm wipe | wipe → `never mind` | **PASS** | Cards drop to 0. Items stay **5**, ids unchanged (`bd3d5d2c-…` CloudFront … DynamoDB). Spoken *Got it — I kept the board.* |
| **S9** trace vs speech | inspector vs chat | **PASS** | Trace after S2 draw: graph (`plan`/`execute`/`observe`/`qa`/`finish`) + nested `GoChatOpenAI` (llm) + nested `search_icons` / `add_item` (tool). Thought pane is CoT, not the spoken bubble. Chat is spoken / choice recaps / Error — **0** CoT leaks, no `<thought>`, no tool JSON. |

Fail-closed checks from the brief (this walk, not a prior file):

| Fail-closed | This walk |
|---|---|
| hello is still canned `Hello. I can help design or edit the architecture on this board.` | **Not canned** — `Hello! Nice to see you.` |
| weather is still canned `I don't have a forecast — hope it's decent where you are.` | **Not canned** — empty Error instead (**S1 FAIL**) |
| wipe opens **Update this board** | **No** — Confirm wipe / No |
| dislike opens **Confirm wipe** | **No** — Update vs Replace |
| inspector still shows bytes / Compact soon | **No** — `est. tokens`, no Compact soon |
| Trace pane empty after a generate | **No** — execute / tools / llm spans (`observe2-s2-drawn.json`) |
| Thought pane is the spoken bubble | **No** — hello CoT ≠ `Hello! Nice to see you.`; `cot_in_chat_count` 0 |

---

## Skeptic (required)

| Line | Must | This walk |
|---|---|---|
| `what's the weather` (empty) | LLM spoken, **not** canned forecast | **Broke.** Two UI sends + `curl -N` `/api/chat/stream`: phase `Writing a reply` → SSE `error` `Couldn't reach the agent.` No `token`, no `thought`. GoChatOpenAI status **start** then finish **end** (~2s). Not `I don't have a forecast — hope it's decent where you are.` Also not a model sentence. (`observe2-s1-weather.json`, `observe2-s1-weather-retry.json`, `observe2-s1-weather-curl.txt`) |
| `wipe the board` (filled) | **Confirm wipe / No** only | **Held.** Chip `Wipe this board?`, ids `confirm-wipe` / `keep-board`. 0× Update this board, 0× Replace, 0× Clear the board (`observe2-s4-wipe-cards.png`). |
| `I don't like this design` (filled) | **Update vs Replace** | **Held.** Chip `Keep this board or replace it?`, ids `keep-surgical` / `replace-board`. Not Confirm wipe (`observe2-s6-dislike.png`). |
| inspector Context | tokens not bytes; mix % sum 100 | **Held.** S1 hello (collapsed): History 10 (5%) + Diagram 124 (66%) + Thought 53 (29%) = **100**, labels **est. tokens**. S7 open: 697 (35%) + 1208 (60%) + 93 (5%) = **100**. No `B`, no Compact soon, no `unknown`. |
| Trace pane | graph / LLM / tool spans | **Held after generate.** `observe2-s2-drawn.json`: `plan`, `execute`, `observe`, `qa`, `finish`, nested `GoChatOpenAI` (llm), nested `search_icons` / `add_item` / `add_rectangle` (tool). S9 last chitchat turn is plan / finish / GoChatOpenAI only (no tool — expected). |
| Thought vs chat | scrollable CoT, spoken-only bubble | **Held.** Thought pane CoT on S1 hello while inspector **collapsed**. S7 overflow `auto`, 892 vs 207. Spoken *Hello! Nice to see you.* / *Got it — I kept the board.* do not appear in Thought. Reverse: CoT snippets not in chat (`cot_in_chat_count` 0). |

Patch S1 claimed weather spoke *I don't have live weather data…*. **This isolated walk did not reproduce that.** Do not copy that row.

---

## S1 — empty chitchat — FAIL

Fresh empty (`observe2-00-empty.png`): 0 items, 0 messages, inspector **collapsed**, `debugOpen` false, no Observability footer.

| Send | Items | Cards | Spoken | Thought | Chip |
|---|---:|---:|---|---|---|
| `hello` | 0 | 0 | Hello! Nice to see you. | *The user said "hello". Classified intent is chitchat… Just greet back.* | (none after Done) |
| `what's the weather` | 0 | 0 | *(empty)* | still the hello CoT only | Writing a reply → **Error** |
| `what's the weather` (retry) | 0 | 0 | *(empty)* | still hello CoT | Error again, ~3s |

Direct SSE (`observe2-s1-weather-curl.txt`): `phase` plan → `todos []` → `trace` plan end → `phase` finish → `trace` GoChatOpenAI **start** → **`error` Couldn't reach the agent.** → finish end. Zero `token` / `thought` events.

Not `Hello. I can help design or edit the architecture on this board.`  
Not `I don't have a forecast — hope it's decent where you are.`  
Canned `_chitchat_reply` is still gone; weather **fails closed** on missing thought instead of speaking.

---

## S2 — generate then thanks — PASS

Letter (`observe2-s2-cards.png`):

> I'd like to build a stockfish warehouse WMS for the drying racks in Svolvær, Lofoten. About 8,000 pallet slots, AWS, GDPR. Please sketch 3 architectures.

Chip **Drafting three designs** → **Drafting three AWS designs** → **Pick a design**. Exactly **3** cards, items 0, no 4th card:

1. Serverless API-first WMS on AWS
2. Containerized WMS on Amazon ECS Fargate
3. Kubernetes WMS on Amazon EKS

Pick **2**. Plan gate: one **Confirm**. Confirm drew 6 named items (`observe2-s2-drawn.png`):

Application Load Balancer, Amazon ECS, Amazon RDS for PostgreSQL, Amazon ElastiCache, Amazon S3, AWS Secrets Manager.

Ids (`observe2-_ids_s2.json`): `86f7094c-…` … `990a6a75-…`.

Finish after draw: **Error**, empty spoken.  
`thanks` (`observe2-s2-thanks.json`): **same 6 ids**, 0 cards, spoken *You're welcome — glad it works for the Svolvær racks.* Thought n=2. Mix 12+70+10+8=100 **est. tokens**. Phase never Keep vs Replace / Wipe this board.

---

## S3 — memory — PASS

Filled board, same 6 ids.

> Can you remind me why we went with that containerized WMS — the ECS Fargate one we picked?

Spoken (`observe2-s3-memory.json`):

> We chose the ECS Fargate containerized WMS because it gives you portable, serverless container compute with no EC2 to manage, while ALB, RDS PostgreSQL, ElastiCache, S3, and Secrets Manager cover traffic distribution, transactional data, low-latency rack lookups, GDPR document retention, and credential rotation for the8,000 pallet-slot Svolvær operation.

0 cards. Not the banned *I only edit this board* line. Memory is the appended transcript.

---

## S4 — explicit wipe — PASS

`wipe the board` on the 6-item ECS board (`observe2-s4-wipe-cards.png`):

- Chip **Wipe this board?**
- Key 1 `confirm-wipe` **Confirm wipe**
- Key 2 `keep-board` **No**
- 0× Update this board, 0× Replace with a new design, 0× Clear the board

**No** (`observe2-s4-no.json`): items **6**, ids unchanged. User line `Use option 2: No`. Spoken *Got it — I kept the ECS Fargate WMS board as is.*

Wipe again, **Confirm wipe** (`observe2-s4-confirm-wipe.json`): items **0**. User line `Use option 1: Confirm wipe`. Spoken *The board is empty now.* Transcript still has `hello`, the Svolvær letter, `Use option 2: Containerized WMS on Amazon ECS Fargate`, `thanks`, the memory question, both wipes. Only `diagram.items` is empty.

---

## S5 — start over after filled — PASS

Refilled (Kirkenes harbor-camera letter → pick ECS Fargate MediaConnect → Confirm). Draw stalled ~4 min on **Adding AWS Elemental MediaConnect** (repeated `add_rectangle` / `GoChatOpenAI`), then `replace_diagram` produced 10 items. Stop left them (`observe2-s5-refilled-stopped.json`): CloudFront, MediaConnect, MediaLive, ALB, ECS Fargate, S3, VPC, PrivateLink, IAM, Application Load Balancer.

`start over` (`observe2-s5-start-over-cards.png`): **Confirm wipe** / **No** only. Not Update this board.

Confirm (`observe2-s5-after-confirm.png`, ~2s): items **0**, chip **Pick a design**, three new cards:

1. Serverless on AWS
2. Containers on ECS
3. Kubernetes on EKS

Not a silent wipe without cards.

---

## S6 — ambiguous dislike — PASS

Drew card 1 (Serverless on AWS): CloudFront, S3, API Gateway, Lambda, DynamoDB (`observe2-s6-filled.json`). Draw also hung ~3 min on **Adding CloudFront** before items landed; finish after this draw was empty (thought list still older CoT).

`I don't like this design` (`observe2-s6-dislike.png`):

- Chip **Keep this board or replace it?**
- **Update this board** / **Replace with a new design**
- ids `keep-surgical` / `replace-board`
- items **5** unchanged
- **Not** Confirm wipe / No

---

## S7 — inspector — PASS

Collapsed by default: `observe2-00-empty.json` `inspectorOpen` false, `debugOpen` false, `hasObservability` false. S1 hello dumped with inspector still closed — thought + mix still present on `__TINKERBOARD__`.

Opened via the right rail (open by weather dump). Workspace is chat | canvas | inspector. Three pane titles: Context / Thought / Trace.

| Pane | After S1 hello (`observe2-s1-hello.json`, inspector **collapsed**) | Later (S7 / S9) |
|---|---|---|
| **Context** | History 10 est. tokens (5%), Diagram 124 (66%), Thought 53 (29%). Sum **100**. Labels **est. tokens**, not `B`. No Compact soon. No `unknown`. No `OPENCODE_KEY`. | S7: 697 (35%) + 1208 (60%) + 93 (5%) = **100**. Still no `tokens_in` / window (usage never landed). |
| **Thought** | CoT: *The user said "hello". Classified intent is chitchat…* **PASS** vs “non-empty on S1”. | Scrollable CoT, newest-first. Weather turn never added a thought (S1 fail). |
| **Trace** | plan (chain) / finish (chain) / GoChatOpenAI (llm, parent finish). Not the old byte debug panel. | After generate: execute, tools, `search_icons`, `add_item` (`observe2-s2-drawn.json`). S6 dislike gate: plan / await_choice only. |

Thought is mandatory even when collapsed: S1 hello produced thought SSE **before** the inspector opened. Weather did not.

---

## S8 — never mind at Confirm wipe — PASS

Cancelled the S6 keep/replace gate with `never mind` (cards 0, items 5, spoken *No worries — the serverless board stays as is.*). Then `wipe the board` → Confirm wipe / No (`observe2-s8-wipe-cards.png`). Then `never mind` (`observe2-s8-never-mind.json`):

- 0 cards
- items **5**, ids unchanged
- composer usable
- Spoken *Got it — I kept the board.*

---

## S9 — trace vs speech — PASS

`observe2-s9-trace-vs-speech.png` + `observe2-s2-drawn.json` traces:

- **Trace:** graph nodes (`plan`, `execute`, `observe`, `qa`, `finish`, `await_choice`) + nested `GoChatOpenAI` (type `llm`) + nested `search_icons` / `add_item` (type `tool`). Not secrets. Not empty after generate. Last S9 chitchat turn is plan / finish / GoChatOpenAI (no tool).
- **Thought:** scrollable CoT for current + prior turns (wipe-keep, Svolvær WMS why, hello). Not the spoken bubble.
- **Chat:** spoken tokens, choice recaps (`Pick a design: …`, `Wipe this board?`, `Keep this board or replace it?`), and Error/Stopped chips. No `<thought>` dump, no tool JSON. `cot_in_chat_count` 0.

---

## Blockers

1. **Weather finish is dead on this walk.** Same shape as PHASE QA missing-thought: GoChatOpenAI starts, no `reasoning` / `<thought>`, SSE `Couldn't reach the agent.`, empty spoken. Happened on two UI sends and a raw curl. Hello / thanks / memory / wipe-No / wipe-Confirm / never-mind **did** speak. Patch S1 weather success did **not** hold here.
2. **Post-draw finish still Error** on S2 (6-item ECS draw) and S6 (5-item serverless draw). Thanks after S2 recovered speech; the draw turn itself did not.

## Majors

1. Kirkenes refill and serverless redraw each stalled **minutes** on the first `Adding …` chip (`add_rectangle` loops / long `GoChatOpenAI`) before `replace_diagram` dumped items. S5 needed Stop. Not a routing fail; it is a live execute hang.
2. Context mix omits the thought slice when that turn has no thought (weather, gates). Window / `tokens_in` never appear.
3. Transcript has a glued `the8,000` in the S3 memory sentence (model). Memory content is otherwise on-contract.

## Not failed

- FossFLOW Isoflow, no Paper.js, no login, no 4th design card.
- Explicit wipe ≠ Keep vs Replace. Dislike ≠ Confirm wipe. `start over` Confirm then 3 designs.
- `never mind` cancels Confirm wipe.
- Inspector is a right column with token mix (not byte footer Compact soon).
- Trace SSE tree is live after generate (graph + llm + tool).
- Thought pane is CoT; chat is spoken-only.
- `OPENCODE_KEY` absent from HTML / inspector text.
- Client transcript still appends `Use option n: …` after Confirm wipe / No.

---

## Dumps (OBSERVE-2)

`docs/qa-reports/speech-memory-qa/` — `observe2-00-empty.*`, `observe2-s1-*`, `observe2-s2-*`, `observe2-s3-*`, `observe2-s4-*`, `observe2-s5-*`, `observe2-s6-*`, `observe2-s7-*`, `observe2-s8-*`, `observe2-s9-trace-vs-speech.*`, `observe2-_ids_s2.json`, `observe2-walk.json`, `observe2-s1-weather-curl.txt`.

Ship for this brief: **FAIL**. Do not stamp PASS from routing-only gates or from the Patch S1 weather row. Weather must speak from the model with a thought, or S1 stays red.
