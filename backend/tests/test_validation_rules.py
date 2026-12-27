"""GutGuard Mobile — Form & Input Validation Backend Tests.

Verifies backend validation rules across register, login, meals, custom food,
water, stress, symptoms, and reminders using in-memory SQLite.
"""
from datetime import datetime, timedelta, timezone
import pytest

from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import FoodCategory, FoodCatalogue, Role


@pytest.fixture
def val_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        db.session.add(Role(name="student"))
        cat = FoodCategory(name="Test Cat", sort_order=1)
        db.session.add(cat)
        db.session.flush()
        db.session.add(
            FoodCatalogue(name="Idli", name_normalized="idli", category_id=cat.id, is_vegetarian=True)
        )
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(val_app):
    return val_app.test_client()


@pytest.fixture
def auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "val@college.edu",
            "password": "ValidPassword123!",
            "display_name": "Val Student",
            "student_id": "V001",
        },
    )
    assert res.status_code == 201
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login_validation(client):
    # Invalid email
    r = client.post("/api/auth/register", json={"email": "bad-email", "password": "ValidPassword123", "display_name": "Ab"})
    assert r.status_code == 400

    # Short name (< 2 chars)
    r = client.post("/api/auth/register", json={"email": "a@b.com", "password": "ValidPassword123", "display_name": "A"})
    assert r.status_code == 400

    # Short password (< 8 chars)
    r = client.post("/api/auth/register", json={"email": "a@b.com", "password": "short", "display_name": "Valid Name"})
    assert r.status_code == 400

    # Valid registration + duplicate email -> 409
    r = client.post("/api/auth/register", json={"email": "dup@b.com", "password": "ValidPassword123", "display_name": "Valid Name"})
    assert r.status_code == 201
    r2 = client.post("/api/auth/register", json={"email": "dup@b.com", "password": "ValidPassword123", "display_name": "Valid Name"})
    assert r2.status_code == 409

    # Login empty fields -> 400, wrong password -> 401
    assert client.post("/api/auth/login", json={"email": "", "password": ""}).status_code == 400
    assert client.post("/api/auth/login", json={"email": "dup@b.com", "password": "WrongPassword123"}).status_code == 401


def test_meal_validation_rules(client, auth_headers, val_app):
    with val_app.app_context():
        food_id = FoodCatalogue.query.first().id

    # Missing items
    r = client.post("/api/meals", json={"meal_type": "lunch", "items": []}, headers=auth_headers)
    assert r.status_code == 400

    # Quantity <= 0
    r = client.post(
        "/api/meals",
        json={"meal_type": "lunch", "items": [{"food_id": food_id, "quantity": 0, "unit": "piece"}]},
        headers=auth_headers,
    )
    assert r.status_code == 400

    # Hunger/fullness out of 1-5
    r = client.post(
        "/api/meals",
        json={"meal_type": "lunch", "hunger_before": 6, "items": [{"food_id": food_id, "quantity": 1, "unit": "piece"}]},
        headers=auth_headers,
    )
    assert r.status_code == 400
    r = client.post(
        "/api/meals",
        json={"meal_type": "lunch", "fullness_after": 0, "items": [{"food_id": food_id, "quantity": 1, "unit": "piece"}]},
        headers=auth_headers,
    )
    assert r.status_code == 400

    # Future meal time rejected
    future_iso = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    r = client.post(
        "/api/meals",
        json={"meal_type": "lunch", "meal_time": future_iso, "items": [{"food_id": food_id, "quantity": 1, "unit": "piece"}]},
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_custom_food_and_water_validation(client, auth_headers):
    # Custom food requires name >= 2 chars
    assert client.post("/api/catalogue/custom", json={"name": ""}, headers=auth_headers).status_code == 400
    assert client.post("/api/catalogue/custom", json={"name": "A"}, headers=auth_headers).status_code == 400

    # Water <= 0 and > 5000 rejected
    assert client.post("/api/water", json={"quantity": 0}, headers=auth_headers).status_code == 400
    assert client.post("/api/water", json={"quantity": -50}, headers=auth_headers).status_code == 400
    assert client.post("/api/water", json={"quantity": 5001}, headers=auth_headers).status_code == 400
    assert client.post("/api/water", json={"quantity": 250}, headers=auth_headers).status_code == 201


def test_stress_symptom_and_reminder_validation(client, auth_headers):
    # Stress level 1-5
    assert client.post("/api/stress", json={"level": 0}, headers=auth_headers).status_code == 400
    assert client.post("/api/stress", json={"level": 6}, headers=auth_headers).status_code == 400
    assert client.post("/api/stress", json={"level": 3}, headers=auth_headers).status_code == 201

    # Symptom type required and severity 1-5
    assert client.post("/api/symptoms", json={"severity": 3}, headers=auth_headers).status_code == 400
    assert client.post("/api/symptoms", json={"symptom_type": "bloating", "severity": 6}, headers=auth_headers).status_code == 400
    assert client.post("/api/symptoms", json={"symptom_type": "bloating", "severity": 2}, headers=auth_headers).status_code == 201

    # Reminder invalid HH:MM rejected
    assert client.put("/api/reminders", json={"breakfast_time": "25:99"}, headers=auth_headers).status_code == 400
    assert client.put("/api/reminders", json={"breakfast_time": "08:15"}, headers=auth_headers).status_code == 200
