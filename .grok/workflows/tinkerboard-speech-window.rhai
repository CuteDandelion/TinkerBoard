let meta = #{
    name: "tinkerboard-speech-window",
    description: "Fix clarify CoT leak, plumb real tokens_in/128000, stream propose thoughts, keep full spoken memory",
    when_to_use: "After speech-memory: haunted clarify, empty drafting CoT, mix-only Context, no compact of talk",
    phases: [
        #{ title: "Brief", detail: "Lock speech/window/drafting/memory contract" },
        #{ title: "Speech", detail: "One thought channel; no tag leak; persist final spoken" },
        #{ title: "Context", detail: "Real tokens_in/128000; no fallback cards on overflow" },
        #{ title: "Drafting", detail: "Live propose CoT; silent gates; last-3 thoughts POST" },
        #{ title: "Tests", detail: "Pytest + e2e for splitter, usage, propose stream" },
        #{ title: "QA", detail: "browser-use live walk C1-C6" },
        #{ title: "Patch", detail: "TDD-fix every failed C-gate" },
        #{ title: "Observe-2", detail: "Fresh tab re-walk" },
        #{ title: "Patch-2", detail: "Second patch if Observe-2 failed" },
        #{ title: "Finish", detail: "Pass bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF: docs/qa-reports/speech-window-brief.md (write in Brief, then obey).\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000. GET /api/health must be {ok:true}.\n";
    s += "Start Vite as: cd web && npm run dev -- --host 127.0.0.1 --port 5173 (not localhost-only).\n";
    s += "LLM: OpenCode Go kimi-k2.7-code temperature=1. OPENCODE_KEY never in browser/logs/POST. No TINKERBOARD_LLM=fake. No create_agent.\n";
    s += "Keep graph nodes: plan/propose/clarify/await_choice/execute/observe/replan/qa/finish.\n";
    s += "fossflow Isoflow only. No Paper.js. No login. No 4th design card.\n";
    s += "\n";
    s += "LOCKED PLAN (do not compact talk; do not fake CoT on gates):\n";
    s += "1) SPEECH. One thought channel: provider reasoning_content only. Drop 'Start with <thought>' from FINISH_PROMPT and CLARIFY_PROMPT.\n";
    s += "   astream_speech: Thought SSE <- native reasoning; token SSE <- spoken deltas only; never emit tags.\n";
    s += "   If content still contains <thought> tags (model ignores prompt), strip complete tags from spoken; never dump incomplete markup as spoken.\n";
    s += "   Cumulative provider snapshots must not restart the bubble (Which / Which cloud / Which cloud or).\n";
    s += "   Persist the FINAL spoken string, not concatenated stutter. Empty spoken still errors. Missing thought -> short fallback note, not crash, not skip speech.\n";
    s += "2) CONTEXT. Keep usage from the actual ainvoke/astream model message. Enable stream usage (stream_usage / include_usage) so streaming calls return prompt_tokens.\n";
    s += "   Do not replace the model message with a bare AIMessage(content=spoken) until usage is copied onto it.\n";
    s += "   Inspector headline: tokens_in / 128000. Under it: tokens_out, then mix % of THAT SAME LLM payload (system + board compact + transcript + injected thoughts), not the browser POST body.\n";
    s += "   Label est only until the first usage chunk. Never print unknown. Never OPENCODE_KEY. No compact_soon.\n";
    s += "   Context-length and 70s timeout: a specific public_error line, not generic Could not reach the agent if you can tell them apart.\n";
    s += "   NEVER fallback_options or fallback_todos after a context-length / timeout exception. Propose/plan must SSE error instead of canned cards/todos.\n";
    s += "3) DRAFTING. Propose streams reasoning live (astream or astream_speech-style emit_reasoning deltas). JSON stays off the chat bubble.\n";
    s += "   await_choice has no LLM: Confirm / Pick a design keep the PREVIOUS thought; 0 new thought SSE this hop.\n";
    s += "4) MEMORY POLICY. Full spoken thread stays (user lines, assistant bubbles, Pick a design listings, Use option N). Wipe clears tiles not talk.\n";
    s += "   Resend board as to_compact each call. Drop tool rows. Do NOT archive raw CoT as chat.\n";
    s += "   Native thinking COUNTS in THIS call 128k (prompt + reasoning + spoken). It does NOT automatically enter the next HTTP call.\n";
    s += "   Last 3 thoughts x 400 chars as Prior thought: only if the client POSTs them. Today _initial_state sets thoughts:[]. Wire POST thoughts or drop the claim — do not leak CoT into the bubble to fake it.\n";
    s += "   No silent trim of talk (no 160/240/2000-char compact_go_messages). No new thread_id / checkpointer.\n";
    s += "TDD first. make test must pass after each implement phase.\n";
    s
}

fn files() {
    let s = "";
    s += "Touch list (do not wander):\n";
    s += "server/app/nodes/finish.py server/app/nodes/clarify.py server/app/nodes/propose.py server/app/nodes/common.py server/app/nodes/plan.py server/app/graph.py server/app/llm.py server/app/main.py server/app/state.py\n";
    s += "web/src/App.tsx web/src/chat/DebugPanel.tsx web/src/lib/sse.ts web/src/lib/storage.ts\n";
    s += "server/tests/test_finish.py test_graph.py test_llm.py test_propose.py test_plan.py test_flow_contract.py\n";
    s += "web/e2e/chat.spec.ts if inspector copy changes.\n";
    s += "docs/qa-reports/speech-window-brief.md speech-window-qa.md speech-window-finish.md\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES — FRESH empty project, isolated localStorage.clear + reload, viewport 1280x800. Fail closed if servers down.\n";
    s += "Prefer MCP browser-use. First nav: new_tab(\"http://127.0.0.1:5173/\"). If chrome-error, use the same origin Vite bound (host 127.0.0.1). Inject dump of window.__TINKERBOARD__ plus SSE thought/token/debug events.\n";
    s += "Open the Inspector before the first send.\n";
    s += "C1 Vague: send exactly 'design a payments API'. Chip Asking one question. items 0. cards 0.\n";
    s += "   Spoken is ONE placement question (AWS, GCP, Azure, on-prem, or no preference). NO '<thought>' in the bubble. NO restart ladder (Which / Which cloud / Which cloud or).\n";
    s += "   Thought pane has CoT (not the spoken question). cotInChatCount 0.\n";
    s += "C2 After C1 answer 'AWS, about 50k users' (or a headline AWS+50k letter on a fresh project if C1 already passed).\n";
    s += "   During chip Drafting three AWS designs: thought SSE events arrive BEFORE Pick a design (live, not one dump after ainvoke). JSON must not appear in the chat bubble.\n";
    s += "C3 Pick a design: exactly 3 cards. Thought pane may show the propose CoT from C2. No new spoken essay of the JSON.\n";
    s += "C4 Click card 1: Confirm (do-it) gate. THIS hop thought SSE count is 0. Spoken tokens 0. Previous thought remains. Chip Adding ... / Confirm.\n";
    s += "C5 Context pane after a finish or clarify LLM turn: shows Window tokens_in / 128000 (or est-sum / 128000 labeled est ONLY if usage truly missing). Mix % of payload slices sum 100. No bytes. No Compact soon. No unknown. No OPENCODE_KEY.\n";
    s += "C6 Fresh empty: hello then what's the weather. Spoken from the model, Thought present, items 0, 0 cards. Not canned Hello. I can help design.\n";
    s += "Dump screenshots+JSON under docs/qa-reports/speech-window-qa/. Do not copy a prior PASS from speech-memory-qa.md.\n";
    s
}

phase("Brief");
let p0 = "";
p0 += ctx();
p0 += files();
p0 += "PHASE BRIEF. Write docs/qa-reports/speech-window-brief.md that restates the LOCKED PLAN with file:line pointers from CURRENT code. Use read_file/grep. Do not invent line numbers.\n";
p0 += "Must cite: finish.py astream_speech provider_thought + _strip_thought_markup incomplete dump; FINISH_PROMPT/CLARIFY_PROMPT thought tags; propose.py ainvoke JSON-only + emit_reasoning; graph.py _debug_payload mix vs window; _initial_state thoughts:[]; encodeChatBody role+content only; public_error maps context errors to Couldn't reach the agent; propose except -> fallback_options; compact_go_messages does not trim talk.\n";
p0 += "Include live gates C1-C6. No product code except that markdown.\n";
let r0 = agent(p0, #{ label: "window-brief", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Brief agent failed."); }

phase("Speech");
let p1 = "";
p1 += ctx();
p1 += files();
p1 += "PHASE SPEECH. Read speech-window-brief.md. TDD in test_finish.py FIRST.\n";
p1 += "Required failing tests before product edits:\n";
p1 += "- provider reasoning PLUS content that contains <thought>private reasoning</thought> and then a growing question must emit spoken WITHOUT tags and WITHOUT restart prefixes. Token events must be true deltas of the final question.\n";
p1 += "- incomplete </thought (no greater-than) must NOT dump raw markup as token events.\n";
p1 += "- Keep test_astream_speech_kimi_reasoning_then_spoken. Keep missing-thought-still-speaks with fallback note, not RuntimeError.\n";
p1 += "- XML-only content without provider reasoning may still split tags (defensive), but prompts must not request XML.\n";
p1 += "Then implement astream_speech + drop thought-tag instructions from FINISH_PROMPT and CLARIFY_PROMPT.\n";
p1 += "Client persistAssistant must store tidy final spoken, not the stutter ladder — fix emit first; if needed add done.spoken and prefer it when persisting.\n";
p1 += "make test must pass. Do not implement inspector window or propose streaming in this phase except what speech needs.\n";
let r1 = agent(p1, #{ label: "window-speech", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Speech implementer failed."); }

phase("Context");
let p2 = "";
p2 += ctx();
p2 += files();
p2 += "PHASE CONTEXT. Read speech-window-brief.md. Do not revert speech.\n";
p2 += "TDD in test_graph.py test_llm.py: debug payload includes tokens_in/window when usage ints exist; public_error has a context-length specific line; propose/plan on a context-length exception do NOT call fallback_options/fallback_todos (assert error SSE or empty options with error, not canned trio).\n";
p2 += "Wire: copy usage_metadata from the live model message onto whatever you return; enable stream usage on GoChatOpenAI; graph.py snapshot uses last call usage; mix slices measured from the actual messages array sent to the model when possible.\n";
p2 += "DebugPanel ContextPane: Window tokensIn / CONTEXT_WINDOW_TOKENS as headline when tokensIn exists; else est total / 128000 labeled est. Mix rows stay underneath.\n";
p2 += "make test. Do not stream propose yet.\n";
let r2 = agent(p2, #{ label: "window-context", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Context implementer failed."); }

phase("Drafting");
let p3 = "";
p3 += ctx();
p3 += files();
p3 += "PHASE DRAFTING + LAST-3 THOUGHTS. Read speech-window-brief.md. Do not revert speech/context.\n";
p3 += "Propose: stream model output; emit_reasoning deltas while Drafting three designs; parse JSON from the final content; never token-SSE the JSON. Tests in test_propose.py: a fake astream with reasoning_content emits thought events before options are returned.\n";
p3 += "Gates: no LLM on await_choice. Do not emit thought there.\n";
p3 += "Last 3 thoughts: persist on the client (storage + encodeChatBody thoughts array of strings, max 3, each clipped 400). graph _initial_state reads them into BoardState thoughts. node_transcript already injects Prior thought. Tests: encode/decode round-trip; _initial_state keeps posted thoughts; compact_go_messages still does not trim spoken thread.\n";
p3 += "make test.\n";
let r3 = agent(p3, #{ label: "window-drafting", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Drafting implementer failed."); }

phase("Tests");
let p4 = "";
p4 += ctx();
p4 += files();
p4 += "PHASE TESTS. Read speech-window-brief.md. Fill gaps: flow_contract still bans create_agent; e2e inspector still has no Compact soon / unknown; add or adjust chat.spec if Context headline copy changed.\n";
p4 += "Run: cd server && uv run pytest -q  (make test). Fix failures from this program only. Do not reintroduce thought-tag prompts, fallback_options-on-any-exception, or compact_go_messages trim.\n";
let r4 = agent(p4, #{ label: "window-tests", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Tests agent failed."); }

phase("QA");
let p5 = "";
p5 += ctx();
p5 += live_gates();
p5 += "PHASE QA. Do NOT implement features. Start make dev-server and Vite --host 127.0.0.1 --port 5173 if down. Health-check both origins. Walk C1-C6 with browser-use MCP (browser_exec / browser_screenshot). Write docs/qa-reports/speech-window-qa.md pass/fail per gate with evidence (png + json dumps). Fail closed if C1 still leaks tags or restarts, if C2 has 0 thought SSE during drafting, if C4 emits new thought, if C5 has no / 128000 line, or if OPENCODE_KEY appears. Do not copy speech-memory PASS tables.\n";
let r5 = agent(p5, #{ label: "window-qa", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "QA agent failed."); }

phase("Patch");
let p6 = "";
p6 += ctx();
p6 += live_gates();
p6 += "PHASE PATCH. Read speech-window-qa.md. Fix every failed C-gate. TDD first. make test. Do not reintroduce XML thought prompts, silent compact of talk, canned fallback cards on LLM errors, or fake thoughts on Confirm. If QA already passed all C1-C6, write a short note that patch was a no-op and do not churn code.\n";
let r6 = agent(p6, #{ label: "window-patch", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Patch agent failed."); }

phase("Observe-2");
let p7 = "";
p7 += ctx();
p7 += live_gates();
p7 += "PHASE OBSERVE-2. NEW browser-use tab, localStorage.clear, isolated from QA tab. Re-walk C1-C6. Skeptic: C1 must be one question without CoT in chat; C2 live CoT while drafting; C4 Confirm 0 thought SSE; C5 Window n / 128000; C6 hello/weather still LLM. Update speech-window-qa.md with OBSERVE-2. Do not copy QA PASS.\n";
let r7 = agent(p7, #{ label: "window-observe2", capability_mode: "all" });
if r7 == () || !r7.success { pause("verification", "Observe-2 failed."); }

phase("Patch-2");
let p8 = "";
p8 += ctx();
p8 += live_gates();
p8 += "PHASE PATCH-2. Read OBSERVE-2 in speech-window-qa.md. If any C-gate FAIL, fix with TDD and make test. If all PASS, write that patch-2 was a no-op. Do not churn.\n";
let r8 = agent(p8, #{ label: "window-patch2", capability_mode: "all" });
if r8 == () || !r8.success { pause("verification", "Patch-2 failed."); }

phase("Finish");
let p9 = "";
p9 += ctx();
p9 += live_gates();
p9 += "PHASE FINISH. Read speech-window-brief.md and speech-window-qa.md OBSERVE-2 (and patch-2 notes). Write docs/qa-reports/speech-window-finish.md. PASS only if C1 tag/stutter gone, C2 live drafting thought, C4 silent Confirm, C5 shows x/128000, C6 chitchat still LLM, make test green, talk was not compacted. List remaining minors. Do not inflate scores. Do not stamp PASS if Observe-2 C1 failed.\n";
let r9 = agent(p9, #{ label: "window-finish", capability_mode: "all" });
if r9 == () || !r9.success { pause("verification", "Finish agent failed."); }

complete(#{
    summary: "tinkerboard-speech-window finished. Read docs/qa-reports/speech-window-brief.md, speech-window-qa.md, speech-window-finish.md.",
    brief: "docs/qa-reports/speech-window-brief.md",
    qa: "docs/qa-reports/speech-window-qa.md",
    finish: "docs/qa-reports/speech-window-finish.md",
});
