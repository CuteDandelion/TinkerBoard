# Harden QA loop (no login)

Locked for `tinkerboard-harden`. v1 stays a single-machine app with **no accounts, no sessions, no CSRF, no login UI**.

## In scope

- Live UX: 3 architecture choices + keys, trust zones, hello/surgical skip, phase summaries, shimmer ring.
- Quiet chat: tool calls **and** TODO/progress under the Done chevron. Open thread = user / task summary / spoken **why**.
- Streaming: `finish` emits token **deltas** over time (not one joined blob).
- Canvas: hover tooltip with name + description (always-on Isoflow balloons are not enough).
- Security critic + report (`docs/qa-reports/security.md`) for localhost v1.
- Fault-tolerance critic + report (`docs/qa-reports/fault-tolerance.md`).
- Patch blockers/majors and friendliness/security/FT dims < 4.

## Out of scope (do not implement)

- Authentication, login, signup, API keys in the browser, OAuth, sessions, CSRF tokens, user accounts.
- Production TLS, WAF, or moving off loopback as a requirement to ship localhost.

Document Docker `0.0.0.0` and prompt-injection residual. Do not turn those into login work.
