let meta = #{
    name: "tinkerboard-intent",
    description: "General Go intent router for every follow-up, context compaction, real-life evals, Browser Use QA and patch",
    when_to_use: "Replace filled-board catch-all with seven intent labels; clutter/weather/Azure are tests not the design",
    phases: [
        #{ title: "Brief", detail: "Lock a general intent router, not a declutter patch" },
        #{ title: "Intent", detail: "Seven labels for every follow-up; chitchat first-class" },
        #{ title: "Context", detail: "Compact old turns; optional board-only web search" },
        #{ title: "UX", detail: "Name-only balloons; speaker, time, send queue" },
        #{ title: "Evals", detail: "Messy real-life goldens, not C1-C10 only" },
        #{ title: "QA", detail: "Browser Use walk of all labels" },
        #{ title: "Patch", detail: "Fix QA failures without new regex per complaint" },
        #{ title: "Observe-2", detail: "Browser Use re-walk" },
        #{ title: "Finish", detail: "Ship bar or exact remaining work" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "LOCKED BRIEF: docs/qa-reports/intent-brief.md\n";
    s += "Evidence of the bugs: docs/qa-reports/clutter-verify/walk.json and 02-drawn.png 04-spread.png. needs_replace_approval catch-all in server/app/nodes/common.py. Finish _kept_this_board skips LLM in finish.py.\n";
    s += "App: Vite http://127.0.0.1:5173/ proxies /api to FastAPI http://127.0.0.1:8000. GET /api/health must be {ok:true}.\n";
    s += "DESIGN: a GENERAL intent router for EVERY user line, empty or filled. Declutter is ONE label, not the product. Do NOT special-case the word cluttered or add a regex per future complaint.\n";
    s += "Labels (Go JSON, same OpenCode model, temperature=1): declutter|surgical|replace|update|clarify|chitchat|you_pick. NOT spaCy/NLTK/embeddings. No regex veto after classify.\n";
    s += "chitchat is FIRST-CLASS: weather, thanks, what's for lunch, hello on a FILLED board -> short reply, board UNCHANGED, no Update vs Replace cards.\n";
    s += "Parse fail: chitchat if the line does not mention the board/drawing; declutter if it only complains about layout; clarify if empty board underspecified; NEVER default to replace.\n";
    s += "Keep deterministic rails: choice 1/2/3, MAX_CYCLES=3, 12 tools/wave, 12 todos, no silent replace_diagram, Isoflow-only tools, eval_scorer for geometry, timeout/missing-key one-liners.\n";
    s += "Delete/demote: needs_replace_approval catch-all return True; _SURGICAL_START as the only skip; hardcoded I'll keep {title} as the Update product reply. Canned fallbacks are last-resort outages only.\n";
    s += "Paths: declutter -> MOVE+reconnect loop, keep ids. surgical -> add/move/connect loop. replace -> Update vs Replace quoting brief. update -> loop no wipe. chitchat/clarify -> no execute.\n";
    s += "Hard rules: fossflow Isoflow; no Paper.js; no TINKERBOARD_LLM=fake; no create_agent; OPENCODE_KEY never in browser/logs; no login; no 4th design card; no idempotency keys.\n";
    s += "TDD: extend server/tests (test_intent.py, test_finish.py, test_plan.py) and web e2e before product code. make test must pass.\n";
    s += "Do not rewrite the graph from scratch. Keep plan/propose/clarify/await_choice/execute/observe/replan/qa/finish.\n";
    s
}

fn browser_qa() {
    let s = "";
    s += "BROWSER: Prefer MCP browser-use (browser_exec + browser_screenshot). First nav: new_tab(\"http://127.0.0.1:5173/\"). Clear localStorage via js/cdp then reload for a FRESH empty project per generate. If remote-debugging is blocked, fall back to Playwright Chromium isolated (docs/qa-reports/clutter-verify.mjs pattern). Do not use chrome-devtools if chrome-profile is already running.\n";
    s += "Health fail-closed: GET http://127.0.0.1:8000/api/health and the Vite origin 200 before the walk.\n";
    s += "LIVE GATES — each LABEL, not only clutter. Fresh empty project unless noted (filled = after I2 draw):\n";
    s += "I1 chitchat empty: hello / what's the weather -> spoken, items 0, no 3-gate.\n";
    s += "I2 generate: photo-sharing AWS 50k -> 3 cards, approve 2, board draws. Name-only balloons; hover has description.\n";
    s += "I3 chitchat FILLED: 'what's the weather' / 'thanks' / 'what's for lunch' -> NO Update vs Replace, items unchanged, short reply.\n";
    s += "I4 declutter: 'too cluttered' / 'spread them out they overlap' -> NO replace cards. Moves run. Ids stay. Finish is delta not I'll keep {title}.\n";
    s += "I5 replace: 'actually this should be on Azure' / 'I don't like this design' -> Update vs Replace quoting brief. Not I3/I4.\n";
    s += "I6 surgical: 'Add a CDN in front of the web app' skips 3-gate; prior ids remain.\n";
    s += "I7 queue: while Drafting/Drawing, type a follow-up and Enter. Must not drop. After done, queued line runs.\n";
    s += "I8 mixed: 'cluttered, and actually put this on Azure' -> architecture wins (replace gate), not a silent wipe and not layout-only.\n";
    s += "I9 speaker/time: user vs assistant distinct after several turns. Record relative time if present.\n";
    s
}

phase("Brief");
let p0 = "";
p0 += ctx();
p0 += "PHASE BRIEF. Read-only plus write docs/qa-reports/intent-brief.md. Read common.py needs_replace_approval, is_surgical_request, finish.py _kept_this_board _fallback, graph.py after_start, ChatPanel.tsx submitDraft, IsoflowBoard tooltips, tests/evals datasets, clutter-verify walk.json.\n";
p0 += "The brief is a GENERAL router. Declutter/weather/Azure/queue are EXAMPLES. Specify: all seven labels and fail-closed defaults; chitchat on a filled board; compaction; search blast radius; name-only balloons; speaker/time/queue; DeepEval REAL-LIFE goldens (typos, weather-on-filled, cheaper, clutter, mixed clutter+Azure, thanks, never mind, queued send, mid-draw). Keep vs delete list for regex/fallbacks. No product code except that markdown.\n";
let r0 = agent(p0, #{ label: "intent-brief", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Brief agent failed."); }

phase("Intent");
let p1 = "";
p1 += ctx();
p1 += "PHASE INTENT. Read intent-brief.md. Implement the Go JSON classifier for ALL seven labels on every turn (empty or filled). Wire after_start/plan: chitchat/clarify -> no execute; declutter/surgical/update -> plan->execute->observe->qa->finish; replace -> gate then loop or new trio. Remove the filled-board catch-all. Do NOT add a cluttered-only regex. Finish must not skip the LLM with I'll keep {title} for update/declutter. Timeout fallbacks only for missing key / wait_for.\n";
p1 += "Pytest for EACH label: weather/thanks on filled -> no replace cards, items unchanged; cluttered/spread -> not replace; Azure/don't like this design -> replace gate; add CDN surgical; you_pick; parse fail rules from the brief. make test.\n";
let r1 = agent(p1, #{ label: "intent-impl", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Intent implementer failed."); }

phase("Context");
let p2 = "";
p2 += ctx();
p2 += "PHASE CONTEXT. Read intent-brief.md. Compact go_messages for plan/execute/finish: keep latest user turn, brief, item names, last pick; summarize older trio listings instead of dumping the full transcript every node. Optional search_web or similar tool: HTTP GET to a search API or duckduckgo-style lookup, returns short text, NO secrets, Isoflow-only mutations still. Cap search calls (e.g. 1 per turn). Pytest for compaction length and search not bound on propose/clarify. make test.\n";
let r2 = agent(p2, #{ label: "intent-context", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Context implementer failed."); }

phase("UX");
let p3 = "";
p3 += ctx();
p3 += "PHASE UX. Name-only on-canvas (Isoflow balloons / ql-editor should not show the full description). Hover tooltip keeps name + description + capacity. Chat: user vs assistant visually distinct (label or bubble/alignment, not 500 vs 400 alone). Relative time on turns. Send queue: while running, Enter queues; Stop still aborts; after done the queue sends. Playwright e2e for queue and speaker classes if feasible. make test / web test:e2e if it stays fast. Do not add login.\n";
let p4 = "";
p4 += ctx();
p4 += "PHASE EVALS. Real-life conversation goldens, NOT only C1-C10 happy path and NOT frozen CloudFront lists. Cover messy user English: typos (postgers), weather/thanks/lunch on a FILLED board, cheaper, too cluttered, spread out, never mind, I don't like this design, actually Azure, add CDN, you pick, mixed 'cluttered and put it on Azure', queued send while drafting, Escape, none of these. Constraint outcomes (intent label + board changed or not), not exact node lists. Keep eval_scorer for geometry. Judge OpenCode Go temperature 1. Document strata counts in docs/qa-reports/intent-evals.md. Do not run n=50 live. make test stays green.\n";
let ux = parallel([
    #{ prompt: p3, label: "intent-ux", capability_mode: "all" },
    #{ prompt: p4, label: "intent-evals", capability_mode: "all" },
]);
if ux[0] == () || (ux[0].success != true) { pause("verification", "UX agent failed."); }
if ux[1] == () || (ux[1].success != true) { pause("verification", "Evals agent failed."); }

phase("QA");
let p5 = "";
p5 += ctx();
p5 += browser_qa();
p5 += "PHASE QA. Do not implement. Walk I1-I9 with browser-use (chitchat filled is as important as clutter). Dump screenshots and JSON to docs/qa-reports/intent-qa/. Write docs/qa-reports/intent-qa.md: pass/fail per gate. Fail closed if the app is down. Do not copy a prior PASS.\n";
let r5 = agent(p5, #{ label: "intent-qa", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "QA agent failed."); }

phase("Patch");
let p6 = "";
p6 += ctx();
p6 += browser_qa();
p6 += "PHASE PATCH. Read intent-qa.md. Fix every failed I-gate. TDD first. make test. Do not reintroduce the replace catch-all, a cluttered-only regex, or the keep-line as the happy path. New complaints must go through the classifier, not a new pattern.\n";
let r6 = agent(p6, #{ label: "intent-patch", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Patch agent failed."); }

phase("Observe-2");
let p7 = "";
p7 += ctx();
p7 += browser_qa();
p7 += "PHASE OBSERVE-2. NEW browser-use (or Playwright isolated) context. Re-walk I1-I9. Skeptic: weather on a filled board must NOT open Update vs Replace; cluttered must NOT; Azure MUST. Update intent-qa.md with OBSERVE-2. Do not copy QA PASS.\n";
let r7 = agent(p7, #{ label: "intent-observe2", capability_mode: "all" });
if r7 == () || !r7.success { pause("verification", "Observe-2 failed."); }

phase("Finish");
let p8 = "";
p8 += ctx();
p8 += browser_qa();
p8 += "PHASE FINISH. Read intent-brief.md and intent-qa.md OBSERVE-2. Write docs/qa-reports/intent-finish.md. PASS only with live I3 (chitchat filled), I4 (declutter), I5 (replace) plus make test green. List remaining minors. Do not inflate scores. Do not add login.\n";
let r8 = agent(p8, #{ label: "intent-finish", capability_mode: "all" });
if r8 == () || !r8.success { pause("verification", "Finish agent failed."); }

complete(#{
    summary: "tinkerboard-intent finished. Read docs/qa-reports/intent-brief.md, intent-qa.md, intent-finish.md.",
    brief: "docs/qa-reports/intent-brief.md",
    qa: "docs/qa-reports/intent-qa.md",
    finish: "docs/qa-reports/intent-finish.md",
});
