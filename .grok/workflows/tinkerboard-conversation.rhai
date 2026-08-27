let meta = #{
    name: "tinkerboard-conversation",
    description: "Clarify before designs, re-open alternatives, honest phase copy, then conversation critic + patch",
    when_to_use: "Fix TinkerBoard chat intent: clarify, reject/another, update vs replace, Pick a design chip",
    phases: [
        #{ title: "Graph", detail: "Intent, clarify node, propose without re-draft, options echo" },
        #{ title: "UI", detail: "Pick a design chip, composer at the gate, transcript, none of these" },
        #{ title: "Observe", detail: "Conversation critic C1-C10 plus hello/surgical" },
        #{ title: "Fix", detail: "Patch blockers, majors, dims under 4" },
        #{ title: "Observe-2", detail: "Re-score conversation critic on a new isolated context" },
        #{ title: "Finish", detail: "Pass bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "DISCUSSION (source of truth for the bugs): docs/qa-reports/conversation.md — the five confirmed claims, routing table, proposed flow, and C1-C10 walk. Implement and score against that discussion.\n";
    s += "LOCKED BRIEF: docs/qa-reports/conversation-brief.md — follow it. Sheet: docs/qa-critic.md conversation critic (add the 10 dims if missing).\n";
    s += "App: http://127.0.0.1:5173/ proxies /api to http://127.0.0.1:8000\n";
    s += "Hard rules:\n";
    s += "- fossflow Isoflow only. No Paper.js. No TINKERBOARD_LLM=fake. No create_agent / create_react_agent.\n";
    s += "- OpenCode Go via OPENCODE_KEY. Never print or send the key to the browser.\n";
    s += "- Latest user turn is the task; history binds references (option N, the serverless one).\n";
    s += "- Underspecified architecture asks ONE question (clarify node). Specified (cloud+scale or cloud+workload) skips to 3 designs.\n";
    s += "- Reject / another / none of these / option N are never chitchat. Filled board: Update vs Replace before a new trio.\n";
    s += "- Phase: Drafting only while proposing; Pick a design while cards are up; Drawing {title} after confirm. Never Drafting after approve.\n";
    s += "- SSE choices include todos. Second POST sends choice + options. Wipe only after replace AND a design pick.\n";
    s += "- Chat left 300px. Freeze EXPLORABLE_READONLY while drawing; EDITABLE on done/error/Stop/await-choice/clarify.\n";
    s += "- Vite 127.0.0.1:5173. Chrome MCP: isolated context, select_page before clicks.\n";
    s += "- Pass: conversation dims >= 4, avg >= 4.2, 0 blockers, 0 majors. Fail closed without live evidence.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "CONVERSATION GATES (fresh empty project unless noted):\n";
    s += "C1 Vague: design a payments API -> one clarify question, items 0, composer enabled, no 3 cards.\n";
    s += "C2 Rich: photo-sharing AWS 50k -> 3 cards, chip Pick a design (not Drafting) once cards are up.\n";
    s += "C3 Approve key 2: chip Drawing {title} or Adding ..., never Drafting; then draw.\n";
    s += "C4 Reject at gate: None of these or typed none of these -> 3 NEW cards, items 0.\n";
    s += "C5 After draw: I don't like this, show me other architectures -> Update vs Replace, not I only edit this board.\n";
    s += "C6 Surgical Add a CDN skips 3-gate; prior nodes remain.\n";
    s += "C7 the serverless one instead (or option 1) resolves; asks replace vs update if the board is drawn.\n";
    s += "C8 actually this should be on Azure -> latest topic; Update vs Replace, not a random extra box.\n";
    s += "C9 Empty board Now add a CDN... is surgical, not 3 cards.\n";
    s += "C10 hello skips. Stop/Escape at cards unfreezes, items 0.\n";
    s
}

phase("Graph");
let p0 = "";
p0 += ctx();
p0 += "PHASE GRAPH. Read docs/qa-reports/conversation.md (the discussion) before any code. Then graph.py, plan.py, propose.py, common.py, finish.py, main.py, tests.\n";
p0 += "In-progress work may already exist (clarify node, intent helpers, Pick a design phase, ChatRequest.options). Finish it; do not rewrite from scratch. Remaining: finish.py speak clarify / never chitchat on dislike; execute wipe when replace_approved; nodes/__init__.py; pytest green including tests/test_intent.py; test_graph includes clarify; test_plan replace titles.\n";
p0 += "TDD first: add/extend server/tests for routing phrases in conversation.md (I don't like this, suggest another, none of these, option 1, Now add a CDN, small internal wiki, design a payments API, PHOTO specified).\n";
p0 += "Implement: intent classifier; clarify node; after_start -> plan|propose|clarify; needs_replace_approval covers dislike/another/new architecture on a filled board; replace cards titled Update this board / Replace with a new design; choice 2 on that gate goes to propose (choice cleared) not immediate wipe; propose with choice+echoed options skips LLM and emits Drawing {title}; propose without choice ends with Pick a design then choices (todos included); ChatRequest.options optional; stream_chat passes options; finish never says I only edit this board on a design reject. pytest must pass. Do not mock chat.\n";
let r0 = agent(p0, #{ label: "conversation-graph", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Graph agent failed."); }

phase("UI");
let p1 = "";
p1 += ctx();
p1 += "PHASE UI. ChatPanel + App.tsx + sse.ts + storage.ts.\n";
p1 += "Awaiting 3 designs: chip Pick a design. Awaiting replace gate: Keep this board or replace it?. After POST choice: Drawing {title} from phase summary.\n";
p1 += "Composer enabled at the gate. Empty Enter still confirms focused card. Typed text Enter sends (none of these). None of these button on 3-design cards. Keys 1/2/3 still select.\n";
p1 += "streamChat sends options (with todos) plus choice. Persist a transcript the next turn can read: option titles and Use option N: title. Playwright chat.spec: awaiting summary is Pick a design, composer not disabled.\n";
let r1 = agent(p1, #{ label: "conversation-ui", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "UI agent failed."); }

phase("Observe");
let p2 = "";
p2 += ctx();
p2 += live_gates();
p2 += "PHASE OBSERVE. Do not implement features. Confirm servers. Chrome isolated context. Walk conversation critic C1-C10. Score the 10 conversation dims in docs/qa-critic.md. Write docs/qa-reports/conversation.md filled scores plus docs/qa-reports/latest.md conversation section. Dump __TINKERBOARD__ if useful. Fail closed if you cannot open the app.\n";
let r2 = agent(p2, #{ label: "conversation-qa", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Observe failed."); }

phase("Fix");
let p3 = "";
p3 += ctx();
p3 += live_gates();
p3 += "PHASE FIX. Read conversation.md / latest.md. Fix every blocker/major and any conversation dim < 4. Do not mock chat. make test. Restart is uvicorn --reload.\n";
let r3 = agent(p3, #{ label: "conversation-fix", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Fix failed."); }

phase("Observe-2");
let p4 = "";
p4 += ctx();
p4 += live_gates();
p4 += "PHASE OBSERVE-2. Re-walk C1-C10 on a NEW isolated context. Do not copy the previous PASS. Update conversation.md scores. Skeptic: vague still clarifies; approve chip is not Drafting; dislike re-opens a gate.\n";
let r4 = agent(p4, #{ label: "conversation-rescore", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p5 = "";
p5 += ctx();
p5 += live_gates();
p5 += "PHASE FINISH. Read the conversation scores. Write docs/qa-reports/finish-conversation.md. PASS only with live evidence for C1-C5 at minimum. Do not inflate scores.\n";
let r5 = agent(p5, #{ label: "conversation-finish", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "Finish failed."); }

complete(#{
    summary: "Conversation workflow finished. Read docs/qa-reports/conversation.md and docs/qa-reports/finish-conversation.md.",
    qa_report: "docs/qa-reports/conversation.md",
    finish: "docs/qa-reports/finish-conversation.md",
    brief: "docs/qa-reports/conversation-brief.md",
});
