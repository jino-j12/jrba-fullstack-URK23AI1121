import os

os.environ["DATABASE_PATH"] = "test_arena.db"   # tests use their own database
import pytest

import app as arena
import pricing


@pytest.fixture
def client():
    arena.init_db()                              # fresh tables + seed data for every test
    return arena.app.test_client()


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_quote_weekday_morning():
    assert pricing.quote(400, "2026-12-14", 7, 1)["total"] == 472


# ---- GET /api/quote (Task 4) ----
# AI-assisted (Claude Code)
def quote_url(court_id=3, date="2026-12-14", start_hour=7, hours=1):
    return f"/api/quote?court_id={court_id}&date={date}&start_hour={start_hour}&hours={hours}"


def test_quote_endpoint_is_public_and_follows_the_contract(client):
    # Badminton Court 1, Monday 7 AM, 1 hour: not peak, not a weekend. No login needed.
    response = client.get(quote_url())
    assert response.status_code == 200
    data = response.get_json()
    assert set(data) == {"court_id", "date", "start_hour", "hours", "lines", "subtotal", "gst", "total"}
    assert (data["court_id"], data["date"], data["start_hour"], data["hours"]) == (3, "2026-12-14", 7, 1)
    assert data["lines"] == [{"hour": 7, "rate": 400}]
    assert (data["subtotal"], data["gst"], data["total"]) == (400, 72, 472)


def test_quote_unknown_or_inactive_court_is_404(client):
    for court_id in (99, 6):          # 6 exists but is not active
        response = client.get(quote_url(court_id=court_id))
        assert response.status_code == 404
        assert response.get_json() == {"error": "Court not found"}


def test_quote_validation_errors_name_every_wrong_field(client):
    response = client.get("/api/quote")
    assert response.status_code == 400
    assert response.get_json()["error"] == "Validation failed"
    assert set(response.get_json()["details"]) == {"court_id", "date", "start_hour", "hours"}

    response = client.get("/api/quote?court_id=abc&date=2026-02-30&start_hour=5&hours=4")
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"court_id", "date", "start_hour", "hours"}


def test_quote_huge_or_odd_numbers_are_400_not_500(client):
    response = client.get(quote_url(court_id="99999999999999999999", start_hour="1" + "0" * 30))
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"court_id", "start_hour"}
    for bad in ("-1", "1.5", "+7", " 7", "0x7", ""):
        assert client.get(quote_url(start_hour=bad)).status_code == 400


def test_quote_needs_the_start_hour_parameter_from_the_contract(client):
    # The contract name is start_hour. A request that says "start" is a validation error.
    response = client.get("/api/quote?court_id=1&date=2026-12-12&start=18&hours=2")
    assert response.status_code == 400
    assert "start_hour" in response.get_json()["details"]

# ---- Fix tests: one per starter bug ----
# AI-assisted (Claude Code)
def test_t3_peak_pricing_starts_at_18_00(client):
    # 18:00 is already peak (+25%); 17:00 is not.
    assert pricing.is_peak(18) is True
    assert pricing.is_peak(17) is False
    # PDF check row 1: Turf A, Saturday 12 Dec 2026, 18:00-20:00, 2 hours.
    # Both hours are peak and on a weekend, so each costs 1600.
    data = client.get(quote_url(court_id=1, date="2026-12-12", start_hour=18, hours=2)).get_json()
    assert [line["rate"] for line in data["lines"]] == [1600, 1600]
    assert (data["subtotal"], data["gst"], data["total"]) == (3200, 576, 3776)

# AI-assisted (Claude Code)
def test_t4_arena_can_be_booked_until_22_00(client):
    # A booking may END at 22:00. The last 1-hour slot starts at 21:00.
    assert pricing.check_slot(21, 1) is None
    assert pricing.check_slot(20, 2) is None
    assert pricing.check_slot(21, 2) == "Arena closes at 22:00"
    # PDF check row 4: court 4 on Tuesday 15 Dec 2026 at 21:00 for 1 hour (peak, so 400 + 25%)
    data = client.get(quote_url(court_id=4, date="2026-12-15", start_hour=21, hours=1)).get_json()
    assert data["lines"] == [{"hour": 21, "rate": 500}]
    assert data["total"] == 590
    # PDF check row 5: 20:00 for 3 hours would end at 23:00, so it is refused.
    response = client.get(quote_url(court_id=3, date="2026-12-14", start_hour=20, hours=3))
    assert response.status_code == 400
    assert response.get_json()["details"] == {"slot": "Arena closes at 22:00"}

# AI-assisted (Claude Code)
def test_t5_gst_rounds_half_up(client):
    # PDF check row 2: Cricket Net (court 5), Monday 14 Dec 2026, 19:00, 1 hour.
    # 375 x 18% = 67.5, which must round UP to 68 (not be cut down to 67).
    data = client.get(quote_url(court_id=5, date="2026-12-14", start_hour=19, hours=1)).get_json()
    assert (data["subtotal"], data["gst"], data["total"]) == (375, 68, 443)
    # Same rule in the pricing function, and exact amounts do not change.
    assert pricing.quote(300, "2026-12-14", 7, 1)["gst"] == 54
    assert pricing.quote(400, "2026-12-14", 7, 1)["gst"] == 72

# ---- PDF "check yourself" rows that cross the 17:00 / 18:00 line ----
# AI-assisted (Claude Code)
def test_quote_across_the_peak_line_and_booking_uses_the_same_price(client):
    # PDF check row 3: court 4, Monday 14 Dec 2026, 17:00-19:00. 17:00 normal, 18:00 peak.
    data = client.get(quote_url(court_id=4, date="2026-12-14", start_hour=17, hours=2)).get_json()
    assert [line["rate"] for line in data["lines"]] == [400, 500]
    assert data["total"] == 1062
    # The booking endpoint charges the server's quote: Divya books the 18:00-20:00 slot, 1180.
    assert login(client, "divya@example.com", "Divya@2026").status_code == 200
    response = client.post("/api/bookings", json={
        "court_id": 4, "date": "2026-12-14", "start_hour": 18, "hours": 2})
    assert response.status_code == 201
    assert response.get_json()["amount"] == 1180
