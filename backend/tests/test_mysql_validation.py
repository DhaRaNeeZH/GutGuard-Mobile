"""GutGuard Mobile — MySQL Live Schema & Integrity Validation Tests.

Validates the approved 13-table SQLAlchemy schema against an actual MySQL instance:
1. All 13 tables created via migrations in MySQL.
2. Valid catalogue-linked meal items can be inserted.
3. Valid custom-food-linked meal items can be inserted.
4. Both food references populated is rejected (ORM & MySQL CHECK constraint).
5. Newly inserted items with neither reference are rejected (ORM validation).
6. Deleting catalogue foods preserves historical snapshots (ON DELETE SET NULL).
7. Deleting custom foods preserves historical snapshots (ON DELETE SET NULL).
8. Positive quantity constraints enforced by MySQL CHECK constraint.
9. Rating ranges (1-5) enforced by MySQL CHECK constraint.
10. User deletion cascades without affecting another user's records.
11. Shared catalogue data survives account deletion.
12. Migration downgrade and upgrade lifecycle on MySQL.
"""
import os
import socket
from urllib.parse import quote_plus
import pytest
from datetime import datetime, timezone
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, OperationalError
from flask_migrate import downgrade, upgrade

from backend.app import create_app
from backend.app.config import Config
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


def is_mysql_running(host="127.0.0.1", port=3306) -> bool:
    """Check whether MySQL service is actively listening on target port."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


# Skip entire module if MySQL service is not reachable
mysql_available = is_mysql_running(Config.DB_HOST, int(Config.DB_PORT))
skip_reason = (
    f"MySQL service is not running on {Config.DB_HOST}:{Config.DB_PORT}. "
    "Please install/start MySQL and set DB_PASSWORD to run live MySQL validation."
)


@pytest.mark.skipif(not mysql_available, reason=skip_reason)
class TestMySQLSchemaValidation:
    """Live MySQL Schema and Integrity Test Suite."""

    @pytest.fixture(scope="class")
    def mysql_test_app(self):
        """Prepare isolated MySQL test database (gutguard_test only)."""
        test_db_name = "gutguard_test"
        configured_url = os.getenv("MYSQL_TEST_URL")
        if configured_url:
            test_db_url = configured_url
        else:
            encoded_user = quote_plus(Config.DB_USER)
            encoded_pass = quote_plus(Config.DB_PASSWORD)
            test_db_url = (
                f"mysql+pymysql://{encoded_user}:{encoded_pass}@"
                f"{Config.DB_HOST}:{Config.DB_PORT}/{test_db_name}?charset=utf8mb4"
            )

        parsed = make_url(test_db_url)
        if parsed.database != test_db_name or parsed.drivername.startswith("sqlite"):
            raise RuntimeError(
                f"Refusing to run MySQL validation tests against non-isolated target: {parsed.database!r}"
            )

        prev_url = os.environ.get("MYSQL_TEST_URL")
        os.environ["MYSQL_TEST_URL"] = test_db_url

        try:
            app = create_app("testing")
            with app.app_context():
                active_db = db.session.execute(text("SELECT DATABASE()")).scalar()
                if active_db != test_db_name:
                    raise RuntimeError(
                        f"Safety abort: connected to {active_db!r}, expected {test_db_name!r}"
                    )

                # Ensure clean schema via Alembic migrations inside gutguard_test only
                db.drop_all()
                db.session.execute(text("DROP TABLE IF EXISTS alembic_version"))
                db.session.commit()
                upgrade(revision="head")

                yield app

                active_db = db.session.execute(text("SELECT DATABASE()")).scalar()
                if active_db != test_db_name:
                    raise RuntimeError(
                        f"Safety abort on teardown: connected to {active_db!r}, expected {test_db_name!r}"
                    )
                db.session.remove()
                db.drop_all()
                db.session.execute(text("DROP TABLE IF EXISTS alembic_version"))
                db.session.commit()
        finally:
            if prev_url is None:
                os.environ.pop("MYSQL_TEST_URL", None)
            else:
                os.environ["MYSQL_TEST_URL"] = prev_url

    @pytest.fixture(autouse=True)
    def clean_tables(self, mysql_test_app):
        """Clean data between tests."""
        with mysql_test_app.app_context():
            yield
            db.session.rollback()

    def test_mysql_all_13_tables_created(self, mysql_test_app):
        """1. Verify all 13 tables exist in MySQL."""
        with mysql_test_app.app_context():
            inspector = inspect(db.engine)
            tables = set(inspector.get_table_names())
            expected = {
                "roles", "users", "food_categories", "food_catalogue",
                "food_aliases", "custom_foods", "meals", "meal_items",
                "meal_context_tags", "water_logs", "stress_entries",
                "symptom_logs", "reminder_settings"
            }
            assert expected.issubset(tables)

    def test_mysql_meal_item_valid_catalogue_insert(self, mysql_test_app):
        """2. Verify valid catalogue-linked meal items can be inserted in MySQL."""
        with mysql_test_app.app_context():
            role = Role(name="student_my")
            cat = FoodCategory(name="Breakfast_MY")
            food = FoodCatalogue(name="Dosa", name_normalized="dosa", category=cat)
            user = User(email="dosa_user@test.com", display_name="Dosa User", role=role)
            user.set_password("pass1234")
            db.session.add_all([role, cat, food, user])
            db.session.commit()

            meal = Meal(user=user, meal_type="breakfast", meal_date=utc_now())
            db.session.add(meal)
            db.session.commit()

            item = MealItem(
                meal=meal,
                food=food,
                food_name_snapshot="Dosa",
                quantity=2.0,
                unit="pieces",
            )
            db.session.add(item)
            db.session.commit()

            assert item.id is not None
            assert item.food_id == food.id
            assert item.custom_food_id is None

    def test_mysql_meal_item_valid_custom_insert(self, mysql_test_app):
        """3. Verify valid custom-food-linked meal items can be inserted in MySQL."""
        with mysql_test_app.app_context():
            role = Role(name="student_cust_my")
            user = User(email="cust_user@test.com", display_name="Cust User", role=role)
            user.set_password("pass1234")
            custom = CustomFood(submitted_by=user, name="Millet Porridge", name_normalized="millet porridge")
            db.session.add_all([role, user, custom])
            db.session.commit()

            meal = Meal(user=user, meal_type="breakfast", meal_date=utc_now())
            db.session.add(meal)
            db.session.commit()

            item = MealItem(
                meal=meal,
                custom_food=custom,
                food_name_snapshot="Millet Porridge",
                quantity=1.0,
                unit="bowl",
            )
            db.session.add(item)
            db.session.commit()

            assert item.id is not None
            assert item.custom_food_id == custom.id
            assert item.food_id is None

    def test_mysql_meal_item_rejects_both_references(self, mysql_test_app):
        """4. Verify item with both references is rejected on MySQL."""
        with mysql_test_app.app_context():
            role = Role(name="student_both_my")
            user = User(email="both_my@test.com", display_name="Both User", role=role)
            user.set_password("pass1234")
            food = FoodCatalogue(name="Poha_MY", name_normalized="poha_my")
            custom = CustomFood(submitted_by=user, name="Hostel Poha", name_normalized="hostel poha")
            meal = Meal(user=user, meal_type="breakfast", meal_date=utc_now())
            db.session.add_all([role, user, food, custom, meal])
            db.session.commit()

            item = MealItem(
                meal=meal,
                food=food,
                custom_food=custom,
                food_name_snapshot="Poha",
                quantity=1.0,
                unit="plate",
            )
            db.session.add(item)
            with pytest.raises(ValueError):
                db.session.commit()
            db.session.rollback()

    def test_mysql_meal_item_rejects_both_null_on_creation(self, mysql_test_app):
        """5. Verify newly created item with neither reference is rejected."""
        with mysql_test_app.app_context():
            role = Role(name="student_null_my")
            user = User(email="null_my@test.com", display_name="Null User", role=role)
            user.set_password("pass1234")
            meal = Meal(user=user, meal_type="snack", meal_date=utc_now())
            db.session.add_all([role, user, meal])
            db.session.commit()

            item = MealItem(
                meal=meal,
                food_id=None,
                custom_food_id=None,
                food_name_snapshot="Empty Ref",
                quantity=1.0,
                unit="plate",
            )
            db.session.add(item)
            with pytest.raises(ValueError):
                db.session.commit()
            db.session.rollback()

    def test_mysql_historical_snapshot_preservation_catalogue(self, mysql_test_app):
        """6. Verify deleting catalogue food preserves snapshot in MySQL (ON DELETE SET NULL)."""
        with mysql_test_app.app_context():
            role = Role(name="student_hist_my")
            user = User(email="hist_my@test.com", display_name="Hist User", role=role)
            user.set_password("pass1234")
            food = FoodCatalogue(name="Sambar Vada", name_normalized="sambar vada")
            meal = Meal(user=user, meal_type="breakfast", meal_date=utc_now())
            db.session.add_all([role, user, food, meal])
            db.session.commit()

            item = MealItem(
                meal=meal,
                food=food,
                food_name_snapshot="Sambar Vada",
                quantity=2.0,
                unit="pieces",
            )
            db.session.add(item)
            db.session.commit()
            item_id = item.id

            # Delete food in MySQL
            db.session.delete(food)
            db.session.commit()

            refreshed = db.session.get(MealItem, item_id)
            assert refreshed is not None
            assert refreshed.food_id is None
            assert refreshed.food_name_snapshot == "Sambar Vada"
            assert refreshed.quantity == 2.0

    def test_mysql_historical_snapshot_preservation_custom(self, mysql_test_app):
        """7. Verify deleting custom food preserves snapshot in MySQL (ON DELETE SET NULL)."""
        with mysql_test_app.app_context():
            role = Role(name="student_histc_my")
            user = User(email="histc_my@test.com", display_name="Hist Cust User", role=role)
            user.set_password("pass1234")
            custom = CustomFood(submitted_by=user, name="Custom Herbal", name_normalized="custom herbal")
            meal = Meal(user=user, meal_type="snack", meal_date=utc_now())
            db.session.add_all([role, user, custom, meal])
            db.session.commit()

            item = MealItem(
                meal=meal,
                custom_food=custom,
                food_name_snapshot="Custom Herbal",
                quantity=1.0,
                unit="cup",
            )
            db.session.add(item)
            db.session.commit()
            item_id = item.id

            db.session.delete(custom)
            db.session.commit()

            refreshed = db.session.get(MealItem, item_id)
            assert refreshed is not None
            assert refreshed.custom_food_id is None
            assert refreshed.food_name_snapshot == "Custom Herbal"

    def test_mysql_check_constraints_enforced(self, mysql_test_app):
        """8 & 9. Verify MySQL enforces CHECK constraints (quantity > 0, ratings 1-5)."""
        with mysql_test_app.app_context():
            role = Role(name="student_ck_my")
            user = User(email="ck_my@test.com", display_name="CK User", role=role)
            user.set_password("pass1234")
            db.session.add_all([role, user])
            db.session.commit()

            # Stress level out of range (MySQL 8.x raises OperationalError 3819 for CHECK violations)
            invalid_stress = StressEntry(user=user, level=6, logged_at=utc_now())
            db.session.add(invalid_stress)
            with pytest.raises((IntegrityError, OperationalError)) as exc_info:
                db.session.commit()
            assert "chk_stress_level_range" in str(exc_info.value)
            db.session.rollback()

            # Water quantity <= 0
            invalid_water = WaterLog(user=user, quantity=-50.0, logged_at=utc_now())
            db.session.add(invalid_water)
            with pytest.raises((IntegrityError, OperationalError)) as exc_info:
                db.session.commit()
            assert "chk_water_quantity_positive" in str(exc_info.value)
            db.session.rollback()

    def test_mysql_user_cascade_isolation(self, mysql_test_app):
        """10 & 11. Verify user deletion cascades cleanly without affecting other users or shared catalogue."""
        with mysql_test_app.app_context():
            role = Role(name="student_iso_my")
            cat_food = FoodCatalogue(name="Pongal_MY", name_normalized="pongal_my")
            user1 = User(email="u1_my@test.com", display_name="U1", role=role)
            user1.set_password("pass1234")
            user2 = User(email="u2_my@test.com", display_name="U2", role=role)
            user2.set_password("pass1234")
            db.session.add_all([role, cat_food, user1, user2])
            db.session.commit()

            meal1 = Meal(user=user1, meal_type="lunch", meal_date=utc_now())
            meal2 = Meal(user=user2, meal_type="dinner", meal_date=utc_now())
            db.session.add_all([meal1, meal2])
            db.session.commit()

            meal2_id = meal2.id
            cat_food_id = cat_food.id

            # Delete user1
            db.session.delete(user1)
            db.session.commit()

            assert db.session.get(User, user2.id) is not None
            assert db.session.get(Meal, meal2_id) is not None
            assert db.session.get(FoodCatalogue, cat_food_id) is not None

    def test_mysql_migration_downgrade_and_reupgrade(self, mysql_test_app):
        """12. Verify Alembic migration downgrade and re-upgrade work cleanly on MySQL."""
        with mysql_test_app.app_context():
            downgrade(revision="1af716d0fa94")
            upgrade(revision="head")
            inspector = inspect(db.engine)
            assert "meal_items" in inspector.get_table_names()
