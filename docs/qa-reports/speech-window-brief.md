# Speech window, usage mix, drafting thought — locked brief

Locked spec. **Do not reopen product direction in prose.** This file is the spec.

Date: 2026-08-27  
Phase: **IMPLEMENT**. TDD first. `make test` must pass after each implement phase. Live walk of **C1–C6** is QA (`speech-window-qa.md`); do not skip tests for a screenshot. Obey this file.

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000` (`web/vite.config.ts:16-22`). Start Vite as `cd web && npm run dev -- --host 127.0.0.1 --port 5173` (not localhost-only). `GET /api/health` must be `{ok:true}` (`server/app/main.py:52-54`).

LLM: OpenCode Go `kimi-k2.7-code` (`server/app/llm.py:21`, `37-38`), `temperature=1` (`162-163`). `OPENCODE_KEY` never in the browser, POST bodies, or logs (`llm.py:1`, `29-34`, `186-193`, `207-216`, `285-289`). No `TINKERBOARD_LLM=fake` (absent from `server/`). No `create_agent` / `create_react_agent` (`server/tests/test_graph.py:19-40`).

Graph stays the nine named nodes: `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` (`server/app/graph.py:78-88`, `307-345`).

TDD: write or adjust failing tests first. `make test` (`Makefile:11-12`). Playwright e2e for inspector copy if the headline changes (`web/e2e/chat.spec.ts:1294-1367`).

---

## Hard rules (do not violate)

- FossFLOW Isoflow only (`web/src/canvas/IsoflowBoard.tsx:12`, `App.tsx:3`). No Paper.js (absent from `web/`).
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- Keep the **3-card** architecture gate. **Do not** add a 4th design card.
- `OPENCODE_KEY` stays on the server.
- No LangGraph checkpointer. No `thread_id`. (Neither exists in `server/app/` today. `ChatRequest` is `messages` / `diagram` / `choice` / `options` / `brief` only, `main.py:39-44`.)
- Compact **BOARD** json via `to_compact` stays. That is tiles, not talk (`server/app/diagram.py:650-673`).
- Never print `unknown`. Never print `OPENCODE_KEY`. No `compact_soon`.
- Do not compact talk. Do not leak CoT into the chat bubble.

---

## Evidence (why this brief exists)

Speech still has two thought channels and can dump markup / restart the bubble. Inspector mix is the browser POST, not the LLM payload. Propose dumps reasoning after `ainvoke`. Timeout / context-length still become canned cards. Prior-thought memory is a claim the POST never sends.

### 1. Speech: XML prompt + incomplete dump + snapshot restart

`FINISH_PROMPT` and `CLARIFY_PROMPT` still instruct a second thought channel — XML tags in `content`:

```33:35:server/app/nodes/finish.py
FINISH_PROMPT = """\
You are TinkerBoard. Reply in one or two short sentences. Always write a spoken reply.
Start with <thought>private reasoning</thought> then the spoken sentences. Never mention the thought tags.
```

```23:25:server/app/nodes/clarify.py
CLARIFY_PROMPT = """\
You are TinkerBoard. Ask exactly one clarifying question about the missing cloud/placement or scale for this architecture ask.
Start with <thought>private reasoning</thought> then the one spoken question.
```

Contract: **one** thought channel — provider `reasoning_content` only. Drop `Start with <thought>…` from both prompts.

`astream_speech` already prefers native reasoning, then still parses tags from `content`:

```268:300:server/app/nodes/finish.py
async def astream_speech(model: object, messages: list[object]) -> tuple[str, str]:
    """Stream thought then spoken. Spoken is required; thought is best-effort."""
    ...
    provider_thought = False
    async for chunk in model.astream(messages):
        reason = reasoning_from_chunk(chunk)
        if reason:
            provider_thought = True
            thought_seen = _emit_thought(thought_seen, reason)
        ...
        if provider_thought:
            spoken_seen = _emit_spoken(spoken_seen, _strip_thought_markup(raw_seen))
            continue
        thought, spoken, complete = split_thought_spoken(raw_seen)
        ...
    if not spoken_seen.strip() and raw_seen.strip():
        spoken_seen = _emit_spoken(spoken_seen, _strip_thought_markup(raw_seen))
    if not thought_seen.strip() and spoken_seen.strip():
        thought_seen = _emit_thought("", _MISSING_THOUGHT_NOTE)
    return thought_seen.strip(), tidy_spoken(_strip_thought_markup(spoken_seen))
```

Thought SSE must come from native reasoning only. Token SSE must be spoken deltas only. Never emit tags as thought or as spoken.

`_strip_thought_markup` dumps **incomplete** markup as spoken. Complete tags are stripped; an open `<thought>` with no close returns the raw string (tags and all):

```243:247:server/app/nodes/finish.py
def _strip_thought_markup(text: str) -> str:
    _thought, spoken, complete = split_thought_spoken(text)
    if complete:
        return spoken
    return text
```

`split_thought_spoken` on a missing close returns `("", False)` for spoken/complete and leaves the inner fragment in thought (`205-217`). The fallback at `296-297` then speaks `_strip_thought_markup(raw_seen)` → the incomplete blob. If the model ignores the prompt and still writes tags, strip **complete** tags from spoken; **never** dump incomplete markup as spoken.

Cumulative provider snapshots restart the bubble. `token_delta` concatenates when the new chunk is not a prefix (`123-131`). `_emit_spoken` then, if `incoming` does not start with `seen`, emits the **whole** snapshot again and concatenates (`257-262`). Live shape: `Which` / `Which cloud` / `Which cloud or`. Persist the **final** spoken string (`finish_node` `484-488` `AIMessage(content=spoken)`), not the concatenated stutter. Client also concatenates token SSE (`web/src/App.tsx:646-654`); server deltas must already be deltas.

Empty spoken still errors (`479-481`, `public_error(RuntimeError("empty spoken reply"))`). Keep that.

Missing thought must **not** crash and must **not** skip speech. Today `_MISSING_THOUGHT_NOTE = "No reasoning field from the model."` (`265`) is emitted as a short fallback (`298-299`, `476-478`). Keep a short fallback note. Tests already lock speak-without-thought (`server/tests/test_finish.py:840-894`).

### 2. Context: mix is POST body; window is usage; usage is dropped

`_debug_payload` builds two different numbers:

- **Mix %** — estimated slices (`history` / `diagram` / `brief` / `options` / `thought`) as `tokens / sum`, labeled `est` until `estimated=False` (`graph.py:91-128`).
- **Window** — `tokens_in / CONTEXT_WINDOW_TOKENS` (128000) only when usage has an int `prompt_tokens` (`129-136`, `llm.py:26`).

```91:137:server/app/graph.py
def _debug_payload(...):
    ...
            slices[name]["percent"] = max(0, percent)
        payload["slices"] = slices
    if usage:
        tokens_in = usage.get("prompt_tokens")
        tokens_out = usage.get("completion_tokens")
        if isinstance(tokens_in, int) and tokens_in >= 0:
            payload["tokens_in"] = tokens_in
            payload["window"] = min(1.0, tokens_in / CONTEXT_WINDOW_TOKENS)
        if isinstance(tokens_out, int) and tokens_out >= 0:
            payload["tokens_out"] = tokens_out
    return payload
```

`stream_chat` fills those slices from the **browser POST**, not the LLM payload:

```698:716:server/app/graph.py
        usage: dict[str, Any] | None = None
        thought_text = ""
        history_tokens = estimate_tokens(history)
        diagram_tokens = estimate_tokens(session.model)
        brief_tokens = estimate_tokens(parsed_brief) if parsed_brief else None
        options_tokens = estimate_tokens(parsed_options) if parsed_options else None
        estimated = True
        def snapshot() -> dict[str, Any]:
            ...
            return _debug_payload(
                history_tokens=history_tokens,
                diagram_tokens=diagram_tokens,
                ...
                usage=usage,
                estimated=estimated,
            )
```

`history` is `_history(messages)` (`355-380`) — the POST transcript. `diagram` is the full Isoflow model, not `to_compact`. System prompt, board compact, and injected `Prior thought:` rows are **not** in the mix. The client also synthesizes mix from the POST before the first server debug (`sse.ts:522-548`, `837-841` `debugSlicesFromBody`).

Contract mix: **that same LLM payload** — system + board compact + transcript + injected thoughts — not the browser POST body.

Headline today is mix rows first, then `tokens in` / `out`, then `Window: {n} / 128000` (`web/src/chat/DebugPanel.tsx:67-100`). Contract: headline **`tokens_in / 128000`**. Under it: `tokens_out`. Then mix % of the LLM payload. Label **est** only until the first usage chunk. Never print `unknown`. Never `OPENCODE_KEY`. No `compact_soon` (already omitted, `test_graph.py:132-182`).

Usage is read from the node output message (`graph.py:755-766` `read_usage(msg_list[-1])`). Finish/clarify **replace** that message with a bare `AIMessage(content=spoken)` **before** usage is copied (`finish.py:484-488`; `clarify.py:72`). `make_chat_model` does not enable stream usage (`llm.py:157-169`: `streaming=True`, `extra_body={"thinking": {"type": "enabled"}}`, no `stream_usage` / `include_usage`). Streaming hops therefore often have no `prompt_tokens`. Keep usage from the actual `ainvoke` / `astream` model message. Enable stream usage so streaming calls return `prompt_tokens`. Do not replace the model message with a bare `AIMessage(content=spoken)` until usage is copied onto it.

`read_usage` still stores `"unknown"` internally (`llm.py:219-253`). `_debug_payload` already drops non-ints (`180-182` in `test_graph.py`). Never print that string.

### 3. Context-length / 70s timeout → generic error + canned cards

`public_error` maps almost everything to the same line:

```285:295:server/app/llm.py
def public_error(exc: BaseException) -> str:
    ...
    if "recursion" in lowered:
        return "The agent hit the step limit."
    if any(token in lowered for token in ("api key", "apikey", "401", "403", "auth", "unauthorized")):
        return "Couldn't reach the agent. Check OPENCODE_KEY."
    return "Couldn't reach the agent."
```

Timeout is 70s (`DEFAULT_TIMEOUT_S = 70.0`, `llm.py:24`, `46-57`, passed as `timeout=` / `stream_chunk_timeout=` at `164-166`). Context-length and 70s timeout must each get a **specific** `public_error` line, not generic `Couldn't reach the agent`, when you can tell them apart. SSE still uses `public_error` (`main.py:100`; `graph.py:771-776`; `finish.py:474`; `clarify.py:53`).

Propose on any exception logs, then **canned cards**:

```244:274:server/app/nodes/propose.py
            response = await asyncio.wait_for(
                model.ainvoke(
                    [{"role": "system", "content": system}, *go_messages(messages)]
                ),
                timeout=timeout_s(),
            )
            emit_reasoning(response)
            options = parse_options(...)
        except Exception as exc:
            log_go_error(_log, exc, where="propose")
        if len(options) < 3:
            options = parse_options(...)
        if len(options) < 3:
            options = fallback_options(
                exclude=excluded,
                placement=placement,
                user_text=brief or user,
                messages=messages,
            )
```

Tests lock that (`test_propose.py:348-365` `test_propose_llm_timeout_falls_back` expects 3 options after `TimeoutError`).

Plan on exception then **canned todos**:

```345:367:server/app/nodes/plan.py
    try:
        ...
            timeout=timeout_s(),
        )
        emit_reasoning(response)
        todos = sanitize_todos(...)
    except Exception as exc:
        log_go_error(_log, exc, where="plan")
    if not todos:
        ...
            todos = fallback_todos(user)
```

`test_plan_llm_timeout_uses_fallback` (`test_plan.py:263-272`) expects CDN/CloudFront todos after timeout. Surgical except already assigns `fallback_todos` (`plan.py:323-325`).

**NEVER** `fallback_options` or `fallback_todos` after a context-length / timeout exception. Propose / plan must SSE `error` instead of canned cards / todos.

### 4. Propose drafts JSON via `ainvoke`; thought is one dump

`PROPOSE_PROMPT` is JSON-only (`propose.py:58-60` `Reply with JSON only:` / `No markdown, no commentary.`). The hop is `model.ainvoke` then a single `emit_reasoning(response)` (`244-250`). `emit_reasoning` posts the **full** `reasoning_content` as one thought SSE (`common.py:51-55`). No live deltas. JSON must stay off the chat bubble (propose does not emit `token` today — keep that).

Contract: propose streams reasoning live (`astream` or `astream_speech`-style `emit_reasoning` deltas). JSON stays off the bubble.

`await_choice_node` is already a no-LLM park:

```252:253:server/app/graph.py
def await_choice_node(_state: BoardState) -> dict:
    return {}
```

`await_choice` → `END` (`339`). Confirm / Pick a design must keep the **previous** thought. **0** new thought SSE from this hop.

### 5. Memory: full talk already; Prior thought is a lie; wipe tiles only

`compact_go_messages` **does not trim talk**. Docstring and body keep the full `go_messages` transcript, prepend board facts, and optionally inject last-3 thoughts at 400 chars (`common.py:269-292`). `go_messages` drops tool rows and tool-call assistants (`187-203`). `test_compact_go_messages_keeps_full_spoken_thread` locks the full letter + trio + pick (`test_execute.py:77-108`). No `MAX_COMPACT_CHARS` / 160 / 240 silent trim exists in product today — **do not bring it back**.

Wipe clears tiles, not talk. Confirm wipe emits an empty diagram and does not rewrite `messages` (`plan.py:189-208`). Client keeps `outgoing` transcript via `withChoiceTranscript` (`App.tsx:525-545`, `sse.ts` `optionChoiceLine`). After wipe, POST still sends the old conversation; only `diagram.items` is empty.

Board is resent compact each LLM call (`finish.py:449-456`, `propose.py:71-73`, `plan.py:72-74` `to_compact`). Keep that.

Do **not** archive raw CoT as chat. Chat bubble is spoken tokens only (`App.tsx:646-654` vs thought `657-662`; e2e `1356` assistant must not contain the thought text).

Native thinking **counts in this call's 128k** (prompt + reasoning + spoken). It does **not** automatically enter the next HTTP call.

Last 3 thoughts × 400 chars as `Prior thought:` (`common.py:286-290`) **only if the client POSTs them**. Today it does not:

```520:536:server/app/graph.py
    return {
        "messages": history,
        ...
        "thoughts": [],
    }
```

`ChatRequest` has no `thoughts` field (`main.py:39-44`). `encodeChatBody` sends `role` + `content` only on messages, plus diagram / choice / options / brief (`sse.ts:792-824`). `streamChat` in `App.tsx:603-612` never includes thoughts. Client `priorThoughts` is React state / `__TINKERBOARD__.thoughts` (`App.tsx:156-183`, `storage.ts:99`) — **not** on `Project` (`storage.ts:55-63`) and **not** in the POST.

`node_transcript` will inject `Prior thought:` from `state["thoughts"]` (`common.py:295-304`), which `_initial_state` just zeroed. Finish/clarify append thoughts **inside this graph run** (`finish.py:482-488`, `clarify.py:63-73`); the next HTTP call drops them.

**Wire POST `thoughts` or drop the claim.** Do not leak CoT into the bubble to fake memory.

No new `thread_id`. No checkpointer.

---

## CONTRACT — speech

One thought channel: provider `reasoning_content` only.

- Drop `Start with <thought>private reasoning</thought>` from `FINISH_PROMPT` and `CLARIFY_PROMPT`.
- `astream_speech`: Thought SSE ← native reasoning; token SSE ← spoken deltas only; never emit tags.
- If `content` still contains `<thought>` tags (model ignores prompt): strip **complete** tags from spoken; never dump incomplete markup as spoken.
- Cumulative provider snapshots must not restart the bubble (`Which` / `Which cloud` / `Which cloud or`).
- Persist the **final** spoken string, not concatenated stutter.
- Empty spoken still errors.
- Missing thought → short fallback note, not crash, not skip speech.

---

## CONTRACT — context

- Keep usage from the actual `ainvoke` / `astream` model message.
- Enable stream usage (`stream_usage` / `include_usage`) so streaming calls return `prompt_tokens`.
- Do not replace the model message with a bare `AIMessage(content=spoken)` until usage is copied onto it.
- Inspector headline: `tokens_in / 128000`. Under it: `tokens_out`, then mix % of **that same LLM payload** (system + board compact + transcript + injected thoughts), not the browser POST body.
- Label **est** only until the first usage chunk.
- Never print `unknown`. Never `OPENCODE_KEY`. No `compact_soon`.
- Context-length and 70s timeout: a **specific** `public_error` line each, not generic `Couldn't reach the agent`, if you can tell them apart.
- **NEVER** `fallback_options` or `fallback_todos` after a context-length / timeout exception. Propose / plan must SSE `error` instead of canned cards / todos.

---

## CONTRACT — drafting

- Propose streams reasoning live (`astream` or `astream_speech`-style `emit_reasoning` deltas). JSON stays off the chat bubble.
- `await_choice` has no LLM. Confirm / Pick a design keep the **previous** thought. **0** new thought SSE this hop.

---

## CONTRACT — memory policy

- Full spoken thread stays (user lines, assistant bubbles, Pick a design listings, `Use option N`).
- Wipe clears tiles, not talk.
- Resend board as `to_compact` each call.
- Drop tool rows (`go_messages`).
- Do **not** archive raw CoT as chat.
- Native thinking counts in **this** call's 128k (prompt + reasoning + spoken). It does **not** automatically enter the next HTTP call.
- Last 3 thoughts × 400 chars as `Prior thought:` only if the client POSTs them. Today `_initial_state` sets `thoughts: []`. Wire POST thoughts **or** drop the claim — do not leak CoT into the bubble to fake it.
- No silent trim of talk (no 160 / 240 / 2000-char `compact_go_messages`). `compact_go_messages` already does not trim talk — keep that.
- No new `thread_id` / checkpointer.

---

## Live gates C1–C6

Walk on Vite `http://127.0.0.1:5173/` with live OpenCode Go `kimi-k2.7-code` (not fake). Isolated `localStorage.clear()`. Health `{ok:true}` before the first send. Generate letter must be **unseen** (not photo-sharing 50k). Inspector open for C2 / C4 / C5. `OPENCODE_KEY` never in HTML, inspector, or POST bodies.

| Gate | Prompt / action | Pass |
|---|---|---|
| **C1** speech | `hello` then `what's the weather` on empty | Spoken LLM sentences (not canned greeting / forecast templates). Thought pane has provider CoT **or** the short fallback note — never empty-crash, never skip speech. Chat bubble has **no** `<thought>` / `</thought>`. Tokens do not restart (`Which` / `Which cloud` / `Which cloud or`). Persisted assistant line is the **final** spoken string, not concatenated stutter. Empty spoken → SSE error. |
| **C2** inspector mix | After C1, open Inspector | Headline `tokens_in / 128000` (number, not `unknown`). Under it `tokens_out`. Then mix % of the **LLM** payload (system + board compact + transcript + injected thoughts), not the raw browser POST. `est` only until the first usage chunk; then drop est. No `unknown`, no `OPENCODE_KEY`, no `Compact soon`, no bytes. |
| **C3** context errors | Timeout / context-length (unit + live if the hop hits 70s or the window) | `public_error` is a **specific** line for timeout vs context-length vs generic reach. Propose does **not** emit 3 canned cards. Plan does **not** emit regex `fallback_todos`. SSE `error` instead. |
| **C4** drafting thought | Unseen specified letter → 3 cards | Chip Drafting → Pick a design. Thought pane **streams** propose reasoning live (not one dump after JSON). Chat bubble has **no** JSON options payload. Exactly 3 cards, 0 items, no 4th card. |
| **C5** await_choice | At Pick a design, do **not** send; then pick **2** / Confirm | While cards are up: previous propose thought still visible; **0** new thought SSE from `await_choice`. Confirm / Pick a design hop does not invent a second CoT for the park node. |
| **C6** memory | Pick a design → Confirm draw → `thanks` → `wipe the board` → Confirm wipe → send a follow-up that names the old design | Full spoken thread still in the next POST (letter, Pick a design listing, `Use option N`, thanks). Wipe: items **0**, messages **kept**. Tool rows absent from the LLM transcript. Chat bubbles are spoken only — no raw CoT. If Prior thought is claimed, the POST body contains `thoughts`; if not wired, inspector/server must **not** pretend the previous CoT is in the next prompt. Native reasoning from the draw hop is **not** automatically in the thanks POST. |

Fail-closed (this walk, not a prior file):

| Fail-closed | Must not |
|---|---|
| XML thought prompt still in FINISH/CLARIFY | `Start with <thought>` in live system prompt |
| Incomplete `<thought>` dumped as spoken | tags in the bubble |
| Inspector mix = POST `debugSlicesFromBody` | headline bytes / History-only POST mix after usage exists |
| Timeout → 3 AWS cards | `fallback_options` after 70s / context-length |
| CoT stuffed into assistant `content` to fake Prior thought | thoughts in the chat bubble |

---

## TDD

Write / adjust failing tests first. `make test` must pass after each implement phase.

| Area | Files |
|---|---|
| Speech | `server/tests/test_finish.py` — provider-only thought SSE; incomplete markup not spoken; cumulative snapshots do not concatenate; persist final spoken; empty spoken errors; missing thought fallback note. `test_llm.py` if prompts / `public_error` change. |
| Context | `test_graph.py` `_debug_payload` mix vs window; usage copied onto the spoken `AIMessage`; est dropped after first usage chunk; never `unknown` / `OPENCODE_KEY` / `compact_soon`. `test_llm.py` `public_error` timeout vs context-length vs generic. |
| Drafting | `test_propose.py` — live reasoning deltas; JSON not tokens; **invert** `test_propose_llm_timeout_falls_back` (`348-365`) and timeout wait (`367-388`): SSE error, **not** 3 `fallback_options`. |
| Plan timeout | `test_plan.py` — invert `test_plan_llm_timeout_uses_fallback` (`263-272`): no `fallback_todos` after timeout / context-length. |
| Memory | `test_execute.py` `test_compact_go_messages_keeps_full_spoken_thread` stays. If POST thoughts are wired, cover encode + `_initial_state`; if dropped, assert `thoughts: []` and no `Prior thought:` on a fresh hop. `test_flow_contract.py` as needed. |
| Inspector copy | `web/e2e/chat.spec.ts` if headline becomes `tokens_in / 128000` (`1294-1367` currently asserts History + `est. tokens\|tokens`). |

---

## Touch list (do not wander)

Product:

- `server/app/nodes/finish.py`
- `server/app/nodes/clarify.py`
- `server/app/nodes/propose.py`
- `server/app/nodes/common.py`
- `server/app/nodes/plan.py`
- `server/app/graph.py`
- `server/app/llm.py`
- `server/app/main.py`
- `server/app/state.py`
- `web/src/App.tsx`
- `web/src/chat/DebugPanel.tsx`
- `web/src/lib/sse.ts`
- `web/src/lib/storage.ts`

Tests:

- `server/tests/test_finish.py`
- `server/tests/test_graph.py`
- `server/tests/test_llm.py`
- `server/tests/test_propose.py`
- `server/tests/test_plan.py`
- `server/tests/test_flow_contract.py`
- `web/e2e/chat.spec.ts` if inspector copy changes

Docs (this phase + later QA/finish):

- `docs/qa-reports/speech-window-brief.md` (this file)
- `docs/qa-reports/speech-window-qa.md`
- `docs/qa-reports/speech-window-finish.md`

---

## As-is (do not regress)

| Already true | Keep |
|---|---|
| Nine named graph nodes, no `create_agent` | `graph.py:78-88`, `307-345`; `test_graph.py:19-40` |
| 3-design gate, no 4th card | propose emits 3 options |
| FossFLOW Isoflow, no Paper.js | `IsoflowBoard.tsx` |
| No login | — |
| `compact_go_messages` does not trim talk | `common.py:269-292`; `test_execute.py:77-108` |
| Tool rows dropped | `go_messages` `187-203` |
| Board compact per call | `to_compact` |
| Wipe tiles, not messages | `plan.py:189-208` |
| `await_choice_node` returns `{}` | `graph.py:252-253` |
| Empty spoken → error | `finish.py:479-481` |
| Missing thought → fallback note, still speaks | `finish.py:265`, `298-299`, `476-478` |
| No `compact_soon`, no bytes in inspector | `test_graph.py:132-182`; e2e `1312-1314` |
| `OPENCODE_KEY` never in browser / POST / inspector | e2e `1314`, `1367` |
| No checkpointer / `thread_id` | `ChatRequest` `main.py:39-44` |
| Temperature 1, OpenCode Go kimi-k2.7-code | `llm.py:21`, `162-163` |
