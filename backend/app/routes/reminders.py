"""GutGuard Mobile — Reminder Settings Blueprint.

Endpoints:
- GET /api/reminders  : Get the authenticated student's reminder preferences
- PUT /api/reminders  : Update reminder preferences (creates defaults if none exist)
"""
import re
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import User, ReminderSetting, utc_now

reminders_bp = Blueprint("reminders", __name__, url_prefix="/api/reminders")

TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def _validate_time(value: str, field_name: str):
    """Return None if valid HH:MM, or an error string."""
    if not value or not isinstance(value, str):
        return f"{field_name} must be a string in HH:MM format"
    value = value.strip()
    if not TIME_RE.match(value):
        return f"{field_name} must be in HH:MM format (e.g. '08:30')"
    hh, mm = int(value[:2]), int(value[3:])
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return f"{field_name} has an invalid time value: '{value}'"
    return None


def _serialize_settings(settings: ReminderSetting) -> dict:
    """Serialize a ReminderSetting record to a JSON-safe dict."""
    return {
        "breakfast_time": settings.breakfast_time,
        "lunch_time": settings.lunch_time,
        "dinner_time": settings.dinner_time,
        "snack_time": settings.snack_time,
        "is_enabled": settings.is_enabled,
        "updated_at": settings.updated_at.isoformat() if settings.updated_at else None,
    }


def _get_or_create_settings(user: User) -> ReminderSetting:
    """Return existing ReminderSetting for user, or create defaults."""
    settings = user.reminder_setting
    if settings is None:
        settings = ReminderSetting(
            user_id=user.id,
            breakfast_time="08:00",
            lunch_time="13:00",
            dinner_time="20:00",
            snack_time="17:00",
            is_enabled=True,
        )
        db.session.add(settings)
        db.session.commit()
    return settings


@reminders_bp.route("", methods=["GET"])
@reminders_bp.route("/", methods=["GET"])
@jwt_required()
def get_reminders():
    """Get the authenticated student's reminder preferences."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    settings = _get_or_create_settings(user)

    return jsonify({
        "status": "success",
        "reminders": _serialize_settings(settings),
    }), 200


@reminders_bp.route("", methods=["PUT"])
@reminders_bp.route("/", methods=["PUT"])
@jwt_required()
def update_reminders():
    """Update the authenticated student's meal reminder preferences."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}
    settings = _get_or_create_settings(user)

    # Validate and apply each time field if provided
    time_fields = {
        "breakfast_time": "Breakfast time",
        "lunch_time": "Lunch time",
        "dinner_time": "Dinner time",
        "snack_time": "Snack time",
    }
    for field, label in time_fields.items():
        if field in data:
            error = _validate_time(str(data[field]), label)
            if error:
                return jsonify({"error": error}), 400
            setattr(settings, field, str(data[field]).strip())

    if "is_enabled" in data:
        is_enabled = data["is_enabled"]
        if not isinstance(is_enabled, bool):
            return jsonify({"error": "is_enabled must be true or false"}), 400
        settings.is_enabled = is_enabled

    settings.updated_at = utc_now().replace(tzinfo=None)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Reminder preferences updated successfully.",
        "reminders": _serialize_settings(settings),
    }), 200
