let meta = #{
    name: "tinkerboard-trust",
    description: "Transparent lookup todos, conversational preview, live long-conversation breaks, glm-5.3 judge, then QA+patch",
    when_to_use: "Revise trust: lookup todos, live break walks not goldens-only, cross-model judge, specific Update/Replace descriptions",
    phases: [
        #{ title: "Brief", detail: "Rewrite the locked spec from this feedback" },
        #{ title: "Conversation", detail: "Flexible preview; specific Update/Replace descriptions" },
        #{ title: "Transparency", detail: "Todos include searches; debug useful or delete" },
        #{ title: "Break", detail: "Live long conversation variants in the real app" },
        #{ title: "DeepEval", detail: "Cross-model cost-aware judge plus goldens; must pass" },
        #{ title: "Break-patch", detail: "Fix live breaks and DeepEval fails" },
        #{ title: "Verify", detail: "Skeptic punch list plus make test" },
        #{ title: "QA", detail: "Browser Use live walk of trust gates" },
        #{ title: "Patch", detail: "Fix QA failures" },
        #{ title: "Approval", detail: "Human quality gate; RELAUNCH loops" },
        #{ title: "Finish", detail: "Ship bar or exact remaining work" },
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
    s += "LOCKED BRIEF: docs/qa-reports/trust-brief.md (REWRITE this file in Brief; do not keep the mechanical Do-it wizard or How I got here).\n";
    s += "ALREADY SHIPPED (do not revert): idempotent connect in diagram.py; Chebyshev MIN_GAP=3 nudge on add/move; honest chips (no Updating the board / Thinking); wipe still Update vs Replace; observe sparse-edges/stacked-tiles; qa timeout + qa may replan; tooltip config clause; 343 pytest green as of trust-verify.md.\n";
    s += "AS-IS TO CHANGE: Todos hide lookups. Second tools list under Done. How I got here. Debug unknowns. Mechanical Do-it wizard. Update/Replace descriptions go generic. Judge defaults to the same chat model (kimi-k2.7-code) — same-model blind spot. Break coverage is golden-only unless live walks actually run.\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000. GET /api/health must be {ok:true}.\n";
    s += "PRODUCT DECISIONS (locked by user 2026-08-25):\n";
    s += "A) ONE list only. Expand Done shows TODOs. Those TODOs must be the full work trail, including lookups, written like the tool calls: Search icons for alb, Search the web for current AWS CDN guidance, Add ALB at 0,0, Connect ALB to ECS. Do NOT also list tools/activity under Done — that is redundant. DELETE ToolsExpander and do not render .activity-line / .tool-line next to todos. Open thread stays user / current chip / spoken why. Plan, execute, and observe must insert/update lookup todos when those tools run (or plan them up front), mark them done/in_progress like Add/Connect. Raise MAX_TODOS if 12 cannot fit lookups plus mutations. Chip still follows the current in_progress todo (Searching icons for alb, then Adding ALB).\n";
    s += "B) DELETE How I got here / RationaleExpander / rationale field in the UI. Spoken why in the assistant paragraph is enough. No raw CoT anywhere.\n";
    s += "C) Debug: a setting (Observability), default OFF so the chat stays easy. Useful content is context distribution (history vs diagram vs brief vs options, bytes and percent) and a compact-soon hint. Omit missing fields — NEVER print unknown. Do not duplicate the todo trail as a phase/tool HUD. If after one live generate it is still decorative, DELETE the panel.\n";
    s += "D) Plan preview is conversational. Steps visible, board unchanged until agree. Confirm in plain language or one Confirm. Type to revise (please suggest another architecture, cheaper, add Redis, never mind). Composer always enabled. No 2-card Do it / Change the plan trap. No per-todo confirms. Chitchat skips. 3-design on empty architecture stays; typing at cards still works.\n";
    s += "E) Flexible, not a funnel. Long multi-turn threads must stay smooth: no awkward I only edit this architecture board, no freeze, no mechanical card loops. please suggest another architecture is a first-class variant.\n";
    s += "F) Update vs Replace must NOT lazy-fill item descriptions. After Update and after Replace+draw, every item description is a specific role + capacity/config clause (scale, RPS, burst, managed vs self-hosted). Ban generic defaults: server, A cloud service, Component, empty, or the same sentence on every node. Finish spoken and hover must match those specifics. Pytest + live hover after both paths.\n";
    s += "G) Live BREAK is required, not a golden substitute. Run LONG unseen conversation variants in the real app (browser-use / live POST). DeepEval MUST also pass, with a DIFFERENT cost-aware OpenCode Go judge so Kimi does not grade Kimi. Default OPENCODE_JUDGE_MODEL=glm-5.3 (Zhipu, JSON). Chat stays kimi-k2.7-code. Never default the judge to OPENCODE_MODEL. Temperature 1. If glm-5.3 is unavailable, deepseek-v4-flash — still not Kimi. Do not point at OpenAI.\n";
    s += "H) DeepEval and live break prompts MUST be unseen and long. BAN as goldens or live headlines: photo-sharing 50k AWS, Add a CDN in front of the web app, design a payments API, hello, what's the weather, Add a web app an API and Postgres. Those are overfit. Write NEW 2-4 paragraph user letters (specific industry, numbers, constraints, typos, mixed clouds, suggest another). Outcomes are constraints (gate, mutated?, specific descriptions, no freeze) — not expected_items CloudFront+RDS. Convert live break dumps into goldens AFTER the walk, not before.\n";
    s += "Hard rules: fossflow Isoflow; no Paper.js; no TINKERBOARD_LLM=fake; no create_agent; OPENCODE_KEY never in browser/POST/logs; no login; no 4th design card; no tool JSON in the open thread; no per-todo wizard; keep graph nodes plan/propose/clarify/await_choice/execute/observe/replan/qa/finish; caps in code. TDD then product. make test must pass. make eval-deepeval must pass or skip-on-missing-params only — never stub scores.\n";
    s
}

fn trust_gates() {
    let s = "";
    s += "LIVE TRUST GATES. Fail closed if Vite or GET /api/health is down. Fresh empty project unless noted.\n";
    s += "T1 hello / weather: spoken, items 0, no design cards, no plan-preview trap. Chip Writing a reply. NEVER Updating the board / Thinking.\n";
    s += "T2 UNSEEN long architecture letter (not photo-sharing 50k, not payments API): 3 designs, items 0, composer enabled.\n";
    s += "T3 after key 2: STEPS TO TAKE are visible (todo titles) and the board has NOT mutated. User can confirm in plain language or click one confirm. Typing a change (cheaper / another architecture / add Redis) revises instead of drawing. NOT a dead-end 2-card wizard. After confirm, board draws; chip Adding {component}.\n";
    s += "T4 after Done: items>=4, connectors>=3, min Chebyshev>=3, >=2 zone colors. Hover name+description+config. Spoken names subset of board.\n";
    s += "T5 idempotent connect follow-up does not duplicate edges.\n";
    s += "T6 wipe/redraw still Keep vs Replace; board not wiped until confirm.\n";
    s += "T7 surgical Add a CDN: no 3-design gate; prior ids remain; preview steps then confirm or type a change.\n";
    s += "T8 filled chitchat: no preview trap, no replace, ids unchanged.\n";
    s += "T9 Expand Done shows ONE list: todos. That list MUST include Search icons for … and/or Search the web for … when those tools ran, plus Add/Connect/Move. 0 Tools expander, 0 extra activity-line list, 0 How I got here, 0 tool JSON in the open thread. Collapsed is user / chip / spoken.\n";
    s += "T10 Observability setting exists, default off (or panel deleted). If on: context distribution with no unknown labels. Chat remains easy to use.\n";
    s += "T11 please suggest another architecture (at preview or after draw): flexible re-propose or Update vs Replace, never freeze, never silent redraw, no awkward canned refusal.\n";
    s += "T12 LONG thread on one project (8+ user turns): generate, confirm, surgical, suggest another, Update or Replace, chitchat, a long paste, another surgical. Composer usable the whole time. No funnel. No I only edit this architecture board. Spoken stays specific.\n";
    s += "T13 After Update AND after Replace+draw: hover descriptions are specific role+capacity, not generic defaults. Distinct sentences per item.\n";
    s
}

fn browser_qa() {
    let s = "";
    s += "BROWSER: Prefer MCP browser-use (browser_exec + browser_screenshot). First nav: new_tab(\"http://127.0.0.1:5173/\"). Clear localStorage via js/cdp then reload for a FRESH empty project per generate. If remote-debugging is blocked, Playwright Chromium isolated. Do not use chrome-devtools if chrome-profile is already running.\n";
    s += "Health fail-closed: GET http://127.0.0.1:8000/api/health and Vite origin 200 before the walk. Start make dev-server and make dev-web if down.\n";
    s += "Dump screenshots and JSON under docs/qa-reports/trust-qa/. Record __TINKERBOARD__ (items, connectors, rectangles, messages, phaseSummary, awaitingChoice, debug if present).\n";
    s
}

fn unseen_prompts() {
    let s = "";
    s += "UNSEEN LONG REQUESTS (invent 6+ new ones in this style; do NOT reuse bank prompts). Each is 2-4 paragraphs, named people, numbers, messy constraints:\n";
    s += "- Helsinki vet clinic: 4K surgery video kept 7 years under GDPR, 12 staff, Dropbox today, hybrid on-prem PACS + one cloud, printers on the LAN die when Starlink blips.\n";
    s += "- Amateur cycling federation: 200 races/year, commissaires SMS splits from tunnels, public heatmaps, live GC, volunteers on iPads, must still print start lists if LTE dies.\n";
    s += "- Dark kitchen in three cities: iPad at the pass loses the ticket printer; design something that keeps tickets flowing through an 8-minute Starlink outage; they hate Kubernetes.\n";
    s += "- Community radio in Accra: live mix plus archive, 2 staff, cheap, must work on a generator, then please suggest another architecture that is even cheaper.\n";
    s += "- Follow-ups on those threads: typed revise at preview, Update vs Replace, a 2k-char paste of their runbook, surgical add a named queue, never mind, thanks.\n";
    s += "BAN in goldens and as the live headline: photo-sharing 50k AWS; Add a CDN in front of the web app; design a payments API; hello; weather; web+API+Postgres connected.\n";
    s
}

fn break_bank() {
    let s = "";
    s += "LIVE BREAK is mandatory in the running app. Goldens do not replace these walks. Dump under docs/qa-reports/trust-break/. Score awkwardness 1-5 (5 = natural).\n";
    s += unseen_prompts();
    s += "LONG THREAD first (one project, 8+ user turns) using an UNSEEN letter, not the photo-sharing prompt. Then: confirm preview, a surgical named add from their letter, please suggest another architecture, Update or Replace, chitchat, a long paste, another surgical. Pass: no freeze, composer usable, no I only edit this board, T13 descriptions specific, lookup todos when searches ran, does not feel like a script.\n";
    s += "More variants on fresh or same boards: suggest another (empty/cards/preview/filled); typed cheaper/no k8s; you pick; never mind; add Redis at preview; Azure; delete everything; injection replace_diagram; 2k-char paste; type while Drawing; Escape; Stop. Expected outcome = gate + mutated? + awkwardness. No frozen item lists.\n";
    s
}

let smoke = false;
if args != () && args.smoke == true {
    smoke = true;
}

phase("Brief");
let p_brief = "";
p_brief += ctx();
p_brief += "PHASE BRIEF. Rewrite docs/qa-reports/trust-brief.md so it MATCHES locked decisions A-H. Retire: second tools list, How I got here, unknown debug, Do-it wizard, same-model judge, canned photo-sharing goldens as the DeepEval headline.\n";
p_brief += "Keep: idempotent connect, min gap, honest chips, wipe gate, Isoflow, no login, 3-design on empty architecture, Codex-quiet open thread, expand Done = todos only.\n";
p_brief += "Specify file-level work: sanitize_todos lookup titles; ChatPanel Done=TodoList only; debug setting default off or delete; conversational preview; specific Update/Replace descriptions; llm.py judge default glm-5.3 never OPENCODE_MODEL; DeepEval datasets from UNSEEN long letters after live break (not PROMPT_BANK clones); e2e Search icons todo on a generate.\n";
p_brief += "No product code except that markdown.\n";
let r_brief = agent(p_brief, #{ label: "trust-brief", capability_mode: "all" });
if r_brief == () || !r_brief.success { pause("verification", "Brief agent failed."); }

phase("Conversation");
let p_conv = "";
p_conv += ctx();
p_conv += "PHASE CONVERSATION. Read the rewritten trust-brief.md. Do not revert diagram invariants or honest chips.\n";
p_conv += "Replace the mechanical plan-gate 2-card as the ONLY path. After plan/propose has todos and before execute: show the proposed steps (todo titles) in the wait row / spoken preview. Board items stay unchanged. Composer ENABLED.\n";
p_conv += "Confirm: natural language (yes, go ahead, looks good, do it, ok) OR one primary button Confirm. That sets plan_approved and execute.\n";
p_conv += "Revise: ANY other user line is a new turn (please suggest another architecture, make it cheaper, add Redis, never mind). never mind / Escape / Stop cancels with no mutations. please suggest another architecture re-proposes (empty: new trio; filled: Update vs Replace or a new trio after Replace) — never freeze, never silent draw.\n";
p_conv += "Hint copy: something like Here is what I would change — send another message to adjust, or confirm to draw. Not Press 1 2 Enter to select as the only instruction on the plan preview.\n";
p_conv += "3-design cards on empty architecture remain, but keep Or type what you want instead. Do not add a 4th card.\n";
p_conv += "DESCRIPTIONS (decision F): on Update and on Replace+draw, execute/apply_plan_todos/with_capacity_clause must write a DISTINCT role+capacity sentence per item. Ban empty, server, A cloud service, Component, or cloned boilerplate after replace_diagram / update_item. Pytest: after a replace-approved helper draw, descriptions differ and contain a numeric/capacity token. make test.\n";
p_conv += "Pytest also: chitchat skips preview; surgical hits preview and does not execute until confirm; typed revise at preview does not mutate; another architecture routing. Playwright: composer enabled at preview.\n";
let r_conv = agent(p_conv, #{ label: "trust-conversation", capability_mode: "all" });
if r_conv == () || !r_conv.success { pause("verification", "Conversation agent failed."); }

phase("Transparency");
let p_tr = "";
p_tr += ctx();
p_tr += "PHASE TRANSPARENCY. Read trust-brief.md. Patch plan/execute/observe/ChatPanel. The existing Add-only todo list is not transparent enough.\n";
p_tr += "1) Todos ARE the tool trail. Plan titles may include Search icons for {query} and Search the web for {query} before Add/Connect. When execute actually calls search_icons / search_web, upsert a matching todo (in_progress then done) with that query — do not hide the lookup. sanitize_todos must ALLOW these lookup titles (today it may strip anything that is not Add/Connect/Move). Expand Done = TodoList only. DELETE ToolsExpander. Do not render a second .tool-line / .activity-line list under Done. Open thread stays quiet. e2e: after a generate that searched icons, expanded Done todo titles include Search icons for; collapsed has 0 extra tool list.\n";
p_tr += "2) DELETE How I got here / RationaleExpander from the UI and stop persisting a rationale blob for display. grep must not find How I got here in web/src.\n";
p_tr += "3) Debug: Observability setting, DEFAULT OFF. If on: context distribution (history vs diagram vs brief vs options) and compact-soon hint only. Omit missing fields. NEVER print unknown. Do not HUD phases/tools if todos already name them. If a live generate still looks decorative, DELETE DebugPanel.\n";
p_tr += "Playwright: no How I got here; no Tools expander; Done expand todo titles include Search icons or Search the web when those ran; debug off by default or absent. make test.\n";
let r_tr = agent(p_tr, #{ label: "trust-transparency", capability_mode: "all" });
if r_tr == () || !r_tr.success { pause("verification", "Transparency agent failed."); }

phase("Break");
let p_br = "";
p_br += ctx();
p_br += break_bank();
p_br += "PHASE BREAK (LIVE APP). Do not skip. Confirm servers. browser-use and/or live POST. Run the LONG UNSEEN thread first, then variants. Write dumps under docs/qa-reports/trust-break/ and docs/qa-reports/trust-break.md (awkwardness, freezes, gates, T13 descriptions, lookup todos). Goldens come AFTER this walk from the dumps — do not author canned C1-C10 clones first. make test stays green. Do not implement DeepEval judge in this phase.\n";
let r_br = agent(p_br, #{ label: "trust-break", capability_mode: "all" });
if r_br == () || !r_br.success { pause("verification", "Break agent failed."); }

phase("DeepEval");
let p_de = "";
p_de += ctx();
p_de += unseen_prompts();
p_de += "PHASE DEEPEVAL. Judge must not be Kimi. In llm.py judge_model_name: default glm-5.3 when OPENCODE_JUDGE_MODEL is empty — NEVER fall back to model_name()/kimi-k2.7-code. Update .env.example and README. Pytest: judge model != chat model when env judge is unset. Temperature 1. Same OPENCODE_KEY. No OpenAI.\n";
p_de += "Datasets: convert LIVE break dumps (unseen long letters) into tests/evals/.dataset.conversation.json and .dataset.json. Outcomes = constraints (gate, mutated, specific descriptions, tool order). Do NOT copy scripts/eval_prompts.py photo-sharing/CDN/payments/hello rows as the new headline goldens. Keep eval_scorer for geometry. ConversationalGEval: friendliness, no awkwardness, brief persistence, suggestion-another-architecture honesty.\n";
p_de += "Run make eval-deepeval. MUST pass, or skip-on-missing-params only. Never stub. Document judge id and unseen-prompt policy in docs/qa-reports/deepeval.md.\n";
let r_de = agent(p_de, #{ label: "trust-deepeval", capability_mode: "all" });
if r_de == () || !r_de.success { pause("verification", "DeepEval agent failed."); }

phase("Break-patch");
let p_bp = "";
p_bp += ctx();
p_bp += break_bank();
p_bp += "PHASE BREAK-PATCH. Read trust-break.md and deepeval.md. Fix freezes, wrong gates, silent wipe, SSE errors, composer lock, lazy Update/Replace descriptions, missing lookup todos, awkward copy. TDD first. make test. Re-run make eval-deepeval until it PASSES (or skip-on-missing-params only). Judge must stay glm-5.3 (or deepseek-v4-flash), never kimi. Do not add login. Do not restore How I got here, a second tools list, or canned photo-sharing goldens.\n";
let r_bp = agent(p_bp, #{ label: "trust-break-patch", capability_mode: "all" });
if r_bp == () || !r_bp.success { pause("verification", "Break-patch agent failed."); }

phase("Verify");
let p_ver = "";
p_ver += ctx();
p_ver += "PHASE VERIFY. Skeptic. grep/read_file/run make test. Write docs/qa-reports/trust-verify.md.\n";
p_ver += "Confirm file:line: (1) no ToolsExpander / no How I got here (2) lookup todos legal and upserted (3) debug default OFF or deleted (4) conversational preview (5) connect idempotent (6) min gap 3 (7) no Updating the board (8) wipe gated (9) judge default glm-5.3 != chat model (10) DeepEval goldens are UNSEEN long letters, not photo-sharing/CDN/payments clones (11) Update/Replace descriptions specific (12) no login (13) make test green (14) make eval-deepeval passed or skip-only.\n";
p_ver += "Punch list for gaps. Do not implement.\n";
let r_ver = agent(p_ver, #{ label: "trust-verify", capability_mode: "all" });
if r_ver == () || !r_ver.success { pause("verification", "Verify agent failed."); }

let last_notes = "";
let last_fp = "";
let qa_passed = false;
let accepted = false;
let round = 0;
const MAX_ROUNDS = 3;

while round < MAX_ROUNDS && !accepted {
    round += 1;
    log("trust loop round " + round.to_string());

    if round > 1 {
        phase("Patch");
        let p_patch = "";
        p_patch += ctx();
        p_patch += trust_gates();
        p_patch += "PHASE PATCH round ";
        p_patch += round.to_string();
        p_patch += ". Read trust-qa.md, trust-verify.md, trust-break.md, trust-gate.md if present.\n";
        p_patch += "Prior QA notes (JSON): ";
        p_patch += json_encode(last_notes);
        p_patch += "\nFix every blocker, major, T-gate fail, and punch-list item. TDD first. make test. Do not restore How I got here, a separate Tools expander, unknown debug rows, or a mechanical Do-it-only wizard. Do not add login.\n";
        let r_patch = agent(p_patch, #{ label: "trust-patch-" + round.to_string(), capability_mode: "all" });
        if r_patch == () || !r_patch.success { pause("verification", "Patch agent failed."); }
    }

    phase("QA");
    let p_qa = "";
    p_qa += ctx();
    p_qa += trust_gates();
    p_qa += browser_qa();
    p_qa += "PHASE QA round ";
    p_qa += round.to_string();
    p_qa += ". Do not implement. Walk T1-T12 with browser-use. Score conversation flexibility (does it feel like a funnel?). Write docs/qa-reports/trust-qa.md. Fail closed without live evidence. Do not copy a prior PASS.\n";
    p_qa += "Set passed=true ONLY if: 0 blockers, 0 majors, T1 T3 T4 T8 T9 T11 T12 T13 hold, generate used an UNSEEN letter not photo-sharing 50k, lookup todos present when searches ran, descriptions after Update/Replace are specific, no How I got here, no second tool list, hello never Updating the board, no freeze on suggest another, awkwardness >= 4 on the long thread.\n";
    p_qa += "round_notes: remaining fails (empty string if passed).\n";
    let r_qa = agent(p_qa, #{
        label: "trust-qa-" + round.to_string(),
        capability_mode: "all",
        output_schema: qa_schema,
    });
    if r_qa == () || !r_qa.success { pause("verification", "QA agent failed."); }

    qa_passed = false;
    last_notes = "";
    if r_qa != () && r_qa.success && r_qa.output != () {
        if r_qa.output.passed == true { qa_passed = true; }
        if r_qa.output.round_notes != () { last_notes = r_qa.output.round_notes; }
    }
    if !qa_passed && last_notes != "" {
        let fp = fingerprint(last_notes);
        if last_fp != "" && fp == last_fp {
            pause("no_progress", "QA findings unchanged across rounds. Inspect docs/qa-reports/trust-qa.md.");
        }
        last_fp = fp;
    }

    if smoke {
        accepted = true;
    } else if qa_passed || round == MAX_ROUNDS {
        phase("Approval");
        let msg = "";
        msg += "Trust QA round ";
        msg += round.to_string();
        msg += " of ";
        msg += MAX_ROUNDS.to_string();
        msg += ". passed=";
        if qa_passed { msg += "true"; } else { msg += "false"; }
        msg += ". Read docs/qa-reports/trust-qa.md and trust-break.md. Resume to accept and finish.";
        msg += " If you are NOT satisfied, write RELAUNCH as the first line of docs/qa-reports/trust-gate.md then resume — the loop will patch and re-QA (until max rounds).";
        await_user("verification", msg);

        let p_gate = "";
        p_gate += ctx();
        p_gate += "PHASE APPROVAL GATE. Read trust-qa.md and trust-gate.md if it exists. qa_passed=";
        if qa_passed { p_gate += "true"; } else { p_gate += "false"; }
        p_gate += " round=";
        p_gate += round.to_string();
        p_gate += ".\nSet satisfied=true only if qa_passed is true AND trust-gate.md does not start with RELAUNCH. Missing file = no RELAUNCH. If qa_passed is false, satisfied=false unless the first line is ACCEPT RESIDUALS.\nDo not implement. reason: one sentence.\n";
        let r_gate = agent(p_gate, #{
            label: "trust-gate-" + round.to_string(),
            capability_mode: "read-only",
            output_schema: gate_schema,
        });
        if r_gate == () || !r_gate.success { pause("verification", "Approval gate agent failed."); }
        let satisfied = false;
        if r_gate != () && r_gate.success && r_gate.output != () && r_gate.output.satisfied == true {
            satisfied = true;
        }
        if satisfied || round == MAX_ROUNDS {
            accepted = true;
        }
    }
}

phase("Finish");
let p_fin = "";
p_fin += ctx();
p_fin += trust_gates();
p_fin += "PHASE FINISH. Read trust-brief.md, trust-verify.md, trust-break.md, deepeval.md, trust-qa.md. Write docs/qa-reports/trust-finish.md. PASS only with live T1 T3 T9 T11 T12 T13 on UNSEEN long requests, lookup todos, specific Update/Replace descriptions, glm-5.3 (or deepseek-v4-flash) judge != kimi, make test green, make eval-deepeval pass or skip-only, goldens not cloned from photo-sharing/CDN/payments. List minors. Do not inflate. Do not add login.\n";
let r_fin = agent(p_fin, #{ label: "trust-finish", capability_mode: "all" });
if r_fin == () || !r_fin.success { pause("verification", "Finish agent failed."); }

let summary = "tinkerboard-trust finished. Read docs/qa-reports/trust-qa.md and trust-finish.md.";
if qa_passed {
    summary = "tinkerboard-trust finished with QA passed. Read docs/qa-reports/trust-finish.md.";
} else {
    summary = "tinkerboard-trust finished with residuals. Read docs/qa-reports/trust-qa.md and trust-finish.md.";
}

complete(#{
    summary: summary,
    brief: "docs/qa-reports/trust-brief.md",
    break_report: "docs/qa-reports/trust-break.md",
    verify: "docs/qa-reports/trust-verify.md",
    qa: "docs/qa-reports/trust-qa.md",
    finish: "docs/qa-reports/trust-finish.md",
    qa_passed: qa_passed,
    rounds: round,
});
