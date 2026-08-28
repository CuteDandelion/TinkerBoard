# Web Agent Guide

This file extends the repository-root `AGENTS.md` for `web/`.

## UI boundaries

- React presents project state, conversation, approvals, diagnostics, and the
  Isoflow projection. It does not own provider orchestration or credentials.
- Keep the chat, canvas, and Inspector synchronized to the same active project.
  Switching or creating a project must clear all live state from the prior one.
- The canvas remains empty through design selection and plan preview. Only an
  approved, validated diagram event may change it.
- Never interpret focus, hover, a pressed style, typed option prose, or a default
  card highlight as approval.
- Preserve stable, unique React keys even when model-provided IDs are duplicated
  or malformed. Model identifiers are untrusted UI input.
- Keep controls keyboard-accessible and use roles/names that can be exercised by
  browser tests.

## Conversation and approval UX

- Architecture requests show exactly three cards plus the explicit rejection
  path. “None of these,” “suggest another,” and “suggest more” must yield a new
  trio on an empty board without mutation.
- Material edits show the concrete todo preview and one clear Confirm action.
- Revision text replaces the stale preview; it never executes it.
- Status copy has one meaning: asking, drafting, pick a design, previewing,
  drawing, reviewing, done, stopped, or error. Do not leave generic or stale
  chips after the state changes.
- The composer must remain usable whenever typing is the next valid action.
- Stop/Escape must unfreeze the board and must not send queued work silently.

## Inspector and debugging bar

The right bar is a debugging surface, not customer-facing chain-of-thought.

- Show context as `x / 128,000 tokens (p%)` and label the denominator/model.
- Separate request estimate, current model call, peak this run, retained
  conversation context, run input/output totals, and current output.
- Distribution slices must be labeled, non-negative, and sum to 100% after
  rounding reconciliation. Distinguish measured values from estimates.
- Context growth across turns must use retained conversation data; do not imply
  that varying per-call input is cumulative memory.
- Logs are chronological and color-coded by severity: info, warning, error.
  Include source, elapsed time, phase, choice waits, model usage, tool outcome,
  validation, stop, completion, and error.
- Mark model reasoning as unverified and keep authoritative facts separate.
- Never render provider keys, bearer tokens, raw secret-bearing responses, or
  sensitive environment/configuration values.

## Diagram rendering quality

- Render canonical component names, coordinates, trust-zone rectangles, labels,
  and directed connectors exactly as approved.
- Do not reverse connectors or move nodes silently to make the layout prettier.
- Prefer readable spacing and bounded layouts; avoid overlaps, clipped labels,
  tangled crossings, duplicated nodes, and disconnected components.
- Always-on labels should be compact names. Put longer explanation and config in
  accessible hover/detail UI.
- Validate visual results at desktop and narrow viewport sizes.

## Web tests

- Add Playwright regressions for visible bugs, console errors, approval flows,
  project isolation, context metrics, and canvas state.
- Assert user-visible behavior and canonical model state. Do not prove a browser
  journey only through implementation details.
- Capture console errors and page errors for flows that previously produced
  React warnings or silent UI corruption.
- Use mocked SSE for deterministic UI state tests and a real local server/model
  for primary live acceptance. Report these as separate lanes.
- Run from `web/`:

  ```sh
  npm run lint
  npm run build
  npm run test:e2e
  ```

- For a focused browser regression, use Playwright `--grep`, then run the
  surrounding spec or full suite before completion.
- For material UI changes, also perform the live browser walk in
  `docs/qa-critic.md`, inspect console and server logs, and save screenshot
  evidence under an ignored QA/test-results location.

## Screenshot QA checklist

- Capture named, ordered journey states at desktop and narrow widths when the
  layout is affected. Include the Inspector open when its content is under test.
- Capture after the UI settles; do not hide loading, error, warning, approval,
  or recovery states that are relevant to the behavior under test.
- Inspect each image for clipping, overlap, unreadable labels, stale status,
  misleading selection, missing log severity colors, and canvas/Inspector drift.
- For architecture diagrams, pair the final screenshot with canonical item,
  zone, coordinate, and directed-edge assertions. Pixels alone cannot prove
  semantic correctness.
- For Inspector QA, pair the screenshot with assertions for context numerator,
  `128,000` denominator, percentage, distribution total, severity ordering, and
  secret redaction.
- Report the viewport, interaction sequence, console/page errors, server errors,
  screenshot path, and whether the run used mocked SSE or a live provider.

## Web completion checklist

- focused regression and surrounding Playwright suite passed;
- lint exits successfully and existing/new warnings are reported separately;
- production build passed and bundle-size warnings are reported;
- no provider or bearer secret appears in source or built client output;
- desktop and narrow layouts remain usable;
- screenshot, console, and canonical-model evidence support visible claims.
- README, QA critic, Inspector labels, tests, and screenshot report describe the
  same visible behavior; `make docs-check` passes from the repository root.
