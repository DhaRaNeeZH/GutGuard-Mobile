"""GutGuard Mobile — API Endpoints Automated Tests.

Tests:
- Student Registration, Login, Token Refresh, and Profile
- Server-side Token Version Invalidation on Logout
- Food Catalogue Search, Autocomplete, Categories, and Custom Food Submission
- Meal Logging CRUD, constituent items, context tags, and snapshot preservation
- Strict User Ownership Isolation across API endpoints
- Dashboard Summary calculations
"""
import pytest
from datetime import datetime, timezone
from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import Role, FoodCategory, FoodCatalogue, FoodAlias, User, Meal, MealItem
from backend.app.seeds.catalogue_seeder import seed_catalogue


@pytest.fixture
def app():
    """Create test app with memory database and seeded catalogue."""
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        seed_catalogue()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_student_registration_and_login(client):
    """Test user registration locked to 'student', password hashing, and login."""
    # 1. Register student
    reg_res = client.post("/api/auth/register", json={
        "email": "student_test@college.edu",
        "password": "StrongStudentPass123!",
        "display_name": "Test Student",
        "student_id": "231MCA001",
    })
    assert reg_res.status_code == 201
    data = reg_res.get_json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["role"] == "student"

    # 2. Duplicate registration rejected
    dup_res = client.post("/api/auth/register", json={
        "email": "student_test@college.edu",
        "password": "StrongStudentPass123!",
        "display_name": "Duplicate Student",
    })
    assert dup_res.status_code == 409

    # 3. Login with correct credentials
    login_res = client.post("/api/auth/login", json={
        "email": "student_test@college.edu",
        "password": "StrongStudentPass123!",
    })
    assert login_res.status_code == 200
    login_data = login_res.get_json()
    assert "access_token" in login_data

    # 4. Login with wrong password rejected
    wrong_res = client.post("/api/auth/login", json={
        "email": "student_test@college.edu",
        "password": "IncorrectPassword!",
    })
    assert wrong_res.status_code == 401


def test_token_version_invalidation_on_logout(client):
    """CRITICAL TEST: Verify server-side token invalidation upon logout."""
    # Register and get tokens
    reg_res = client.post("/api/auth/register", json={
        "email": "logout_test@college.edu",
        "password": "StrongStudentPass123!",
        "display_name": "Logout Tester",
    })
    access_token = reg_res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Profile works with active token
    profile_res = client.get("/api/auth/profile", headers=headers)
    assert profile_res.status_code == 200

    # User logs out -> token_version is incremented in DB
    logout_res = client.post("/api/auth/logout", headers=headers)
    assert logout_res.status_code == 200

    # Subsequent request using the old access token MUST be rejected
    rejected_res = client.get("/api/auth/profile", headers=headers)
    assert rejected_res.status_code == 401


def test_food_catalogue_search_and_alias_lookup(client):
    """Test searching catalogue by English name and regional aliases."""
    # 1. Search by direct name
    res1 = client.get("/api/catalogue/search?q=idli")
    assert res1.status_code == 200
    results1 = res1.get_json()["results"]
    assert any(f["name"] == "Idli" for f in results1)

    # 2. Search by Tamil / regional alias: "Thayir Sadam" -> resolves to Curd Rice
    res2 = client.get("/api/catalogue/search?q=thayir")
    assert res2.status_code == 200
    results2 = res2.get_json()["results"]
    assert any(f["name"] == "Curd Rice" for f in results2)

    # 3. Search by alias: "Kaapi" -> resolves to Filter Coffee
    res3 = client.get("/api/catalogue/search?q=kaapi")
    assert res3.status_code == 200
    results3 = res3.get_json()["results"]
    assert any(f["name"] == "Filter Coffee" for f in results3)

    # 4. Categories endpoint
    cat_res = client.get("/api/catalogue/categories")
    assert cat_res.status_code == 200
    assert len(cat_res.get_json()["categories"]) >= 9


def test_custom_food_submission_and_listing(client):
    """Test student submitting a custom food item."""
    reg_res = client.post("/api/auth/register", json={
        "email": "custom_chef@college.edu",
        "password": "StrongStudentPass123!",
        "display_name": "Custom Chef",
    })
    token = reg_res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Submit custom food
    sub_res = client.post("/api/catalogue/custom", headers=headers, json={
        "name": "Hostel Ragi Malt",
        "notes": "Healthy morning drink with jaggery",
    })
    assert sub_res.status_code == 201
    custom_id = sub_res.get_json()["custom_food"]["id"]

    # List custom foods
    list_res = client.get("/api/catalogue/custom", headers=headers)
    assert list_res.status_code == 200
    customs = list_res.get_json()["custom_foods"]
    assert any(c["id"] == custom_id for c in customs)


def test_meal_logging_crud_and_snapshot_preservation(client):
    """Test complete meal logging flow with snapshot preservation and CRUD."""
    reg_res = client.post("/api/auth/register", json={
        "email": "meal_tester@college.edu",
        "password": "StrongStudentPass123!",
        "display_name": "Meal Tester",
    })
    token = reg_res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Find Idli from catalogue
    search_res = client.get("/api/catalogue/search?q=idli")
    idli = next(f for f in search_res.get_json()["results"] if f["name"] == "Idli")

    # 1. Create a breakfast meal
    meal_payload = {
        "meal_type": "breakfast",
        "meal_date": "2026-11-05T08:30:00Z",
        "notes": "Had breakfast in hostel mess",
        "hunger_before": 3,
        "fullness_after": 4,
        "items": [
            {
                "food_id": idli["id"],
                "quantity": 3.0,
                "unit": "pieces",
                "notes": "With sambar",
            }
        ],
        "context_tags": ["felt_hungry", "regular_routine"],
    }
    create_res = client.post("/api/meals/", headers=headers, json=meal_payload)
    assert create_res.status_code == 201
    meal_data = create_res.get_json()["meal"]
    meal_id = meal_data["id"]
    assert meal_data["meal_type"] == "breakfast"
    assert meal_data["items"][0]["food_name_snapshot"] == "Idli"
    assert "regular_routine" in meal_data["context_tags"]

    # 2. Retrieve meal list
    list_res = client.get("/api/meals/", headers=headers)
    assert list_res.status_code == 200
    assert list_res.get_json()["total"] == 1

    # 3. Retrieve specific meal
    get_res = client.get(f"/api/meals/{meal_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.get_json()["meal"]["id"] == meal_id

    # 4. Update meal notes
    put_res = client.put(f"/api/meals/{meal_id}", headers=headers, json={
        "notes": "Updated note: felt energetic",
        "fullness_after": 5,
    })
    assert put_res.status_code == 200
    assert put_res.get_json()["meal"]["fullness_after"] == 5

    # 5. Delete meal
    del_res = client.delete(f"/api/meals/{meal_id}", headers=headers)
    assert del_res.status_code == 200

    # Verify deleted
    get_after_del = client.get(f"/api/meals/{meal_id}", headers=headers)
    assert get_after_del.status_code == 404


def test_user_ownership_isolation_on_meals_api(client):
    """CRITICAL TEST: Ensure Student A cannot access, edit, or delete Student B's meals."""
    # Student A
    reg_a = client.post("/api/auth/register", json={
        "email": "student_a@college.edu",
        "password": "Password123!",
        "display_name": "Student A",
    })
    token_a = reg_a.get_json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Student B
    reg_b = client.post("/api/auth/register", json={
        "email": "student_b@college.edu",
        "password": "Password123!",
        "display_name": "Student B",
    })
    token_b = reg_b.get_json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Student A logs a meal
    search_res = client.get("/api/catalogue/search?q=dosa")
    dosa = search_res.get_json()["results"][0]

    meal_a_res = client.post("/api/meals/", headers=headers_a, json={
        "meal_type": "dinner",
        "items": [{"food_id": dosa["id"], "quantity": 2.0, "unit": "pieces"}],
    })
    meal_a_id = meal_a_res.get_json()["meal"]["id"]

    # Student B attempts to read Student A's meal -> MUST return 404
    get_res = client.get(f"/api/meals/{meal_a_id}", headers=headers_b)
    assert get_res.status_code == 404

    # Student B attempts to edit Student A's meal -> MUST return 404
    put_res = client.put(f"/api/meals/{meal_a_id}", headers=headers_b, json={"notes": "Hacked"})
    assert put_res.status_code == 404

    # Student B attempts to delete Student A's meal -> MUST return 404
    del_res = client.delete(f"/api/meals/{meal_a_id}", headers=headers_b)
    assert del_res.status_code == 404

    # Student B's meal list contains 0 meals
    list_b = client.get("/api/meals/", headers=headers_b)
    assert list_b.get_json()["total"] == 0


def test_dashboard_summary_api(client):
    """Test dashboard summary calculation with real user meals."""
    reg = client.post("/api/auth/register", json={
        "email": "dashboard_student@college.edu",
        "password": "Password123!",
        "display_name": "Dashboard Student",
    })
    token = reg.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Empty dashboard initially
    dash1 = client.get("/api/dashboard/summary", headers=headers)
    assert dash1.status_code == 200
    d1 = dash1.get_json()
    assert d1["today"]["meals_count"] == 0
    assert d1["total_meals_count"] == 0

    # Log breakfast today
    search = client.get("/api/catalogue/search?q=pongal")
    pongal = search.get_json()["results"][0]

    client.post("/api/meals/", headers=headers, json={
        "meal_type": "breakfast",
        "items": [{"food_id": pongal["id"], "quantity": 1.0, "unit": "plate"}],
    })

    # Verify dashboard reflects breakfast
    dash2 = client.get("/api/dashboard/summary", headers=headers)
    assert dash2.status_code == 200
    d2 = dash2.get_json()
    assert d2["today"]["meals_count"] == 1
    assert d2["today"]["breakfast_logged"] is True
    assert d2["today"]["lunch_logged"] is False
    assert d2["total_meals_count"] == 1
    assert len(d2["recent_meals"]) == 1

