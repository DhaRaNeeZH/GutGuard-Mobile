"""GutGuard Mobile — Dashboard Summary Blueprint.

Endpoint:
- GET /api/dashboard/summary : Returns real-time meal counts, today's meal status,
  and recent meal history for the authenticated student.
"""
from datetime import datetime, timezone, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import User, Meal, WaterLog, StressEntry, SymptomLog, utc_now

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


def _get_water_total(user_id: int, start_utc, end_utc) -> float:
    """Return total water logged (ml) for the student within the given UTC window."""
    logs = WaterLog.query.filter(
        WaterLog.user_id == user_id,
        WaterLog.unit == "ml",
        WaterLog.logged_at >= start_utc.replace(tzinfo=None),
        WaterLog.logged_at < end_utc.replace(tzinfo=None),
    ).all()
    return sum(log.quantity for log in logs)


def _stress_logged_today(user_id: int, start_utc, end_utc) -> bool:
    """Return True if the student logged at least one stress entry today."""
    return StressEntry.query.filter(
        StressEntry.user_id == user_id,
        StressEntry.logged_at >= start_utc.replace(tzinfo=None),
        StressEntry.logged_at < end_utc.replace(tzinfo=None),
    ).first() is not None


def _get_symptoms_today_count(user_id: int, start_utc, end_utc) -> int:
    """Return count of symptom logs recorded today for the student."""
    return SymptomLog.query.filter(
        SymptomLog.user_id == user_id,
        SymptomLog.logged_at >= start_utc.replace(tzinfo=None),
        SymptomLog.logged_at < end_utc.replace(tzinfo=None),
    ).count()


@dashboard_bp.route("/summary", methods=["GET"])
@jwt_required()
def get_dashboard_summary():
    """Retrieve personal dashboard routine data for the student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    # Optional date override for explicit day queries: ?date=YYYY-MM-DD
    target_date_str = request.args.get("date")
    tz_offset_min = request.args.get("tz_offset", type=int, default=0)

    if target_date_str:
        try:
            client_today = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        except ValueError:
            client_today = (utc_now() + timedelta(minutes=tz_offset_min)).date()
    else:
        client_now = utc_now() + timedelta(minutes=tz_offset_min)
        client_today = client_now.date()

    # Calculate window for client's target day
    start_today_local = datetime.combine(client_today, datetime.min.time()) - timedelta(minutes=tz_offset_min)
    start_today_utc = start_today_local.replace(tzinfo=timezone.utc)
    end_today_utc = start_today_utc + timedelta(days=1)

    # Fetch target day's meals
    today_meals = (
        Meal.query.filter(
            Meal.user_id == user.id,
            Meal.meal_date >= start_today_utc,
            Meal.meal_date < end_today_utc,
        )
        .order_by(Meal.meal_date.asc())
        .all()
    )

    logged_types = {m.meal_type for m in today_meals}

    # Fetch recent 5 meals across all time
    recent_meals = (
        Meal.query.filter_by(user_id=user.id)
        .order_by(Meal.meal_date.desc())
        .limit(5)
        .all()
    )

    total_meals_count = Meal.query.filter_by(user_id=user.id).count()

    today_meals_map = {
        "breakfast": {
            "logged": "breakfast" in logged_types,
            "count": sum(1 for m in today_meals if m.meal_type == "breakfast"),
            "latest_time": next((m.meal_date.isoformat() for m in reversed(today_meals) if m.meal_type == "breakfast"), None),
        },
        "lunch": {
            "logged": "lunch" in logged_types,
            "count": sum(1 for m in today_meals if m.meal_type == "lunch"),
            "latest_time": next((m.meal_date.isoformat() for m in reversed(today_meals) if m.meal_type == "lunch"), None),
        },
        "dinner": {
            "logged": "dinner" in logged_types,
            "count": sum(1 for m in today_meals if m.meal_type == "dinner"),
            "latest_time": next((m.meal_date.isoformat() for m in reversed(today_meals) if m.meal_type == "dinner"), None),
        },
        "snack": {
            "logged": "snack" in logged_types,
            "count": sum(1 for m in today_meals if m.meal_type == "snack"),
            "latest_time": next((m.meal_date.isoformat() for m in reversed(today_meals) if m.meal_type == "snack"), None),
        },
    }

    return jsonify({
        "status": "success",
        "date": client_today.isoformat(),
        "user": {
            "id": user.id,
            "display_name": user.display_name,
            "email": user.email,
            "student_id": user.student_id,
        },
        "today": {
            "date": client_today.isoformat(),
            "meals_count": len(today_meals),
            "breakfast_logged": "breakfast" in logged_types,
            "lunch_logged": "lunch" in logged_types,
            "dinner_logged": "dinner" in logged_types,
            "snack_logged": "snack" in logged_types,
        },
        "today_meals": today_meals_map,
        "recent_meals": [
            {
                "id": m.id,
                "meal_type": m.meal_type,
                "meal_time": m.meal_date.isoformat() if m.meal_date else None,
                "meal_date": m.meal_date.isoformat() if m.meal_date else None,
                "item_count": len(m.items),
                "items_count": len(m.items),
                "items_summary": ", ".join(item.food_name_snapshot for item in m.items),
                "food_names": [item.food_name_snapshot for item in m.items],
            }
            for m in recent_meals
        ],
        "total_meals_count": total_meals_count,
        "total_meals_logged": total_meals_count,
        "habit_snapshot": {
            "water_logged_ml": _get_water_total(user.id, start_today_utc, end_today_utc),
            "water_target_ml": 2500.0,
            "stress_logged_today": _stress_logged_today(user.id, start_today_utc, end_today_utc),
            "active_symptoms_count": _get_symptoms_today_count(user.id, start_today_utc, end_today_utc),
        },
    }), 200
