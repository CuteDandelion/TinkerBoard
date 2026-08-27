.PHONY: dev-web dev-server test test-live eval eval-live eval-deepeval

N ?= 20

dev-web:
	cd web && npm run dev

dev-server:
	cd server && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test:
	cd server && uv run pytest -q

test-live:
	cd server && uv run python ../scripts/qa_live.py
	cd server && uv run python ../scripts/qa_canvas.py

eval:
	cd server && uv run python ../scripts/eval_report.py

eval-live:
	cd server && uv run python ../scripts/eval_live.py --n $(N)

eval-deepeval:
	cd server && uv run --extra eval deepeval test run tests/evals/test_tinkerboard_agent.py tests/evals/test_tinkerboard_conversation.py --identifier tinkerboard-deepeval --skip-on-missing-params
