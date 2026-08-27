# ReACT StateGraph plan (survey)

Date: 2026-08-23  
Scope: read-only. No product code changed this phase.  
Target harness: `langgraph.graph.StateGraph` — **not** `langchain.agents.create_agent` / `create_react_agent`.

Cycle (locked):

```
START → plan → execute → observe
  if cycle == 0 and (open todos or observe issues) → replan → execute → observe → qa → finish → END
  else (all todos done or cycle == 1) → qa → finish → END
```

Caps: `max_cycles=2`, execute wave ≤ 12 tool calls, todos ≤ 12, `recursion_limit=40`.  
LLM: OpenCode Go, `OPENCODE_KEY` / `OPENCODE_API_KEY`, `https://opencode.ai/zen/go/v1`, `kimi-k2.7-code` unless `OPENCODE_MODEL`. Never mock chat UI.

---

## 1. What exists

The product is already a local Isoflow board + FastAPI chat. The **agent harness is the banned wrapper**. Diagram ops, Isoflow canvas, Codex-quiet chrome, and OpenCode Go wiring are useful and should stay.

### 1.1 Tree (`server/app`)

| File | Role | Verdict |
|---|---|---|
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/__init__.py` | Package marker | keep |
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/main.py` | FastAPI, dotenv, `/api/health`, `/api/chat/stream` SSE envelope | keep envelope; add `phase` passthrough |
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/llm.py` | `ChatOpenAI` → OpenCode Go; `get_api_key`; `public_error` | keep as-is |
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/diagram.py` | Pure Isoflow: compact expand, add/move/update/remove/connect/disconnect/replace | **keep**. Do not rewrite |
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/icons.py` | Catalog + `search_icons` / `resolve_icon` | keep |
| `/Users/cutedandelion/Documents/ChatGPT/TinkerBoard/server/app/agent.py` | Tools **and** `create_agent` graph + `stream_chat` | **replace harness**; keep tool bodies |

**Missing vs plan layout:** no `graph.py`, no `nodes/` (`plan` / `execute` / `observe` / `replan` / `qa` / `finish`), no first-class todos, no observe validators.

`langgraph>=1.0` is already in `server/pyproject.toml` (lock: langgraph 1.2.11). `StateGraph` is unused.

### 1.2 `create_agent` (must go)

Only hit in the repo:

```13:18:server/app/agent.py
from langchain.agents import AgentState, create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain.messages import AIMessage, ToolMessage
from langchain.tools import ToolRuntime, tool
from langgraph.errors import GraphRecursionError
from langgraph.types import Command
```

```266:276:server/app/agent.py
def get_agent():
    global _agent
    if _agent is None:
        _agent = create_agent(
            make_chat_model(),
            tools=TOOLS,
            system_prompt=SYSTEM_PROMPT,
            state_schema=BoardState,
            middleware=[GoEmptyAssistantMiddleware()],
        )
    return _agent
```

No `create_react_agent`. No `langgraph.graph.StateGraph`.

`create_agent` hides the tool loop. That is why we cannot stream `phase`, cannot replan from the board, and cannot insert architecture QA as a node.

### 1.3 Current graph (implicit)

`BoardState` is `AgentState` plus `diagram` only:

```47:48:server/app/agent.py
class BoardState(AgentState):
    diagram: dict[str, Any]
```

Absent vs required `BoardState`: `todos`, `observation`, `qa`, `cycle`, `tool_calls_this_wave`.

`get_agent().astream(..., stream_mode=["messages", "updates", "custom"], recursion_limit=25)`.

Caps today: **`RECURSION_LIMIT = 25` only**. No `max_cycles`, no 12-tool wave cap, no 12-todo cap. Live QA (`docs/qa-reports/latest.md`) shows the hidden loop: `search_icons` ×3 + three `add_item`, then SSE `error`, **0 connectors**, empty spoken reply.

### 1.4 Tools (keep, rebind onto execute only)

Nine `@tool` functions in `agent.py`, same names the plan requires:

`search_icons`, `add_item`, `move_item`, `update_item`, `remove_item`, `connect`, `disconnect`, `replace_diagram`, `get_diagram`

They mutate a request-scoped `BoardSession` (`ContextVar` + `runtime.config["configurable"]["board"]`) and return `Command(update={messages, diagram})`. Custom `stream_writer` emits `{event: tool|diagram}`.

`diagram.py` is the source of truth for mutations. Tests in `server/tests/test_diagram.py` call those functions directly (no LLM). Keep that.

`server/tests/test_agent_tools.py` invokes `add_item.func` with `langgraph.prebuilt.tool_node.ToolRuntime`. That stays valid if tools still accept `ToolRuntime` and return `Command`.

### 1.5 SSE today vs required

`main.py` already wraps whatever `stream_chat` yields:

```61:68:server/app/main.py
    async def events() -> AsyncIterator[str]:
        sent_done = False
        try:
            async for event, data in stream_chat(body.messages, body.diagram):
                if await request.is_disconnected():
                    return
                yield _sse(event, data)
            yield _sse("done", {})
```

`stream_chat` yields `token` | `tool` | `diagram` | `error`. **Never `phase`.** FastAPI then always sends `done`.

Client (`web/src/lib/sse.ts` `ChatEvent`) types the same five events. `ChatPanel` Working label is hardcoded `"Working"` — it does not track Planning / Working / Checking.

### 1.6 UI / canvas to keep

Do not replace these for the ReACT cut:

- `web/src/canvas/IsoflowBoard.tsx` — FossFLOW `<Isoflow />`, no Paper.js of ours
- `web/src/styles/tokens.css`, `app.css`, collapsible left chat, top project selector
- `web/src/lib/storage.ts`, `web/src/projects/ProjectSelector.tsx`
- Freeze `EXPLORABLE_READONLY` while running (in `App.tsx`)
- `window.__TINKERBOARD__` test hook
- Codex-quiet aggregation of `tool` into activity (not chips)

Small UI follow-on (not this survey’s edit, but required before chat QA): consume `phase` so the one Working row reads Planning / Working / Checking; expanded activity lists **todo titles + status**, not JSON.

### 1.7 LLM factory (keep)

```32:43:server/app/llm.py
def make_chat_model() -> ChatOpenAI:
    key = get_api_key()
    if not key:
        raise RuntimeError(MISSING_KEY_ERROR)
    return ChatOpenAI(
        api_key=key,
        base_url=OPENCODE_BASE_URL,
        model=model_name(),
        streaming=True,
        temperature=1,
    )
```

Missing key: `/api/chat/stream` → 503 `"The server has no OPENCODE_KEY."`; health still 200 (`test_health.py`). Keep.

OpenCode Go rejects empty assistant `content` even with tool calls. Today `GoEmptyAssistantMiddleware` (`AgentMiddleware`) fills `" "`. That middleware is `create_agent`-only — **port the fill** onto every model call (plan / execute / replan / qa / finish). Client already drops empty assistant rows in history (`_history` + `App.tsx` filter).

### 1.8 Tests today

| Test | What it covers | After ReACT |
|---|---|---|
| `tests/test_diagram.py` | compact, add/move/connect/remove, unique names, icon fallback | keep |
| `tests/test_agent_tools.py` | one tool mutates request-scoped board | keep if tools stay `Command` |
| `tests/test_health.py` | health + missing key 503 | keep |
| observe validators | **missing** | add, no LLM |
| graph-shape | **missing** | compiled node names include `plan`, `execute`, `observe`, `replan`, `qa`, `finish` |
| Fake chat UI / stub LLM | none (good) | still none |

`scripts/qa_live.py` hits real `/api/chat/stream` and asserts a mutating tool + `done` and no `error`. Keep as live hammer; expect `phase` events too after the cut.

---

## 2. What must change for StateGraph

Replace the hidden `create_agent` loop with an explicit graph. Keep `diagram.py` / Isoflow / SSE envelope / Go factory.

### 2.1 New / rewritten server files

```
server/app/
  llm.py          # unchanged
  diagram.py      # unchanged (plus optional observe helpers — see 2.5)
  icons.py        # unchanged
  tools.py        # MOVE the nine @tool fns + TOOLS from agent.py
  state.py        # BoardState, Todo (or live in graph.py)
  graph.py        # StateGraph compile — the harness
  nodes/
    plan.py
    execute.py    # only node that binds tools
    observe.py    # validators, no tools
    replan.py     # cycle += 1, no tools
    qa.py         # architecture critic, no tools
    finish.py     # one spoken reply, no tools
  stream.py       # stream_chat SSE adapter (or keep name in agent.py)
  main.py         # import stream_chat from the new module
```

`agent.py` may become a thin re-export so `main.py` / tests do not churn, then delete `create_agent`.

Ban list in the new harness file:

- `from langchain.agents import create_agent`
- `from langgraph.prebuilt import create_react_agent`
- `create_agent(` / `create_react_agent(`

Required import shape:

```python
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode  # execute subgraph only
```

### 2.2 State

```python
class Todo(TypedDict):
    id: str
    title: str
    status: Literal["pending", "in_progress", "done", "failed"]

class BoardState(TypedDict):
    messages: Annotated[list, add_messages]
    diagram: dict
    todos: list[Todo]
    observation: str
    qa: dict            # {ok: bool, issues: list[str]}
    cycle: int          # 0, then 1 after replan
    tool_calls_this_wave: int
```

Do **not** subclass `langchain.agents.AgentState`. Diagram in state is the snapshot the client sent, then tool results. Prefer `state["diagram"]` as source of truth; keep `BoardSession` only if `ToolRuntime` still needs a mutable board, and always write the same model back into state.

### 2.3 Nodes

| Node | Tools? | Writes | SSE `phase` |
|---|---|---|---|
| **plan** | no | `todos` (≤ 12). Empty board → architecture todos. Existing board → surgical todos | `plan` |
| **execute** | **yes** | Mutate `diagram` via tools; `tool_calls_this_wave`; todo `in_progress`/`done`/`failed` | `execute` |
| **observe** | no | Validators on the **actual** diagram; mark todos; `observation` gloss | `observe` |
| **replan** | no | Repair leftover todos (do not wipe `done`); append; still ≤ 12 incomplete; `cycle += 1` | `replan` |
| **qa** | no | `{ok, issues}` vs the user request (LLM critic, **no tools**) | `qa` |
| **finish** | no | One spoken assistant reply (stream `token`) | `finish` |

Routing after **observe**:

- `cycle == 0` and (any todo not `done`, or observation issues) → **replan**
- else → **qa** → **finish** → END
- After second observe (`cycle == 1`) always **qa** → **finish** (max two execute waves)

When a cap hits: jump to **observe** if there is a diagram, then **finish** with a short “stopped after N steps” line. Do not hang on Working.

### 2.4 Execute = tools only (inner loop)

Outer graph node `execute` is the **only** place a model is `bind_tools(TOOLS)`.

Inner loop (subgraph or while-loop inside the node — subgraph preferred so ToolNode is real LangGraph, not a hand-rolled executor):

```
execute_model → (tool_calls and count < 12) → ToolNode → execute_model
              → (no tool_calls or count >= 12 or no pending todos) → return to outer observe
```

Rules:

- Increment `tool_calls_this_wave` per successful tool invocation (reset to 0 at the start of each execute wave).
- Mark the current todo `in_progress` while its tools run; `done`/`failed` when that step’s tools return (observe may override from the board).
- Stream `tool` + `diagram` as they land (reuse today’s `_emit` / custom writer).
- Plan / observe / replan / qa / finish models: **plain `make_chat_model()`**, no `bind_tools`.

Empty-assistant fill: apply `_fill_empty_assistant` to messages before every `ainvoke` / `astream` (replace `GoEmptyAssistantMiddleware`).

### 2.5 Observe validators (pytest, no LLM)

Pure functions over `diagram` + `todos` + last user text. Suggested checks (match live failures):

1. **Broken connector** — anchor item ids that are not in `items`.
2. **Duplicate name** — two items with the same `name`.
3. **Missing icon** — item icon not in catalog and not fallback `server`.
4. **Orphan / unconnected generate** — user asked for connections (or todos titled `Connect …`) and `views[0].connectors` is empty while ≥ 2 items exist.
5. **Unknown item named in a todo** — `Add Redis` done in todos but no item named Redis.

`observe` sets leftover todos to `failed` or leaves `pending` for replan; writes a short `observation` string. **No tools. No mocked chat UI.**

New test file e.g. `server/tests/test_observe.py` — construct models with `diagram.add_item` / `connect`, call `observe` / validators directly.

Graph-shape test (no LLM):

```python
assert set(compile_graph().nodes) >= {"plan", "execute", "observe", "replan", "qa", "finish"}
```

### 2.6 SSE

`stream_chat` must yield, in order of appearance:

| Event | Payload | Who |
|---|---|---|
| `phase` | `{ "phase": "plan"\|"execute"\|"observe"\|"replan"\|"qa"\|"finish" }` | each node entry |
| `token` | `{ "text": "..." }` | finish (and plan/qa only if we ever stream those — product: spoken reply is **finish**) |
| `tool` | `{ "name", "summary" }` | execute / ToolNode |
| `diagram` | Isoflow model via `client_diagram` | after each successful mutating tool |
| `error` | `{ "message" }` | caps / exceptions (`public_error`) |
| `done` | `{}` | FastAPI after the iterator (already) |

Do not stream todo JSON or tool JSON into `token`. Optional later: a quiet `todos` custom event for the expanded Working row; until then the UI can list `tool` summaries plus whatever we add as `summary` lines like `plan · Add Redis at 6,0`.

Chat UI mapping (follow-on, same slice as SSE):

| `phase` | Working label |
|---|---|
| `plan`, `replan` | Planning |
| `execute` | Working |
| `observe`, `qa` | Checking |
| after `done` | Done |

Keep Codex-quiet: one row, activity collapsed, no chip stacks.

### 2.7 `stream_chat` / FastAPI

Keep signature `stream_chat(messages, diagram) -> AsyncIterator[tuple[str, Any]]`.

Change the body:

1. Coerce diagram (`diagram_ops.coerce_diagram`).
2. Build initial `BoardState`: history via existing `_history`, `todos=[]`, `cycle=0`, `tool_calls_this_wave=0`, `qa={ok: True, issues: []}`.
3. `graph.astream(..., stream_mode=["messages", "updates", "custom"], config={"recursion_limit": 40})`.
4. On node start / custom `{event: "phase"}` → yield `phase`.
5. Keep today’s token filter (skip `tool_call_chunks`) and tool/diagram custom/update mapping.
6. Catch `GraphRecursionError` → existing public “The agent hit the step limit.”

`main.py` stays the SSE serializer + missing-key 503. No checkpointer.

### 2.8 Prompts (split; tools only on execute)

- **plan / replan:** write todos only. Empty board → architecture as todos (`Add Web App at …`, `Connect API to Postgres`). Existing board → surgical. Max 12. No tool names in the user-visible titles.
- **execute:** pending todos + compact `get_diagram` snapshot in the system text; surgical named ops; connect **after** items exist (today’s rule, now enforced by observe/replan instead of hoping the hidden loop continues).
- **qa:** critic vs request: missing tiers, no connectors when asked, stacked tiles, unnamed items.
- **finish:** one or two sentences. Never mention icon ids, tool names, or JSON. Always speak (fixes UI-002 empty answer). If a cap stopped the run, say so.

Keep the useful bits of today’s `SYSTEM_PROMPT` (sparse grid, unique names, `search_icons` before unfamiliar icons, don’t disconnect unless asked).

### 2.9 Caps (three layers)

| Cap | Value | Enforcement |
|---|---|---|
| `max_cycles` | **2** | `replan` sets `cycle=1`; observe never routes to replan when `cycle >= 1` |
| tool calls / execute wave | **12** | execute inner loop stops → observe |
| graph `recursion_limit` | **40** | `astream` config (was 25) |
| max todos | **12** | plan/replan truncate; incomplete cap after replan |

Do not raise these in v1.

---

## 3. Risks

1. **`create_agent` leftover.** A single remaining import re-hides the loop. Gate: grep must be empty; graph-shape test must see named nodes.
2. **OpenCode Go empty-assistant 400.** Middleware dies with `create_agent`. If the fill is not applied on plan/execute/finish, live turns fail the same way `latest.md` recorded (`Couldn't reach the agent.` after `add_item`).
3. **Connect-after-add.** Prompt already forbids `connect` in the same batch as `add_item`. The old harness then died before a second batch → 0 connectors. Observe must treat “asked to connect, connectors empty” as an issue so **replan → execute** actually calls `connect`.
4. **Dual board mutation.** Tools write `BoardSession.model` *and* `Command.update["diagram"]`. If execute’s ToolNode only sees messages, `state["diagram"]` can lag. Pass full state into ToolNode; after each tool, copy session.model → state.diagram; SSE `diagram` from that.
5. **Execute subgraph vs outer `recursion_limit`.** A naive `execute_model ↔ tools` on the *outer* graph will burn the 40-step budget. Keep the 12-call loop **inside** `execute` (compiled subgraph with its own small limit, or an explicit for-loop around `ToolNode`). Outer graph should be ~8–12 node visits max (plan, execute, observe, replan, execute, observe, qa, finish).
6. **Plan/QA LLMs calling tools.** If someone `bind_tools` on those nodes, the product contract breaks. Unit-test: those node functions’ models have no tools; only execute’s does.
7. **Streaming `phase` without UI.** Backend-only cut leaves the Working label stuck on “Working”. Same slice should extend `ChatEvent` + `StatusRow`. Do not dump todo JSON into the answer.
8. **Finish silent.** Live generate often had no `token`. Finish must `astream` a spoken reply even when tools already ran. Client fallback `spokenFromActivity` is a last resort, not the product.
9. **Isoflow remount / freeze.** Unrelated to the graph, but execute will emit more `diagram` events (plan does not). Keep the existing 80ms debounce + unfreeze on `done`/`error`/Stop. Do not touch Paper.js / FossFLOW internals.
10. **Missing `OPENCODE_KEY`.** Still a blocker for proving the path; do not stub. Health stays up. Live proof: tiny prompt through **full** plan→execute→observe (and replan if observe flags connectors).
11. **`ToolRuntime` / `Command` vs ToolNode 1.2.** Current tools are written for the create_agent runtime. ToolNode in langgraph 1.2 still injects `ToolRuntime` and honors `Command` — keep that; do not rewrite tools as raw Python unless tests force it.
12. **Todo over-planning.** Uncapped plan can emit a 40-step manifesto and freeze the canvas. Truncate at 12 in the node, not only in the prompt.

---

## 4. Keep / drop

**Keep**

- FossFLOW `Isoflow` in the right pane; no Paper.js of our own
- `diagram.py`, `icons.py`, `llm.py`, dotenv + 503 on missing key
- Nine named board tools and their unit tests
- FastAPI SSE envelope, CORS, health
- Codex-quiet left chat, top project selector, tokens, collapse `[`
- Live-only chat evidence (`scripts/qa_live.py`, no fake LLM)

**Drop**

- `langchain.agents.create_agent` and `AgentMiddleware` harness
- `BoardState(AgentState)` with only `diagram`
- `RECURSION_LIMIT = 25` as the only cap
- Tool-capable model on every step of the hidden loop

**Add**

- `StateGraph` with named nodes above
- `phase` SSE + Working label map
- observe validators + graph-shape pytest
- `max_cycles=2`, 12 tools/wave, 12 todos, `recursion_limit=40`

---

## 5. Implementation order (next phases — not this one)

1. Split tools out of `agent.py`. Add `BoardState` / `Todo`. Compile empty `StateGraph` with the six node names; pytest graph-shape. Still no `create_agent`.
2. Implement plan (todos only) + execute (ToolNode loop, caps, stream tool/diagram) + observe validators + tests.
3. replan, qa, finish, routing, `phase` SSE. Port empty-assistant fill.
4. Chat UI: Working label follows `phase`; activity shows todo titles/status.
5. Live Go: “Add a web app, an API, and Postgres, connected.” Expect `phase` sequence, connectors > 0 after observe/replan, spoken finish, then surgical “Add Redis…”. If key missing, stop — do not mock.

This phase: survey only. Product code untouched.
