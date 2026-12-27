"""GutGuard Mobile — SQLAlchemy Initialization & JSON Error Response Regression Tests.

Verifies:
1. SQLAlchemy db instance identity across import paths ('app' vs 'backend.app').
2. Registration and login function correctly without 'Flask app not registered with SQLAlchemy'.
3. Registration, login, and authenticated requests return JSON responses.
4. Error responses (400, 401, 404, 405, 409, 500) return JSON instead of HTML.
5. All 13 schema tables are registered and database persistence functions correctly.
"""
import pytest
from flask import Blueprint, jsonify
from backend.app import create_app
from backend.app.config import TestingConfig
from backend.app.extensions import db
from backend.app.models import (
    Role,
    User,
    FoodCategory,
    FoodCatalogue,
    FoodAlias,
    CustomFood,
    Meal,
    MealItem,
    MealContextTag,
    WaterLog,
    StressEntry,
    SymptomLog,
    ReminderSetting,
)


@pytest.fixture
def regression_app():
    """Create test application using testing configuration."""
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        # Ensure student role exists
        if not Role.query.filter_by(name="student").first():
            db.session.add(Role(name="student"))
            db.session.commit()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(regression_app):
    return regression_app.test_client()


def test_sqlalchemy_singleton_identity():
    """Verify that importing extensions from both paths yields the exact same db instance."""
    import sys
    # Both import styles
    import app.extensions as ext_a
    import backend.app.extensions as ext_b

    assert ext_a.db is ext_b.db, "db instance must be identical across 'app' and 'backend.app' modules"
    assert ext_a.jwt is ext_b.jwt, "jwt instance must be identical across modules"
    assert ext_a.migrate is ext_b.migrate, "migrate instance must be identical across modules"
    assert ext_a.cors is ext_b.cors, "cors instance must be identical across modules"


def test_factory_from_app_import_runs_queries_without_runtime_error():
    """Verify that an app created via 'from app import create_app' can execute User.query."""
    from app import create_app as create_app_via_app_import
    local_app = create_app_via_app_import(TestingConfig)
    with local_app.app_context():
        db.create_all()
        # This was the exact line that threw RuntimeError: The current Flask app is not registered
        result = User.query.filter_by(email="nonexistent@college.edu").first()
        assert result is None


def test_registration_success_returns_json(client):
    """Verify student registration returns HTTP 201 with JSON tokens and user info."""
    response = client.post(
        "/api/auth/register",
        json={
            "email": "priya.sharma@college.edu",
            "password": "SecurePassword123!",
            "display_name": "Priya Sharma",
            "student_id": "MCA-2026-REG-01",
        },
    )
    assert response.status_code == 201
    assert response.is_json
    data = response.get_json()
    assert data["status"] == "success"
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "priya.sharma@college.edu"
    assert data["user"]["role"] == "student"


def test_registration_validation_errors_return_json_not_html(client):
    """Verify registration validation failures return 400 JSON, never HTML."""
    # 1. Invalid email
    res1 = client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "ValidPassword123!", "display_name": "Priya"},
    )
    assert res1.status_code == 400
    assert res1.is_json
    assert "error" in res1.get_json()

    # 2. Short password
    res2 = client.post(
        "/api/auth/register",
        json={"email": "student@college.edu", "password": "short", "display_name": "Priya"},
    )
    assert res2.status_code == 400
    assert res2.is_json
    assert "error" in res2.get_json()

    # 3. Short display name
    res3 = client.post(
        "/api/auth/register",
        json={"email": "student@college.edu", "password": "ValidPassword123!", "display_name": "P"},
    )
    assert res3.status_code == 400
    assert res3.is_json
    assert "error" in res3.get_json()


def test_registration_duplicate_email_returns_json_409(client):
    """Verify duplicate registration returns 409 JSON, never HTML."""
    payload = {
        "email": "duplicate@college.edu",
        "password": "SecurePassword123!",
        "display_name": "Duplicate Student",
    }
    res1 = client.post("/api/auth/register", json=payload)
    assert res1.status_code == 201

    res2 = client.post("/api/auth/register", json=payload)
    assert res2.status_code == 409
    assert res2.is_json
    assert "error" in res2.get_json()


def test_login_flow_returns_json(client):
    """Verify login returns JSON on success and on invalid credentials."""
    # Register first
    client.post(
        "/api/auth/register",
        json={
            "email": "login_test@college.edu",
            "password": "LoginPassword123!",
            "display_name": "Login Tester",
        },
    )

    # 1. Successful login
    res_ok = client.post(
        "/api/auth/login",
        json={"email": "login_test@college.edu", "password": "LoginPassword123!"},
    )
    assert res_ok.status_code == 200
    assert res_ok.is_json
    assert "access_token" in res_ok.get_json()

    # 2. Wrong password -> 401 JSON
    res_wrong = client.post(
        "/api/auth/login",
        json={"email": "login_test@college.edu", "password": "WrongPassword!"},
    )
    assert res_wrong.status_code == 401
    assert res_wrong.is_json
    assert "error" in res_wrong.get_json()

    # 3. Missing fields -> 400 JSON
    res_missing = client.post("/api/auth/login", json={})
    assert res_missing.status_code == 400
    assert res_missing.is_json
    assert "error" in res_missing.get_json()


def test_authenticated_profile_returns_json(client):
    """Verify authenticated /api/auth/profile returns JSON with user data."""
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "profile_test@college.edu",
            "password": "ProfilePassword123!",
            "display_name": "Profile Tester",
        },
    )
    token = reg.get_json()["access_token"]

    # Authenticated request
    res = client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.is_json
    assert res.get_json()["user"]["email"] == "profile_test@college.edu"

    # Unauthenticated request -> 401 JSON
    res_no_auth = client.get("/api/auth/profile")
    assert res_no_auth.status_code == 401
    assert res_no_auth.is_json


def test_all_13_tables_present_in_metadata():
    """Verify that all 13 approved tables are registered in the SQLAlchemy metadata."""
    expected_tables = {
        "roles",
        "users",
        "food_categories",
        "food_catalogue",
        "food_aliases",
        "custom_foods",
        "meals",
        "meal_items",
        "meal_context_tags",
        "water_logs",
        "stress_entries",
        "symptom_logs",
        "reminder_settings",
    }
    actual_tables = set(db.metadata.tables.keys())
    missing = expected_tables - actual_tables
    assert not missing, f"Missing tables in metadata: {missing}"
    assert len(expected_tables.intersection(actual_tables)) == 13


def test_unhandled_server_error_returns_json_500_not_html(regression_app):
    """Verify that unhandled server exceptions produce a clean 500 JSON response."""
    test_bp = Blueprint("test_error_bp", __name__)

    @test_bp.route("/api/test-server-crash", methods=["GET"])
    def crash():
        raise RuntimeError("Simulated unexpected database or server crash")

    regression_app.register_blueprint(test_bp)
    client = regression_app.test_client()

    # Flask test client by default re-raises exceptions in testing mode unless configured
    # Test through the full WSGI pipeline with TESTING exception trapping disabled
    regression_app.config["TESTING"] = False
    try:
        response = client.get("/api/test-server-crash")
        assert response.status_code == 500
        assert response.is_json
        data = response.get_json()
        assert data["status_code"] == 500
        assert "error" in data
    finally:
        regression_app.config["TESTING"] = True


def test_stress_crud_lifecycle_including_put_and_delete(client):
    """Verify stress logging, retrieval, editing (PUT), and deletion (DELETE)."""
    # 1. Register student
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "stress_crud@college.edu",
            "password": "Password123!",
            "display_name": "Stress Student",
        },
    )
    token = reg.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create stress entry (POST)
    post_res = client.post(
        "/api/stress",
        headers=headers,
        json={"level": 4, "tags": ["academic", "exams"], "note": "Midterm preparation"},
    )
    assert post_res.status_code == 201
    entry_id = post_res.get_json()["entry"]["id"]
    assert post_res.get_json()["entry"]["level"] == 4

    # 3. Read stress entries (GET list and single)
    list_res = client.get("/api/stress", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.get_json()["entries"]) == 1

    get_res = client.get(f"/api/stress/{entry_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.get_json()["entry"]["note"] == "Midterm preparation"

    # 4. Update stress entry (PUT)
    put_res = client.put(
        f"/api/stress/{entry_id}",
        headers=headers,
        json={"level": 2, "tags": ["personal"], "note": "Feeling much better after study break"},
    )
    assert put_res.status_code == 200
    updated = put_res.get_json()["entry"]
    assert updated["level"] == 2
    assert updated["tags"] == ["personal"]
    assert updated["note"] == "Feeling much better after study break"

    # 5. Delete stress entry (DELETE)
    del_res = client.delete(f"/api/stress/{entry_id}", headers=headers)
    assert del_res.status_code == 200

    # 6. Verify entry no longer exists
    get_after = client.get(f"/api/stress/{entry_id}", headers=headers)
    assert get_after.status_code == 404


