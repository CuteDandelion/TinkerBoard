# TinkerBoard

Local isometric architecture board. Draw by hand on a FossFLOW grid, or chat with a LangGraph agent that edits the same diagram.

v1 is a single-machine app: named projects in the top bar, Codex-quiet chat on the left, Isoflow canvas on the right. No accounts.

## Setup

- Node 22+
- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- An OpenCode Go key. Copy `.env.example` to `.env` (gitignored) and set `OPENCODE_KEY`. Never commit `.env`. The key stays on the server; it is never sent to the browser.

```sh
cp .env.example .env
cd server && uv sync --extra dev
# optional DeepEval extra: uv sync --extra eval
cd ../web && npm install
```

Default chat model is `kimi-k2.7-code`. Override with `OPENCODE_MODEL` in `.env` if needed. Optional: `OPENCODE_BASE_URL` (default `https://opencode.ai/zen/go/v1`), `OPENCODE_TIMEOUT_S` (default `70`, plan/propose/execute/finish LLM calls). `OPENCODE_JUDGE_MODEL` is the DeepEval judge only — default **`glm-5.3`** when empty, never `OPENCODE_MODEL` / Kimi, never OpenAI. If `glm-5.3` is unavailable, set `deepseek-v4-flash`. Temperature is always `1`. Graph caps stay in code, not `.env`.

## Run

Two terminals from the repo root:

```sh
make dev-server   # FastAPI http://127.0.0.1:8000  — GET /api/health, POST /api/chat/stream
make dev-web      # Vite   http://127.0.0.1:5173  — proxies /api → :8000
```

## Test

```sh
make test
make lint
make test-web
make docs-check
```

Runs pytest for the API, including Isoflow diagram functions (compact expand, add/move/connect/remove) and the local phase-eval scorer. `make eval` scores checked-in gold traces (hello / surgical / architecture) and writes `docs/qa-reports/evals.md`. `make eval-live N=20` runs a **stratified** n live OpenCode Go prompts (`n` is 10, 20, or 50 — not `PROMPT_BANK[:n]`) against `POST /api/chat/stream`, writes raw dumps under `docs/qa-reports/evals/live/`, and appends per-slice tables (no single accuracy headline). Architecture live rows use placement/zone/forbidden-cloud **constraints**, not a frozen CloudFront+RDS item list. `make eval-deepeval` runs DeepEval (`uv sync --extra eval`) with a **different** OpenCode Go judge (`OPENCODE_JUDGE_MODEL`, default `glm-5.3`, temperature 1 — never the chat model). Geometry stays on `make eval` / `eval_scorer`. `make test-live` and `make eval-live` exit 2 if `OPENCODE_KEY` is missing — they do not stub live rows. A DeepEval run without a key skips rather than fake-passing.

`make lint` runs Ruff for Python and Oxlint for the web app. `make test-web`
runs the TypeScript/Vite production build and the Playwright browser suite.
`make docs-check` verifies repeated defaults, documented Make targets, and
canonical local links against the current source tree. `make ci` combines that
documentation check, lint, server tests, the web build, and browser tests.
GitHub Actions runs the same deterministic lanes on pushes and pull requests.
Live provider and DeepEval runs are manual because they require `OPENCODE_KEY`
and must not silently fall back to fixtures.

## Docker

```sh
docker compose up
```

The web container proxies `/api` to the `server` service. For day-to-day work, prefer the Makefile targets.
