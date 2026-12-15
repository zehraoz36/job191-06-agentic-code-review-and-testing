import pytest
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


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_create_habit_rejects_empty_name(name):
    r = client.post("/habits", json={"name": name})
    assert r.status_code == 422
    assert "name must not be empty" in r.text


@pytest.mark.parametrize("name", ["\u200b", "Run\x00fast", "Run\nfast"])
def test_create_habit_rejects_control_and_invisible_chars(name):
    r = client.post("/habits", json={"name": name})
    assert r.status_code == 422
    assert "control or invisible" in r.text


def test_create_habit_strips_name():
    r = client.post("/habits", json={"name": "  Run  "})
    assert r.status_code == 200
    assert r.json()["name"] == "Run"


def test_create_habit_rejects_too_long_name():
    r = client.post("/habits", json={"name": "a" * 101})
    assert r.status_code == 422
    assert "at most 100 characters" in r.text
    assert client.post("/habits", json={"name": "a" * 100}).status_code == 200


def test_name_is_stripped_before_length_check():
    assert client.post("/habits", json={"name": " " + "a" * 100 + " "}).status_code == 200


@pytest.fixture
def habit_id():
    return client.post("/habits", json={"name": "Meditate"}).json()["id"]


BAD_FORMAT = [
    "",
    "tomorrow",
    "20260922",
    "2026-9-2",
    "2026-W39-2",
    "\u0662\u0660\u0662\u0666-\u0660\u0669-\u0662\u0662",
]


@pytest.mark.parametrize("day", BAD_FORMAT)
def test_checkin_rejects_bad_day_format(habit_id, day):
    r = client.post(f"/habits/{habit_id}/checkin", json={"day": day})
    assert r.status_code == 422
    assert "day must be an ISO date in YYYY-MM-DD format" in r.text
    assert client.get(f"/habits/{habit_id}/checkins").json() == []


@pytest.mark.parametrize("day", ["2026-13-01", "2026-02-30", "0000-01-01"])
def test_checkin_rejects_impossible_date(habit_id, day):
    r = client.post(f"/habits/{habit_id}/checkin", json={"day": day})
    assert r.status_code == 422
    assert "day is not a valid calendar date" in r.text
