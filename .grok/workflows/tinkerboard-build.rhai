let meta = #{
    name: "tinkerboard-build",
    description: "Build TinkerBoard per the approved plan using sequential implementer agents, then a user-friendliness QA critic and UI bugs audit",
    when_to_use: "Implement or finish TinkerBoard (Isoflow canvas + LangGraph agent + Codex-quiet chat)",
    phases: [
        #{ title: "Scaffold", detail: "Server health, dotenv, tokens, layout shell" },
        #{ title: "Diagram", detail: "diagram.py with failing tests already written" },
        #{ title: "Canvas", detail: "Isoflow, local projects, collapse chat" },
        #{ title: "Agent", detail: "LangGraph + OpenCode Go + SSE" },
        #{ title: "Chat", detail: "Codex-quiet live apply, Stop, unfreeze" },
        #{ title: "QA", detail: "Friendliness scores and UI bugs audit" },
        #{ title: "Fix", detail: "Patch blockers and scores under 4" },
        #{ title: "Re-QA", detail: "Re-score until pass bar or report remaining gaps" },
    ],
};

fn ctx() {
    let s = "";
    s += "You are implementing TinkerBoard in /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "Read the approved plan first:\n";
    s += "/Users/cutedandelion/.grok/sessions/%2FUsers%2Fcutedandelion%2FDocuments%2FChatGPT%2FTinkerBoard/01a02d4b-2e92-7a91-9c04-1d191c7c8850/plan.md\n";
    s += "Read docs/qa-critic.md and follow it.\n";
    s += "Rules that you must not violate:\n";
    s += "- Embed fossflow Isoflow. Do not write Paper.js.\n";
    s += "- LangGraph StateGraph ReACT: plan->execute->observe->replan->execute->observe->qa->finish. Ban create_agent. LLM is OpenCode Go via OPENCODE_KEY. Base URL https://opencode.ai/zen/go/v1 model kimi-k2.7-code unless OPENCODE_MODEL is set.\n";
    s += "- Never mock the chat UI or add TINKERBOARD_LLM=fake. Chat is proven with a real OpenCode Go call.\n";
    s += "- Never print or commit OPENCODE_KEY. Never send the key to the browser.\n";
    s += "- UI: chat LEFT collapsible 300px, project selector TOP, Isoflow canvas RIGHT with FossFLOW tools. Codex-quiet: user / Working / answer. No tool chips or JSON in the main thread.\n";
    s += "- Freeze canvas EXPLORABLE_READONLY while running; restore EDITABLE on done/error/Stop.\n";
    s += "- Test hook window.__TINKERBOARD__ = { activeId, projects, model, messages, running, chatCollapsed }.\n";
    s += "- Vite proxies /api to FastAPI :8000. Work in this repo, not a worktree you forget to merge.\n";
    s
}

phase("Scaffold");
let p0 = "";
p0 += ctx();
p0 += "PHASE: Scaffold. Inspect the repo with ls/read_file first.\n";
p0 += "Already present: web Vite React TS with fossflow and @isoflow/isopacks installed; .gitignore; .env.example; gitignored .env; docs/qa-critic.md; server/pyproject.toml; server/tests/test_diagram.py (tests only).\n";
p0 += "Do: FastAPI app/main.py GET /api/health, dotenv from repo root .env, CORS, uvicorn entry. Makefile (dev-web, dev-server, test). docker-compose.yml. README. web/src/styles/tokens.css per the plan (paper/ink/chlorite, Syne + Source Sans 3 + IBM Plex Mono). Replace App.tsx vite template with the shell: 48px top bar (wordmark + project button placeholder), left 300px chat column + collapse rail, right empty canvas pane. vite.config.ts proxy /api -> http://127.0.0.1:8000. index.html title TinkerBoard, Google fonts. Do not embed Isoflow yet. Do not implement the agent. uv sync the server.\n";
p0 += "Verify: pytest collection or health import; npm run build or at least tsc if feasible. Leave the app runnable.\n";
let r0 = agent(p0, #{ label: "scaffold", capability_mode: "all" });
if r0 == () || !r0.success { pause("verification", "Scaffold agent failed. Resume after inspecting /workflows."); }

phase("Diagram");
let p1 = "";
p1 += ctx();
p1 += "PHASE: Diagram core. TDD: server/tests/test_diagram.py already exists and should fail until you implement.\n";
p1 += "Implement server/app/diagram.py and server/app/icons.py so pytest passes: empty_model, compact_to_model (FossFLOW compact t/i/v), add_item/move_item/update_item/remove_item/connect/disconnect, unique names, unknown icon fallback to server, connect missing name raises and does not mutate.\n";
p1 += "Isoflow model shape: items {id,name,description,icon}, views[{id,name,items:[{id,tile:{x,y}}],connectors:[{id,anchors:[{id,ref:{item}}]}]}], icons[{id,name,url}], colors[{id,value}].\n";
p1 += "Clean up the sloppy test_move_and_connect_and_remove if a line is nonsense, but keep the behaviors. Run pytest and do not proceed with a red suite. No LLM in this phase.\n";
let r1 = agent(p1, #{ label: "diagram", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Diagram agent failed. Resume after inspecting /workflows."); }

phase("Canvas");
let p2 = "";
p2 += ctx();
p2 += "PHASE: Canvas. Embed fossflow Isoflow in the RIGHT pane. Pass icons from @isoflow/isopacks flattenCollections so the picker works. Hide FossFLOW GitHub/Discord menu. initialData + onModelUpdated (check installed types for the exact prop name).\n";
p2 += "Projects in localStorage: {activeId, chatCollapsed, projects:[{id,title,model,messages,updatedAt}]}. Top bar project selector: list, New project, Rename, Import JSON into a new project, Export current, Delete with confirm (cannot delete last).\n";
p2 += "Chat column collapse to 48px rail, persist chatCollapsed, [ shortcut. Canvas must grow; Isoflow tools must remain reachable with chat open and collapsed. Do not cover Isoflow toolbar with our chrome.\n";
p2 += "Set window.__TINKERBOARD__. Autosave debounce 500ms. Default project Untitled.\n";
p2 += "Do not wire live chat SSE yet; composer can be a disabled-looking field or local-only placeholder text, but no fake agent replies.\n";
p2 += "Verify in the browser if chrome-devtools MCP is available (screenshot empty + collapse). Otherwise npm run build.\n";
let r2 = agent(p2, #{ label: "canvas", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Canvas agent failed. Resume after inspecting /workflows."); }

phase("Agent");
let p3 = "";
p3 += ctx();
p3 += "PHASE: Agent + SSE. LangGraph StateGraph in server/app/graph.py: plan, execute (tool subgraph), observe, replan, qa, finish. Ban create_agent. llm.py ChatOpenAI OpenCode Go. Tools mutate diagram via diagram.py.\n";
p3 += "POST /api/chat/stream SSE: phase, token, tool, diagram, error, done. Max two execute waves. pytest observe validators. One live tiny prompt through plan->execute->observe. If key missing, stop; do not stub.\n";
let r3 = agent(p3, #{ label: "agent", capability_mode: "all" });
if r3 == () || !r3.success { pause("verification", "Agent agent failed. Resume after inspecting /workflows."); }

phase("Chat");
let p4 = "";
p4 += ctx();
p4 += "PHASE: Chat UI. Wire composer to POST /api/chat/stream. Codex-quiet: user text; one Working row with spinner (expand for muted activity lines from tool summaries); stream assistant tokens only into the answer block. No tool JSON, no chip stacks.\n";
p4 += "On diagram events remount Isoflow via key=revision or load API. Freeze EXPLORABLE_READONLY while running; restore EDITABLE on done/error/Stop. Stop aborts fetch. Enter sends, Shift+Enter newline.\n";
p4 += "Empty: Ask the board to design or edit this project. plus two text prompts. Errors one sentence under composer.\n";
p4 += "Start web+server if needed. Live DevTools: send Add a web app, an API, and Postgres, connected. then Add Redis in front of Postgres. Screenshot. Patch freeze-stuck, covered tools, remount flicker, clipped composer until a person can use it.\n";
let r4 = agent(p4, #{ label: "chat", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Chat agent failed. Resume after inspecting /workflows."); }

phase("QA");
let p5 = "";
p5 += ctx();
p5 += "PHASE: QA critic. You do NOT implement features. Drive the running app (chrome-devtools if available, else Playwright non-chat + live chat if OPENCODE_KEY is set).\n";
p5 += "Fill the 10 user-friendliness scores (1-5) from docs/qa-critic.md with one evidence sentence each. Walk the 10-step UI bugs audit on ~1280px and ~390px. Severity blocker/major/minor.\n";
p5 += "Write docs/qa-reports/latest.md with the score table, average, pass/fail vs bar (every dimension >= 4, average >= 4.2, 0 blockers, 0 majors), and open bugs. Screenshot evidence. Fail closed if you cannot actually open the app.\n";
let r5 = agent(p5, #{ label: "qa-critic", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "QA critic failed. Resume after inspecting /workflows."); }

phase("Fix");
let p6 = "";
p6 += ctx();
p6 += "PHASE: Fix. Read docs/qa-reports/latest.md. Fix every blocker and major, and any friendliness dimension scored under 4. Patch until Isoflow tools, collapse, project switch, live chat, Stop, and unfreeze work. Do not mock chat. Do not argue with the critic in prose — change the UI.\n";
let r6 = agent(p6, #{ label: "qa-fix", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Fix agent failed. Resume after inspecting /workflows."); }

phase("Re-QA");
let p7 = "";
p7 += ctx();
p7 += "PHASE: Re-QA. Re-walk docs/qa-critic.md on the running app after fixes. Update docs/qa-reports/latest.md with new scores, remaining bugs, and pass/fail. Be a skeptic: set pass only with screenshots and __TINKERBOARD__.model evidence for live chat. If still failing, list exact remaining work; do not inflate scores.\n";
let r7 = agent(p7, #{ label: "qa-rescore", capability_mode: "all" });
if r7 == () || !r7.success { pause("verification", "Re-QA agent failed. Resume after inspecting /workflows."); }

complete(#{
    summary: "TinkerBoard build workflow finished. Read docs/qa-reports/latest.md for friendliness scores and UI bugs.",
    qa_report: "docs/qa-reports/latest.md",
});
