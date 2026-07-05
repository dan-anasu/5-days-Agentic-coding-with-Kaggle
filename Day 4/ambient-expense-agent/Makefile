.PHONY: install playground run generate-traces grade

install:
	uv sync

playground:
	uv run agents-cli playground

run:
	uv run python -m expense_agent.fast_api_app

generate-traces:
	uv run python tests/eval/generate_traces.py

grade:
	uv run python tests/eval/run_grading.py
