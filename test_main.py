from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


def test_create_and_list_habit():
    r = client.post("/habits", json={"name": "Read 20 minutes"})
    assert r.status_code == 200
    hid = r.json()["id"]
    r2 = client.get("/habits")
    assert r2.status_code == 200
    assert any(h["id"] == hid for h in r2.json())


def test_checkin_flow():
    hid = client.post("/habits", json={"name": "Stretch"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200
    r2 = client.get(f"/habits/{hid}/checkins")
    assert r2.json() == ["2026-09-22"]


def test_checkin_unknown_habit_404():
    r = client.post("/habits/99999/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 404


TODAY = date(2026, 9, 22)


@pytest.fixture
def fixed_today(monkeypatch):
    """Pin the server's idea of 'today' so streak tests can't flake at midnight."""
    monkeypatch.setattr(main, "_today", lambda: TODAY)


def _habit_with_days(offsets):
    hid = client.post("/habits", json={"name": "Streaky"}).json()["id"]
    for o in offsets:
        day = (TODAY - timedelta(days=o)).isoformat()
        client.post(f"/habits/{hid}/checkin", json={"day": day})
    return hid


def _streak(hid):
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    return r.json()["streak"]


def test_streak_consecutive_days(fixed_today):
    assert _streak(_habit_with_days([0, 1, 2])) == 3


def test_streak_gap_breaks_run(fixed_today):
    assert _streak(_habit_with_days([0, 1, 3, 4])) == 2


def test_streak_not_broken_before_today_is_checked_in(fixed_today):
    assert _streak(_habit_with_days([1, 2, 3])) == 3


def test_streak_zero_when_yesterday_also_missing(fixed_today):
    assert _streak(_habit_with_days([2, 3])) == 0


def test_streak_counts_duplicate_days_once(fixed_today):
    assert _streak(_habit_with_days([0, 0, 1])) == 2


def test_streak_empty_habit_is_zero(fixed_today):
    assert _streak(_habit_with_days([])) == 0


def test_streak_ignores_future_checkins(fixed_today):
    assert _streak(_habit_with_days([-1, 0])) == 1


def test_streak_unknown_habit_404():
    assert client.get("/habits/99999/streak").status_code == 404


def test_streak_skips_malformed_stored_days(fixed_today):
    hid = _habit_with_days([0, 1])
    with main.get_db() as conn:
        conn.executemany(
            "INSERT INTO checkins (habit_id, day) VALUES (?, ?)",
            [(hid, "garbage"), (hid, "2026-9-20")],
        )
    assert _streak(hid) == 2


def test_streak_future_day_neither_starts_nor_extends_a_run(fixed_today):
    assert _streak(_habit_with_days([-1])) == 0
    assert _streak(_habit_with_days([-1, 1, 2])) == 2


def test_streak_single_day(fixed_today):
    assert _streak(_habit_with_days([0])) == 1
    assert _streak(_habit_with_days([1])) == 1
