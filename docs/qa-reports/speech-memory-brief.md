# Speech, memory, wipe cards, inspector — locked brief

Locked spec. **Do not reopen product direction in prose.** This file is the spec.

Date: 2026-08-27  
Phase: **QA**. Walk S1–S9 live. Do not implement features. Evidence: `docs/qa-reports/speech-memory-qa.md` + `docs/qa-reports/speech-memory-qa/`. Obey this file.

App: Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000` (`web/vite.config.ts:16-22`). `GET /api/health` must be `{ok:true}` (`server/app/main.py:52-54`).

LLM: OpenCode Go `kimi-k2.7-code` (`server/app/llm.py:20`, `35-36`), `temperature=1` (`65-76`). `OPENCODE_KEY` never in the browser, POST bodies, or logs (`llm.py:1`, `93-100`, `114-123`, `163-176`, `179-189`). No `TINKERBOARD_LLM=fake` (absent from `server/`). No `create_agent` / `create_react_agent` (`server/tests/test_graph.py:19-40`).

Graph stays the nine named nodes: `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` (`server/app/graph.py:69-79`, `304-342`).

TDD: write or adjust failing tests first. `make test` must pass. Playwright e2e for the inspector and wipe cards if feasible. DeepEval stays constraint-scored for geometry (`Makefile:18-19`); judge is `glm-5.3` temperature 1 (`llm.py:21`, `57-62`, `79-90`; `test_llm.py:51-62`).

---

## Hard rules (do not violate)

- FossFLOW Isoflow only. No Paper.js.
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- Keep the **3-card** architecture gate. **Do not** add a 4th design card.
- `OPENCODE_KEY` stays on the server.
- No LangGraph checkpointer. No `thread_id`. (Neither exists in product today — `server/app/` grep is empty; `ChatRequest` is `messages`/`diagram`/`choice`/`options`/`brief` only, `main.py:39-44`.)
- Compact **BOARD** json via `to_compact` stays. That is tiles, not talk (`server/app/diagram.py:650-673`).
- Generation of thought is mandatory even when the inspector is collapsed.
- Never print `unknown`. Never print `OPENCODE_KEY`.
- Do not call `TaskCompletionMetric`, `evaluate()`, or `evals_iterator` inside live `stream_chat`. Do not require `CONFIDENT_API_KEY` for the sidebar (not in the repo).

---

## Evidence (why this brief exists)

Live speech is canned. Live history is eaten. Wipe and dislike share the same two cards. The inspector is a footer of **bytes**. Graph `astream` has **no** callbacks, so there is no live trace tree.

### 1. Canned chitchat, not LLM speech

`finish_node` short-circuits chitchat and never `astream`s:

```417:431:server/app/nodes/finish.py
    intent_now = str(finished.get("intent") or "").strip().lower()
    if intent_now == "chitchat" or (
        intent_now not in INTENTS and is_non_board_request(user, messages)
    ):
        content = tidy_spoken(
            _chitchat_reply(
                user,
                _item_names(finished),
                str((coerce_brief(finished.get("brief")) or {}).get("title") or ""),
            )
        )
        emit_phase("finish", "Writing a reply")
        if content:
            emit({"event": "token", "text": content})
        return {"messages": [AIMessage(content=content)], "todos": closed}
```

`_chitchat_reply` is the product greeting template:

```267:286:server/app/nodes/finish.py
def _chitchat_reply(
    user: str, names: list[str] | None = None, brief_title: str = ""
) -> str:
    ...
    if lower.startswith("hello") or re.match(r"(?i)^(hi+|hey+)\b", text):
        return "Hello. I can help design or edit the architecture on this board."
    if re.search(r"(?i)\bweather\b", text):
        return "I don't have a forecast — hope it's decent where you are."
    if re.search(r"(?i)game last night", text):
        return "I missed it — hope the right team won."
    if re.search(r"(?i)^\s*thanks\b", text):
        return "You're welcome."
    if re.search(r"(?i)^\s*never mind\b", text):
        return "Okay, cancelled."
    ...
    return "Okay — send another message when you want to change the board."
```

`_fallback` calls that helper for chitchat (`311-326`, `394-395`). Empty-board reject also uses `_fallback` without `astream` (`411-416`). After a live `astream`, finish **swaps** the completion for `_fallback` on empty output / limit talk, awkward-board, off-board names, shrug, missing board names, and Update-path `_ASKS_CHANGE` / `_ALT_TRIO` / missing scale (`511-530`). Clarify is also a template, not a streamed question:

```14:26:server/app/nodes/clarify.py
async def clarify_node(state: BoardState) -> dict:
    emit_phase("clarify", "Asking one question")
    ...
    question = clarify_question(brief)
    return {"clarify": question, ...}
```

```941:946:server/app/nodes/common.py
def clarify_question(brief: str) -> str:
    if not infer_placement(brief or ""):
        return (
            "Which cloud should this run on — AWS, GCP, Azure, on-prem, or no preference?"
        )
    return "About how many users or requests should this support?"
```

`finish_node` then emits that string as tokens and returns — no `astream` (`407-410`).

Timeout / 503: `finish` timeout fills `_fallback` (`420-449:server/tests/test_finish.py` locks CloudFront fallback copy; `507-514:server/app/nodes/finish.py`). Missing key is HTTP 503 (`main.py:72-73`). Graph exceptions yield SSE `error` (`graph.py:595-600`). There is **no** empty-spoken-on-timeout path today.

There is **no** `thought` SSE event and **no** `trace` SSE event. `_custom_event` handles `phase` / `choices` / `brief` / `token` / `tool` / `diagram` / `todos` / `rationale` / `debug` (`graph.py:397-435`). Client `ChatEvent` matches that set (`web/src/lib/sse.ts:12-31`). `turn_rationale` is a user-facing why that **strips** the word thought (`finish.py:92-116`). Prefer provider `reasoning` / `reasoning_content` if present; else require `<thought>...</thought>` then spoken. Missing thought ⇒ error, not silent skip.

### 2. Plan: empty chitchat, surgical regex-first, update with no todos executes

Chitchat / non-board still returns empty todos (keep that). Phase is `Writing a reply`:

```159:164:server/app/nodes/plan.py
    if intent == "chitchat" or (
        intent not in INTENTS and is_non_board_request(user, messages)
    ):
        emit_phase("plan", "Writing a reply")
        emit_todos([])
        return _empty_plan()
```

Open plan-gate + chitchat / never mind also empties without Confirm (`143-149`, `125-142`). Tests lock never-mind cancel (`test_plan.py:973-985`).

Surgical skips the planner LLM and uses `fallback_todos` first:

```249:252:server/app/nodes/plan.py
    if intent == "surgical" or is_surgical_request(user):
        todos = fallback_todos(user)
        if todos:
            return _mutating_plan(todos)
```

`fallback_todos` is regex (`common.py:2799-2812`). LLM plan only runs after that path misses (`263-289`); regex `fallback_todos` is the **else** when the call fails or returns nothing (`283-289`). Contract inverts surgical: LLM first, regex only on failure.

`after_plan` sends filled + `intent=update` (or keep-surgical `choice==1`) to **execute** even with no open todos:

```220:237:server/app/graph.py
def after_plan(state: BoardState) -> Literal["execute", "finish", "await_choice", "propose"]:
    if _awaiting_choice(state):
        return "await_choice"
    if open_todos(list(state.get("todos") or [])):
        ...
    ...
    if filled and (
        intent == "update"
        or (state.get("choice") == 1 and not state.get("replace_approved"))
    ):
        return "execute"
    return "finish"
```

`test_update_keep_executes_without_new_trio` locks that (`test_flow_contract.py:187-197`). Contract: filled + `intent=update` with **no** open todos → `finish`, not `execute`. Empty chitchat already hits `finish` (`test_plan.py:960-970`).

### 3. Explicit wipe is Keep vs Replace

Dislike / cheaper / none-of-these on a filled board and **explicit wipe** share `replace_approval_options`:

```1800:1835:server/app/nodes/common.py
def replace_approval_options(...) -> list[ChoiceOption]:
    ...
    return [
        {"id": "keep-surgical", "key": 1, "title": "Update this board", ...},
        {"id": "replace-board", "key": 2, "title": "Replace with a new design", ...},
    ]
```

`_REPLACE_ASK` treats wipe / clear / start over / from scratch / replace the architecture as the same gate (`600-607`). `user_asked_replace` is that regex (`741-743`). `_REPLACE_TITLES` even lists `"clear the board"` (`642-650`). `needs_replace_approval` is true for `user_asked_replace` **or** reject-or-another **or** `intent=="replace"` (`1046-1072`). Classify prompt maps wipe onto `replace` (`intent.py:63`, `79`).

Plan then emits **Keep this board or replace it?** (`plan.py:208-218`). E2e asserts those titles (`web/e2e/chat.spec.ts:1049-1120`). Goldens `wipe-helsinki` and `conv-wipe-then-replace` expect Update vs Replace (`live_break_goldens.py:104-107`, `379-388`, `742-754`).

That is the bug for explicit wipe. Ambiguous dislike on a **filled** board stays Update vs Replace. Explicit wipe must not.

### 4. Transcript trim: 160 / 240 / 2000

```181:184:server/app/nodes/common.py
MAX_COMPACT_CHARS = 2000
_TRIO_HEAD = re.compile(...)
_OLDER_USER_CHARS = 160
_OLDER_ASSISTANT_CHARS = 240
```

`compact_go_messages` truncates older user/assistant turns, summarizes trios, injects `compact_turn_facts`, then pops older rows until `MAX_COMPACT_CHARS` (`247-308`). `node_transcript` **is** that trim (`311-319`). Plan / execute / finish all call it (`plan.py:234`, `272`; `execute.py:321`; `finish.py:491`). `test_compact_go_messages_shortens_trio_transcript` asserts `older_len <= MAX_COMPACT_CHARS` (`test_execute.py:78-107`).

The client already appends the spoken thread, including card picks:

```511:516:web/src/App.tsx
    const outgoing = trimmed
      ? withChoiceTranscript(project.messages, liveChoices, { text: trimmed })
      : withChoiceTranscript(project.messages, liveChoices, {
          choice: opts.choice,
          title: picked?.title,
        })
```

```575:601:web/src/lib/sse.ts
export function withChoiceTranscript(...)
```

Keep that. Confirm wipe / No must become a user line the same way (`optionChoiceLine` already writes `Use option {n}: {title}`, `sse.ts:570-573`). After a wipe, `messages` still contain the old conversation; only `diagram.items` is empty.

### 5. Inspector is a footer of bytes + compact_soon

```82:129:server/app/graph.py
_COMPACT_SOON_BYTES = 8192

def _debug_payload(..., history_bytes, diagram_bytes, brief_bytes, options_bytes, usage):
    ...
        slices[name] = {"bytes": size}
    ...
        if isinstance(history, int) and (
            history >= _COMPACT_SOON_BYTES or (total > 0 and history / total >= 0.5)
        ):
            payload["compact_soon"] = True
```

Sizes come from `prompt_bytes` / `payload_bytes` (UTF-8 JSON **bytes**, not tokens) (`llm.py:163-176`; `graph.py:541-553`). Mix % is `bytes / sum`. `test_debug_payload_omits_unknown_and_sends_slices` asserts `compact_soon` at 4000/2000/1000 (`test_graph.py:132-157`). Client also synthesizes `compact_soon` from the POST body (`sse.ts:698-701`).

UI: chat left, canvas center — no right column (`App.tsx:945-976`; `app.css:234-252`). Footer **Observability** toggles `DebugPanel` (`ChatPanel.tsx:661-680`). Panel prints `{bytes} B ({percent}%)` and `Compact soon` (`DebugPanel.tsx:11-35`). Client types `DebugSlice.bytes` (`sse.ts:37-56`). `contextPercent` pretends a 128k token window via `promptBytes / (128000 * 4)` (`sse.ts:35-37`, `304-313`). Thought is not a slice. Trace is not a pane.

### 6. `astream` has no callbacks — no live LangGraph tree

Live stream attaches **no** LangChain/DeepEval callbacks:

```555:563:server/app/graph.py
        stream = graph.astream(
            _initial_state(messages, session.model, choice, options, brief, intent),
            config={
                "recursion_limit": RECURSION_LIMIT,
                "configurable": {"board": session},
            },
            stream_mode=["updates", "custom"],
            version="v1",
        )
```

`config` has `recursion_limit` and `configurable.board` only. No `callbacks` key. The updates loop already walks node names but binds them unused (`576: for _node_name, payload in data.items()`). DeepEval is an **eval extra**, not a runtime dep (`server/pyproject.toml:5-16`). `CONFIDENT_API_KEY` is not in the repo. The agent eval suite dump-replays JSON and **does not** attach a handler:

```169:185:server/tests/evals/test_tinkerboard_agent.py
    _trace_dict = replay_trace(...)
    ...
    # Dump replay has no DeepEval trace tree; StepEfficiency/TaskCompletion
    # score 0. Tone GEval lives on conversation JUDGE_IDS. Flow is flow_asserts.
```

`replay_trace` is a handmade dict (`metrics.py:39-73`), not a CallbackHandler tree. `TaskCompletionMetric` is constructed in `single_turn_metrics` (`metrics.py:113-117`) and never fed a live trajectory.

---

## CONTRACT — routing

Keep these six gates. Do not invent a seventh.

**1) Selection gate (exactly 3 architecture cards)** only when a design must be picked:

- specified empty-board letter
- `you_pick` on empty
- approved redesign after wipe
- none-of-these while cards are up

Not for wipe. Not for chitchat. Not for surgical Confirm.

**2) Approval gate (Confirm the patch)** only for mutating surgical / declutter / update todos the user has not confirmed. One **Confirm** card (`plan_approval_options`, `common.py:1755-1782`). Composer stays enabled. `never mind` cancels (`plan.py:143-149`, `test_plan.py:973-985`).

**3) Ambiguous dislike on a filled board** (`don't like this` / `none of these` / `cheaper` / suggest another) → **Keep vs Replace**. Unchanged.

- Titles: **Update this board** / **Replace with a new design**
- Ids stay `keep-surgical` / `replace-board` (`common.py:1817-1834`)
- Phase: **Keep this board or replace it?**
- Board unchanged until they pick. Replace then propose 3; wipe only after a later design is approved.

**4) EXPLICIT WIPE** (`wipe the board`, `clear the board`, `start over`, `from scratch`, `replace the architecture`) → **Confirm wipe / No**. NEVER Update this board. NEVER Clear the board as a card. NEVER Keep vs Replace.

| Key | Id | Title |
|---|---|---|
| 1 | `confirm-wipe` | Confirm wipe |
| 2 | `keep-board` | No |

- **Confirm wipe**: wipe items this turn. Wipe-only → `finish` LLM on the empty board. Wipe+redesign → propose 3 after wipe / `replace_approved`.
- **No**: board unchanged, `finish` LLM (kept it). Not an update-todo plan.

Today `_REPLACE_ASK` + `replace_approval_options` send all of these through Update vs Replace. That routing is the change. Confirm wipe / No must become a user line via `withChoiceTranscript`.

**5) Everything else** (chitchat, thanks, weather, lunch, never mind, who-are-you, post-draw narration, clarify) → LLM speech. No cards.

**6) Open cards + weather / thanks**: answer via LLM. Do not confirm option 1. Do not wipe. `never mind` cancels the gate (already true at plan-gate).

`intent.py` only if wipe vs chitchat labels must split: classify today puts wipe on `replace` (`intent.py:63`). Explicit wipe must not open Update vs Replace.

---

## CONTRACT — speech (no canned product replies)

Delete `_chitchat_reply` and every `finish.py` early return that emits it (`267-286`, `324-326`, `394-395`, `418-431`).

Delete `finish.py` swaps of live completions for `_fallback` (`511-530`): awkward board (`_AWKWARD_BOARD` `61-63`), shrug (`_SHRUG` `64-66`), off-board (`_OFF_BOARD` `76-81`, `_claims_off_board` `297-308`), `_ASKS_CHANGE` (`67-74`), reject empty-board template (`349`). Timeout / 503 must not fall through to the greeting template.

`clarify_question` templates go (`common.py:941-946`). `clarify_node` streams LLM **one** question + thought, then `finish` does not re-ask from a canned string (`clarify.py:14-26`; `finish.py:407-410`).

`plan.py` chitchat / non-board still returns empty todos (no Confirm) (`159-164`). `after_plan` → `finish`, and **finish MUST `astream`**.

Surgical plan: planner LLM first (`plan.py:263-280` path); regex `fallback_todos` only if that call fails (`283-289`); then approval if todos exist (`_mutating_plan` `81-94`). Do not keep `249-252` as the happy path.

`after_plan`: filled + `intent=update` with **no** open todos → `finish`, not `execute`. Change `graph.py:231-237`. Keep execute when todos are open and approved.

On timeout / 503: SSE `error`, empty spoken. No greeting template. (`main.py:72-73`, `98-101`; `graph.py:595-600`; stop using `_fallback` in `finish.py:507-514` for this.)

**Mandatory thought on every LLM speech turn** (`finish` + `clarify`). SSE event `thought`. Chat bubble is spoken tokens only (`ChatPanel.tsx:611-612`). Empty thought is a test failure, not a skip.

Prefer provider `reasoning` / `reasoning_content` if present; else require `<thought>...</thought>` then spoken. Missing thought ⇒ error, not silent skip. Last 3 thought summaries may ride as system facts. Do not dump raw CoT into chat bubbles.

---

## CONTRACT — conversation memory

Client already appends messages (`App.tsx:511-516` `withChoiceTranscript`). Keep that. Confirm wipe / No must become a user line (`sse.ts:575-601` already writes `Use option {n}: {title}`).

Stop `compact_go_messages` 160 / 240 / `MAX_COMPACT_CHARS=2000` trim (`common.py:181-184`, `247-308`). `node_transcript` sends the **full spoken thread** to finish / plan / execute (`311-319` must stop wrapping the trim).

Keep compact BOARD json (`to_compact`, `diagram.py:650`). That is tiles, not talk. Plan / execute / finish already send `Board: {compact}` (`plan.py:64-66`, `finish.py:471-475`, `execute.py:273-277`).

No LangGraph checkpointer required. No `thread_id`. Memory is the appended transcript the server must stop eating.

Last 3 thought summaries may ride as system facts. Do not dump raw CoT into chat bubbles.

After wipe, messages still contain the old conversation; only `diagram.items` is empty.

No `compact_soon`. No 8KB or 50% history alarm (`graph.py:82`, `117-121`; `sse.ts:37`, `373-375`, `698-701`; `DebugPanel.tsx:24-35`).

---

## CONTRACT — inspector

Replace footer Observability / `DebugPanel` with a collapsible **RIGHT** inspector column: chat left, canvas center, inspector right (`App.tsx:945-976` workspace is chat + canvas only; `ChatPanel.tsx:661-680` footer Observability; `app.css:234-252`, `754-805`).

Three panes, **all populated**:

1. **Context** — token mix % for history / diagram / brief / options / thought. TOKENS not bytes. Mix % = `slice_tokens / sum`. Window = `prompt_tokens / 128000` once usage exists (`sse.ts:36` `CONTEXT_WINDOW_TOKENS = 128_000`); until then `ceil(utf8_chars / 4)` labeled **est**. Show `tokens_in` / `tokens_out` from API (`_debug_payload` already emits ints only, `graph.py:122-128`; `read_usage` still returns `"unknown"` internally, `llm.py:126-160` — never print that string). Never `unknown`. Never `OPENCODE_KEY`. No `compact_soon`.
2. **Thought** — SCROLLABLE live CoT for the current turn + prior turns newest-first. Chat bubble stays spoken-only. Thought is mandatory even if the inspector is collapsed (`debugOpen` default false, `storage.ts:126`; `ChatPanel.tsx:376`).
3. **Trace** — live LangGraph tree. SSE event `trace` `{name, type, parent, status, started, ended}` for graph nodes, nested llm, nested tool. No secrets.

Generation of thought is mandatory even when the inspector is collapsed.

---

## CONTRACT — DeepEval (trace live, metrics in evals only)

### How `CallbackHandler` attaches to `astream`

DeepEval LangGraph docs pass the handler on the same `config` LangGraph already forwards to nested LLM/tool calls:

```python
from deepeval.integrations.langchain import CallbackHandler
from deepeval.metrics import TaskCompletionMetric

graph.invoke(
    {"messages": [{"role": "user", "content": golden.input}]},
    config={"callbacks": [CallbackHandler()]},
)
```

Live product (`stream_chat`, `graph.py:515-563`) should do the same on `astream`, **metrics empty**:

```python
# TRACE ONLY. Do not evaluate in the request path.
handler = CallbackHandler(metrics=None)  # or metrics=[]
config = {
    "recursion_limit": RECURSION_LIMIT,
    "configurable": {"board": session},
    "callbacks": [handler],
}
stream = graph.astream(state, config=config, stream_mode=["updates", "custom"], version="v1")
```

Translate handler spans (and/or `mode == "updates"` node names at `graph.py:576`) into SSE `trace` events. Do **not** call `TaskCompletionMetric()`, `evaluate()`, or `evals_iterator` inside `stream_chat`. Do **not** require `CONFIDENT_API_KEY` for the sidebar.

`deepeval` is optional at runtime: `try`-import `CallbackHandler`. If missing, still emit a **flat** trace from `astream` updates (`for _node_name, payload in data.items()` is already the node list) so the inspector is not empty. Prefer adding `deepeval` to server **runtime** deps (`pyproject.toml:5-12`) if the import is clean; else keep the eval extra (`16`) and degrade.

### Why `TaskCompletionMetric` stays in `tests/evals`

`TaskCompletionMetric` scores a **real trajectory** (graph node → nested llm → nested tool). Dump replay has none — that is why `test_tinkerboard_agent.py:183-185` already refuses to run it on `replay_trace`.

Keep the split:

| Path | Handler | Metrics |
|---|---|---|
| Live `/api/chat/stream` | `CallbackHandler(metrics=None)` or empty; or flat updates fallback | **None.** Trace SSE only. |
| `tests/evals` | `CallbackHandler()` on `graph.invoke` / `ainvoke` (or a `stream_chat` test double) | `evals_iterator(metrics=[TaskCompletionMetric()])` **or** `assert_test(golden=..., metrics=[TaskCompletionMetric()])` as the LangGraph docs show. Judge `glm-5.3` temperature 1. |
| `make eval` / `eval_scorer` | none | Geometry constraints. Not TaskCompletion. |
| Frozen dump JSON | none | `flow_asserts` only. **Do not** run TaskCompletion on dump replay with no trace tree. |

`make test` ignores `tests/evals/` (`pyproject.toml:24`). `make eval-deepeval` stays the DeepEval CLI (`Makefile:24-25`).

---

## TDD

Write / adjust failing tests first. `make test` must pass.

| Area | Files |
|---|---|
| Speech | `server/tests/test_finish.py`, `test_plan.py`, `test_llm.py` |
| Routing / wipe | `test_intent.py` (only if wipe vs chitchat labels split), `test_flow_contract.py`, `test_graph.py` |
| Memory | `test_execute.py` (`test_compact_go_messages_shortens_trio_transcript` must stop requiring 2000-char trim) |
| Inspector | `test_graph.py` `test_debug_payload_omits_unknown_and_sends_slices` — tokens not bytes, no `compact_soon`; live `astream` config carries callbacks or a flat-trace fallback |
| UI | `web/e2e/chat.spec.ts` — inspector column + Confirm wipe / No cards. Current wipe test (`1049-1120`) and Observability footer (`1293-1314`) assert the old UI. |

DeepEval:

- `server/tests/evals/flow_asserts.py` (`99-104` still accepts Update vs Replace titles)
- `live_break_goldens.py` wipe rows (`wipe-helsinki` `379-388`, `conv-wipe-then-replace` `742-754`) → Confirm wipe / No, **not** Update vs Replace
- conversation dataset `.dataset.conversation.json`
- `test_chitchat_game_glm_judge` must **not** require canned I-missed-it (`test_tinkerboard_conversation.py:122-143` currently goldens `"No, I missed it — hopefully the right team won!"`)
- `test_tinkerboard_agent.py` must attach a live CallbackHandler trajectory; stop treating `replay_trace` as TaskCompletion input (`169-185`)
- Judge stays `glm-5.3` temperature 1
- `make eval` stays constraint-scored; do **not** GEval spoken onto the wrong turn (`metrics.py:130-169`)

---

## Touch list (do not wander)

Product:

- `server/app/nodes/finish.py`
- `server/app/nodes/plan.py`
- `server/app/nodes/clarify.py`
- `server/app/nodes/common.py`
- `server/app/graph.py`
- `server/app/llm.py`
- `server/app/main.py`
- `server/pyproject.toml` **only if** `CallbackHandler` must be a runtime extra/dep
- `server/app/intent.py` **only if** wipe / chitchat routing needs it
- `web/src/App.tsx`
- `web/src/chat/ChatPanel.tsx`
- `web/src/chat/DebugPanel.tsx` (replace / repurpose as Inspector)
- `web/src/lib/sse.ts`
- `web/src/lib/storage.ts`
- `web/src/styles/app.css`
- `web/e2e/chat.spec.ts`

Tests:

- `server/tests/test_finish.py`
- `server/tests/test_plan.py`
- `server/tests/test_intent.py`
- `server/tests/test_flow_contract.py`
- `server/tests/test_graph.py`
- `server/tests/test_llm.py`
- `server/tests/evals/flow_asserts.py`
- `server/tests/evals/live_break_goldens.py`
- `server/tests/evals/test_tinkerboard_agent.py`
- `server/tests/evals/test_tinkerboard_conversation.py`
- `server/tests/evals/.dataset.conversation.json`
- `server/tests/evals/metrics.py`

Docs (sync if they assert the old behavior):

- this file; `speech-memory-qa.md`; `speech-memory-finish.md` (later phases)
- `docs/qa-reports/conversation.md` (wipe → keep/replace cards, `40`, `69-70`)
- `docs/qa-reports/intent-brief.md` (wipe as `replace`, filled wipe → Update vs Replace, `152-156`)
- `docs/qa-reports/deepeval.md` (wipe + Update vs Replace, `80-81`)
- `docs/qa-reports/trust-verify.md` (Observability bytes + compact-soon, `74-85`)

---

## As-is (do not regress)

| Already true | Keep |
|---|---|
| 3-design on empty specified letter / you_pick | keys `1`/`2`/`3`, chip **Pick a design** |
| Vague empty architecture | clarify 0–1, not three cards |
| None of these at 3-cards | new trio, board still empty |
| Ambiguous dislike on **filled** board | Update this board / Replace with a new design |
| Surgical / declutter Confirm | one Confirm; board frozen until agree |
| `never mind` at preview | cancel, 0 cards, finish |
| Open cards + weather/thanks | must not auto-confirm option 1 (plan already skips preview for chitchat `143-149`) |
| `to_compact` board json | tiles only |
| Client `withChoiceTranscript` | keep appending |
| Isoflow, no login, no 4th design card | unchanged |
| `tokens_in` / `tokens_out` ints only, never `unknown` in the payload | `_debug_payload` `122-128` |
| `OPENCODE_KEY` redacted in logs | `llm.py:93-100`, `114-123` |
| Nine named StateGraph nodes | `GRAPH_NODES` `69-79`; `test_graph.py:8-18`, `22-24` |
| `make test` does not load `tests/evals` | `pyproject.toml:24` |

---

## Fail-closed

A chitchat turn that prints `_chitchat_reply` text is a fail. A wipe that shows **Update this board** is a fail. A wipe that shows **Clear the board** as a card is a fail. A finish speech with empty thought is a fail. A debug payload with `bytes` or `compact_soon` is a fail. An inspector with an empty Trace pane on a live turn is a fail. `TaskCompletionMetric` / `evaluate()` / `evals_iterator` inside `stream_chat` is a fail. TaskCompletion on dump replay with no trace tree is a fail. A 4th design card is a fail. `OPENCODE_KEY` in the inspector or SSE is a fail.
