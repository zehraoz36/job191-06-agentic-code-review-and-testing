#!/usr/bin/env bash
# Guardrails: lint, format check, tests. Exits non-zero (fails the build) on the first problem.
set -euo pipefail
echo "== ruff (lint)";          ruff check .
echo "== black (format check)"; black --check .
echo "== pytest";               python -m pytest
echo "All checks passed."
