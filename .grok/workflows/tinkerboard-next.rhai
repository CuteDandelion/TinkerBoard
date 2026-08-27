let meta = #{
    name: "tinkerboard-next",
    description: "Land architecture brief, placement/on-prem gate, DeepEval on OpenCode Go, then patch and live QA",
    when_to_use: "After conversation/FT ship: persist design brief, on-prem/none/you-pick, stratified DeepEval on Go, then patch+QA, no login",
    phases: [
        #{ title: "Brief", detail: "Lock the delivery spec from the discussion" },
        #{ title: "Architecture-brief", detail: "Persist chosen design; finish/replace quote it" },
        #{ title: "Placement-gate", detail: "On-prem / no preference; none-of-these vs type vs you-pick" },
        #{ title: "Polish", detail: "Capacity in descriptions; OPENCODE_BASE_URL; small FT leftovers" },
        #{ title: "DeepEval", detail: "Stratified goldens, Go judge, two pytest suites" },
        #{ title: "Verify", detail: "pytest plus skeptic punch list against the locked brief" },
        #{ title: "Patch", detail: "Close DeepEval and verify residuals" },
        #{ title: "QA", detail: "Live walk: brief, placement, gates, surgical, hello" },
        #{ title: "Fix", detail: "Patch blockers, majors, dims under 4" },
        #{ title: "Observe-2", detail: "Re-walk on a fresh isolated context" },
        #{ title: "Finish", detail: "Ship bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF (write then follow): docs/qa-reports/next-brief.md\n";
    s += "Sheet: docs/qa-critic.md. Existing evals: docs/qa-reports/evals.md, scripts/eval_prompts.py, server/app/eval_scorer.py\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000\n";
    s += "Hard rules:\n";
    s += "- fossflow Isoflow only. No Paper.js. No TINKERBOARD_LLM=fake. No create_agent / create_react_agent.\n";
    s += "- OPENCODE_KEY stays on the server. Never in the browser, POST bodies, or logs.\n";
    s += "- No login, signup, sessions, OAuth, CSRF, or browser API keys.\n";
    s += "- Keep the 3-card gate (keys 1/2/3). Do NOT add a 4th on-prem/none/I'll-type card.\n";
    s += "- Do NOT add idempotency keys, retry layers, load simulators, or a per-node YAML inspector.\n";
    s += "- Graph caps stay in code (MAX_CYCLES=3, 12 tools/wave, 12 todos). Do not put them in .env.\n";
    s += "- Keep make eval / eval_scorer for board geometry. DeepEval does not replace them.\n";
    s += "- TDD: extend server/tests (and web e2e if UI) before product code. make test must pass.\n";
    s += "- In-progress graph: plan/propose/clarify/await_choice/execute/observe/replan/qa/finish. Finish it; do not rewrite from scratch.\n";
    s += "- Vite 127.0.0.1:5173. Chrome MCP: isolated context, select_page before clicks. Fail closed without live evidence.\n";
    s += "- Pass: conversation dims >= 4, avg >= 4.2; friendliness same; 0 blockers; 0 majors. Do not copy a prior PASS.\n";
    s
}

fn live_gates() {
    let s = "";
    s += "LIVE GATES (fresh empty project unless noted). Fail closed if Vite or GET /api/health is down.\n";
    s += "N1 Vague payments API -> one placement/clarify question, items 0, no 3 cards.\n";
    s += "N2 On-prem (or I don't want a cloud) -> 3 on-prem-class designs, not an AWS trio. Chip Pick a design. No 4th card.\n";
    s += "N3 Photo-sharing AWS 50k -> 3 AWS-class cards. None of these -> NEW trio, items 0. Typed constraints at the composer accepted.\n";
    s += "N4 You pick / just recommend one on an empty design ask -> skips cards, draws one, finish says why.\n";
    s += "N5 Approve key 2: chip Drawing {title}; board mutates; finish quotes the architecture brief (title + why), not a name list only.\n";
    s += "N6 After draw: I don't like this -> Update vs Replace cards QUOTE the current brief. Update keeps ids; Replace then a new trio contrasting the old brief.\n";
    s += "N7 Surgical Add a CDN skips 3-gate; prior nodes remain; tooltip/description has a capacity clause if scale was in the brief.\n";
    s += "N8 hello skips; Stop/Escape at cards unfreezes, items 0. Error outcome chip is not Stopped.\n";
    s
}

phase("Brief");
let p_brief = "";
p_brief += ctx();
p_brief += "PHASE BRIEF. Read-only plus write ONE spec file. Read graph.py, nodes/common.py (clarify_question, fallback_options, replace_approval_options), finish.py, plan.py, propose.py, llm.py, eval_prompts.py, evals.md, docs/qa-reports/conversation.md, security.md, fault-tolerance.md.\n";
p_brief += "Write docs/qa-reports/next-brief.md covering ALL of:\n";
p_brief += "1) Conversation workflow: intake 0-1 (placement: AWS/GCP/Azure/on-prem/no preference) -> 3 designs IN THAT CLASS -> await choice (1/2/3, type=constraints, none=new trio, you pick=skip to one design, Escape=cancel). After a board: surgical vs Update vs Replace. Replace re-proposes contrasting the old brief.\n";
p_brief += "2) Architecture brief persisted on the project/graph state after first pick: title, 2-3 sentence summary, placement, scale, tradeoffs, zones. Finish after update/replace is brief+delta. Update/Replace cards quote the current brief.\n";
p_brief += "3) Capacity: extra clause in item description (autoscale/RPS), tooltip already shows description. No config panel.\n";
p_brief += "4) .env: OPENCODE_KEY, OPENCODE_MODEL, OPENCODE_BASE_URL, optional OPENCODE_TIMEOUT_S and OPENCODE_JUDGE_MODEL. Caps stay in code.\n";
p_brief += "5) FT leftovers optional (error chip not Stopped, quota on New, Isoflow Reload, execute timeout). Idempotency not in scope.\n";
p_brief += "6) DeepEval: two suites (Golden surgical/hello vs ConversationalGolden). Architecture goldens are CONSTRAINTS not CloudFront+RDS lists. Stratify to fix n=20 bias (hello 6-8, surgical 12-15 several seeds, arch 10-12 mixed choice keys, conversation 10-12). Judge is OpenCode Go (temperature=1, JSON parse). Keep eval_scorer. Do not generate 50 frozen architecture node lists.\n";
p_brief += "7) Delivery order: A brief persist, B placement/gate, C descriptions, D env, E FT optional, F DeepEval last.\n";
p_brief += "No product code in this phase except the brief markdown.\n";
let r_brief = agent(p_brief, #{ label: "next-brief", capability_mode: "all" });
if r_brief == () || !r_brief.success { pause("verification", "Brief agent failed."); }

phase("Architecture-brief");
let p_a = "";
p_a += ctx();
p_a += "PHASE ARCHITECTURE-BRIEF (delivery A). Read docs/qa-reports/next-brief.md first.\n";
p_a += "Persist a short architecture brief after a design is chosen (propose pick or equivalent). Store it in graph state AND on the client project so refresh/next turn still has it (storage.ts Project type + POST if needed).\n";
p_a += "replace_approval_options summaries must quote the current brief (Keep the {title}… / Replace the {title}…), not the thin Keep nodes / Wipe copy.\n";
p_a += "finish.py FINISH_PROMPT and _fallback: if a brief exists, speak brief+delta (what changed) not a name list. After replace, contrast old vs new. Never invent nodes off the canvas.\n";
p_a += "propose.py: after replace, prompt must contrast with the old brief, not 'empty board' only.\n";
p_a += "Pytest: brief round-trips; finish fallback includes brief title; replace cards mention it. make test. Do not touch DeepEval yet. Do not add a 4th choice card.\n";
let r_a = agent(p_a, #{ label: "next-brief-impl", capability_mode: "all" });
if r_a == () || !r_a.success { pause("verification", "Architecture-brief implementer failed."); }

phase("Placement-gate");
let p_b = "";
p_b += ctx();
p_b += "PHASE PLACEMENT-GATE (delivery B). Read next-brief.md. The architecture brief from A must already exist — use it, do not revert A.\n";
p_b += "Clarify: first question is placement, not only AWS/GCP/Azure. Options: AWS, GCP, Azure, on-prem, no preference. Scale question only if placement is known and scale is missing. Skip when the user already specified placement. 'You pick' / no preference means the agent chooses placement then still shows THREE designs in that class.\n";
p_b += "fallback_options and PROPOSE_PROMPT must follow placement class. On-prem trio is one-VM / HA pair / k8s-in-DC (or equivalent), not one on-prem card in an AWS trio.\n";
p_b += "Await choice: keep exactly 3 design cards. Composer stays the type-constraints path. Keep none of these -> new trio (not collapsed into freeform-only). Phrase 'you pick' / 'just recommend one' skips cards and draws one recommended design, then finish says why. Hint under cards: Or type what you want instead.\n";
p_b += "Do not add a 4th card. Pytest for clarify_question on-prem; fallback on-prem class; reject still new trio; you-pick routing. Playwright if the hint is UI. make test.\n";
let r_b = agent(p_b, #{ label: "next-placement", capability_mode: "all" });
if r_b == () || !r_b.success { pause("verification", "Placement-gate implementer failed."); }

phase("Polish");
let p_c = "";
p_c += ctx();
p_c += "PHASE DESCRIPTIONS (delivery C). Read next-brief.md. Do not revert A/B.\n";
p_c += "When adding items during execute / apply_plan_todos, append a short capacity clause to description when the brief has scale (example: API (ECS): 2-4 tasks, ~500 rps). Tooltip already shows name+description in IsoflowBoard — do not add a config panel or new metadata store unless description overflows, in which case a notes string on the item is enough.\n";
p_c += "Numbers must be consistent with the brief scale. Pytest: descriptions nonempty and include a numeric/range token after an architecture draw helper. make test.\n";
let p_d = "";
p_d += ctx();
p_d += "PHASE ENV + FT MINORS (delivery D and optional E). Read next-brief.md, llm.py, .env.example, ChatPanel.tsx StatusRow, storage.ts adoptProject, IsoflowBoard BoardErrorBoundary, execute.py / propose.py timeouts.\n";
p_d += "Env: OPENCODE_BASE_URL from env defaulting to https://opencode.ai/zen/go/v1; optional OPENCODE_TIMEOUT_S used by plan/propose wait_for and execute/finish LLM calls; optional OPENCODE_JUDGE_MODEL documented for DeepEval later. Do NOT put MAX_CYCLES or CORS in env. Update .env.example and README one-liners.\n";
p_d += "FT leftovers (small, allowed): (1) StatusRow: outcome error is not labeled Stopped — use Error or the public sentence. (2) adoptProject must not wipe a quota SAVE_ERROR banner. (3) BoardErrorBoundary Reload button like RootErrorBoundary. (4) asyncio.wait_for around execute_model / finish astream using OPENCODE_TIMEOUT_S default 70. Do not add auth. Pytest for public_error/redaction still pass. make test.\n";
let polish = parallel([
    #{ prompt: p_c, label: "next-descriptions", capability_mode: "all" },
    #{ prompt: p_d, label: "next-env-ft", capability_mode: "all" },
]);
if polish[0] == () || (polish[0].success != true) { pause("verification", "Descriptions agent failed."); }
if polish[1] == () || (polish[1].success != true) { pause("verification", "Env/FT agent failed."); }

phase("DeepEval");
let p_f = "";
p_f += ctx();
p_f += "PHASE DEEPEVAL (delivery F). Read next-brief.md, scripts/eval_prompts.py, server/app/eval_scorer.py, docs/qa-reports/evals.md, .grok/skills/deepeval/SKILL.md (metrics, datasets, traced-evals, synthetic-data).\n";
p_f += "Do NOT replace make eval. Do NOT freeze architecture as CloudFront+RDS expected_items. Do NOT call OpenAI. Judge is OpenCode Go.\n";
p_f += "Add server extra: deepeval in pyproject optional-dependencies eval or dev. Implement:\n";
p_f += "- server/tests/evals/judge.py: DeepEvalBaseLLM wrapping ChatOpenAI like app.llm.make_chat_model, api_key OPENCODE_KEY, base_url OPENCODE_BASE_URL, model OPENCODE_JUDGE_MODEL or OPENCODE_MODEL, temperature=1 always. generate/a_generate accept optional schema and parse JSON (reuse extract_json pattern). No secrets in logs.\n";
p_f += "- server/tests/evals/metrics.py: 3-5 single-turn (TaskCompletion, StepEfficiency, ToolCorrectness where expected_tools exist, one GEval spoken-subset-board/why) using the Go judge. Multi-turn: ConversationCompleteness or GoalAccuracy plus ConversationalGEval brief persistence and gate honesty. Import eval_scorer for geometry — do not reimplement F1 as GEval.\n";
p_f += "- Convert the existing prompt bank into tests/evals/.dataset.json (single-turn) and tests/evals/.dataset.conversation.json (multi-turn). Stratify: keep surgical expected_items; architecture rows use constraints (placement, scale, min zones, expects_choices) NOT a single stack. Mix auto_choice 1/2/3. Mark conversation goldens for clarify, none-of-these, type, you-pick, update vs replace. If the bank is still thin, add seed goldens by adapting eval_prompts remainder (21-50) — do not deepeval generate architecture node lists.\n";
p_f += "- tests/evals/test_tinkerboard_agent.py and test_tinkerboard_conversation.py per deepeval pytest shape. Conversation suite uses scripted turns (C1-C10 style), NOT ConversationSimulator as the first harness.\n";
p_f += "- Document in docs/qa-reports/deepeval.md: how to run deepeval test run, that geometry stays make eval, judge is Go temp 1, low-n bias fix (strata counts), skip live n=50 in this phase.\n";
p_f += "Pytest (non-deepeval) still passes. A deepeval test run is optional here if OPENCODE_KEY is missing — do not fake pass. Do not add Confident AI login unless CONFIDENT_API_KEY already exists.\n";
let r_f = agent(p_f, #{ label: "next-deepeval", capability_mode: "all" });
if r_f == () || !r_f.success { pause("verification", "DeepEval agent failed."); }

phase("Verify");
let p_v = "";
p_v += ctx();
p_v += "PHASE VERIFY. Skeptic. Read next-brief.md and the git diff / files actually changed. Use grep and read_file. Do not trust agent claims.\n";
p_v += "Confirm: (1) architecture brief persisted and quoted on Update/Replace and finish. (2) No 4th choice card. (3) Clarify includes on-prem / no preference. (4) none of these still new trio. (5) OPENCODE_BASE_URL in llm.py from env; MAX_CYCLES not in .env. (6) DeepEval judge temperature 1 and uses OPENCODE_KEY not OPENAI_API_KEY. (7) Architecture dataset is constraints not a frozen CloudFront list. (8) eval_scorer still used. (9) make test passes — run it. (10) No login added.\n";
p_v += "Write docs/qa-reports/next-verify.md: pass/fail per check with file:line evidence. If product or DeepEval gaps remain, list exact remaining patches as a punch list (id, file, expected). Do not inflate PASS. Do not implement in this phase.\n";
let r_v = agent(p_v, #{ label: "next-verify", capability_mode: "all" });
if r_v == () || !r_v.success { pause("verification", "Verify agent failed."); }

phase("Patch");
let p_patch = "";
p_patch += ctx();
p_patch += "PHASE PATCH. Read docs/qa-reports/next-brief.md, next-verify.md, deepeval.md. Implement EVERY punch-list item and every DeepEval residual that is a product or harness bug (missing brief persist, AWS-only clarify, frozen architecture goldens, judge using OPENAI_API_KEY or temperature 0, 4th card, make test red).\n";
p_patch += "TDD first. Keep eval_scorer. Do not add login or a 4th card. After patches, make test must pass. If OPENCODE_KEY is set, run a short deepeval test run on the surgical/hello slice only (not full architecture n=50). Missing key: skip live deepeval, do not fake pass. Update next-verify.md punch list statuses.\n";
let r_patch = agent(p_patch, #{ label: "next-patch", capability_mode: "all" });
if r_patch == () || !r_patch.success { pause("verification", "Patch agent failed."); }

phase("QA");
let p_qa = "";
p_qa += ctx();
p_qa += live_gates();
p_qa += "PHASE QA. Do not implement features. Confirm servers. Chrome isolated context (or Playwright Chromium isolated if Chrome MCP is blocked). Walk N1-N8 plus conversation critic C1-C10 from docs/qa-critic.md. Score conversation + friendliness. Dump __TINKERBOARD__ to docs/qa-reports/next-qa/live-model.json. Write docs/qa-reports/next-qa.md with scores, gate table, screenshots if possible. Fail closed if you cannot open the app. Do not copy a prior PASS.\n";
let r_qa = agent(p_qa, #{ label: "next-qa", capability_mode: "all" });
if r_qa == () || !r_qa.success { pause("verification", "QA agent failed."); }

phase("Fix");
let p_fix = "";
p_fix += ctx();
p_fix += live_gates();
p_fix += "PHASE FIX. Read next-qa.md. Patch every blocker, major, and any conversation/friendliness dim < 4. Also close N1-N8 fails. TDD where a unit test can lock the bug. make test. Do not mock chat. Do not add login.\n";
let r_fix = agent(p_fix, #{ label: "next-fix", capability_mode: "all" });
if r_fix == () || !r_fix.success { pause("verification", "Fix agent failed."); }

phase("Observe-2");
let p_o2 = "";
p_o2 += ctx();
p_o2 += live_gates();
p_o2 += "PHASE OBSERVE-2. Re-walk N1-N8 on a NEW isolated context. Re-score conversation critic. Do not copy the QA PASS. Update next-qa.md with an OBSERVE-2 section. Skeptic: vague still clarifies placement; none of these is a new trio; Update/Replace quote the brief; no 4th card; hello still skips.\n";
let r_o2 = agent(p_o2, #{ label: "next-observe2", capability_mode: "all" });
if r_o2 == () || !r_o2.success { pause("verification", "Observe-2 agent failed."); }

phase("Finish");
let p_fin = "";
p_fin += ctx();
p_fin += live_gates();
p_fin += "PHASE FINISH. Read next-brief.md, next-verify.md, deepeval.md, next-qa.md (including OBSERVE-2). Write docs/qa-reports/next-finish.md. PASS only with live evidence for N1-N6 at minimum plus make test green. List remaining minors. Do not inflate scores. Do not add login.\n";
let r_fin = agent(p_fin, #{ label: "next-finish", capability_mode: "all" });
if r_fin == () || !r_fin.success { pause("verification", "Finish agent failed."); }

complete(#{
    summary: "tinkerboard-next finished. Read docs/qa-reports/next-brief.md, next-qa.md, and next-finish.md.",
    brief: "docs/qa-reports/next-brief.md",
    verify: "docs/qa-reports/next-verify.md",
    deepeval: "docs/qa-reports/deepeval.md",
    qa: "docs/qa-reports/next-qa.md",
    finish: "docs/qa-reports/next-finish.md",
});
