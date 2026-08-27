let meta = #{
    name: "tinkerboard-qa-e2e",
    description: "Reset QA+patch: architecture prompts, visible TODOs, hello must not stick, multi-turn ReACT",
    when_to_use: "QA TinkerBoard chat+canvas with real architecture questions, then patch and re-QA",
    phases: [
        #{ title: "Observe", detail: "Chrome walk: architecture, hello, TODOs, multi-turn" },
        #{ title: "Replan", detail: "Ordered remaining patches" },
        #{ title: "Fix", detail: "Patch blockers, majors, scores under 4, ReACT + UI TODOs" },
        #{ title: "Observe-2", detail: "Re-score the new live gates" },
        #{ title: "Finish", detail: "Pass bar or remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "QA sheet (RESET): docs/qa-critic.md — score from a live walk, not from reading the code.\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000\n";
    s += "Health: GET /api/health must be {\"ok\":true} and the web origin must return 200. Fail closed if either is down.\n";
    s += "Test hook: window.__TINKERBOARD__ = { activeId, projects, model, messages, running, chatCollapsed }\n";
    s += "Hard rules:\n";
    s += "- Embed fossflow Isoflow. Do not write Paper.js. Do not mock chat. Do not add TINKERBOARD_LLM=fake.\n";
    s += "- LangGraph StateGraph only. Ban create_agent and create_react_agent in server/app.\n";
    s += "- LLM is OpenCode Go via OPENCODE_KEY. Never print or commit the key. Never send it to the browser.\n";
    s += "- UI: chat LEFT collapsible 300px, project selector TOP, Isoflow canvas RIGHT.\n";
    s += "- Freeze EXPLORABLE_READONLY while running; restore EDITABLE on done/error/Stop.\n";
    s += "- Pass bar: every friendliness dimension >= 4, average >= 4.2, 0 blockers, 0 majors.\n";
    s += "- Prefer Chrome DevTools MCP if present. Isolated context per walk. Vite is on 127.0.0.1:5173 (not IPv6 localhost).\n";
    s += "- Chrome MCP may deny screenshot filePath into the repo — still take screenshots (attached) and dump __TINKERBOARD__ to docs/qa-reports/latest/live-model.json.\n";
    s += "- Do not fight other Chrome tabs: list_pages, select your isolated page before every click.\n";
    s += "- Suggested empty-state prompts should include a natural architecture question, not only surgical Add-X commands.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES (fail closed). Use a FRESH empty project per generate unless the step is multi-turn.\n";
    s += "A) COMPLEX (headline generate): type exactly something a person would ask, e.g.\n";
    s += "   I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?\n";
    s += "   Pass: Planning TODOs visible in the open chat (titles, not JSON); SSE plan->execute->observe (replan allowed) ->qa->finish; >=4 items; >=3 connectors; spoken reply about architecture/AWS; UI Done; unfreeze; no event:error.\n";
    s += "B) SIMPLE: on that board or a tiny board, a short edit such as Add a CDN in front of the web app. Prior nodes remain.\n";
    s += "C) HELLO / UNRELATED: new empty project. Send hello. Must reach Done (or spoken reply) without sticking in Working/Planning. Board items stay 0. Composer usable. Then an off-topic line (e.g. what's the weather) also must not freeze. No SSE error.\n";
    s += "D) MULTI-TURN ReACT: after A, send Now show the AWS deploy path with CloudFront, an ALB, ECS or Lambda, and RDS. Must run another plan/execute/observe cycle on the SAME project. History used. Board grows. after_observe must be allowed to replan while cycle < MAX_CYCLES (today graph.py returns qa at cycle>=1 even though MAX_CYCLES=2 — that is a product bug if complex work still has open todos).\n";
    s += "E) TODO UI: during plan/replan the TODO list is visible without clicking a chevron. Status can update (pending/in progress/done). No raw tool JSON in the main thread.\n";
    s += "Surgical Add a web app, an API, and Postgres, connected. is OPTIONAL extra, not the headline generate.\n";
    s
}

fn observe_prompt(which) {
    let p = "";
    p += ctx();
    p += live_gates();
    p += "PHASE: ";
    p += which;
    p += ". You do NOT implement features unless a one-line blocker is still open at Finish.\n";
    p += "1) Confirm servers. Start make dev-server and Vite --host 127.0.0.1 --port 5173 if down.\n";
    p += "2) Walk docs/qa-critic.md on ~1280x800 and ~390x844. Fill all 10 friendliness scores with one evidence sentence each. Quietness now requires visible TODOs, not a hidden activity dump.\n";
    p += "3) 10-step UI bugs audit from the RESET sheet (complex generate, simple, hello, multi-turn, refresh/narrow).\n";
    p += "4) Dump slim __TINKERBOARD__ (items, views[0] connectors, messages, running, chatCollapsed) plus captured SSE phases to docs/qa-reports/latest/live-model.json.\n";
    p += "5) Grep server/app for StateGraph vs create_agent. Confirm OPENCODE_KEY is not in the JS bundle or chat POST body.\n";
    p += "6) Write docs/qa-reports/latest.md with scores, average, pass/fail vs bar, open bugs (id/severity/repro/screenshot/status). Fail closed if the complex generate, hello, TODO visibility, or multi-turn gate cannot be proven. Do not inflate scores. Do not copy the old PASS from observe-2.\n";
    p
}

phase("Observe");
let r0 = agent(observe_prompt("Observe (first critic, RESET gates)"), #{ label: "qa-observe", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Observe/QA critic failed. Resume after inspecting /workflows."); }

phase("Replan");
let p1 = "";
p1 += ctx();
p1 += live_gates();
p1 += "PHASE: Replan. Read docs/qa-reports/latest.md. Write docs/qa-reports/qa-replan.md with an ordered patch list: blockers first, then majors, then any friendliness dimension < 4. Include file hints.\n";
p1 += "Likely product work if Observe failed closed:\n";
p1 += "- Chat UI: show plan TODOs in the open thread (ChatPanel StatusRow / new todo list). Emit a first-class todos SSE event from plan/replan/observe if needed (sse.ts + App.tsx).\n";
p1 += "- Greeting path: plan must not treat hello as Add hello. Skip tool execute when there is no board work; finish with a spoken reply. Unfreeze always.\n";
p1 += "- Multi-turn: after_observe should use MAX_CYCLES (raise to 3 if complex AWS still has open todos). Update test_after_observe_qa_when_cycle_1. Follow-up user messages already restart the graph with history — keep that, and make plan/execute use the existing board.\n";
p1 += "- Empty-state PROMPTS in ChatPanel: one natural architecture/AWS question and one simple surgical.\n";
p1 += "- Hunt TypeError 'int' object is not subscriptable if it leaked into activity.\n";
p1 += "Do not edit product code in this phase.\n";
let r1 = agent(p1, #{ label: "qa-replan", capability_mode: "read-only" });
if r1 == () || !r1.success { pause("verification", "Replan agent failed. Resume after inspecting /workflows."); }

phase("Fix");
let p2 = "";
p2 += ctx();
p2 += live_gates();
p2 += "PHASE: Fix. Read docs/qa-reports/qa-replan.md and latest.md. Fix every blocker and major, and any friendliness dimension scored under 4.\n";
p2 += "Required product behavior even if the critic was incomplete:\n";
p2 += "1) Visible TODOs: user can read the plan list while the turn is running. Update ChatPanel + SSE. Keep Codex-quiet (no tool JSON).\n";
p2 += "2) hello / unrelated: must not stick. No fallback_todos that turn the user text into a fake Add todo. Finish with a spoken sentence. running false. Board unchanged.\n";
p2 += "3) Multi-turn ReACT: after_observe replans while cycle < MAX_CYCLES. Bump MAX_CYCLES if 2 waves cannot finish an AWS architecture. Tests in server/tests/test_observe.py must match. Follow-up turns see history + current diagram.\n";
p2 += "4) Complex architecture prompts must produce a connected board, not only a spoken essay. Plan todos are board edits (Add ALB, Add RDS, Connect ...).\n";
p2 += "5) Empty-state prompts: natural architecture question + simple surgical.\n";
p2 += "Do not mock chat. Do not reintroduce create_agent. Run make test after patches. Restart uvicorn if graph/nodes changed (reload should pick it up).\n";
let r2 = agent(p2, #{ label: "qa-fix", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Fix agent failed. Resume after inspecting /workflows."); }

phase("Observe-2");
let r3 = agent(observe_prompt("Observe-2 (re-score RESET gates after fixes)"), #{ label: "qa-rescore", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Observe-2 failed. Resume after inspecting /workflows."); }

phase("Finish");
let p4 = "";
p4 += ctx();
p4 += live_gates();
p4 += "PHASE: Finish. Read docs/qa-reports/latest.md. Write docs/qa-reports/finish.md. If the pass bar AND live gates hold, state PASS and how to run. If not, list exact remaining work. Do not inflate scores.\n";
let r4 = agent(p4, #{ label: "qa-finish", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Finish agent failed. Resume after inspecting /workflows."); }

complete(#{
    summary: "Reset TinkerBoard QA loop finished. Read docs/qa-reports/latest.md and docs/qa-reports/finish.md.",
    qa_report: "docs/qa-reports/latest.md",
    finish: "docs/qa-reports/finish.md",
});
