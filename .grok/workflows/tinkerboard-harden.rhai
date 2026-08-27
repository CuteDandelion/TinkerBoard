let meta = #{
    name: "tinkerboard-harden",
    description: "QA+patch for chat/canvas plus security and fault-tolerance critics. No login.",
    when_to_use: "Score TinkerBoard UX, security, and fault tolerance, then patch — without adding auth",
    phases: [
        #{ title: "Observe", detail: "Chrome UX: choices, quiet chat, stream deltas, tooltips" },
        #{ title: "Critics", detail: "Security and fault-tolerance scorecards in parallel" },
        #{ title: "Replan", detail: "Ordered patches; auth stays out of scope" },
        #{ title: "Fix", detail: "Blockers, majors, dims under 4 — still no login" },
        #{ title: "Observe-2", detail: "Re-score UX, security, and FT" },
        #{ title: "Finish", detail: "Ship bar across three reports" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "Brief: docs/qa-reports/harden-brief.md. Sheet: docs/qa-critic.md\n";
    s += "App: http://127.0.0.1:5173/ -> FastAPI http://127.0.0.1:8000\n";
    s += "NO AUTH: do not add login, signup, sessions, OAuth, CSRF, or browser API keys.\n";
    s += "Hard rules: fossflow Isoflow; no Paper.js; no TINKERBOARD_LLM=fake; no create_agent; OPENCODE_KEY never in the browser or logs.\n";
    s += "Pass: friendliness every dim >= 4, avg >= 4.2; same for security and fault-tolerance scorecards; 0 blockers; 0 majors.\n";
    s += "Vite 127.0.0.1:5173. Chrome: isolated context, select_page before clicks. Fail closed without live evidence.\n";
    s
}

fn ux_gates() {
    let s = "";
    s += "UX GATES (fresh empty project unless noted):\n";
    s += "A 3 choices on the photo-sharing AWS prompt; items 0 until approve; keys 1/2/3 Enter Escape.\n";
    s += "B Approve option 2: items>=4 connectors>=3 rectangles>=2; spoken reply includes WHY (not only a parts list).\n";
    s += "C Hello skips the gate. Surgical Add a CDN skips the 3-gate; prior nodes remain.\n";
    s += "D Quiet: open thread has no TODO dump and no tool JSON. Expand Done to see progress + tools.\n";
    s += "E Streaming: hello or finish produces multiple SSE event:token over time (record timestamps). One blob is a fail.\n";
    s += "F Hover a node: tooltip with name+description. Always-on Isoflow balloons alone fail this gate.\n";
    s += "G Stop unfreezes. Phase labels are task sentences, never Planning/Working/Checking.\n";
    s
}

phase("Observe");
let p0 = "";
p0 += ctx();
p0 += ux_gates();
p0 += "PHASE OBSERVE. Do not implement. Drive Chrome. Fill the 10 friendliness scores. Walk UI bugs + UX gates A-G. Dump __TINKERBOARD__ to docs/qa-reports/latest/live-model.json. Write docs/qa-reports/latest.md. Note token event count and whether todos were in the open thread.\n";
let r0 = agent(p0, #{ label: "harden-observe", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Observe failed."); }

phase("Critics");
let sec = "";
sec += ctx();
sec += "PHASE SECURITY CRITIC. Read-only plus curl. Do NOT add login. Score the 10 security dimensions in docs/qa-critic.md from server/app/main.py llm.py tools.py graph.py state.py, web slimDiagram, .gitignore, docker-compose.yml, and a live POST /api/chat/stream body (confirm no OPENCODE_KEY, icons []). Write docs/qa-reports/security.md with the table, average, residuals (prompt injection, Docker 0.0.0.0), pass/fail. Fail closed if you cannot prove key isolation.\n";
let ft = "";
ft += ctx();
ft += "PHASE FAULT-TOLERANCE CRITIC. Score the 10 FT dimensions. Live: Stop mid-run; hello; missing-key path if you can without destroying .env (or cite 503 code); corrupt/quota from storage.ts; error boundaries in main.tsx / IsoflowBoard; finish.py token_delta / multiple token events; spoken vs model.items. Write docs/qa-reports/fault-tolerance.md. Do not add auth. Do not add a fake LLM.\n";
let critics = parallel([
    #{ prompt: sec, label: "harden-security", capability_mode: "all" },
    #{ prompt: ft, label: "harden-fault", capability_mode: "all" },
]);
if critics[0] == () || (critics[0].success != true) { pause("verification", "Security critic failed."); }
if critics[1] == () || (critics[1].success != true) { pause("verification", "Fault-tolerance critic failed."); }

phase("Replan");
let p1 = "";
p1 += ctx();
p1 += "PHASE REPLAN. Read latest.md, security.md, fault-tolerance.md. Write docs/qa-reports/harden-replan.md: blockers, majors, dims < 4. Explicit section Out of scope: login. File hints for quiet TODOs, spoken why, hover tooltips, token deltas, freeze, redaction. No product edits.\n";
let r1 = agent(p1, #{ label: "harden-replan", capability_mode: "read-only" });
if r1 == () || !r1.success { pause("verification", "Replan failed."); }

phase("Fix");
let p2 = "";
p2 += ctx();
p2 += "PHASE FIX. Read harden-replan.md. Patch blockers/majors/dims<4. Allowed: collapse TODOs under the chevron; finish prompt why; hover tooltips; token deltas; freeze; public_error; quota copy; spoken/board match. FORBIDDEN: login, sessions, OAuth, CSRF, browser keys. make test. Do not mock chat.\n";
let r2 = agent(p2, #{ label: "harden-fix", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Fix failed."); }

phase("Observe-2");
let p3 = "";
p3 += ctx();
p3 += ux_gates();
p3 += "PHASE OBSERVE-2. Re-walk UX A-G on a new isolated Chrome context. Re-score security.md and fault-tolerance.md if Fix touched those areas (key isolation, abort, tokens). Update latest.md. Do not copy old PASS. Do not add login.\n";
let r3 = agent(p3, #{ label: "harden-rescore", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p4 = "";
p4 += ctx();
p4 += "PHASE FINISH. Read latest.md, security.md, fault-tolerance.md. Write docs/qa-reports/finish.md: three pass/fail tables (friendliness, security, FT). PASS only with live evidence. List residuals (no auth by design, Docker 0.0.0.0, prompt injection). Do not implement login.\n";
let r4 = agent(p4, #{ label: "harden-finish", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Finish failed."); }

complete(#{
    summary: "Harden QA loop finished (no login). Read latest.md, security.md, fault-tolerance.md, finish.md.",
    qa_report: "docs/qa-reports/latest.md",
    security: "docs/qa-reports/security.md",
    fault_tolerance: "docs/qa-reports/fault-tolerance.md",
    finish: "docs/qa-reports/finish.md",
});
