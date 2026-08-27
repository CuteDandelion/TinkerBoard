let meta = #{
    name: "tinkerboard-speech-memory",
    description: "LLM speech for every non-gate turn, Confirm wipe/No, full conversation memory, token+CoT inspector, DeepEval LangGraph CallbackHandler traces",
    when_to_use: "Patch hardcoded replies, wipe gating, transcript amnesia, and the debug/compaction inspector",
    phases: [
        #{ title: "Brief", detail: "Lock the speech/memory/wipe/inspector/trace contract" },
        #{ title: "Graph", detail: "Speech, gates, wipe confirm, full transcript, CallbackHandler" },
        #{ title: "Inspector", detail: "Right bar: token mix, scrollable CoT, LangGraph trace" },
        #{ title: "Tests", detail: "Pytest, e2e, DeepEval CallbackHandler + TaskCompletion" },
        #{ title: "QA", detail: "Live walk of speech, wipe, memory, inspector" },
        #{ title: "Patch", detail: "Fix QA failures with TDD" },
        #{ title: "Observe-2", detail: "Re-walk after patch" },
        #{ title: "Finish", detail: "Pass bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF (write then obey): docs/qa-reports/speech-memory-brief.md\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000. GET /api/health must be {ok:true}.\n";
    s += "LLM: OpenCode Go kimi-k2.7-code temperature=1. OPENCODE_KEY never in browser/logs/POST. No TINKERBOARD_LLM=fake. No create_agent.\n";
    s += "Keep graph nodes: plan/propose/clarify/await_choice/execute/observe/replan/qa/finish.\n";
    s += "\n";
    s += "CONTRACT — routing:\n";
    s += "1) Selection gate (3 architecture cards) only when a design must be picked: specified empty-board letter, you_pick on empty, approved redesign after wipe, none-of-these while cards are up.\n";
    s += "2) Approval gate (Confirm the patch) only for mutating surgical/declutter/update todos the user has not confirmed.\n";
    s += "3) Ambiguous dislike on a filled board (don't like this / none of these / cheaper) -> Keep vs Replace (Update this board / Replace with a new design). Unchanged.\n";
    s += "4) EXPLICIT WIPE (wipe the board, clear the board, start over, from scratch, replace the architecture) -> Confirm wipe / No. NEVER Update this board. NEVER Clear the board as a card. NEVER Keep vs Replace.\n";
    s += "   Option ids: confirm-wipe (key 1) and keep-board (key 2). Titles: Confirm wipe / No.\n";
    s += "   Confirm wipe: wipe items this turn. Wipe-only -> finish LLM on empty board. Wipe+redesign -> propose 3 after wipe/replace_approved.\n";
    s += "   No: board unchanged, finish LLM (kept it). Not an update-todo plan.\n";
    s += "5) Everything else (chitchat, thanks, weather, lunch, never mind, who-are-you, post-draw narration, clarify) -> LLM speech. No cards.\n";
    s += "6) Open cards + weather/thanks: answer via LLM, do not confirm option 1, do not wipe. never mind cancels the gate.\n";
    s += "\n";
    s += "CONTRACT — speech (no canned product replies):\n";
    s += "Delete _chitchat_reply and every finish.py early return that emits it.\n";
    s += "Delete finish.py swaps of live completions for _fallback (awkward board, shrug, off-board, asks-change, reject empty-board template).\n";
    s += "clarify_question templates go: clarify_node streams LLM one question + thought.\n";
    s += "plan.py chitchat/non-board still returns empty todos (no Confirm). after_plan -> finish, and finish MUST astream.\n";
    s += "Surgical plan: planner LLM first; regex fallback_todos only if that call fails; then approval if todos exist.\n";
    s += "after_plan: filled+intent=update with no open todos -> finish, not execute.\n";
    s += "On timeout/503: SSE error, empty spoken. No greeting template.\n";
    s += "Mandatory thought on every LLM speech turn (finish + clarify). SSE event thought. Chat bubble is spoken tokens only. Empty thought is a test failure, not a skip.\n";
    s += "Prefer provider reasoning/reasoning_content if present; else require <thought>...</thought> then spoken. Missing thought => error, not silent skip.\n";
    s += "\n";
    s += "CONTRACT — conversation memory:\n";
    s += "Client already appends messages (App.tsx withChoiceTranscript). Keep that; Confirm wipe/No must become a user line.\n";
    s += "Stop compact_go_messages 160/240/MAX_COMPACT_CHARS=2000 trim. node_transcript sends the full spoken thread to finish/plan/execute.\n";
    s += "Keep compact BOARD json (to_compact). That is tiles, not talk.\n";
    s += "No LangGraph checkpointer required. No thread_id. Memory is the appended transcript the server must stop eating.\n";
    s += "Last 3 thought summaries may ride as system facts. Do not dump raw CoT into chat bubbles.\n";
    s += "After wipe, messages still contain the old conversation; only diagram.items is empty.\n";
    s += "No compact_soon. No 8KB or 50% history alarm.\n";
    s += "\n";
    s += "CONTRACT — inspector (three panes, all populated):\n";
    s += "Replace footer Observability / DebugPanel with a collapsible RIGHT inspector (chat left, canvas center, inspector right).\n";
    s += "Context: token mix % for history/diagram/brief/options/thought. TOKENS not bytes. Mix % = slice_tokens / sum. Window = prompt_tokens / 128000 once usage exists; until then ceil(utf8_chars/4) labeled est. tokens_in/out from API. Never unknown. Never OPENCODE_KEY. No compact_soon.\n";
    s += "Thought: SCROLLABLE live CoT for the current turn + prior turns newest-first. Chat bubble stays spoken-only. Thought is mandatory even if the inspector is collapsed.\n";
    s += "Trace: live LangGraph tree from deepeval.integrations.langchain.CallbackHandler on graph.astream config callbacks. SSE event trace {name, type, parent, status, started, ended} for graph nodes, nested llm, nested tool. No secrets.\n";
    s += "\n";
    s += "CONTRACT — DeepEval (trace live, metrics in evals only):\n";
    s += "Live /api/chat/stream: CallbackHandler(metrics=None) or empty metrics. TRACE ONLY. Do not call TaskCompletionMetric, evaluate(), or evals_iterator inside stream_chat. Do not require CONFIDENT_API_KEY for the sidebar.\n";
    s += "deepeval is optional at runtime: try-import CallbackHandler; if missing, still emit a flat trace from astream updates so the inspector is not empty. Prefer adding deepeval to server runtime deps if import is clean; else keep eval extra and degrade.\n";
    s += "Eval suite: tests/evals attach CallbackHandler() to graph.invoke/ainvoke (or stream_chat test double) so TaskCompletionMetric sees a real trajectory. Use evals_iterator(metrics=[TaskCompletionMetric()]) or assert_test(golden=..., metrics=[TaskCompletionMetric()]) as DeepEval LangGraph docs show. Judge glm-5.3 temperature 1. Do NOT run TaskCompletion on dump replay with no trace tree.\n";
    s += "Update flow_asserts, live_break_goldens wipe rows (Confirm wipe/No, not Update vs Replace), conversation dataset. test_chitchat_game_glm_judge must not require canned I-missed-it. make eval stays constraint-scored for geometry.\n";
    s += "\n";
    s += "TDD: write/adjust failing tests first. make test must pass. Playwright e2e for inspector + wipe cards if feasible.\n";
    s += "Hard rules: fossflow Isoflow; no Paper.js; no login; no 4th design card; no create_agent.\n";
    s
}

fn files() {
    let s = "";
    s += "Touch list (do not wander):\n";
    s += "server/app/nodes/finish.py server/app/nodes/plan.py server/app/nodes/clarify.py server/app/nodes/common.py server/app/graph.py server/app/llm.py server/app/main.py server/pyproject.toml (only if CallbackHandler must be a runtime extra/dep)\n";
    s += "server/app/intent.py only if wipe/chitchat routing needs it.\n";
    s += "web/src/App.tsx web/src/chat/ChatPanel.tsx web/src/chat/DebugPanel.tsx (replace/repurpose as Inspector) web/src/lib/sse.ts web/src/lib/storage.ts web/src/styles/app.css web/e2e/chat.spec.ts\n";
    s += "server/tests/test_finish.py test_plan.py test_intent.py test_flow_contract.py test_graph.py test_llm.py\n";
    s += "server/tests/evals/flow_asserts.py live_break_goldens.py test_tinkerboard_agent.py test_tinkerboard_conversation.py .dataset.conversation.json metrics.py\n";
    s += "docs/qa-reports/speech-memory-brief.md speech-memory-qa.md speech-memory-finish.md plus sync conversation.md intent-brief.md deepeval.md trust-verify.md if they assert the old behavior.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES — fresh empty project unless noted. Fail closed if servers are down.\n";
    s += "S1 empty chitchat: hello then what's the weather. Spoken from the model (not Hello. I can help design... and not I don't have a forecast — hope it's decent). items 0. No cards. Thought present in inspector.\n";
    s += "S2 generate: a specified architecture letter -> 3 cards, pick 2, board draws. Then thanks on filled board: spoken LLM, ids unchanged, no Update vs Replace, no Confirm wipe.\n";
    s += "S3 memory: after S2, refer to the chosen design by implication (that serverless one / the one we picked). Reply must use prior titles/components, not I only edit this board.\n";
    s += "S4 explicit wipe: wipe the board -> Confirm wipe / No only. Not Update this board. Not Clear the board. Pick No -> items stay, spoken keep. Then wipe again, Confirm wipe -> items 0, spoken, history still has earlier turns.\n";
    s += "S5 start over after filled: start over -> Confirm wipe / No. Confirm then 3 new designs (redesign), not silent wipe without cards if they asked to start over.\n";
    s += "S6 ambiguous dislike: I don't like this design -> Update vs Replace (NOT Confirm wipe).\n";
    s += "S7 inspector: collapsed by default or via control; open it; THREE panes. Context: token mix percents sum 100, labels tokens not B, no Compact soon. Thought: scrollable CoT non-empty on S1. Trace: at least classify/plan/finish (or the nodes that actually ran) as a tree/list from CallbackHandler SSE, not the old byte debug panel.\n";
    s += "S8 never mind at Confirm wipe cancels, board unchanged.\n";
    s += "S9 trace vs speech: Trace pane shows graph/LLM/tool spans; Thought pane shows CoT text; chat shows spoken only. Do not dump raw CoT or tool JSON into the transcript.\n";
    s += "Prefer MCP browser-use. First nav new_tab(\"http://127.0.0.1:5173/\"). Isolated context. Dump screenshots+JSON under docs/qa-reports/speech-memory-qa/.\n";
    s
}

phase("Brief");
let p0 = "";
p0 += ctx();
p0 += files();
p0 += "PHASE BRIEF. Write docs/qa-reports/speech-memory-brief.md that restates the CONTRACT above with file:line pointers from the CURRENT code (finish.py _chitchat_reply, plan.py empty chitchat, replace_approval_options, compact_go_messages, _debug_payload bytes, DebugPanel, graph.py astream with no callbacks). Include how CallbackHandler will attach to astream and why TaskCompletionMetric stays in tests/evals. No product code except that markdown. Use read_file/grep. Do not invent line numbers.\n";
let r0 = agent(p0, #{ label: "speech-brief", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Brief agent failed."); }

phase("Graph");
let p1 = "";
p1 += ctx();
p1 += files();
p1 += "PHASE GRAPH. Read speech-memory-brief.md then implement backend: wipe Confirm wipe/No gate, finish always astreams with mandatory thought, no _chitchat_reply/_fallback swap, clarify LLM, full node_transcript, surgical planner LLM, after_plan empty-todo finish. Attach deepeval.integrations.langchain.CallbackHandler to graph.astream config callbacks (metrics empty/None). Mirror handler spans to SSE event trace. If deepeval import fails, emit trace from astream updates. NEVER run TaskCompletionMetric or evaluate() inside stream_chat. TDD first in test_finish.py test_plan.py test_intent.py test_flow_contract.py test_graph.py. Invert tests that require canned weather/thanks/hello or wipe->Update vs Replace. make test must pass. Do not build the inspector UI in this phase except SSE thought, trace, and token slice fields the client will need.\n";
let r1 = agent(p1, #{ label: "speech-graph", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Graph implementer failed."); }

phase("Inspector");
let p2 = "";
p2 += ctx();
p2 += files();
p2 += "PHASE INSPECTOR. Right collapsible inspector with THREE scrollable panes: Context (token mix), Thought (CoT), Trace (LangGraph/DeepEval spans from SSE trace). Replace DebugPanel footer Observability. Tokens not bytes. No compact_soon. Thought pane must scroll independently. Trace pane renders a tree/list of name+type+status, nested llm/tool under graph nodes. Playwright: panel hidden until opened; no unknown; no Compact soon; thought and trace regions exist after a mocked stream. Do not regress chat left + canvas. make test and web e2e for the new panel.\n";
let r2 = agent(p2, #{ label: "speech-inspector", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Inspector implementer failed."); }

phase("Tests");
let p3 = "";
p3 += ctx();
p3 += files();
p3 += "PHASE TESTS+DOCS+DEEPEVAL. Sync docs that still say Update vs Replace for wipe, compact_soon, hardcoded chitchat, or bytes debug panel. Update live_break_goldens conv-wipe-then-replace and Lagos wipe rows to Confirm wipe/No. flow_asserts: chitchat still rejects replace cards; add wipe-confirm mark if needed. Conversation dataset rebuild if goldens module writes JSON. Wire CallbackHandler into test_tinkerboard_agent.py (and conversation tests that actually invoke the graph) so TaskCompletionMetric can see a trajectory; keep dump-only flow_asserts without TaskCompletion. Judge glm-5.3. Do not assert I missed it in unit finish tests. Do not call evaluate() from FastAPI. Run: cd server && uv run pytest -q (make test). Optional: uv run --extra eval deepeval test run tests/evals/test_tinkerboard_agent.py --skip-on-missing-params if cheap. Document strata plus the live-trace vs eval-metrics split in docs/qa-reports/speech-memory-evals.md and sync docs/qa-reports/deepeval.md.\n";
let r3 = agent(p3, #{ label: "speech-tests", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Tests/docs agent failed."); }

phase("QA");
let p4 = "";
p4 += ctx();
p4 += live_gates();
p4 += "PHASE QA. Do not implement features. Start make dev-server and Vite --host 127.0.0.1 --port 5173 if down. Walk S1-S9. Write docs/qa-reports/speech-memory-qa.md pass/fail per gate with evidence. Fail closed if hello is still the canned Hello. I can help design line, wipe opens Update this board, inspector still shows bytes/Compact soon, or Trace pane is empty after a generate. Do not copy a prior PASS.\n";
let r4 = agent(p4, #{ label: "speech-qa", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "QA agent failed."); }

phase("Patch");
let p5 = "";
p5 += ctx();
p5 += live_gates();
p5 += "PHASE PATCH. Read speech-memory-qa.md. Fix every failed S-gate. TDD first. make test. Do not reintroduce _chitchat_reply, compact_go_messages 2000-char drop, compact_soon, wipe->Update vs Replace, or TaskCompletionMetric inside stream_chat. If QA already passed all S1-S9, write a short note in speech-memory-qa.md that patch was a no-op and do not churn code.\n";
let r5 = agent(p5, #{ label: "speech-patch", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "Patch agent failed."); }

phase("Observe-2");
let p6 = "";
p6 += ctx();
p6 += live_gates();
p6 += "PHASE OBSERVE-2. NEW browser context. Re-walk S1-S9. Skeptic: weather must be LLM not canned; wipe must be Confirm wipe/No; dislike must still be Update vs Replace; inspector tokens not bytes; Trace pane has graph/LLM/tool spans; Thought is scrollable CoT not the spoken bubble. Update speech-memory-qa.md with OBSERVE-2. Do not copy QA PASS.\n";
let r6 = agent(p6, #{ label: "speech-observe2", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p7 = "";
p7 += ctx();
p7 += live_gates();
p7 += "PHASE FINISH. Read speech-memory-brief.md and speech-memory-qa.md OBSERVE-2. Write docs/qa-reports/speech-memory-finish.md. PASS only if S1 canned-speech is gone, S4 wipe confirm holds, S3 memory holds, S7 token+CoT+trace inspector holds, S9 does not leak CoT into chat, and make test is green. List remaining minors. Do not inflate scores.\n";
let r7 = agent(p7, #{ label: "speech-finish", capability_mode: "all" });
if r7 == () || !r7.success { pause("verification", "Finish agent failed."); }

complete(#{
    summary: "tinkerboard-speech-memory finished. Read docs/qa-reports/speech-memory-brief.md, speech-memory-qa.md, speech-memory-finish.md.",
    brief: "docs/qa-reports/speech-memory-brief.md",
    qa: "docs/qa-reports/speech-memory-qa.md",
    finish: "docs/qa-reports/speech-memory-finish.md",
});
