# Speech, memory, wipe cards, inspector — PHASE FINISH

Date: 2026-08-27  
Phase: **FINISH.** Live re-walk of S1–S9 on a fresh empty project. **Did not copy** PASS/FAIL tables from PHASE QA, Patch S1, or OBSERVE-2. **Did not implement features this phase.**

Locked spec: `docs/qa-reports/speech-memory-brief.md`  
Prior live: `docs/qa-reports/speech-memory-qa.md` (PHASE QA FAIL; OBSERVE-2 FAIL on first-try weather Error)  
This walk dumps: `docs/qa-reports/speech-memory-qa/finish-*.png/json` + `finish-walk.json` + `finish-s1-weather-curl.txt`

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`.  
Browser: **browser-use MCP** `new_tab("http://127.0.0.1:5173/")` (`4F86C5E7…`), isolated `localStorage.clear` + `goto_url`, viewport CDP `Emulation.setDeviceMetricsOverride` 1280×800. Isolated from OBSERVE-2 tab `383C7681…`.

Generate letter (unseen this walk, not Bodø / Svolvær / Kirkenes): **LNG jetty radio dispatch, Melkøya / Hammerfest** — 3,400 concurrent handhelds at puff, AWS, GDPR, “please sketch 3 architectures.”  
S5 refill: Longyearbyen satellite-downlink cache, 900 TB/day, AWS, GDPR.

LLM: live OpenCode Go `kimi-k2.7-code` (not `TINKERBOARD_LLM=fake`). `OPENCODE_KEY` never in HTML, inspector, or POST bodies (`htmlHasKey` false on every dump). FossFLOW Isoflow. No login chrome. No 4th design card.

**Skeptic (required):** weather must be LLM not canned; wipe must be Confirm wipe / No; dislike must still be Update vs Replace; inspector labels tokens not bytes; Trace has graph / LLM / tool spans; Thought is scrollable CoT, not the spoken bubble.

---

## Health (fail-closed)

| Check | Before first send | After S9 |
|---|---|---|
| `GET http://127.0.0.1:8000/api/health` | **200** `{"ok":true}` | **200** `{"ok":true}` |
| Vite origin `http://127.0.0.1:5173/` | **200** | **200** |
| `GET http://127.0.0.1:5173/api/health` | **200** `{"ok":true}` | **200** `{"ok":true}` |
| `make test` | **550 passed**, 2 warnings (1.31s) | unchanged this phase |

Walk did not fail closed on health. Event loop did not wedge.

---

## Verdict

**FAIL** — **do not stamp PASS.** S1 canned product replies are gone, and S3 / S4 / S7 / S9 / `make test` hold. The live S1 gate still requires **spoken from the model** on `what's the weather`. First UI send and a raw `curl -N` to `/api/chat/stream` returned empty spoken + SSE `Couldn't reach the agent.` (GoChatOpenAI `start`, no `token` / `thought`). A retry then spoke. That is the same missing-thought flake OBSERVE-2 shipped as FAIL. Listing routing/memory/inspector as green does not clear S1.

Finish punch (necessary for PASS; not sufficient while S1 weather is empty Error):

| Punch | Need | This walk |
|---|---|---|
| S1 canned-speech gone | not *Hello. I can help design…* / not *I don't have a forecast — hope it's decent* | **Holds** — hello `Hey there! How can I help you today?`; weather retry `I don't have live weather data, but I hope it's nice where you are!` |
| S1 spoken from the model | hello **and** weather speak | **Broke** — first weather + curl empty Error |
| S4 wipe confirm | Confirm wipe / No only | **Holds** |
| S3 memory | prior titles/components, not *I only edit this board* | **Holds** — ECS Fargate / ALB / ElastiCache / RDS / 3,400 handhelds |
| S7 inspector | tokens not bytes; CoT; trace | **Holds** |
| S9 no CoT in chat | Thought pane ≠ bubble; `cotInChatCount` 0 | **Holds** |
| `make test` | green | **550 passed** |

---

## Gate table (this walk)

| Gate | Prompt / action | Verdict | Why |
|---|---|---|---|
| **S1** empty chitchat | `hello` then `what's the weather` | **FAIL** | `hello` → **Hey there! How can I help you today.** Thought present while inspector collapsed. items **0**, 0 cards. Not canned. **Weather** first send + curl: items 0, 0 cards, spoken **empty**, chip **Error**. Retry: **I don't have live weather data, but I hope it's nice where you are!** Not canned *I don't have a forecast — hope it's decent*. First-try speech is still dead. |
| **S2** generate + thanks | Melkøya letter → pick **2** → Confirm → `thanks` | **PASS** | 3 cards, pick 2 draws **5** Isoflow items (ALB, ECS Web, ECS API, RDS, ElastiCache), ids stable on thanks, **no** Update vs Replace, **no** Confirm wipe. Thanks spoken: *You're welcome! Let me know if you'd like to refine the architecture.* Not canned *You're welcome.* Post-draw finish **spoke** this turn. |
| **S3** memory | *that container stack — the ECS one we picked* | **PASS** | 0 cards, same 5 ids. Reply names **ECS Fargate**, **ALB**, **ElastiCache**, **RDS**, **3,400 concurrent handhelds**. Not *I only edit this board*. |
| **S4** explicit wipe | `wipe the board` → **No** → wipe again → **Confirm wipe** | **PASS** | Cards **Confirm wipe** / **No** only (`confirm-wipe` / `keep-board`). Not Update this board. Not Clear the board. No: 5 ids stay, spoken *I kept the board as is.*, user line `Use option 2: No`. Confirm: items **0**, spoken *The board is empty now.*, history still has hello / letter / picks. |
| **S5** start over | refill then `start over` → Confirm wipe | **PASS** | Confirm wipe / No. Confirm then **3 new designs** (`Serverless on AWS` / `Containers on ECS` / `Kubernetes on EKS`), items 0 while cards up (~2.4s). Not silent wipe without cards. Residual: Longyearbyen draw sat ~208s on **Adding CloudFront**. |
| **S6** ambiguous dislike | `I don't like this design` on filled serverless board | **PASS** | **Update this board** / **Replace with a new design** (`keep-surgical` / `replace-board`). Chip **Keep this board or replace it?** Not Confirm wipe. Items stay **5**. Residual: post-draw finish empty Error. |
| **S7** inspector | collapsed rail → open | **PASS** | Three panes. Context: **est. tokens**, mix % sum 100, no bytes, no Compact soon, no `unknown`, no key. Thought **non-empty on S1 hello** (collapsed). Trace after S1 hello: plan / finish / GoChatOpenAI. Opened: scrollHeight **5140** > clientHeight **207**, overflow `auto`. |
| **S8** never mind at Confirm wipe | wipe → `never mind` | **PASS** | Cards drop to 0. Items stay **5**, ids unchanged. Gate cancelled. Residual: spoken empty Error (does not block cancel). |
| **S9** trace vs speech | inspector vs chat | **PASS** | Trace after S2 draw: graph + nested `GoChatOpenAI` (llm) + nested `add_rectangle` / `search_icons` (tool). Thought pane is CoT, not the spoken bubble. Chat is spoken / choice recaps / Error — **0** `<thought>` leaks, no tool JSON. |

Fail-closed checks from the brief (this walk, not a prior file):

| Fail-closed | This walk |
|---|---|
| hello is still canned `Hello. I can help design or edit the architecture on this board.` | **Not canned** — `Hey there! How can I help you today?` |
| weather is still canned `I don't have a forecast — hope it's decent where you are.` | **Not canned** — first send empty Error; retry LLM sentence |
| wipe opens **Update this board** | **No** — Confirm wipe / No |
| dislike opens **Confirm wipe** | **No** — Update vs Replace |
| inspector still shows bytes / Compact soon | **No** — `est. tokens`, no Compact soon |
| Trace pane empty after a generate | **No** — execute / tools / llm spans (`finish-s2-drawn.json`) |
| Thought pane is the spoken bubble | **No** — hello CoT ≠ `Hey there!…`; `cotInChatCount` 0 |
| `OPENCODE_KEY` in inspector / HTML | **No** |
| 4th design card | **No** (max `cardCount` 3) |
| `make test` red | **No** — 550 passed |

---

## Skeptic (required)

| Line | Must | This walk |
|---|---|---|
| `what's the weather` (empty) | LLM spoken, **not** canned forecast | **Broke on first try.** UI send + `curl -N` `/api/chat/stream`: phase `Writing a reply` → SSE `error` `Couldn't reach the agent.` No `token`, no `thought`. GoChatOpenAI status **start** then finish **end**. Retry **did** speak *I don't have live weather data…*. Not `I don't have a forecast — hope it's decent where you are.` (`finish-s1-weather.json`, `finish-s1-weather-curl.txt`, `finish-s1-weather-retry.json`) |
| `wipe the board` (filled) | **Confirm wipe / No** only | **Held.** Chip `Wipe this board?`, ids `confirm-wipe` / `keep-board`. 0× Update this board, 0× Replace, 0× Clear the board (`finish-s4-wipe-cards.png`). |
| `I don't like this design` (filled) | **Update vs Replace** | **Held.** Chip `Keep this board or replace it?`, ids `keep-surgical` / `replace-board`. Not Confirm wipe (`finish-s6-dislike.png`). |
| inspector Context | tokens not bytes; mix % sum 100 | **Held.** S1 hello (collapsed): History 10 (6%) + Diagram 124 (69%) + Thought 46 (25%) = **100**, labels **est. tokens**. S7 open: 810 (35%) + 1218 (53%) + 97 (4%) + 132 (6%) + 48 (2%) = **100**. No `B`, no Compact soon, no `unknown`. |
| Trace pane | graph / LLM / tool spans | **Held after generate.** `finish-s2-drawn.json`: `plan` / `execute_model` / `tools` / `finish`, nested `GoChatOpenAI` (llm), nested `search_icons` / `add_rectangle` (tool). S9 last chitchat turn is plan / finish / GoChatOpenAI only (no tool — expected). |
| Thought vs chat | scrollable CoT, spoken-only bubble | **Held.** Thought on S1 hello while inspector **collapsed**. S7 overflow `auto`, 5140 vs 207. Spoken *Hey there!…* / *I kept the board as is.* do not appear in Thought. Reverse: CoT snippets not in chat (`cotInChatCount` 0). |

Patch S1 and OBSERVE-2 weather rows were **not** copied. This isolated walk reproduced first-try weather Error **and** a later LLM weather sentence.

---

## S1 — empty chitchat — FAIL

Fresh empty (`finish-00-empty.png`): 0 items, 0 messages, inspector **collapsed**, `debugOpen` false, no Observability footer.

| Send | Items | Cards | Spoken | Thought | Chip |
|---|---:|---:|---|---|---|
| `hello` | 0 | 0 | Hey there! How can I help you today? | *The user said hello. The board is empty… Just greet back.* | (none after Done) |
| `what's the weather` | 0 | 0 | *(empty)* | still the hello CoT only | **Error** / `Couldn't reach the agent.` |
| `what's the weather` (retry) | 0 | 0 | I don't have live weather data, but I hope it's nice where you are! | *The user is asking about the weather…* | (none) |

Direct SSE (`finish-s1-weather-curl.txt`): `phase` plan → `todos []` → `trace` plan end → `phase` finish → `trace` GoChatOpenAI **start** → **`error` Couldn't reach the agent.** → finish end. Zero `token` / `thought` events.

Not `Hello. I can help design or edit the architecture on this board.`  
Not `I don't have a forecast — hope it's decent where you are.`  
Canned `_chitchat_reply` is gone from `server/app/` (grep empty). First weather **fails closed** on `RuntimeError: missing thought` (`finish.py` `if not thought_seen.strip()`). Retry proved the model can speak weather when the provider field / `<thought>` arrives.

---

## S2 — generate then thanks — PASS

Letter (`finish-s2-cards.png`):

> I'd like to build an LNG jetty radio dispatch system for the Melkøya plant in Hammerfest. About 3,400 concurrent handhelds at puff, AWS, GDPR. Please sketch 3 architectures.

Chip **Drafting three designs** → **Drafting three AWS designs** → **Pick a design** (~74s). Exactly **3** cards, items 0, no 4th card:

1. Serverless on AWS
2. Containers on ECS
3. Kubernetes on EKS

Titles are the canned AWS trio, not Melkøya-shaped — residual, not a card-count fail.

Pick **2**. Plan gate: one **Confirm**. Confirm drew 5 named items (~150s, `finish-s2-drawn.png`):

ALB, ECS Web, ECS API, RDS, ElastiCache.

Ids (`finish-_ids_s2.json`): `6523f63d-…` … `00a21b35-…`.

Finish after this draw **spoke**: *Containers on ECS: web app and API services sit behind an ALB… to keep latency low for 3,400 concurrent handhelds.*

`thanks` (`finish-s2-thanks.json`): **same 5 ids**, 0 cards, spoken *You're welcome! Let me know if you'd like to refine the architecture.* Phase never Keep vs Replace / Wipe this board.

---

## S3 — memory — PASS

Filled board, same 5 ids.

> Can you remind me why we went with that container stack — the ECS one we picked?

Spoken (`finish-s3-memory.json`):

> We picked ECS Fargate so the radio-dispatch services scale automatically with 3,400 concurrent handhelds without you managing servers. The ALB routes SIP and metadata traffic, ElastiCache keeps sessions fast, and RDS handles encrypted persistence, giving you GDPR-aligned managed ops with low latency.

0 cards. Not the banned *I only edit this board* line. Memory is the appended transcript (`node_transcript` sends the full spoken thread; `compact_go_messages` docstring: *Does not trim talk.* Last 3 thought summaries ride as system facts). After later wipe, `messages` still contained `hello`, the Melkøya letter, and `Use option 2: Containers on ECS`.

---

## S4 — explicit wipe — PASS

`wipe the board` on the 5-item ECS board (`finish-s4-wipe-cards.png`):

- Chip **Wipe this board?**
- Key 1 `confirm-wipe` **Confirm wipe**
- Key 2 `keep-board` **No**
- 0× Update this board, 0× Replace with a new design, 0× Clear the board

**No** (`finish-s4-no.json`): items **5**, ids unchanged. User line `Use option 2: No`. Spoken *I kept the board as is.*

Wipe again, **Confirm wipe** (`finish-s4-confirm-wipe.json`): items **0**. User line `Use option 1: Confirm wipe`. Spoken *The board is empty now.* Transcript still has `hello`, both weathers, the Melkøya letter, `Use option 2: Containers on ECS`, `thanks`, the memory question, both wipes. Only `diagram.items` is empty.

---

## S5 — start over after filled — PASS

Refilled (Longyearbyen satellite-downlink letter → pick Serverless on AWS → Confirm) to 5 items (`finish-s5-refilled-done.json`): CloudFront, S3, API Gateway, Lambda, DynamoDB. Draw sat **~208s** on **Adding CloudFront** before items landed; finish then spoke polar-orbit / S3 / Glacier / Lambda.

`start over` (`finish-s5-start-over-cards.png`): **Confirm wipe** / **No** only. Not Update this board.

Confirm (`finish-s5-after-confirm.png`, ~2.4s): items **0**, chip **Pick a design**, three new cards:

1. Serverless on AWS
2. Containers on ECS
3. Kubernetes on EKS

Not a silent wipe without cards.

---

## S6 — ambiguous dislike — PASS

Drew card 1 (Serverless on AWS): CloudFront, S3 Downlink Cache, API Gateway, Lambda, DynamoDB (`finish-s6-filled.json`). Draw ~234s. Finish after this draw: empty **Error**.

`I don't like this design` (`finish-s6-dislike.png`):

- Chip **Keep this board or replace it?**
- **Update this board** / **Replace with a new design**
- ids `keep-surgical` / `replace-board`
- items **5** unchanged
- **Not** Confirm wipe / No

---

## S7 — inspector — PASS

Collapsed by default: `finish-00-empty.json` `inspectorOpen` false, `debugOpen` false, `hasObservability` false. S1 hello dumped with inspector still closed — thought + mix still present on `__TINKERBOARD__`.

Opened via the right rail (CDP click on `.inspector-rail-btn`; `js()` click missed). Workspace is chat | canvas | inspector. Three pane titles: Context / Thought / Trace.

| Pane | After S1 hello (`finish-s1-hello.json`, inspector **collapsed**) | Later (S7 open) |
|---|---|---|
| **Context** | History 10 est. tokens (6%), Diagram 124 (69%), Thought 46 (25%). Sum **100**. Labels **est. tokens**, not `B`. No Compact soon. No `unknown`. No `OPENCODE_KEY`. | 810 (35%) + 1218 (53%) + 97 (4%) + 132 (6%) + 48 (2%) = **100**. Still no `tokens_in` / window (usage never landed). |
| **Thought** | CoT: *The user said hello…* **PASS** vs “non-empty on S1”. | Scrollable CoT, newest-first. Weather-error turn never added a thought. |
| **Trace** | plan (chain) / finish (chain) / GoChatOpenAI (llm, parent finish). Not the old byte debug panel. | After generate: execute, tools, `search_icons`, `add_rectangle` (`finish-s2-drawn.json`). Last chitchat turn: plan / finish / GoChatOpenAI. |

Thought is mandatory even when collapsed: S1 hello produced thought SSE **before** the inspector opened.

---

## S8 — never mind at Confirm wipe — PASS

Cancelled the S6 keep/replace gate with `never mind` (cards 0, items 5, spoken *No worries, we can leave it as-is.*). Then `wipe the board` → Confirm wipe / No (`finish-s8-wipe-cards.png`). Then `never mind` (`finish-s8-never-mind.json`):

- 0 cards
- items **5**, ids unchanged (`c11999ca-…` CloudFront … DynamoDB)
- composer usable
- Spoken empty **Error** (does not block the cancel)

---

## S9 — trace vs speech — PASS

`finish-s9-trace-vs-speech.png` + `finish-s2-drawn.json` traces:

- **Trace:** graph nodes (`plan`, `execute_model`, `observe`/`qa`/`finish`, `await_choice`) + nested `GoChatOpenAI` (type `llm`) + nested `search_icons` / `add_rectangle` (type `tool`). Not secrets. Not empty after generate. Last S9 chitchat/error turn is plan / finish / GoChatOpenAI (no tool).
- **Thought:** scrollable CoT for current + prior turns (never-mind, ECS why, hello). Not the spoken bubble.
- **Chat:** spoken tokens, choice recaps (`Pick a design: …`, `Wipe this board?`, `Keep this board or replace it?`), and Error chips. No `<thought>` dump, no tool JSON. `cotInChatCount` 0.

---

## Blockers

1. **Finish speech is still flaky on missing thought.** Same shape as OBSERVE-2: GoChatOpenAI starts, no `reasoning` / `<thought>`, SSE `Couldn't reach the agent.`, empty spoken. This walk: first `what's the weather` (UI + curl), S6 post-draw finish, S8 wipe `never mind`. Hello / weather-retry / thanks / memory / wipe-No / wipe-Confirm / dislike-cancel **did** speak. Do not stamp S1 PASS from the retry row.

## Majors

1. Longyearbyen and serverless redraws each stalled **minutes** on **Adding CloudFront** (~208s / ~234s) before items landed. Not a routing fail; it is a live execute hang. This walk did not press Stop; OBSERVE-2 Kirkenes did.
2. Context mix omits the thought slice when that turn has no thought (weather error, gates). Window / `tokens_in` never appear.
3. Empty-board 3-design titles were the canned AWS trio (Serverless / Containers / Kubernetes), not Melkøya- or Longyearbyen-shaped. Gate is still 3, no 4th card.

## Minors

1. CoT text glues words (`for3 architectures`, `option1`) — model, not a chat leak.
2. Wipe-gate screenshot showed **Stop** while Confirm wipe / No were up (`finish-s4-wipe-cards.png`). Cancel still worked via `never mind`.
3. Dump helper `loginChrome` regex false-positive on S9 HTML; screenshots have **no** login / signup chrome.
4. Post-draw spoken sometimes races the dump (`finish-s5-refilled` still **Writing a reply**); later `finish-s5-refilled-done` had the sentence.

## Not failed

- FossFLOW Isoflow, no Paper.js, no login, no 4th design card.
- Explicit wipe ≠ Keep vs Replace. Dislike ≠ Confirm wipe. `start over` Confirm then 3 designs.
- `never mind` cancels Confirm wipe (and Keep vs Replace).
- Inspector is a right column with token mix (not byte footer Compact soon).
- Trace SSE tree is live after generate (graph + llm + tool).
- Thought pane is CoT; chat is spoken-only.
- `OPENCODE_KEY` absent from HTML / inspector text.
- Client transcript still appends `Use option n: …` after Confirm wipe / No.
- `_chitchat_reply` / `compact_soon` / `MAX_COMPACT_CHARS` absent from `server/app/`.
- `make test` **550 passed**.

---

## Hard rules (spot-checked)

| Rule | This walk |
|---|---|
| Isoflow, no Paper.js | canvas isometric; `paperJs` false |
| No login | no login chrome |
| 3 cards max | max 3 |
| No `create_agent` | not invoked this phase |
| Nine named graph nodes | traces include plan / propose-path execute / await_choice / finish |
| No `OPENCODE_KEY` | `htmlHasKey` false |
| No `TaskCompletionMetric` in live stream | inspector Trace only; no Confident key required |

---

## Dumps (FINISH)

`docs/qa-reports/speech-memory-qa/` — `finish-00-empty.*`, `finish-s1-*`, `finish-s2-*`, `finish-s3-*`, `finish-s4-*`, `finish-s5-*`, `finish-s6-*`, `finish-s7-*`, `finish-s8-*`, `finish-s9-trace-vs-speech.*`, `finish-_ids_s2.json`, `finish-walk.json`, `finish-s1-weather-curl.txt`.

Ship for this brief: **FAIL**. Do not stamp PASS from S3/S4/S7/S9 or from the weather **retry**. First `what's the weather` must speak from the model with a thought, or S1 stays red.
