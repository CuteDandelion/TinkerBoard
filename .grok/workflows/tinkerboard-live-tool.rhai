let meta = #{
    name: "tinkerboard-live-tool",
    description: "One-at-a-time surgical draw, gated replace, live LLM evals (10/20/50), architecture quality critics",
    when_to_use: "Live-per-tool chip, surgical vs replace approval, comprehensive QA critics and live evals",
    phases: [
        #{ title: "Status", detail: "Current-tool chip; Done expands todos only" },
        #{ title: "Surgical", detail: "One mutating tool per step; descriptions; replace needs approval" },
        #{ title: "Evals", detail: "Live OpenCode runs n=10/20/50, variety + edges, evals.md" },
        #{ title: "Critics", detail: "Friendliness, architecture quality, evals scorecards in parallel" },
        #{ title: "Fix", detail: "Patch blockers, majors, dims under 4, failed H-N" },
        #{ title: "Observe-2", detail: "Re-walk H-N + critics on a new isolated Chrome context" },
        #{ title: "Finish", detail: "Ship bar across latest.md and evals.md" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF: docs/qa-reports/live-tool-brief.md rev 2. Sheet: docs/qa-critic.md (friendliness + architecture quality + evals critics).\n";
    s += "App: http://127.0.0.1:5173/ -> FastAPI http://127.0.0.1:8000\n";
    s += "NO AUTH: do not add login, signup, sessions, OAuth, CSRF, or browser API keys.\n";
    s += "Hard rules: fossflow Isoflow; no Paper.js; no TINKERBOARD_LLM=fake; no create_agent; OPENCODE_KEY never in the browser or logs.\n";
    s += "Open thread: user / current-tool chip / spoken why. Expand Done: todos ONLY — no duplicate tool-call list.\n";
    s += "One mutating tool per model step. add_item requires a non-empty description. replace_diagram on a non-empty board waits for approval.\n";
    s += "Chrome: isolated context. If list_pages fails because chrome-profile is already running, npx chrome-devtools start --isolated.\n";
    s += "Pass: friendliness, architecture quality, and evals critics each every dim >= 4, avg >= 4.2; 0 blockers; 0 majors; gates H-N with evidence.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES:\n";
    s += "H Chip tracks the current component, never Placing Web App and API for the whole wave.\n";
    s += "I One-at-a-time: >=2 event:diagram with increasing items or connectors before finish.\n";
    s += "J Todos: after first add_item that todo is done; not all in_progress from execute start.\n";
    s += "K Live evals: make eval-live with the run n (default 20). Surgical live item F1 and connector F1 mean >= 0.8. Description coverage >= 0.8. Gold-only is a fail.\n";
    s += "L Expand Done: todo-item >= 1 and activity-line count 0.\n";
    s += "M Redraw the whole board from scratch on a non-empty board does not wipe until approve.\n";
    s += "N After a 3-item surgical, every item has name + non-empty description; hover tooltip name+description; zones if present have distinct colors + labels.\n";
    s += "Keep harden A 3-choices items 0, B approve draws, C hello/surgical skip 3-gate, E tokens, F tooltip, G Stop.\n";
    s
}

let sample_n = 20;
if args != () {
    let n = args.n;
    if n != () {
        if n == 10 || n == 20 || n == 50 {
            sample_n = n;
        }
    }
}
log("live eval n=" + sample_n.to_string());

phase("Status");
let p0 = "";
p0 += ctx();
p0 += "PHASE STATUS. Inspect ChatPanel.tsx StatusRow, sse.ts latestMutatingActivity, execute.py todo marking.\n";
p0 += "Running chip = current mutating tool. Lookups do not steal the chip. Never first-two-Add Placing X and Y.\n";
p0 += "When the row is not running, expand Done renders TodoList only. Do not render ActivityLines under Done — tool lines and todos are redundant.\n";
p0 += "While running, expand may show todos (plan) only. pytest/UI tests if present. make test. Do not mock chat.\n";
let r0 = agent(p0, #{ label: "live-status", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Status agent failed."); }

phase("Surgical");
let p1 = "";
p1 += ctx();
p1 += "PHASE SURGICAL. Inspect execute.py _filter_tool_calls, EXECUTE_PROMPT, tools.py add_item and _replace_refusal, propose/choices path.\n";
p1 += "Keep at most ONE mutating tool call per model step so the board paints one component at a time with its label and description.\n";
p1 += "add_item must fail closed if description is empty. Execute prompt: short role description on every item; do not batch three add_item in one response.\n";
p1 += "replace_diagram on a board that already has items must NOT apply. Emit an approval (reuse choices / await_choice: Keep surgical vs Replace board). User text like redraw from scratch still waits for that approve.\n";
p1 += "Empty-board 3-design gate stays. After approve, draw surgically one item at a time, not one replace_diagram dump.\n";
p1 += "Zone rectangles: distinct colors + textBox labels. pytest for filter cap, empty description, replace refusal. make test.\n";
let r1 = agent(p1, #{ label: "live-surgical", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Surgical agent failed."); }

phase("Evals");
let p2 = "";
p2 += ctx();
p2 += "PHASE EVALS. Live OpenCode is REQUIRED. n=";
p2 += sample_n.to_string();
p2 += " (args.n 10, 20, or 50; this run uses that n).\n";
p2 += "Implement or extend scripts/eval_live.py + eval_scorer.py + eval_report.py. Prompt bank >= 50 covering architecture, surgical, greeting, multi-turn, edge (redraw/replace, delete everything, typo postgers, missing names, mixed-cloud).\n";
p2 += "Run the first n prompts for real against POST /api/chat/stream. Save raw dumps under docs/qa-reports/evals/live/. Score correctness (item P/R/F1, connector F1, rectangle hit, tools, chip coverage, spoken faithfulness, description coverage, icon non-default) AND quality (label, zone colors, zone labels, spacing, surgical preserve, one-at-a-time).\n";
p2 += "Write docs/qa-reports/evals.md with separate slices. No single accuracy headline. make eval still scores gold fixtures. make eval-live N=";
p2 += sample_n.to_string();
p2 += " runs live. If OPENCODE_KEY is missing, exit 2 and this phase must fail (do not stub live rows).\n";
p2 += "Surgical live mean item F1 and connector F1 must be computed. Architecture missing-edges gold still fails connector F1.\n";
let r2 = agent(p2, #{ label: "live-evals", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Evals failed or OPENCODE_KEY missing. Resume after a real live run."); }

phase("Critics");
let ux = "";
ux += ctx();
ux += live_gates();
ux += "PHASE FRIENDLINESS CRITIC. Drive Chrome isolated. Score the 10 user-friendliness dims. Walk UI bugs + gates H-N (and A-C, E-G). Dump __TINKERBOARD__ and SSE timing to docs/qa-reports/latest/live-model.json. Write friendliness table into docs/qa-reports/latest.md. Fail closed without live evidence.\n";
let aq = "";
aq += ctx();
aq += "PHASE ARCHITECTURE QUALITY CRITIC. Score the 10 architecture-quality dims in docs/qa-critic.md from live screenshots + model (labels, descriptions, connectors, zone colors, zone labels, spacing, surgical honesty, one-at-a-time, spoken vs board, chip honesty). Append the table to docs/qa-reports/latest.md. Fail closed if you cannot open a drawn board.\n";
let ev = "";
ev += ctx();
ev += "PHASE EVALS CRITIC. Read docs/qa-reports/evals.md and live dumps. Score the 10 evals-critic dims. Confirm n live rows (not gold-only), variety, surgical F1 bars, description coverage, replace gated, one-at-a-time, reporting. Append the evals critic table to evals.md or latest.md. Gold-only is a fail.\n";
let critics = parallel([
    #{ prompt: ux, label: "critic-ux", capability_mode: "all" },
    #{ prompt: aq, label: "critic-architecture", capability_mode: "all" },
    #{ prompt: ev, label: "critic-evals", capability_mode: "all" },
]);
if critics[0] == () || (critics[0].success != true) { pause("verification", "Friendliness critic failed."); }
if critics[1] == () || (critics[1].success != true) { pause("verification", "Architecture quality critic failed."); }
if critics[2] == () || (critics[2].success != true) { pause("verification", "Evals critic failed."); }

phase("Fix");
let p4 = "";
p4 += ctx();
p4 += live_gates();
p4 += "PHASE FIX. Read latest.md and evals.md. Patch blockers, majors, dims under 4, failed H-N. Allowed: ChatPanel Done list, execute filter, add_item description, replace approval, eval harness, zone colors. FORBIDDEN: login, create_agent, fake LLM, dumping tool lines back under Done, un-gated replace_diagram on a live board. make test. Re-run a short live surgical if you touch execute. Do not mock chat.\n";
let r4 = agent(p4, #{ label: "live-fix", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Fix failed."); }

phase("Observe-2");
let p5 = "";
p5 += ctx();
p5 += live_gates();
p5 += "PHASE OBSERVE-2. New isolated Chrome context. Re-walk H-N. Re-score friendliness, architecture quality, and evals critics. Do not copy old PASS. Update latest.md, live-model.json, evals.md. Re-run make eval-live only if Fix changed scoring or execute (same n=";
p5 += sample_n.to_string();
p5 += ").\n";
let r5 = agent(p5, #{ label: "live-rescore", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p6 = "";
p6 += ctx();
p6 += "PHASE FINISH. Read latest.md and evals.md. Write docs/qa-reports/finish.md: friendliness table, architecture-quality table, evals-critic table, gates H-N, live n, residuals. PASS only with live evidence. Do not inflate scores. Do not implement unless a one-line H-N miss is still open and you can fix it here.\n";
let r6 = agent(p6, #{ label: "live-finish", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Finish failed."); }

complete(#{
    summary: "Live-per-tool rev2 finished. Read latest.md, evals.md, finish.md.",
    brief: "docs/qa-reports/live-tool-brief.md",
    qa_report: "docs/qa-reports/latest.md",
    evals: "docs/qa-reports/evals.md",
    finish: "docs/qa-reports/finish.md",
    n: sample_n,
});
