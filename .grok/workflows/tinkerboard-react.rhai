let meta = #{
    name: "tinkerboard-react",
    description: "TinkerBoard ReACT loop: plan, execute LangGraph StateGraph, observe QA, replan, execute fixes, observe, finish",
    when_to_use: "Replace create_agent with an explicit LangGraph plan-execute-observe graph and close with UI QA",
    phases: [
        #{ title: "Plan", detail: "Inspect repo vs ReACT plan; remaining work" },
        #{ title: "Execute", detail: "StateGraph harness + SSE phase events" },
        #{ title: "Observe", detail: "Live smoke + UI QA critic" },
        #{ title: "Replan", detail: "Gaps from the QA report" },
        #{ title: "Execute-2", detail: "Patch blockers, majors, scores under 4" },
        #{ title: "Observe-2", detail: "Re-score friendliness and bugs" },
        #{ title: "Finish", detail: "Pass bar or remaining work list" },
    ],
};

fn ctx() {
    let s = "";
    s += "Repo: /Users/cutedandelion/Documents/ChatGPT/TinkerBoard\n";
    s += "Approved plan (ReACT graph is now required):\n";
    s += "/Users/cutedandelion/.grok/sessions/%2FUsers%2Fcutedandelion%2FDocuments%2FChatGPT%2FTinkerBoard/01a02d4b-2e92-7a91-9c04-1d191c7c8850/plan.md\n";
    s += "QA sheet: docs/qa-critic.md\n";
    s += "Hard rules:\n";
    s += "- Harness is langgraph.graph.StateGraph. Ban langchain.agents.create_agent and create_react_agent.\n";
    s += "- Cycle: plan writes todos (max 12) -> execute RUNS TOOLS only (max 12 tool calls/wave) -> observe -> replan todos -> execute -> observe -> architecture qa -> finish. max_cycles=2, recursion_limit=40. Ban create_agent.\n";
    s += "- LLM: OpenCode Go, OPENCODE_KEY, https://opencode.ai/zen/go/v1, kimi-k2.7-code unless OPENCODE_MODEL set. Never mock chat UI.\n";
    s += "- SSE: phase, token, tool, diagram, error, done. Chat UI Codex-quiet; Working label tracks phase (Planning/Working/Checking).\n";
    s += "- Isoflow on the right; collapsible chat left; project selector top. No Paper.js of our own. Do not commit secrets.\n";
    s += "- Inspect the tree first; keep useful existing UI/diagram.py; replace any create_agent harness.\n";
    s
}

phase("Plan");
let p0 = "";
p0 += ctx();
p0 += "PHASE PLAN. Read-only survey: list server/app, grep create_agent, read graph/agent files if any. Write docs/qa-reports/react-plan.md: what exists, what must change for StateGraph, risks. Do not edit product code in this phase.\n";
let r0 = agent(p0, #{ label: "plan", capability_mode: "read-only" });
if r0 == () || !r0.success { pause("verification", "Plan agent failed."); }

phase("Execute");
let p1 = "";
p1 += ctx();
p1 += "PHASE EXECUTE. Implement the LangGraph StateGraph per the plan section LangGraph agent (ReACT graph). Files: server/app/graph.py, nodes (plan/execute/observe/replan/qa/finish), tools, llm.py, wire POST /api/chat/stream to graph.astream. pytest for observe validators and compiled node names. One live tiny prompt that walks plan->execute->observe with OPENCODE_KEY. If create_agent remains, delete that path. Chat UI: consume phase events for the Working label. Keep freeze/unfreeze.\n";
let r1 = agent(p1, #{ label: "execute-graph", capability_mode: "all" });
if r1 == () || !r1.success { pause("verification", "Execute (graph) agent failed."); }

phase("Observe");
let p2 = "";
p2 += ctx();
p2 += "PHASE OBSERVE. Do not implement features. Drive the running app. Fill docs/qa-critic.md scores and the 10-step UI bugs audit. Confirm the graph is StateGraph (grep the repo; SSE phase events). Write docs/qa-reports/latest.md with scores, average, pass/fail, bugs. Fail closed if the app or live chat cannot be opened.\n";
let r2 = agent(p2, #{ label: "observe-qa", capability_mode: "all" });
if r2 == () || !r2.success { pause("verification", "Observe/QA agent failed."); }

phase("Replan");
let p3 = "";
p3 += ctx();
p3 += "PHASE REPLAN. Read docs/qa-reports/latest.md and react-plan.md. Write docs/qa-reports/react-replan.md: ordered remaining patches (blockers first, then majors, then dimensions < 4). No product edits in this phase.\n";
let r3 = agent(p3, #{ label: "replan", capability_mode: "read-only" });
if r3 == () || !r3.success { pause("verification", "Replan agent failed."); }

phase("Execute-2");
let p4 = "";
p4 += ctx();
p4 += "PHASE EXECUTE-2. Read docs/qa-reports/react-replan.md and latest.md. Apply those patches. Do not mock chat. Do not reintroduce create_agent. Preserve the ReACT graph.\n";
let r4 = agent(p4, #{ label: "execute-fix", capability_mode: "all" });
if r4 == () || !r4.success { pause("verification", "Execute-2 agent failed."); }

phase("Observe-2");
let p5 = "";
p5 += ctx();
p5 += "PHASE OBSERVE-2. Re-walk docs/qa-critic.md. Update docs/qa-reports/latest.md. Skeptic: pass only with screenshots and __TINKERBOARD__.model evidence for a live turn. Confirm SSE still emits phase and there is no create_agent.\n";
let r5 = agent(p5, #{ label: "observe-rescore", capability_mode: "all" });
if r5 == () || !r5.success { pause("verification", "Observe-2 agent failed."); }

phase("Finish");
let p6 = "";
p6 += ctx();
p6 += "PHASE FINISH. Read docs/qa-reports/latest.md. If pass bar holds (all dimensions >= 4, avg >= 4.2, 0 blockers, 0 majors) write docs/qa-reports/finish.md stating pass and how to run. If not, write finish.md with the exact remaining list. Do not inflate scores. Do not implement unless a one-line blocker is still open and you can fix it in this step.\n";
let r6 = agent(p6, #{ label: "finish", capability_mode: "all" });
if r6 == () || !r6.success { pause("verification", "Finish agent failed."); }

complete(#{
    summary: "ReACT loop complete. See docs/qa-reports/finish.md and docs/qa-reports/latest.md",
    qa_report: "docs/qa-reports/latest.md",
    finish: "docs/qa-reports/finish.md",
});
