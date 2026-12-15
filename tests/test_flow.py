import os

os.environ["DATABASE_PATH"] = "test_arena.db"   # tests use their own database
import pytest

import app as arena


@pytest.fixture
def client():
    arena.init_db()                              # fresh tables + seed data for every test
    return arena.app.test_client()


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# AI-assisted (Claude Code)
def test_whole_customer_journey(client):
    court, day = 3, "2026-12-30"
    free = lambda: {s["hour"]: s["available"] for s in
                    client.get(f"/api/courts/{court}/slots?date={day}").get_json()["slots"]}

    # 1. register -> logged in straight away
    response = client.post("/api/auth/register", json={
        "name": "Test Player", "email": "player@example.com", "password": "Player2026"})
    assert response.status_code == 201

    # 2. me
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "player@example.com"

    # 3. slots: 6 PM is free
    assert free()[18] is True

    # 4. book 6 PM for 1 hour
    response = client.post("/api/bookings", json={
        "court_id": court, "date": day, "start_hour": 18, "hours": 1})
    assert response.status_code == 201
    booking = response.get_json()
    assert booking["status"] == "booked"

    # 5. the slot is now unavailable
    assert free()[18] is False

    # 6. it appears in My bookings
    mine = client.get("/api/bookings/mine").get_json()
    assert booking["id"] in [b["id"] for b in mine["bookings"]]

    # 7. cancel it
    response = client.post(f"/api/bookings/{booking['id']}/cancel")
    assert response.status_code == 200
    assert response.get_json()["status"] == "cancelled"

    # 8. the slot is free again
    assert free()[18] is True

    # 9. logout, then My bookings needs a login
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/bookings/mine").status_code == 401


# AI-assisted (Claude Code)
def test_customer_cannot_cancel_another_customers_booking(client):
    # Divya books a slot.
    assert login(client, "divya@example.com", "Divya@2026").status_code == 200
    response = client.post("/api/bookings", json={
        "court_id": 3, "date": "2026-12-30", "start_hour": 10, "hours": 1})
    assert response.status_code == 201
    booking_id = response.get_json()["id"]
    client.post("/api/auth/logout")

    # Arun is a different customer: he gets 403, and the booking stays booked.
    assert login(client, "arun@example.com", "Arun@2026").status_code == 200
    response = client.post(f"/api/bookings/{booking_id}/cancel")
    assert response.status_code == 403
    client.post("/api/auth/logout")

    login(client, "divya@example.com", "Divya@2026")
    mine = client.get("/api/bookings/mine").get_json()["bookings"]
    assert [b["status"] for b in mine if b["id"] == booking_id] == ["booked"]
