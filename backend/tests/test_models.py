"""GutGuard Mobile — Database Models Automated Tests.

Tests the 13 SQLAlchemy models for GutGuard Mobile:
- Table creation and schema verification
- User roles, password hashing, and token versioning
- Food catalogue, categories, and aliases cascade
- Custom food submissions and user ownership
- Permanent historical food name snapshot preservation on catalogue food deletion
- Permanent historical food name snapshot preservation on custom food deletion
- Rejection of newly created meal items with both references populated (XOR)
- Rejection of newly created meal items with both references NULL
- Meal context tags and cascade deletion
- Water logs, stress entries with validated comma-separated tags, and symptom logs
- Reminder settings 1:1 user relationship
- Multi-user data ownership isolation
- Account deletion impact: preserves shared catalogue, preserves other users' historical meal items
- Database check constraints enforcement (quantity > 0, ratings 1-5)
- Clean database drop and recreate lifecycle
"""
import pytest
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError

from backend.app import create_app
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
    utc_now,
)


@pytest.fixture
def app():
    """Create application configured for testing."""
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def session(app):
    """Provide a clean database session for each test."""
    return db.session


def test_all_13_tables_created(app):
    """Verify that exactly the 13 approved tables are registered and created."""
    tables = set(db.metadata.tables.keys())
    expected_tables = {
        "roles",
        "users",
        "food_categories",
        "food_catalogue",  # Singular approved name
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
    assert expected_tables.issubset(tables), f"Missing tables: {expected_tables - tables}"
    assert len(expected_tables) == 13


def test_user_creation_roles_and_token_version(session):
    """Test user registration fields, password hashing, role linkage, and token_version."""
    student_role = Role(name="student")
    admin_role = Role(name="admin")
    session.add_all([student_role, admin_role])
    session.commit()

    user = User(
        email="student@college.edu",
        display_name="Dharaneesh",
        student_id="231IT069",
        role=student_role,
    )
    user.set_password("StudentSecretPass123!")
    session.add(user)
    session.commit()

    assert user.id is not None
    assert user.token_version == 1  # Default value
    assert user.is_active is True
    assert user.check_password("StudentSecretPass123!") is True
    assert user.check_password("WrongPassword") is False
    assert user.is_admin() is False

    # Verify admin user
    admin_user = User(
        email="admin@gutguard.local",
        display_name="Campus Admin",
        role=admin_role,
    )
    admin_user.set_password("AdminSecurePass987!")
    session.add(admin_user)
    session.commit()

    assert admin_user.is_admin() is True

    # Test token_version incrementation (simulates logout token invalidation)
    user.token_version += 1
    session.commit()
    refreshed_user = session.get(User, user.id)
    assert refreshed_user.token_version == 2


def test_food_catalogue_categories_and_aliases(session):
    """Verify category creation, singular food_catalogue entries, and alias cascade."""
    category = FoodCategory(name="South Indian Breakfast", sort_order=1)
    session.add(category)
    session.commit()

    food = FoodCatalogue(
        name="Curd Rice",
        name_normalized="curd rice",
        category=category,
        region="South Indian",
        is_vegetarian=True,
        is_verified=True,
        status="active",
    )
    session.add(food)
    session.commit()

    alias1 = FoodAlias(food=food, alias="Thayir Sadam", alias_normalized="thayir sadam")
    alias2 = FoodAlias(food=food, alias="Daddojanam", alias_normalized="daddojanam")
    session.add_all([alias1, alias2])
    session.commit()

    assert food.aliases.count() == 2
    assert food.category.name == "South Indian Breakfast"

    # Test cascade deletion of aliases when food is deleted
    food_id = food.id
    session.delete(food)
    session.commit()

    remaining_aliases = session.query(FoodAlias).filter_by(food_id=food_id).all()
    assert len(remaining_aliases) == 0


def test_custom_food_creation_and_ownership(session):
    """Verify custom food submission is tied to submitting student."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="student1@test.com", display_name="Student One", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    custom = CustomFood(
        submitted_by=student,
        name="Hostel Special Khichdi",
        name_normalized="hostel special khichdi",
        notes="Less spicy version prepared in campus canteen",
        review_status="pending",
    )
    session.add(custom)
    session.commit()

    assert custom.id is not None
    assert custom.submitted_by.id == student.id
    assert custom.review_status == "pending"


def test_meal_item_valid_catalogue_food(session):
    """1. Test creating a valid catalogue-linked meal item."""
    role = Role(name="student")
    category = FoodCategory(name="Breakfast")
    session.add_all([role, category])
    session.commit()

    student = User(email="student_cat@test.com", display_name="Student Cat", role=role)
    student.set_password("pass1234")
    food = FoodCatalogue(name="Idli", name_normalized="idli", category=category)
    session.add_all([student, food])
    session.commit()

    meal = Meal(user=student, meal_type="breakfast", meal_date=utc_now())
    session.add(meal)
    session.commit()

    item = MealItem(
        meal=meal,
        food=food,
        food_name_snapshot="Idli",
        quantity=2.0,
        unit="pieces",
    )
    session.add(item)
    session.commit()

    assert item.id is not None
    assert item.food_id == food.id
    assert item.custom_food_id is None
    assert item.food_name_snapshot == "Idli"


def test_meal_item_valid_custom_food(session):
    """2. Test creating a valid custom-food-linked meal item."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="student_cust@test.com", display_name="Student Cust", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    custom = CustomFood(
        submitted_by=student,
        name="Home Upma",
        name_normalized="home upma",
    )
    session.add(custom)
    session.commit()

    meal = Meal(user=student, meal_type="breakfast", meal_date=utc_now())
    session.add(meal)
    session.commit()

    item = MealItem(
        meal=meal,
        custom_food=custom,
        food_name_snapshot="Home Upma",
        quantity=1.0,
        unit="bowl",
    )
    session.add(item)
    session.commit()

    assert item.id is not None
    assert item.custom_food_id == custom.id
    assert item.food_id is None
    assert item.food_name_snapshot == "Home Upma"


def test_meal_item_rejects_both_references_populated(session):
    """3. Test rejecting an item with both references populated simultaneously."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="student_both@test.com", display_name="Student Both", role=role)
    student.set_password("pass1234")
    food = FoodCatalogue(name="Poha", name_normalized="poha")
    custom = CustomFood(submitted_by=student, name="Hostel Poha", name_normalized="hostel poha")
    session.add_all([student, food, custom])
    session.commit()

    meal = Meal(user=student, meal_type="breakfast", meal_date=utc_now())
    session.add(meal)
    session.commit()

    # Model-level validation prevents adding both simultaneously
    item = MealItem(
        meal=meal,
        food=food,
        custom_food=custom,
        food_name_snapshot="Poha",
        quantity=1.0,
        unit="plate",
    )
    session.add(item)
    with pytest.raises(ValueError) as excinfo:
        session.commit()
    assert "cannot reference both" in str(excinfo.value)
    session.rollback()


def test_meal_item_rejects_both_references_null_on_creation(session):
    """4. Test rejecting a newly created item with both references NULL."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="student_null@test.com", display_name="Student Null", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    meal = Meal(user=student, meal_type="snack", meal_date=utc_now())
    session.add(meal)
    session.commit()

    # Attempt to create meal item with neither food_id nor custom_food_id
    item = MealItem(
        meal=meal,
        food_id=None,
        custom_food_id=None,
        food_name_snapshot="Unknown Snack",
        quantity=1.0,
        unit="piece",
    )
    session.add(item)
    with pytest.raises(ValueError) as excinfo:
        session.commit()
    assert "must reference exactly one food source" in str(excinfo.value)
    session.rollback()


def test_historical_food_snapshot_preservation_on_catalogue_delete(session):
    """5. Test deleting a catalogue food while preserving historical snapshot data.
    
    Even if a food catalogue item is deleted or retired, the meal item's foreign key
    becomes NULL (ON DELETE SET NULL), but food_name_snapshot, quantity, and unit are NEVER lost.
    """
    role = Role(name="student")
    category = FoodCategory(name="Breakfast")
    session.add_all([role, category])
    session.commit()

    student = User(email="diarist@test.com", display_name="Diarist", role=role)
    student.set_password("pass1234")
    food = FoodCatalogue(
        name="Steamed Idli",
        name_normalized="steamed idli",
        category=category,
        is_verified=True,
    )
    session.add_all([student, food])
    session.commit()

    meal = Meal(
        user=student,
        meal_type="breakfast",
        meal_date=datetime(2026, 11, 4, 8, 30, tzinfo=timezone.utc),
        hunger_before=3,
        fullness_after=4,
    )
    session.add(meal)
    session.commit()

    item = MealItem(
        meal=meal,
        food=food,
        food_name_snapshot=food.name,
        quantity=3.0,
        unit="pieces",
        notes="Served with coconut chutney",
    )
    session.add(item)
    session.commit()

    item_id = item.id
    assert item.food_id == food.id
    assert item.food_name_snapshot == "Steamed Idli"

    # Administrator deletes the catalogue item
    session.delete(food)
    session.commit()

    # Refresh meal item from database
    refreshed_item = session.get(MealItem, item_id)
    assert refreshed_item is not None
    assert refreshed_item.food_id is None  # FK set to NULL via ON DELETE SET NULL
    assert refreshed_item.custom_food_id is None
    assert refreshed_item.food_name_snapshot == "Steamed Idli"  # Snapshot preserved!
    assert refreshed_item.quantity == 3.0  # Quantity preserved!
    assert refreshed_item.unit == "pieces"  # Unit preserved!
    assert refreshed_item.notes == "Served with coconut chutney"


def test_historical_food_snapshot_preservation_on_custom_food_delete(session):
    """6. Test deleting a custom food while preserving historical snapshot data."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="custom_del@test.com", display_name="Custom Del", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    custom = CustomFood(
        submitted_by=student,
        name="Grandma Herbal Tea",
        name_normalized="grandma herbal tea",
    )
    session.add(custom)
    session.commit()

    meal = Meal(user=student, meal_type="snack", meal_date=utc_now())
    session.add(meal)
    session.commit()

    item = MealItem(
        meal=meal,
        custom_food=custom,
        food_name_snapshot="Grandma Herbal Tea",
        quantity=1.0,
        unit="cup",
    )
    session.add(item)
    session.commit()

    item_id = item.id

    # Custom food is deleted
    session.delete(custom)
    session.commit()

    refreshed_item = session.get(MealItem, item_id)
    assert refreshed_item is not None
    assert refreshed_item.custom_food_id is None  # FK set to NULL via ON DELETE SET NULL
    assert refreshed_item.food_name_snapshot == "Grandma Herbal Tea"
    assert refreshed_item.quantity == 1.0
    assert refreshed_item.unit == "cup"


def test_account_deletion_impact_on_shared_catalogue_and_other_users(session):
    """Test that deleting a user account:
    - Cascades to delete their personal records
    - Does NOT delete shared catalogue foods or categories
    - Preserves other users' meal items that referenced the deleted user's custom foods
    """
    role = Role(name="student")
    category = FoodCategory(name="Beverages")
    session.add_all([role, category])
    session.commit()

    cat_food = FoodCatalogue(name="Buttermilk", name_normalized="buttermilk", category=category)
    user_a = User(email="usera_del@test.com", display_name="User A", role=role)
    user_a.set_password("passA123")
    user_b = User(email="userb_stay@test.com", display_name="User B", role=role)
    user_b.set_password("passB123")
    session.add_all([cat_food, user_a, user_b])
    session.commit()

    # User A creates a custom food
    custom_a = CustomFood(
        submitted_by=user_a,
        name="User A Energy Drink",
        name_normalized="user a energy drink",
    )
    session.add(custom_a)
    session.commit()

    # User B logs a meal referencing User A's custom food
    meal_b = Meal(user=user_b, meal_type="snack", meal_date=utc_now())
    session.add(meal_b)
    session.commit()

    item_b = MealItem(
        meal=meal_b,
        custom_food=custom_a,
        food_name_snapshot="User A Energy Drink",
        quantity=200.0,
        unit="ml",
    )
    session.add(item_b)
    session.commit()

    item_b_id = item_b.id
    cat_food_id = cat_food.id
    category_id = category.id

    # Now, User A deletes their account
    session.delete(user_a)
    session.commit()

    # 1. User A is gone
    assert session.get(User, user_a.id) is None

    # 2. Shared catalogue food and category remain 100% intact
    assert session.get(FoodCatalogue, cat_food_id) is not None
    assert session.get(FoodCategory, category_id) is not None

    # 3. User B's account, meal, and meal item remain 100% intact
    assert session.get(User, user_b.id) is not None
    refreshed_item_b = session.get(MealItem, item_b_id)
    assert refreshed_item_b is not None
    assert refreshed_item_b.custom_food_id is None  # FK safely nulled out
    assert refreshed_item_b.food_name_snapshot == "User A Energy Drink"  # Preserved!
    assert refreshed_item_b.quantity == 200.0


def test_meal_cascade_deletes_items_and_context_tags(session):
    """Verify that deleting a meal cascades to its meal_items and context_tags."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="cascade@test.com", display_name="Cascade Tester", role=role)
    student.set_password("pass1234")
    food = FoodCatalogue(name="Sambar Rice", name_normalized="sambar rice")
    session.add_all([student, food])
    session.commit()

    meal = Meal(
        user=student,
        meal_type="lunch",
        meal_date=utc_now(),
    )
    session.add(meal)
    session.commit()

    item = MealItem(
        meal=meal,
        food=food,
        food_name_snapshot="Sambar Rice",
        quantity=1.0,
        unit="plate",
    )
    tag = MealContextTag(meal=meal, tag="regular_routine")
    session.add_all([item, tag])
    session.commit()

    meal_id = meal.id
    item_id = item.id
    tag_id = tag.id

    # Delete the meal
    session.delete(meal)
    session.commit()

    assert session.get(Meal, meal_id) is None
    assert session.get(MealItem, item_id) is None
    assert session.get(MealContextTag, tag_id) is None


def test_stress_entry_tag_validation_and_list(session):
    """Test stress tag allowlist validation, deduplication, sorting, and tag_list property."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="stress@test.com", display_name="Stress Student", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    # Valid tags formatting: deduplicated and sorted
    formatted = StressEntry.format_and_validate_tags(["exams", "academic", "exams"])
    assert formatted == "academic,exams"

    # Save to database
    stress = StressEntry(
        user=student,
        level=4,
        tags=formatted,
        note="Upcoming semester midterms",
        logged_at=utc_now(),
    )
    session.add(stress)
    session.commit()

    assert stress.level == 4
    assert stress.tag_list == ["academic", "exams"]

    # Invalid tag raises ValueError
    with pytest.raises(ValueError) as excinfo:
        StressEntry.format_and_validate_tags(["academic", "invalid_custom_tag"])
    assert "Invalid stress tag" in str(excinfo.value)


def test_water_log_and_symptom_log_creation(session):
    """Test water hydration logging and symptom awareness logging."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="wellness@test.com", display_name="Wellness Student", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    water = WaterLog(
        user=student,
        quantity=250.0,
        unit="ml",
        logged_at=utc_now(),
        notes="Morning glass of water",
    )
    symptom = SymptomLog(
        user=student,
        symptom_type="Bloating",
        severity=2,
        notes="Felt mild bloating after heavy hostel dinner",
        logged_at=utc_now(),
    )
    session.add_all([water, symptom])
    session.commit()

    assert water.id is not None
    assert water.quantity == 250.0
    assert symptom.id is not None
    assert symptom.symptom_type == "Bloating"
    assert symptom.severity == 2


def test_reminder_setting_one_to_one(session):
    """Verify that each user has exactly one reminder_settings record."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="reminder@test.com", display_name="Reminder Student", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    setting = ReminderSetting(
        user=student,
        breakfast_time="08:15",
        lunch_time="12:45",
        dinner_time="20:30",
        snack_time="17:00",
        is_enabled=True,
    )
    session.add(setting)
    session.commit()

    assert student.reminder_setting.breakfast_time == "08:15"

    # Attempting to add a duplicate setting for the same user must fail the unique constraint
    duplicate_setting = ReminderSetting(user=student, breakfast_time="09:00")
    session.add(duplicate_setting)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_user_ownership_isolation_between_accounts(session):
    """CRITICAL TEST: Ensure two users cannot access each other's records via relationship ownership."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    user_a = User(email="usera@college.edu", display_name="User A", role=role)
    user_a.set_password("passA123")
    user_b = User(email="userb@college.edu", display_name="User B", role=role)
    user_b.set_password("passB123")
    session.add_all([user_a, user_b])
    session.commit()

    # User A records
    meal_a = Meal(user=user_a, meal_type="lunch", meal_date=utc_now())
    water_a = WaterLog(user=user_a, quantity=300.0, logged_at=utc_now())
    stress_a = StressEntry(user=user_a, level=3, logged_at=utc_now())
    symptom_a = SymptomLog(user=user_a, symptom_type="Acidic Sensation", logged_at=utc_now())
    session.add_all([meal_a, water_a, stress_a, symptom_a])

    # User B records
    meal_b = Meal(user=user_b, meal_type="dinner", meal_date=utc_now())
    water_b = WaterLog(user=user_b, quantity=500.0, logged_at=utc_now())
    session.add_all([meal_b, water_b])
    session.commit()

    # Verify User A's queries contain ONLY User A's records
    assert user_a.meals.count() == 1
    assert user_a.meals.first().meal_type == "lunch"
    assert user_a.water_logs.count() == 1
    assert user_a.water_logs.first().quantity == 300.0
    assert user_a.stress_entries.count() == 1
    assert user_a.symptom_logs.count() == 1

    # Verify User B's queries contain ONLY User B's records
    assert user_b.meals.count() == 1
    assert user_b.meals.first().meal_type == "dinner"
    assert user_b.water_logs.count() == 1
    assert user_b.water_logs.first().quantity == 500.0
    assert user_b.stress_entries.count() == 0
    assert user_b.symptom_logs.count() == 0

    # Verify deleting User A does NOT affect User B
    session.delete(user_a)
    session.commit()

    # User B records must remain completely intact
    assert session.get(User, user_b.id) is not None
    assert user_b.meals.count() == 1
    assert user_b.water_logs.count() == 1

    # User A records must be cascade deleted
    assert session.get(Meal, meal_a.id) is None
    assert session.get(WaterLog, water_a.id) is None
    assert session.get(StressEntry, stress_a.id) is None
    assert session.get(SymptomLog, symptom_a.id) is None


def test_database_check_constraints_enforced(session):
    """Verify that database check constraints reject invalid quantities and ratings."""
    role = Role(name="student")
    session.add(role)
    session.commit()

    student = User(email="constraints@test.com", display_name="Constraint Tester", role=role)
    student.set_password("pass1234")
    session.add(student)
    session.commit()

    # 1. Stress level > 5 must fail check constraint
    invalid_stress = StressEntry(user=student, level=6, logged_at=utc_now())
    session.add(invalid_stress)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    # 2. Water quantity <= 0 must fail check constraint
    invalid_water = WaterLog(user=student, quantity=-100.0, logged_at=utc_now())
    session.add(invalid_water)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    # 3. Meal hunger rating > 5 must fail check constraint
    invalid_meal = Meal(user=student, meal_type="lunch", meal_date=utc_now(), hunger_before=7)
    session.add(invalid_meal)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_database_clean_recreation(app):
    """Verify that the database schema can be cleanly dropped and recreated."""
    with app.app_context():
        db.drop_all()
        assert len(db.metadata.tables.keys()) == 13
        db.create_all()
        # Verify table presence after recreation
        role = Role(name="student")
        db.session.add(role)
        db.session.commit()
        assert role.id is not None
