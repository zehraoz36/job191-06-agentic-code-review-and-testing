from datetime import date, timedelta

from fastapi.testclient import TestClient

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


def _habit_with_days(offsets):
    hid = client.post("/habits", json={"name": "Streaky"}).json()["id"]
    for o in offsets:
        day = (date.today() - timedelta(days=o)).isoformat()
        client.post(f"/habits/{hid}/checkin", json={"day": day})
    return hid


def test_streak_consecutive_days():
    hid = _habit_with_days([0, 1, 2])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 3


def test_streak_gap_breaks_run():
    hid = _habit_with_days([0, 1, 3, 4])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2


def test_streak_zero_without_today():
    hid = _habit_with_days([1, 2])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 0


def test_streak_duplicates_and_empty():
    hid = _habit_with_days([0, 0, 1])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2
    empty = client.post("/habits", json={"name": "None"}).json()["id"]
    assert client.get(f"/habits/{empty}/streak").json()["streak"] == 0


def test_streak_unknown_habit_404():
    assert client.get("/habits/99999/streak").status_code == 404
