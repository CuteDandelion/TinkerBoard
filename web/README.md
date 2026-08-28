# TinkerBoard web client

React and TypeScript render TinkerBoard's chat, editable Isoflow canvas,
approval gates, project switcher, and debugging Inspector. Agent orchestration,
provider calls, and credentials remain in the FastAPI server.

Run from the repository root:

```sh
make dev-web
make lint-web
make test-web
make docs-check
```

The development server listens on `http://127.0.0.1:5173` and proxies `/api`
to `http://127.0.0.1:8000` by default. `make test-web` builds the production
bundle and runs the Playwright browser suite.

The canonical product, approval, screenshot-QA, Inspector, and testing rules
live in the root `AGENTS.md` and `web/AGENTS.md`. Keep this file synchronized
with those rules and the actual Vite/Playwright configuration.
