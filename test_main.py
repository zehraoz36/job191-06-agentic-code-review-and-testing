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


def test_create_habit_rejects_empty_name():
    for name in ["", "   "]:
        r = client.post("/habits", json={"name": name})
        assert r.status_code == 422
        assert "name must not be empty" in r.text


def test_create_habit_strips_name():
    r = client.post("/habits", json={"name": "  Run  "})
    assert r.status_code == 200
    assert r.json()["name"] == "Run"


def test_checkin_rejects_malformed_day():
    hid = client.post("/habits", json={"name": "Meditate"}).json()["id"]
    bad_format = [
        "",
        "tomorrow",
        "20260922",
        "2026-9-2",
        "\u0662\u0660\u0662\u0666-\u0660\u0669-\u0662\u0662",
    ]
    for day in bad_format:
        r = client.post(f"/habits/{hid}/checkin", json={"day": day})
        assert r.status_code == 422, day
        assert "day must be an ISO date in YYYY-MM-DD format" in r.text, day
    for day in ["2026-13-01", "2026-02-30"]:
        r = client.post(f"/habits/{hid}/checkin", json={"day": day})
        assert r.status_code == 422, day
        assert "day is not a valid calendar date" in r.text, day
    assert client.get(f"/habits/{hid}/checkins").json() == []


def test_create_habit_rejects_too_long_name():
    r = client.post("/habits", json={"name": "a" * 101})
    assert r.status_code == 422
    assert "at most 100 characters" in r.text
    assert client.post("/habits", json={"name": "a" * 100}).status_code == 200
