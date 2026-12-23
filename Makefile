# All commands run through `uv run`, so the project venv is always used
# whether or not one is activated in the shell.
#
# Recipe lines MUST start with a literal TAB, not spaces.

.DEFAULT_GOAL := help

.PHONY: help install lint lint-check format format-check typecheck \
        test test-cov check hooks migrate up down

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "} {printf "  %-14s %s\n", $$1, $$2}'

install: ## Sync the venv from the lockfile and install git hooks
	uv sync --all-groups
	uv run pre-commit install

lint: ## Lint and apply safe autofixes
	uv run ruff check . --fix

lint-check: ## Lint without writing changes (for CI)
	uv run ruff check .

format: ## Format in place
	uv run ruff format .

format-check: ## Verify formatting without writing (for CI)
	uv run ruff format --check .

typecheck: ## Type-check the application code
	uv run mypy src main.py

test: ## Run the test suite
	uv run pytest

test-cov: ## Run the test suite with a coverage report
	uv run pytest --cov=src --cov=main --cov-report=term-missing

check: lint-check format-check typecheck test ## Everything CI should run

hooks: ## Run every pre-commit hook against all files
	uv run pre-commit run --all-files