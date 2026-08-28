# TinkerBoard Agent Guide

This file governs the whole repository. More specific `AGENTS.md` files under
`server/` and `web/` add local rules and take precedence for files in those
directories.

## Instruction and evidence precedence

1. Follow the user's current request and explicit approval boundaries.
2. Follow the nearest applicable `AGENTS.md`.
3. Treat `README.md`, `docs/qa-critic.md`, the Makefile, tests, and current
   source as repository truth. Reconcile contradictions instead of choosing a
   convenient source silently.
4. Verify current runtime behavior before claiming it. A historical QA report,
   unit test, HTTP 200, or old screenshot is not current browser acceptance.
5. Clearly distinguish implemented and verified behavior from proposed,
   partially implemented, or unverified behavior.

## Code discovery

Prefer the Codebase Memory graph for code discovery:

1. `search_graph`
2. `trace_path`
3. `get_code_snippet`
4. `query_graph`
5. `get_architecture`

Fall back to `rg` for string literals, error messages, configuration,
documentation, or when the graph is unavailable or insufficient. Re-index the
repository before relying on a stale graph for changed code.

## Product North Star

TinkerBoard is a human-agent collaborative architecture workspace. It should
turn a messy, multi-turn design discussion into an accurate, editable, visually
clear architecture diagram whose constraints, decisions, approvals, actions,
and diagnostics remain understandable and auditable.

Optimize for **verified architecture completion**: a user reaches an approved
diagram that preserves their stated constraints, matches the actual canvas,
passes architecture-quality checks, and can be revised safely without losing
context. Time-to-first-diagram matters only after correctness, approval honesty,
and editability.

Supporting product measures:

- constraint retention across turns;
- percentage of approved diagrams passing the architecture-quality critic;
- time from request to first approved, editable diagram;
- revision success without stale-plan execution or board replacement;
- visible error recovery without lost work;
- user ability to explain why the architecture looks the way it does.

Do not optimize token counts, visual density, speed, or model-call count at the
expense of correctness or user control.

## Business model posture

The business model is a working hypothesis, not a committed fact. Do not invent
pricing, customers, adoption, revenue, or validated market demand.

The current product wedge is a local-first, single-user architecture tool for
software architects, senior engineers, technical founders, consultants, and
small engineering teams. A plausible commercial path is:

- keep the local single-user drawing and agent workflow useful on its own;
- charge for team collaboration, shared projects, durable decision history,
  governance, organization controls, hosted execution, and approved external
  integrations;
- make enterprise value come from traceability, review, policy, and safer
  architecture decisions—not from locking user diagrams or local data away;
- keep model/provider costs visible enough to support sustainable pricing.

Treat this as a hypothesis until a PRD or decision record supersedes it. Product
work should state which user problem and measurable outcome it advances.

## Non-negotiable product invariants

- New projects start empty and isolated. Never carry messages, choices, plans,
  approvals, thoughts, logs, memory, or diagram state across projects.
- The browser renders and edits plans; orchestration, provider calls, and
  credentials remain server-side. Never ship provider secrets to the client.
- Architecture generation starts with exactly three distinct, constraint-safe
  choices. The canvas stays unchanged until the user selects a design and
  explicitly approves its concrete plan.
- Typing a revision is not approval. Mentions such as “revise option 1” must
  invalidate stale pending work and create a fresh preview.
- A selection reference must preserve option identity. Do not silently replace
  the selected architecture with another design.
- Question-only or conversational turns may produce zero canvas actions.
- Only validated actions may mutate the diagram. Canvas rendering is a
  projection of canonical model state, not a second source of truth.
- Preserve exact user facts: component names, hard constraints, coordinates,
  trust zones, connector endpoints, and connector direction.
- Safe internal analysis may proceed automatically. External writes,
  destructive or bulk changes, canonical product decisions, new permissions,
  deployments, and other consequential actions require explicit approval.

## Architecture and diagram quality

For every material architecture proposal or draw:

- carry forward placement, scale, workload, data-store, retention, compliance,
  cost, operational, and explicit technology constraints;
- offer three genuinely different options within the requested platform class;
- make tradeoffs specific enough to support a decision;
- preview typed, editable board actions before mutation;
- validate every referenced node and edge before execution;
- preserve exact connector direction and user-specified coordinates;
- use readable spacing, non-overlapping trust zones, visible zone labels,
  meaningful icons, and connected flows rather than a box collection;
- compare the spoken summary with canonical canvas state before finishing;
- run the architecture-quality critic with screenshot and model evidence for
  material visual changes.

Never “improve” an exact approved plan by silently renaming, moving, adding,
removing, or reversing its facts. If reconciliation is necessary, show it in a
new preview and require approval again.

## Context and memory

- Treat the conversation as cumulative project context, not independent turns.
- Preserve user constraints, rejected options, the selected option, approved
  decisions, and current canonical diagram state.
- The latest user message controls current intent; history resolves references
  and constraints but must not override a newer correction.
- Summarization or compaction must preserve decisions and hard constraints.
- Context diagnostics must distinguish request estimate, current model call,
  peak call, retained conversation, and run totals. Do not label per-call usage
  as cumulative conversation growth.
- Never expose secrets or claim raw model thought is authoritative. Diagnostics
  may show sanitized, explicitly unverified reasoning and authoritative facts.

## No silent failures or deceptive fallbacks

Fail visibly and truthfully.

- Never swallow an exception and report success.
- Never draw a fallback architecture as though the model proposed or validated
  it successfully.
- Never treat missing credentials, a skipped judge, an unavailable browser, a
  timeout, malformed model output, or a partial tool run as a pass.
- A deterministic fallback is allowed only when it is safe, constraint-aware,
  covered by tests, and surfaced in diagnostics or the user-facing outcome.
- If a fallback changes semantics, component identity, coordinates, or approval
  state, stop and ask for a new decision instead.
- A run that emits no terminal completion, a partial diagram, or failed actions
  must end as an error or incomplete result with recovery guidance.
- HTTP health proves availability only. Unit tests prove their tested contract
  only. Browser interaction proves the visible journey only. Report each lane
  separately.

## Change workflow

1. Inspect the current branch, status, applicable instructions, and relevant
   source/tests before editing.
2. Preserve unrelated user and agent changes in dirty worktrees.
3. For a bug or behavior change, write the smallest failing regression first,
   confirm the expected failure, then implement the smallest correction.
4. Update tests, eval goldens, generated datasets, documentation, and UI copy
   together when they describe the same contract.
5. Verify in proportion to risk: focused test, surrounding suite, build/lint,
   and visible browser journey for user-facing behavior.
6. Review `git diff`, run `git diff --check`, and state warnings, skips, and
   unverified lanes explicitly.

## Documentation synchronization

Documentation is part of the feature contract and changes atomically with the
source, tests, evals, and workflows it describes.

- Update `README.md`, the nearest `AGENTS.md`, applicable `docs/` critic or QA
  contract, tests/eval goldens, and user-visible copy in the same change when a
  behavior, command, default, approval rule, or quality bar changes.
- Treat dated files under `docs/qa-reports/` as immutable run snapshots, not as
  proof of the current checkout. Never copy an old PASS into a new report.
- Keep `docs/qa-reports/latest.md` explicitly dated and replace its evidence
  only after a fresh complete walk. Do not silently edit historical evidence to
  match a newer implementation.
- Prefer one canonical definition for model names, context limits, ports, test
  commands, and workflow behavior. Where prose must repeat a value, keep it
  covered by `make docs-check`.
- New commands documented as `make <target>` must exist. Referenced local files
  and workflows must exist. Remove template or aspirational prose once it no
  longer describes this repository.
- Run `make docs-check` before completion and in CI. A documentation drift
  failure blocks completion; do not weaken the check to preserve stale prose.
- If two documents conflict and the intended product contract is ambiguous,
  stop and resolve the contract rather than choosing whichever text is easier
  to implement.

## Git branches and commits

- Use a focused branch named `codex/<short-topic>` unless the user specifies a
  different branch. Do not switch branches while another task has uncommitted
  work without coordinating first.
- Inspect `git status --short`, current branch, and recent history before edits
  and again before commit.
- Never reset, clean, discard, overwrite, or stage unrelated changes.
- Stage explicit paths. Do not use broad staging in a mixed worktree.
- Keep commits coherent and reviewable. Prefer imperative Conventional Commit
  messages such as `fix(agent): preserve revised plan approval` or
  `test(chat): cover suggest-more re-proposals`.
- A commit must contain its necessary regression tests and generated artifacts.
- Do not amend, rebase shared work, force-push, merge, tag, publish, deploy, or
  push to a remote without explicit authorization.
- Before pushing, verify the remote, branch ancestry, clean intended diff, and
  required local suites. Never call work “green” until remote CI is green when
  CI is part of the requested workflow.

## Test and evaluation policy

Use the smallest relevant lane first, then broaden:

- server unit/integration: `make test`;
- deterministic local eval scorer: `make eval`;
- live provider QA: `make test-live` and `make eval-live N=20`;
- DeepEval: `make eval-deepeval`;
- web lint/build: `cd web && npm run lint && npm run build`;
- browser tests: `cd web && npm run test:e2e`;
- primary user-facing acceptance: a real browser walk with screenshots and
  console/server-log inspection.

Do not replace the primary visible-browser lane with source inspection, DOM-only
assertions, an API response, or a recording. If a lane cannot run, report why
and what remains unverified.

## CI policy

- `.github/workflows/ci.yml` is the deterministic pull-request and push gate.
  Keep its commands aligned with the Makefile rather than creating CI-only test
  behavior.
- `.github/workflows/evals.yml` is the explicit, credentialed live/evaluation
  lane. It must fail clearly when `OPENCODE_KEY` is missing; never substitute
  fixtures or report skipped model checks as passing.
- Use least-privilege GitHub token permissions, dependency lockfiles, immutable
  artifacts, and concurrency cancellation for superseded branch runs.
- Upload browser/eval evidence on failure or manual evaluation without exposing
  secrets.
- Run `make docs-check` in deterministic CI so canonical prose and source
  defaults cannot drift silently.
- Do not weaken a failing CI rule merely to merge. Fix the root cause or make a
  documented product decision that changes the contract and its tests together.

## Screenshot evidence for QA

Screenshot evidence is required for material visible changes and live browser
QA. It supplements browser assertions; it does not replace them.

- Capture the key states that apply to the journey: initial state, selection or
  approval gate, plan preview, post-approval result, and error/recovery state.
- Test desktop and a narrow viewport whenever the changed surface, canvas, or
  Inspector layout can respond or reflow.
- Save transient evidence under `test-results/qa/<YYYY-MM-DD>-<slug>/` or the
  Codex visualization directory. Keep it ignored unless the user or a durable
  QA document explicitly requires committed evidence.
- Name captures in journey order, for example
  `01-empty-desktop.png`, `02-plan-gate-desktop.png`, and
  `03-result-narrow.png`.
- Inspect every captured image after saving it. A successful screenshot command
  is not evidence that the intended UI is visible, legible, or correct.
- Record the tested URL, Git revision and dirty-state note, viewport, exact
  prompts/actions, expected result, observed result, and relevant console/server
  errors in the QA report.
- Pair screenshots with DOM assertions and canonical diagram/model evidence for
  hidden facts such as selected option identity, connector direction, approval
  state, context totals, and project isolation.
- Redact or avoid secrets, credentials, personal data, and raw model thought.
  Do not capture another application or unrelated workspace content.
- Link the evidence files in the final QA report and label whether each capture
  came from deterministic mocked state or a live local provider journey.

## Definition of done

Work is complete only when:

- requested behavior is implemented without violating approval or isolation;
- regressions prove the original failure and surrounding tests pass;
- affected eval datasets and rubrics are updated and repeatable;
- lint/build and applicable browser/live lanes pass;
- no client bundle contains provider keys or server-only orchestration;
- errors, warnings, skips, residual risks, and evidence locations are reported;
- the diff contains only intended work and is committed/pushed only to the
  extent the user authorized.
