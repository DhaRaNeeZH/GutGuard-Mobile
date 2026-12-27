"""GutGuard Mobile — Weekly Insights Endpoint Tests.

Verifies GET /api/insights/weekly using in-memory SQLite:
1. Normal week aggregations (meals, median times, water, stress, symptoms, patterns, doctor_nudge)
2. Empty week (zeros and friendly 'not enough data yet' observation)
3. Timezone boundary handling (tz_offset grouping and late_meal hour >= 21 cutoff)
4. Multi-user data isolation (another user's data never leaks)
5. Non-diagnostic / non-causal wording guardrails (no 'cause', 'because', 'skipped')
"""
from datetime import datetime, timezone
import pytest

from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import (
    FoodCategory,
    FoodCatalogue,
    Meal,
    MealItem,
    Role,
    StressEntry,
    SymptomLog,
    User,
    WaterLog,
)


@pytest.fixture
def insights_app():
    """Create isolated in-memory test app."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        db.session.add(Role(name="student"))
        cat = FoodCategory(name="Test Category", sort_order=1)
        db.session.add(cat)
        db.session.flush()
        db.session.add(
            FoodCatalogue(
                name="Idli",
                name_normalized="idli",
                category_id=cat.id,
                is_vegetarian=True,
            )
        )
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(insights_app):
    return insights_app.test_client()


def _register_and_get_headers(client, email: str, student_id: str) -> tuple[dict, int]:
    res = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "display_name": "Student",
            "student_id": student_id,
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


def _assert_clean_wording(data: dict):
    forbidden = ("cause", "caused", "because", "skipped")
    texts = [obs["text"] for obs in data.get("observations", [])]
    if data.get("doctor_nudge", {}).get("reason"):
        texts.append(data["doctor_nudge"]["reason"])
    if data.get("disclaimer"):
        texts.append(data["disclaimer"])

    for text in texts:
        lowered = text.lower()
        for word in forbidden:
            assert word not in lowered, f"Forbidden word '{word}' found in: {text}"


def test_weekly_insights_empty_week(client):
    """Empty week returns zeros and a friendly 'not enough data yet' observation."""
    headers, _ = _register_and_get_headers(client, "empty@college.edu", "S001")
    res = client.get("/api/insights/weekly?date=2026-12-03&tz_offset=0", headers=headers)
    assert res.status_code == 200
    data = res.get_json()

    assert data["meals"]["breakfast"] == {"days_logged": 0, "typical_time": None}
    assert data["meals"]["lunch"] == {"days_logged": 0, "typical_time": None}
    assert data["meals"]["dinner"] == {"days_logged": 0, "typical_time": None}
    assert data["meals"]["snack"] == {"days_logged": 0, "typical_time": None}
    assert data["meals"]["late_meals_count"] == 0

    assert data["water"] == {
        "days_logged": 0,
        "avg_ml_on_logged_days": 0.0,
        "days_at_or_above_reference": 0,
    }
    assert data["stress"] == {
        "entries": 0,
        "days_logged": 0,
        "avg_level": 0.0,
        "high_level_days": 0,
    }
    assert data["symptoms"] == {
        "days_with_symptoms": 0,
        "entries": 0,
        "by_type": {},
        "max_severity": 0,
    }
    assert data["patterns"] == []
    assert data["doctor_nudge"] == {"show": False, "reason": None}
    assert any("not enough data yet" in o["text"].lower() for o in data["observations"])
    assert "not a medical device" in data["disclaimer"].lower()
    _assert_clean_wording(data)


def test_weekly_insights_normal_week(client, insights_app):
    """Normal week accurately aggregates meals, water, stress, symptoms, patterns, and nudge."""
    headers, user_id = _register_and_get_headers(client, "normal@college.edu", "S002")

    with insights_app.app_context():
        food = FoodCatalogue.query.first()
        # 3 breakfasts on Dec 1, 2, 3 at 08:00, 08:30, 09:00 UTC -> median 08:30
        for dt in [
            datetime(2026, 12, 1, 8, 0),
            datetime(2026, 12, 2, 8, 30),
            datetime(2026, 12, 3, 9, 0),
        ]:
            m = Meal(user_id=user_id, meal_type="breakfast", meal_date=dt)
            db.session.add(m)
            db.session.flush()
            db.session.add(MealItem(meal_id=m.id, food_id=food.id, food_name_snapshot=food.name, quantity=2, unit="piece"))

        # 2 late dinners on Nov 29 (21:30) and Dec 1 (22:15)
        for dt in [datetime(2026, 11, 29, 21, 30), datetime(2026, 12, 1, 22, 15)]:
            m = Meal(user_id=user_id, meal_type="dinner", meal_date=dt)
            db.session.add(m)
            db.session.flush()
            db.session.add(MealItem(meal_id=m.id, food_id=food.id, food_name_snapshot=food.name, quantity=1, unit="plate"))

        # Outside 7-day window (Nov 26 is before Nov 27..Dec 3) -> must be excluded
        old_meal = Meal(user_id=user_id, meal_type="lunch", meal_date=datetime(2026, 11, 26, 13, 0))
        db.session.add(old_meal)

        # Water: Nov 29 = 1000 ml, Dec 1 = 1500 + 1200 = 2700 ml -> 2 days logged, avg 1850.0, 1 day >= 2500
        db.session.add(WaterLog(user_id=user_id, quantity=1000, unit="ml", logged_at=datetime(2026, 11, 29, 10, 0)))
        db.session.add(WaterLog(user_id=user_id, quantity=1500, unit="ml", logged_at=datetime(2026, 12, 1, 11, 0)))
        db.session.add(WaterLog(user_id=user_id, quantity=1200, unit="ml", logged_at=datetime(2026, 12, 1, 16, 0)))

        # Stress: Nov 29 level 4, Dec 1 level 2 & level 5 -> 3 entries, 2 days, avg 3.7, 2 high_level_days
        db.session.add(StressEntry(user_id=user_id, level=4, logged_at=datetime(2026, 11, 29, 18, 0)))
        db.session.add(StressEntry(user_id=user_id, level=2, logged_at=datetime(2026, 12, 1, 12, 0)))
        db.session.add(StressEntry(user_id=user_id, level=5, logged_at=datetime(2026, 12, 1, 20, 0)))

        # Symptoms on 3 days: Nov 29 (bloating, sev 3), Dec 1 (acidity, sev 4), Dec 3 (bloating, sev 2)
        db.session.add(SymptomLog(user_id=user_id, symptom_type="bloating", severity=3, logged_at=datetime(2026, 11, 29, 22, 0)))
        db.session.add(SymptomLog(user_id=user_id, symptom_type="acidity", severity=4, logged_at=datetime(2026, 12, 1, 23, 0)))
        db.session.add(SymptomLog(user_id=user_id, symptom_type="bloating", severity=2, logged_at=datetime(2026, 12, 3, 14, 0)))
        db.session.commit()

    res = client.get("/api/insights/weekly?date=2026-12-03&tz_offset=0", headers=headers)
    assert res.status_code == 200
    data = res.get_json()

    assert data["meals"]["breakfast"] == {"days_logged": 3, "typical_time": "08:30"}
    assert data["meals"]["lunch"] == {"days_logged": 0, "typical_time": None}
    assert data["meals"]["dinner"]["days_logged"] == 2
    assert data["meals"]["late_meals_count"] == 2

    assert data["water"] == {
        "days_logged": 2,
        "avg_ml_on_logged_days": 1850.0,
        "days_at_or_above_reference": 1,
    }
    assert data["stress"] == {
        "entries": 3,
        "days_logged": 2,
        "avg_level": 3.7,
        "high_level_days": 2,
    }
    assert data["symptoms"] == {
        "days_with_symptoms": 3,
        "entries": 3,
        "by_type": {"bloating": 2, "acidity": 1},
        "max_severity": 4,
    }
    assert data["doctor_nudge"]["show"] is True
    assert "3 of the last 7 days" in data["doctor_nudge"]["reason"]

    # Check same-day factors for each symptom day
    patterns_by_date = {p["date"]: p["same_day_factors"] for p in data["patterns"]}
    assert set(patterns_by_date["2026-11-29"]) == {
        "late_meal",
        "high_stress",
        "water_below_1500",
        "breakfast_not_logged",
    }
    assert set(patterns_by_date["2026-12-01"]) == {"late_meal", "high_stress"}
    assert set(patterns_by_date["2026-12-03"]) == {"water_below_1500"}

    _assert_clean_wording(data)


def test_weekly_insights_timezone_boundary(client, insights_app):
    """Records near UTC midnight and 21:00 local cutoff respect tz_offset (IST +330)."""
    headers, user_id = _register_and_get_headers(client, "tz@college.edu", "S003")

    with insights_app.app_context():
        # 2026-12-02 19:00 UTC + 5h30m = 2026-12-03 00:30 IST (falls on Dec 3, not Dec 2)
        db.session.add(WaterLog(user_id=user_id, quantity=500, unit="ml", logged_at=datetime(2026, 12, 2, 19, 0)))
        # 2026-12-02 15:30 UTC + 5h30m = 2026-12-02 21:00 IST (counts as late meal)
        db.session.add(Meal(user_id=user_id, meal_type="dinner", meal_date=datetime(2026, 12, 2, 15, 30)))
        # 2026-12-02 15:29 UTC + 5h30m = 2026-12-02 20:59 IST (NOT late meal)
        db.session.add(Meal(user_id=user_id, meal_type="dinner", meal_date=datetime(2026, 12, 2, 15, 29)))
        db.session.commit()

    # Querying only Dec 2 as end_date would exclude Dec 3 00:30 IST; querying Dec 3 includes it
    res_dec2 = client.get("/api/insights/weekly?date=2026-12-02&tz_offset=330", headers=headers)
    assert res_dec2.status_code == 200
    d2 = res_dec2.get_json()
    assert d2["water"]["days_logged"] == 0
    assert d2["meals"]["late_meals_count"] == 1
    assert d2["meals"]["dinner"]["days_logged"] == 1

    res_dec3 = client.get("/api/insights/weekly?date=2026-12-03&tz_offset=330", headers=headers)
    assert res_dec3.status_code == 200
    d3 = res_dec3.get_json()
    assert d3["water"]["days_logged"] == 1
    assert d3["water"]["avg_ml_on_logged_days"] == 500.0
    _assert_clean_wording(d3)


def test_weekly_insights_user_isolation(client, insights_app):
    """Another user's meals, water, stress, and symptoms never leak into current user's insights."""
    headers_a, _ = _register_and_get_headers(client, "usera@college.edu", "SA01")
    _, user_b_id = _register_and_get_headers(client, "userb@college.edu", "SB01")

    with insights_app.app_context():
        db.session.add(Meal(user_id=user_b_id, meal_type="dinner", meal_date=datetime(2026, 12, 3, 22, 0)))
        db.session.add(WaterLog(user_id=user_b_id, quantity=2600, unit="ml", logged_at=datetime(2026, 12, 3, 12, 0)))
        db.session.add(StressEntry(user_id=user_b_id, level=5, logged_at=datetime(2026, 12, 3, 15, 0)))
        db.session.add(SymptomLog(user_id=user_b_id, symptom_type="acidity", severity=5, logged_at=datetime(2026, 12, 3, 20, 0)))
        db.session.commit()

    res = client.get("/api/insights/weekly?date=2026-12-03&tz_offset=0", headers=headers_a)
    assert res.status_code == 200
    data = res.get_json()
    assert data["meals"]["late_meals_count"] == 0
    assert data["water"]["days_logged"] == 0
    assert data["stress"]["entries"] == 0
    assert data["symptoms"]["entries"] == 0
    assert data["patterns"] == []
    _assert_clean_wording(data)


def test_weekly_insights_requires_auth(client):
    """Unauthenticated requests are rejected with 401."""
    res = client.get("/api/insights/weekly")
    assert res.status_code == 401
