"""GutGuard Mobile — Nutrient Variety Feature Tests.

Verifies:
1. FoodCatalogue nutrient_tags validation (allowed values, dedupe, max 3, reject invalid)
2. Catalogue search and meal item serialization return nutrient_tags list (custom food -> [])
3. GET /api/insights/weekly nutrients aggregation: days_with, meals_with, top_foods (max 3), label thresholds
4. Timezone boundary handling (tz_offset grouping)
5. Empty week & < 3 days_with_meals -> not_enough_data
6. Multi-user data isolation
7. Custom foods counted in items_total and items_untagged with empty tags
8. Non-diagnostic, calm wording check on all observations/labels (no forbidden words)
"""
from datetime import datetime, timezone
import re
import pytest

from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import (
    CustomFood,
    FoodCatalogue,
    FoodCategory,
    Meal,
    MealItem,
    Role,
)


FORBIDDEN_WORDS = (
    "low",
    "deficient",
    "lack",
    "should",
    "need more",
    "cause",
    "skipped",
)


@pytest.fixture
def nv_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        db.session.add(Role(name="student"))
        cat = FoodCategory(name="Test Cat", sort_order=1)
        db.session.add(cat)
        db.session.flush()

        foods = [
            FoodCatalogue(name="Sambar", name_normalized="sambar", category_id=cat.id, is_vegetarian=True, nutrient_tags="protein,iron,fibre"),
            FoodCatalogue(name="Curd Rice", name_normalized="curd rice", category_id=cat.id, is_vegetarian=True, nutrient_tags="protein,calcium"),
            FoodCatalogue(name="Boiled Egg", name_normalized="boiled egg", category_id=cat.id, is_vegetarian=False, nutrient_tags="protein"),
            FoodCatalogue(name="Guava", name_normalized="guava", category_id=cat.id, is_vegetarian=True, nutrient_tags="fibre,vitamin_c"),
            FoodCatalogue(name="Steamed Rice", name_normalized="steamed rice", category_id=cat.id, is_vegetarian=True, nutrient_tags=None),
            FoodCatalogue(name="Dal Tadka", name_normalized="dal tadka", category_id=cat.id, is_vegetarian=True, nutrient_tags="protein,iron,fibre"),
            FoodCatalogue(name="Plain Milk", name_normalized="plain milk", category_id=cat.id, is_vegetarian=True, nutrient_tags="protein,calcium"),
        ]
        db.session.add_all(foods)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(nv_app):
    return nv_app.test_client()


def _register_and_headers(client, email: str, student_id: str) -> tuple[dict, int]:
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


def _assert_no_forbidden_words(texts):
    for text in texts:
        lower = text.lower()
        for word in FORBIDDEN_WORDS:
            pattern = r"\b" + re.escape(word) + r"\b"
            assert re.search(pattern, lower) is None, f"Forbidden word {word!r} in {text!r}"


def test_model_nutrient_tags_validation(nv_app):
    with nv_app.app_context():
        f = FoodCatalogue(name="Valid", name_normalized="valid", nutrient_tags="Protein, fibre ,protein")
        assert f.nutrient_tags == "protein,fibre"
        assert f.get_nutrient_tags_list() == ["protein", "fibre"]

        with pytest.raises(ValueError):
            FoodCatalogue(name="BadTag", name_normalized="badtag", nutrient_tags="protein,zinc")

        with pytest.raises(ValueError):
            FoodCatalogue(
                name="TooMany",
                name_normalized="toomany",
                nutrient_tags="protein,calcium,iron,fibre",
            )


def test_catalogue_and_meals_return_nutrient_tags(client, nv_app):
    headers, user_id = _register_and_headers(client, "nv1@test.com", "NV001")

    # Search catalogue
    res = client.get("/api/catalogue/search?q=sambar")
    assert res.status_code == 200
    items = res.get_json()["results"]
    assert len(items) == 1
    assert items[0]["nutrient_tags"] == ["protein", "iron", "fibre"]

    # Untitled food -> empty list
    res_plain = client.get("/api/catalogue/search?q=steamed%20rice")
    assert res_plain.status_code == 200
    assert res_plain.get_json()["results"][0]["nutrient_tags"] == []

    # Create custom food -> empty list
    res_custom = client.post("/api/catalogue/custom", headers=headers, json={"name": "Hostel Maggi Special"})
    assert res_custom.status_code == 201
    custom_id = res_custom.get_json()["custom_food"]["id"]
    assert res_custom.get_json()["custom_food"]["nutrient_tags"] == []

    # Create meal with catalogue food + custom food
    with nv_app.app_context():
        sambar = FoodCatalogue.query.filter_by(name_normalized="sambar").first()
        sambar_id = sambar.id

    res_meal = client.post(
        "/api/meals/",
        headers=headers,
        json={
            "meal_type": "lunch",
            "meal_date": "2026-12-20T07:00:00Z",
            "items": [
                {"food_id": sambar_id, "quantity": 1, "unit": "bowl"},
                {"custom_food_id": custom_id, "quantity": 1, "unit": "plate"},
            ],
        },
    )
    assert res_meal.status_code == 201
    meal_items = res_meal.get_json()["meal"]["items"]
    by_name = {i["food_name_snapshot"]: i["nutrient_tags"] for i in meal_items}
    assert by_name["Sambar"] == ["protein", "iron", "fibre"]
    assert by_name["Hostel Maggi Special"] == []


def test_empty_week_returns_not_enough_data(client):
    headers, _ = _register_and_headers(client, "nv_empty@test.com", "NV002")
    res = client.get("/api/insights/weekly?date=2026-12-25&tz_offset=330", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    n = data["nutrients"]
    assert n["days_with_meals"] == 0
    assert n["items_total"] == 0
    assert n["items_untagged"] == 0
    for key in ("protein", "calcium", "iron", "fibre", "vitamin_c"):
        entry = n["by_nutrient"][key]
        assert entry["days_with"] == 0
        assert entry["meals_with"] == 0
        assert entry["top_foods"] == []
        assert entry["label"] == "not_enough_data"

    _assert_no_forbidden_words([o["text"] for o in data["observations"]])


def test_nutrient_counts_labels_custom_untagged_and_isolation(client, nv_app):
    headers_a, user_a_id = _register_and_headers(client, "nva@test.com", "NV003")
    headers_b, user_b_id = _register_and_headers(client, "nvb@test.com", "NV004")

    with nv_app.app_context():
        sambar = FoodCatalogue.query.filter_by(name_normalized="sambar").first()
        curd_rice = FoodCatalogue.query.filter_by(name_normalized="curd rice").first()
        egg = FoodCatalogue.query.filter_by(name_normalized="boiled egg").first()
        dal = FoodCatalogue.query.filter_by(name_normalized="dal tadka").first()
        guava = FoodCatalogue.query.filter_by(name_normalized="guava").first()
        rice = FoodCatalogue.query.filter_by(name_normalized="steamed rice").first()
        custom = CustomFood(submitted_by_id=user_a_id, name="Mystery Roll", name_normalized="mystery roll")
        db.session.add(custom)
        db.session.flush()

        # User A: 5 distinct meal days (2026-12-19 .. 2026-12-23) in UTC
        # protein on all 5 days -> "often"
        # iron on 3 days (sambar/dal) -> "sometimes"
        # calcium on 1 day (curd rice) -> "rarely"
        # fibre on 3 days -> "sometimes"
        # vitamin_c on 1 day (guava) -> "rarely"
        def add_meal(uid, dt, mtype, specs):
            m = Meal(user_id=uid, meal_type=mtype, meal_date=dt)
            db.session.add(m)
            db.session.flush()
            for food_obj, custom_obj in specs:
                db.session.add(
                    MealItem(
                        meal_id=m.id,
                        food_id=food_obj.id if food_obj else None,
                        custom_food_id=custom_obj.id if custom_obj else None,
                        food_name_snapshot=(food_obj.name if food_obj else custom_obj.name),
                        quantity=1.0,
                        unit="serving",
                    )
                )

        add_meal(user_a_id, datetime(2026, 12, 19, 8, 0), "breakfast", [(egg, None), (rice, None)])
        add_meal(user_a_id, datetime(2026, 12, 20, 12, 0), "lunch", [(sambar, None), (rice, None), (None, custom)])
        add_meal(user_a_id, datetime(2026, 12, 21, 13, 0), "lunch", [(dal, None), (sambar, None)])
        add_meal(user_a_id, datetime(2026, 12, 22, 12, 0), "lunch", [(curd_rice, None)])
        add_meal(user_a_id, datetime(2026, 12, 23, 12, 0), "lunch", [(sambar, None), (guava, None)])

        # User B: Guava & Milk every day (must NOT leak into User A)
        add_meal(user_b_id, datetime(2026, 12, 20, 10, 0), "snack", [(guava, None)])
        add_meal(user_b_id, datetime(2026, 12, 21, 10, 0), "snack", [(guava, None)])
        db.session.commit()

    res = client.get("/api/insights/weekly?date=2026-12-25&tz_offset=0", headers=headers_a)
    assert res.status_code == 200
    data = res.get_json()
    n = data["nutrients"]

    assert n["days_with_meals"] == 5
    assert n["items_total"] == 10
    assert n["items_untagged"] == 3  # 2x Steamed Rice + 1x Custom Mystery Roll

    bn = n["by_nutrient"]
    assert bn["protein"]["days_with"] == 5
    assert bn["protein"]["label"] == "often"
    assert len(bn["protein"]["top_foods"]) <= 3
    assert bn["protein"]["top_foods"][0] == "Sambar"

    assert bn["iron"]["days_with"] == 3
    assert bn["iron"]["label"] == "sometimes"

    assert bn["calcium"]["days_with"] == 1
    assert bn["calcium"]["label"] == "rarely"

    assert bn["fibre"]["days_with"] == 3
    assert bn["fibre"]["label"] == "sometimes"

    assert bn["vitamin_c"]["days_with"] == 1
    assert bn["vitamin_c"]["label"] == "rarely"
    assert bn["vitamin_c"]["top_foods"] == ["Guava"]

    # Check 3 neutral nutrient observations present
    nu_obs = [o for o in data["observations"] if o["id"].startswith("NU-")]
    assert len(nu_obs) == 3

    _assert_no_forbidden_words([o["text"] for o in data["observations"]])
    _assert_no_forbidden_words([bn[k]["label"] for k in bn])


def test_timezone_boundary_groups_nutrient_day_correctly(client, nv_app):
    headers, user_id = _register_and_headers(client, "nv_tz@test.com", "NV005")
    with nv_app.app_context():
        guava = FoodCatalogue.query.filter_by(name_normalized="guava").first()
        # 2026-12-20 19:00 UTC == 2026-12-21 00:30 IST (+330 min)
        m = Meal(user_id=user_id, meal_type="dinner", meal_date=datetime(2026, 12, 20, 19, 0))
        db.session.add(m)
        db.session.flush()
        db.session.add(
            MealItem(
                meal_id=m.id,
                food_id=guava.id,
                food_name_snapshot=guava.name,
                quantity=1.0,
                unit="serving",
            )
        )
        db.session.commit()

    # Window ending 2026-12-20 in UTC includes it
    res_utc = client.get("/api/insights/weekly?date=2026-12-20&tz_offset=0", headers=headers)
    assert res_utc.status_code == 200
    assert res_utc.get_json()["nutrients"]["by_nutrient"]["vitamin_c"]["days_with"] == 1

    # Window ending 2026-12-20 in IST (+330) does NOT include 2026-12-21 00:30 IST
    res_ist = client.get("/api/insights/weekly?date=2026-12-20&tz_offset=330", headers=headers)
    assert res_ist.status_code == 200
    assert res_ist.get_json()["nutrients"]["by_nutrient"]["vitamin_c"]["days_with"] == 0
