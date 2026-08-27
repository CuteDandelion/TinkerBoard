let meta = #{
    name: "tinkerboard-trust-6",
    description: "Patch Replace wipe, Update descriptions, leftover execute, then live unseen QA+patch",
    when_to_use: "After tinkerboard-trust-5 T12/T13 FAIL: Replace stacked, Update copy lazy, leftover Stop",
    phases: [
        #{ title: "Punch", detail: "Lock the three product bugs from QA round 3" },
        #{ title: "Replace", detail: "Replace+confirm wipes then draws; no stacking" },
        #{ title: "Descriptions", detail: "Update rewrites copy from the letter; no template sentences" },
        #{ title: "Leftover", detail: "No mangled Connect todos; leftover execute cannot trap the turn" },
        #{ title: "Verify", detail: "Skeptic plus make test" },
        #{ title: "QA", detail: "Browser Use unseen long thread: T12 T13" },
        #{ title: "Patch", detail: "Fix QA failures" },
        #{ title: "Approval", detail: "Human quality gate" },
        #{ title: "Finish", detail: "Ship bar or remaining work" },
    ],
};

let qa_schema = #{
    "type": "object",
    "required": ["passed", "blockers", "majors", "round_notes"],
    "properties": #{
        "passed": #{ "type": "boolean" },
        "blockers": #{ "type": "integer", "minimum": 0 },
        "majors": #{ "type": "integer", "minimum": 0 },
        "round_notes": #{ "type": "string" },
        "report_path": #{ "type": "string" },
    },
};

let gate_schema = #{
    "type": "object",
    "required": ["satisfied", "reason"],
    "properties": #{
        "satisfied": #{ "type": "boolean" },
        "reason": #{ "type": "string" },
    },
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED: docs/qa-reports/trust-brief.md. FAIL evidence: docs/qa-reports/trust-qa.md (round 3, Aosta). Break: docs/qa-reports/trust-break.md.\n";
    s += "App: Vite http://127.0.0.1:5173/ -> FastAPI http://127.0.0.1:8000. GET /api/health {ok:true}. Start make dev-server and make dev-web if down.\n";
    s += "DO NOT REVERT: lookup todos, conversational Confirm (not Do it/Change the plan), no How I got here, no Tools expander, observability default off, glm-5.3 judge, kimi-k2.7-code chat, Isoflow, no login, no 4th card, unseen long letters (ban photo-sharing 50k / Add a CDN / payments API / hello as headlines).\n";
    s += "PUNCH (must fix):\n";
    s += "B1 Replace+draw stacked. After Replace then Confirm, OLD item ids must be gone. New architecture only. replace_approved execute must replace_diagram or clear then add — never add_item onto the previous board. Tests: filled board + replace_approved + confirm -> item ids disjoint from prior.\n";
    s += "B2 Update/Replace descriptions. Update must rewrite existing item descriptions from the current brief/letter (role + capacity numbers from the user text). Ban plant-specific {name} work operators actually run, Dedicated {name} capacity, In-memory cache in front of the primary store as the whole description, empty, A cloud service. Distinct sentences. Hover matches.\n";
    s += "M1 Leftover execute. sanitize_todos must drop Connect/Move titles whose names are not on the board (mangled revise leftovers). after_observe/qa must not replan forever on impossible connects. Stopped chips must not linger as the live chip after a later Done. Cap replan when the observation is a missing name that will not appear.\n";
    s += "M2 Named surgical: a turn that names a new component (raspberry pi, MQTT broker, vineyard gateway) must hit plan preview with an Add todo, not finish Kept {title} with 0 new items.\n";
    s += "M3 Update after suggest-another must apply the letter (scale, capacity rewrite) or a short delta — not interview What would you like to update with a multiple-choice. Chip must not flash Drafting three designs on Update/keep.\n";
    s += "TDD then product. make test. Hard rules unchanged from trust-brief (Isoflow, no create_agent, key on server).\n";
    s
}

fn unseen() {
    let s = "";
    s += "UNSEEN letter (invent a NEW one, not Aosta, not Oaxaca, not Akureyri, not photo-sharing): 2-4 paragraphs, named person, numbers, typo, no k8s. Then long thread: 3 cards -> Confirm -> looks good -> named surgical -> suggest another -> Update (must rewrite copy) -> Replace path on a second project or after a fresh generate: Replace -> pick -> looks good MUST wipe. Score T12 T13.\n";
    s
}

fn browser_qa() {
    let s = "";
    s += "BROWSER: MCP browser-use. First nav new_tab(\"http://127.0.0.1:5173/\"). localStorage.clear then reload. Playwright isolated if CDP blocked. Fail closed if health down.\n";
    s += "Dumps: docs/qa-reports/trust-6-qa/. Record items, ids, descriptions, connectors, awaitingChoice.\n";
    s
}

let smoke = false;
if args != () && args.smoke == true {
    smoke = true;
}

phase("Punch");
let p0 = "";
p0 += ctx();
p0 += "PHASE PUNCH. Write docs/qa-reports/trust-6-brief.md: B1 B2 M1 M2 M3 with file hints (graph after_propose/execute replace_approved, diagram.replace_diagram, with_capacity_clause, sanitize_todos, finish update path, plan named-add). No product code except that markdown.\n";
let r0 = agent(p0, #{ label: "trust6-punch", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Punch agent failed."); }

phase("Replace");
let p1 = "";
p1 += ctx();
p1 += "PHASE REPLACE. Read trust-6-brief.md. TDD first. When replace_approved and the user confirmed the plan, execute MUST start from an empty board (replace_diagram or clear items/connectors/rectangles) then draw. Prior ids must not remain. Pytest: filled model + replace_approved + plan_approved -> after execute helper, no prior ids. make test. Do not revert Confirm-only preview.\n";
let r1 = agent(p1, #{ label: "trust6-replace", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Replace agent failed."); }

phase("Descriptions");
let p2 = "";
p2 += ctx();
p2 += "PHASE DESCRIPTIONS. Read trust-6-brief.md. Update path (choice 1 on replace gate, or intent update) must call update_item / rewrite descriptions from the user letter + brief scale. Ban the template strings in trust-qa.md B2. Distinct per item. Replace+draw new items must use letter numbers (not 4k users, not plant-specific {name}). Pytest on update rewrite and replace descriptions. make test.\n";
let r2 = agent(p2, #{ label: "trust6-descriptions", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Descriptions agent failed."); }

phase("Leftover");
let p3 = "";
p3 += ctx();
p3 += "PHASE LEFTOVER + SURGICAL + UPDATE CHIP. (1) sanitize_todos / observe: drop Connect/Move todos whose endpoints are not on the board; do not replan them. (2) Named add in user text -> surgical plan with Add {name}, not empty Kept title. (3) After Update keep, phase is not Drafting three designs. (4) UI: a later Done/reply must not leave a live Stopped chip on the open turn. Pytest + a small ChatPanel test if needed. make test.\n";
let r3 = agent(p3, #{ label: "trust6-leftover", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Leftover agent failed."); }

phase("Verify");
let p4 = "";
p4 += ctx();
p4 += "PHASE VERIFY. Skeptic. grep/read_file/make test. Write docs/qa-reports/trust-6-verify.md. Checks: replace clears prior ids; update rewrites descriptions; impossible connect todos dropped; named add plans; Update chip not Drafting three; no login; lookup todos still legal. Punch list. Do not implement.\n";
let r4 = agent(p4, #{ label: "trust6-verify", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Verify agent failed."); }

let last_notes = "";
let last_fp = "";
let qa_passed = false;
let accepted = false;
let round = 0;
const MAX_ROUNDS = 3;

while round < MAX_ROUNDS && !accepted {
    round += 1;
    log("trust-6 loop round " + round.to_string());
    if round > 1 {
        phase("Patch");
        let p_patch = "";
        p_patch += ctx();
        p_patch += unseen();
        p_patch += "PHASE PATCH round ";
        p_patch += round.to_string();
        p_patch += ". Read docs/qa-reports/trust-6-qa.md. Notes: ";
        p_patch += json_encode(last_notes);
        p_patch += "\nFix every blocker/major. TDD. make test. Do not revert Confirm preview or lookup todos.\n";
        let r_patch = agent(p_patch, #{ label: "trust6-patch-" + round.to_string(), capability_mode: "all" });
        if r_patch == () || !r_patch.success { pause("verification", "Patch failed."); }
    }

    phase("QA");
    let p_qa = "";
    p_qa += ctx();
    p_qa += unseen();
    p_qa += browser_qa();
    p_qa += "PHASE QA round ";
    p_qa += round.to_string();
    p_qa += ". Walk T12 T13 on an UNSEEN letter. Also: hello still Writing a reply; lookup todos if searches ran; Replace ids disjoint from prior; Update hover copy changed toward the letter. Write docs/qa-reports/trust-6-qa.md. passed=true only if 0 blockers, T13 holds (no stacking, descriptions specific after Update AND Replace), leftover execute did not require Stop, awkwardness >= 4.\n";
    let r_qa = agent(p_qa, #{
        label: "trust6-qa-" + round.to_string(),
        capability_mode: "all",
        output_schema: qa_schema,
    });
    if r_qa == () || !r_qa.success { pause("verification", "QA failed."); }
    qa_passed = false;
    last_notes = "";
    if r_qa != () && r_qa.success && r_qa.output != () {
        if r_qa.output.passed == true { qa_passed = true; }
        if r_qa.output.round_notes != () { last_notes = r_qa.output.round_notes; }
    }
    if !qa_passed && last_notes != "" {
        let fp = fingerprint(last_notes);
        if last_fp != "" && fp == last_fp {
            pause("no_progress", "QA findings unchanged. Read docs/qa-reports/trust-6-qa.md.");
        }
        last_fp = fp;
    }
    if smoke {
        accepted = true;
    } else if qa_passed || round == MAX_ROUNDS {
        phase("Approval");
        let msg = "tinkerboard-trust-6 QA round " + round.to_string() + "/3 passed=";
        if qa_passed { msg += "true"; } else { msg += "false"; }
        msg += ". Read docs/qa-reports/trust-6-qa.md. Resume to finish. RELAUNCH in docs/qa-reports/trust-6-gate.md first line to patch again (until max rounds).";
        await_user("verification", msg);
        let p_gate = "";
        p_gate += ctx();
        p_gate += "Read docs/qa-reports/trust-6-qa.md and trust-6-gate.md if present. qa_passed=";
        if qa_passed { p_gate += "true"; } else { p_gate += "false"; }
        p_gate += ". satisfied=true only if qa_passed and file does not start RELAUNCH. Missing file = no RELAUNCH. If qa_passed false, satisfied=false unless first line ACCEPT RESIDUALS.\n";
        let r_gate = agent(p_gate, #{
            label: "trust6-gate-" + round.to_string(),
            capability_mode: "read-only",
            output_schema: gate_schema,
        });
        if r_gate == () || !r_gate.success { pause("verification", "Gate failed."); }
        let satisfied = false;
        if r_gate != () && r_gate.success && r_gate.output != () && r_gate.output.satisfied == true {
            satisfied = true;
        }
        if satisfied || round == MAX_ROUNDS { accepted = true; }
    }
}

phase("Finish");
let p_fin = "";
p_fin += ctx();
p_fin += "PHASE FINISH. Write docs/qa-reports/trust-6-finish.md. PASS only with live Replace ids disjoint + Update descriptions rewritten + no Stop required on the generate. List minors. Do not add login.\n";
let r_fin = agent(p_fin, #{ label: "trust6-finish", capability_mode: "all" });
if r_fin == () || !r_fin.success { pause("verification", "Finish failed."); }

complete(#{
    summary: "tinkerboard-trust-6 finished. Read docs/qa-reports/trust-6-qa.md and trust-6-finish.md.",
    brief: "docs/qa-reports/trust-6-brief.md",
    qa: "docs/qa-reports/trust-6-qa.md",
    finish: "docs/qa-reports/trust-6-finish.md",
    qa_passed: qa_passed,
    rounds: round,
});
