let meta = #{
    name: "tinkerboard-choices",
    description: "Three architecture options with tradeoffs, approval gate, shimmer rings, trust zones, then QA+patch",
    when_to_use: "Add 3-choice architecture approval, wait rings, trust boundaries, then critic and patch",
    phases: [
        #{ title: "Graph", detail: "Propose 3 designs, choice on second POST, phase summaries" },
        #{ title: "UI", detail: "Approval cards, keys 1-3, rainbow wait ring, quiet tools" },
        #{ title: "Zones", detail: "Isoflow rectangles + labels as trust boundaries" },
        #{ title: "Observe", detail: "Chrome critic: choices, keys, zones, edge cases" },
        #{ title: "Fix", detail: "Patch blockers, majors, scores under 4" },
        #{ title: "Observe-2", detail: "Re-score until ship bar or remaining list" },
        #{ title: "Finish", detail: "Pass bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF: docs/qa-reports/choices-brief.md — follow it. QA sheet: docs/qa-critic.md\n";
    s += "App: http://127.0.0.1:5173/ proxies /api to http://127.0.0.1:8000\n";
    s += "Hard rules:\n";
    s += "- fossflow Isoflow only. No Paper.js. No TINKERBOARD_LLM=fake. No create_agent / create_react_agent.\n";
    s += "- OpenCode Go via OPENCODE_KEY. Never print or send the key to the browser.\n";
    s += "- Chat left 300px, project top, canvas right. Freeze EXPLORABLE_READONLY while drawing; EDITABLE on done/error/Stop/await-choice.\n";
    s += "- First architecture POST does not draw. Second POST with choice:1|2|3 draws. hello and surgical skip the gate.\n";
    s += "- Phase UI text is event.phase.summary (task sentence). Never show Planning, Working, or Checking as the label.\n";
    s += "- Tool lines only under collapsed chevron. Rainbow shimmer ring on wait + focused approval card. Keys 1/2/3, Enter, Escape.\n";
    s += "- Trust zones: views[0].rectangles (id, from, to, color) plus textBoxes labels. Rectangle schema has no title.\n";
    s += "- window.__TINKERBOARD__ should also expose choices, awaitingChoice, phaseSummary when live.\n";
    s += "- Vite is 127.0.0.1:5173. Chrome MCP: isolated context, select_page before clicks. Screenshot filePath into the repo may be denied.\n";
    s += "- Pass bar: dims >= 4, avg >= 4.2, 0 blockers, 0 majors. Fail closed on missing live evidence.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES (fresh empty project unless noted):\n";
    s += "A Propose: photo-sharing AWS prompt. Exactly 3 options with tradeoffs. items stay 0. done.await=choice. Cards + shimmer. Keys 1/2/3 documented.\n";
    s += "B Approve key 2 (or click option 2). Board draws. items>=4, connectors>=3, rectangles>=2, spoken reply. Phase summaries were task sentences while waiting.\n";
    s += "C Keyboard: 1 then Enter; Escape cancels a new propose with 0 items. 4/0 do not approve.\n";
    s += "D Hello: no choice cards, plan->finish, items 0. Surgical Add a CDN skips the 3-gate (may still edit).\n";
    s += "E Tools quiet: open thread has no search_icons / JSON / TypeError. Chevron may hold tool lines.\n";
    s += "F 390px: cards usable; 1/2/3 still work. Reduced-motion: no animation (emulate if possible).\n";
    s += "G Stop during propose or draw unfreezes. Refresh persists awaiting choices if you stored them.\n";
    s
}

phase("Graph");
let p0 = "";
p0 += ctx();
p0 += "PHASE GRAPH. Inspect server/app (main.py ChatRequest, graph.py, nodes/plan.py, execute.py, diagram.py, tools.py) first.\n";
p0 += "Implement: ChatRequest.choice optional 1-3. SSE phase includes summary. SSE choices. done.await. propose or plan emits 3 options for empty-board architecture; after_plan/after_propose skips execute until choice is set. Second request with choice runs execute using that option's todos (real Add/Connect titles, never fallback_todos(user[:80])). hello still empty todos -> finish. Tests: after_plan/propose, choice 400, parse 3 options, hello skip. pytest must pass. Do not mock chat.\n";
let r0 = agent(p0, #{ label: "choices-graph", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Graph agent failed."); }

phase("UI");
let p1 = "";
p1 += ctx();
p1 += "PHASE UI. ChatPanel + App.tsx + sse.ts + app.css/tokens.css.\n";
p1 += "Waiting: show phase.summary inside a shimmering rainbow conic-gradient ring (light to dark). Reduced-motion: static chlorite ring.\n";
p1 += "Approval cards for live.choices: title, summary, tradeoffs, zones, key 1/2/3. Focused card shimmer ring. Keys 1/2/3 select, Enter confirm (POST choice), Escape cancel. Click works. Composer disabled or still Stop while awaiting? Prefer Stop/Escape cancel, Send disabled until resolved.\n";
p1 += "Tool activity stays behind StatusChevron collapsed by default. TODOs stay visible. Do not label the row Planning/Working/Checking.\n";
p1 += "Wire streamChat to send choice on confirm. Persist choices on the live turn so refresh can restore the gate if you store them on the project.\n";
let r1 = agent(p1, #{ label: "choices-ui", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "UI agent failed."); }

phase("Zones");
let p2 = "";
p2 += ctx();
p2 += "PHASE ZONES. diagram.py + tools + execute prompt. FossFLOW rectangle = {id, from:{x,y}, to:{x,y}, color?}. Labels via textBoxes {id, tile, content}. Add add_rectangle (and optional add_text) or include rectangles/textBoxes in replace_diagram compact. Chosen architecture must draw >=2 zones (public vs data at minimum). Tests in test_diagram.py. Execute prompt: after approval, place items inside zones; do not skip rectangles. pytest green.\n";
let r2 = agent(p2, #{ label: "choices-zones", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Zones agent failed."); }

phase("Observe");
let p3 = "";
p3 += ctx();
p3 += live_gates();
p3 += "PHASE OBSERVE. Do not implement features. Confirm servers. Chrome isolated context. Walk docs/qa-critic.md including the new choices/wait-ring/trust gates and edge cases (wrong key, Escape, hello, surgical, 390px, Stop). Score 10 dims. Dump __TINKERBOARD__ to docs/qa-reports/latest/live-model.json. Write docs/qa-reports/latest.md. Fail closed if you cannot open the app or prove 3 choices + a chosen draw.\n";
let r3 = agent(p3, #{ label: "choices-qa", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Observe failed."); }

phase("Fix");
let p4 = "";
p4 += ctx();
p4 += live_gates();
p4 += "PHASE FIX. Read latest.md. Fix every blocker/major and any dim < 4. Also fix: plan fallback_todos using the raw user sentence; execute 12-step cap with 0 items; Done on an empty board. Do not mock chat. make test. Restart is uvicorn --reload.\n";
let r4 = agent(p4, #{ label: "choices-fix", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Fix failed."); }

phase("Observe-2");
let p5 = "";
p5 += ctx();
p5 += live_gates();
p5 += "PHASE OBSERVE-2. Re-walk on a NEW isolated context. Do not copy the previous PASS. Update latest.md and live-model.json. Skeptic: 3 cards, key 2 draws zones, hello skips, tools collapsed, phase summary not Planning.\n";
let r5 = agent(p5, #{ label: "choices-rescore", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p6 = "";
p6 += ctx();
p6 += live_gates();
p6 += "PHASE FINISH. Read latest.md. Write docs/qa-reports/finish.md. PASS only with live evidence for choices + approve + rectangles. Do not inflate scores.\n";
let r6 = agent(p6, #{ label: "choices-finish", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Finish failed."); }

complete(#{
    summary: "Choices/approval/trust workflow finished. Read docs/qa-reports/latest.md and docs/qa-reports/finish.md.",
    qa_report: "docs/qa-reports/latest.md",
    finish: "docs/qa-reports/finish.md",
    brief: "docs/qa-reports/choices-brief.md",
});
