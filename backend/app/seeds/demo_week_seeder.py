"""GutGuard Mobile — Development Demo Week Seeder.

Dev-only manual script (NEVER run at application startup).
Creates/resets a separate demo student account (demo@gutguard.test) with
7 realistic days of meals, water, stress, and symptoms using IST -> UTC
timestamps.

Usage (from project root D:\\Projects\\GutGuard-Mobile):
    .\\backend\\.venv\\Scripts\\python.exe -m backend.app.seeds.demo_week_seeder
"""
from datetime import datetime, time, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from ..extensions import db
from ..models import (
    CustomFood,
    FoodCatalogue,
    Meal,
    MealContextTag,
    MealItem,
    ReminderSetting,
    Role,
    StressEntry,
    SymptomLog,
    User,
    WaterLog,
    utc_now,
)

DEMO_EMAIL = "demo@gutguard.test"
DEMO_PASSWORD = "DemoPass123!"
DEMO_DISPLAY_NAME = "Demo Student"
DEMO_STUDENT_ID = "DEMO001"
IST_OFFSET_MINUTES = 330  # UTC+05:30


def _ist_to_utc_naive(local_date, hour: int, minute: int) -> datetime:
    """Convert an IST wall-clock date + time to naive UTC datetime."""
    local_dt = datetime.combine(local_date, time(hour, minute))
    return local_dt - timedelta(minutes=IST_OFFSET_MINUTES)


def _get_or_create_demo_user() -> User:
    """Fetch demo user or create it with student role and default reminders."""
    user = User.query.filter_by(email=DEMO_EMAIL).first()
    if user is None:
        student_role = Role.query.filter_by(name="student").first()
        if not student_role:
            student_role = Role(name="student")
            db.session.add(student_role)
            db.session.flush()

        user = User(
            email=DEMO_EMAIL,
            display_name=DEMO_DISPLAY_NAME,
            student_id=DEMO_STUDENT_ID,
            role=student_role,
            token_version=1,
            is_active=True,
        )
        user.set_password(DEMO_PASSWORD)
        db.session.add(user)
        db.session.flush()

    if not user.reminder_setting:
        db.session.add(
            ReminderSetting(
                user_id=user.id,
                breakfast_time="08:00",
                lunch_time="13:00",
                dinner_time="20:00",
                snack_time="17:00",
                is_enabled=True,
            )
        )
        db.session.flush()

    return user


def _clear_demo_user_data(demo_user_id: int) -> None:
    """Delete only the demo user's personal logs without touching any other user."""
    demo_meals = Meal.query.filter_by(user_id=demo_user_id).all()
    for meal in demo_meals:
        db.session.delete(meal)

    WaterLog.query.filter_by(user_id=demo_user_id).delete(synchronize_session=False)
    StressEntry.query.filter_by(user_id=demo_user_id).delete(synchronize_session=False)
    SymptomLog.query.filter_by(user_id=demo_user_id).delete(synchronize_session=False)
    CustomFood.query.filter_by(submitted_by_id=demo_user_id).delete(synchronize_session=False)
    db.session.flush()


def _resolve_food(preferred_name: str, fallback_food: Optional[FoodCatalogue]) -> Tuple[Optional[int], str]:
    """Find a catalogue food by normalized name, falling back gracefully."""
    food = FoodCatalogue.query.filter_by(name_normalized=preferred_name.lower()).first()
    if food:
        return food.id, food.name
    if fallback_food:
        return fallback_food.id, fallback_food.name
    return None, preferred_name


def seed_demo_week() -> Dict[str, int]:
    """Idempotently populate 7 days of IST-aligned data for demo@gutguard.test."""
    demo_user = _get_or_create_demo_user()
    _clear_demo_user_data(demo_user.id)

    fallback_food = FoodCatalogue.query.first()
    now_ist_date = (utc_now().replace(tzinfo=None) + timedelta(minutes=IST_OFFSET_MINUTES)).date()
    # Day 0 = 6 days ago ... Day 6 = today (IST)
    days = [now_ist_date - timedelta(days=6 - i) for i in range(7)]

    # Meals schedule: (day_index, meal_type, ist_hour, ist_min, food_name, qty, unit, tags)
    meal_plan: List[Tuple[int, str, int, int, str, float, str, List[str]]] = [
        # Breakfast on 4 days (days 0, 2, 4, 6)
        (0, "breakfast", 8, 15, "Idli", 3.0, "piece", ["regular_routine"]),
        (2, "breakfast", 8, 35, "Masala Dosa", 1.0, "piece", ["regular_routine"]),
        (4, "breakfast", 8, 50, "Ven Pongal", 1.0, "bowl", ["regular_routine"]),
        (6, "breakfast", 8, 20, "Idli", 2.0, "piece", ["regular_routine"]),
        # Lunch on 5 days (days 0, 1, 3, 4, 5)
        (0, "lunch", 13, 10, "Sambar Rice", 1.0, "plate", ["dining_hall_mess"]),
        (1, "lunch", 13, 25, "Curd Rice", 1.0, "bowl", ["rushed_eating"]),
        (3, "lunch", 13, 15, "Steamed Rice", 1.0, "plate", ["dining_hall_mess"]),
        (4, "lunch", 13, 40, "Lemon Rice", 1.0, "plate", ["regular_routine"]),
        (5, "lunch", 13, 5, "Sambar Rice", 1.0, "plate", ["rushed_eating"]),
        # Dinner on 6 days, including 3 late dinners (hour >= 21 on days 1, 3, 5)
        (0, "dinner", 20, 0, "Chapati", 2.0, "piece", ["regular_routine"]),
        (1, "dinner", 21, 35, "Parotta", 2.0, "piece", ["late_night_eating", "spicy_food"]),
        (2, "dinner", 19, 45, "Dosa", 2.0, "piece", ["regular_routine"]),
        (3, "dinner", 22, 10, "Chicken Biryani", 1.0, "plate", ["late_night_eating", "spicy_food"]),
        (4, "dinner", 20, 15, "Chapati", 2.0, "piece", ["regular_routine"]),
        (5, "dinner", 21, 50, "Masala Dosa", 1.0, "piece", ["late_night_eating"]),
        # Snacks on 3 days (days 1, 2, 6)
        (1, "snack", 17, 20, "Samosa", 2.0, "piece", ["ate_while_studying"]),
        (2, "snack", 17, 5, "Filter Coffee", 1.0, "cup", ["caffeine_with_meal"]),
        (6, "snack", 16, 45, "Banana", 1.0, "piece", ["felt_hungry"]),
    ]

    meals_created = 0
    for day_idx, mtype, hh, mm, food_name, qty, unit, tags in meal_plan:
        food_id, snapshot = _resolve_food(food_name, fallback_food)
        if food_id is None:
            # Ensure MealItem always has a catalogue reference if DB has no seeded foods
            continue
        meal = Meal(
            user_id=demo_user.id,
            meal_type=mtype,
            meal_date=_ist_to_utc_naive(days[day_idx], hh, mm),
            hunger_before=3,
            fullness_after=4,
        )
        db.session.add(meal)
        db.session.flush()
        db.session.add(
            MealItem(
                meal_id=meal.id,
                food_id=food_id,
                food_name_snapshot=snapshot,
                quantity=qty,
                unit=unit,
            )
        )
        for tag in tags:
            db.session.add(MealContextTag(meal_id=meal.id, tag=tag))
        meals_created += 1

    # Water logs: daily totals between 900 ml and 2600 ml
    water_plan: Dict[int, List[Tuple[int, int, float]]] = {
        0: [(9, 0, 600.0), (13, 30, 700.0), (19, 0, 500.0)],        # 1800 ml
        1: [(10, 0, 500.0), (16, 30, 600.0)],                         # 1100 ml
        2: [(8, 45, 750.0), (12, 30, 850.0), (18, 0, 1000.0)],        # 2600 ml
        3: [(11, 0, 450.0), (18, 15, 450.0)],                         # 900 ml
        4: [(8, 30, 750.0), (14, 0, 900.0), (20, 30, 850.0)],         # 2500 ml
        5: [(10, 30, 600.0), (17, 45, 600.0)],                        # 1200 ml
        6: [(9, 15, 750.0), (13, 0, 750.0), (17, 0, 700.0)],          # 2200 ml
    }
    water_created = 0
    for day_idx, entries in water_plan.items():
        for hh, mm, qty in entries:
            db.session.add(
                WaterLog(
                    user_id=demo_user.id,
                    quantity=qty,
                    unit="ml",
                    logged_at=_ist_to_utc_naive(days[day_idx], hh, mm),
                )
            )
            water_created += 1

    # Stress entries: levels 2 to 5 across 5 days
    stress_plan: List[Tuple[int, int, int, int, str, str]] = [
        (0, 18, 0, 2, "academic", "Normal lecture day"),
        (1, 19, 30, 4, "exams,workload", "Lab deadline pressure"),
        (3, 21, 0, 5, "exams,sleep", "Late study before quiz"),
        (4, 17, 30, 3, "workload", "Project review prep"),
        (5, 20, 15, 4, "academic", "Assignment submission evening"),
    ]
    for day_idx, hh, mm, level, tags, note in stress_plan:
        db.session.add(
            StressEntry(
                user_id=demo_user.id,
                level=level,
                tags=tags,
                note=note,
                logged_at=_ist_to_utc_naive(days[day_idx], hh, mm),
            )
        )

    # Symptom logs on 3 days (days 1, 3, 5)
    symptom_plan: List[Tuple[int, int, int, str, int, str]] = [
        (1, 22, 30, "acidity", 3, "Mild acidity late evening"),
        (3, 23, 0, "bloating", 4, "Bloating after late dinner"),
        (5, 22, 15, "heartburn", 3, "Noticeable heartburn before bed"),
    ]
    for day_idx, hh, mm, stype, sev, notes in symptom_plan:
        db.session.add(
            SymptomLog(
                user_id=demo_user.id,
                symptom_type=stype,
                severity=sev,
                notes=notes,
                logged_at=_ist_to_utc_naive(days[day_idx], hh, mm),
            )
        )

    db.session.commit()
    return {
        "meals": meals_created,
        "water_logs": water_created,
        "stress_entries": len(stress_plan),
        "symptom_logs": len(symptom_plan),
    }


if __name__ == "__main__":
    from backend.app import create_app

    app = create_app()
    with app.app_context():
        counts = seed_demo_week()
        print(f"[GutGuard Demo Seeder] Seeded {DEMO_EMAIL}: {counts}")
