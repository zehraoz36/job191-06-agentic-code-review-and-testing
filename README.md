# Starter — Habit Tracker

A tiny FastAPI + SQLite service for habits and daily check-ins. You'll add two features
on branches, open PRs, and run an AI reviewer.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 3 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Guardrails
```bash
pip install -r requirements-dev.txt
./check.sh        # ruff check . && black --check . && pytest; non-zero exit on any failure
```
The same script runs in GitHub Actions (`.github/workflows/ci.yml`) on every push to main
and on every PR. Evidence that it fails the build is in `docs/guardrails-evidence.txt`.

## Endpoints
- `POST /habits` `{ "name": ... }`
- `GET /habits`
- `POST /habits/{id}/checkin` `{ "day": "2026-09-22" }`
- `GET /habits/{id}/checkins`

## Files
- `main.py` — the app
- `test_main.py` — pytest suite
- `docs/TASKS.md` — the two features to implement
