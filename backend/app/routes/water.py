"""GutGuard Mobile — Water Logging Blueprint.

Endpoints:
- POST /api/water        : Log a water intake entry (ml)
- GET  /api/water        : Get today's water logs for the authenticated student
- GET  /api/water/today  : Get today's total water intake summary
"""
from datetime import datetime, timezone, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import User, WaterLog, utc_now

water_bp = Blueprint("water", __name__, url_prefix="/api/water")


def _serialize_log(log: WaterLog) -> dict:
    """Serialize a WaterLog record to a JSON-safe dict."""
    return {
        "id": log.id,
        "quantity": log.quantity,
        "unit": log.unit,
        "notes": log.notes,
        "logged_at": log.logged_at.isoformat() if log.logged_at else None,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


def _get_today_window(tz_offset_min: int = 330):
    """Return (start_utc, end_utc) for the student's current local day.

    Default tz_offset_min=330 corresponds to IST (UTC+5:30).
    The Flutter client sends ?tz_offset=<minutes> for accuracy.
    """
    client_now = utc_now() + timedelta(minutes=tz_offset_min)
    client_today = client_now.date()
    start_local = datetime.combine(client_today, datetime.min.time())
    start_utc = start_local.replace(tzinfo=timezone.utc) - timedelta(minutes=tz_offset_min)
    end_utc = start_utc + timedelta(days=1)
    return start_utc, end_utc, client_today


@water_bp.route("", methods=["POST"])
@water_bp.route("/", methods=["POST"])
@jwt_required()
def log_water():
    """Log a water intake entry for the authenticated student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}

    quantity = data.get("quantity")
    if quantity is None:
        return jsonify({"error": "quantity (in ml) is required"}), 400

    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        return jsonify({"error": "quantity must be a positive number"}), 400

    if quantity <= 0:
        return jsonify({"error": "quantity must be greater than 0 ml"}), 400

    if quantity > 5000:
        return jsonify({"error": "quantity cannot exceed 5000 ml per single entry"}), 400

    unit = str(data.get("unit", "ml")).strip() or "ml"
    notes = (data.get("notes") or "").strip() or None

    # Parse logged_at or use current UTC time
    logged_at_str = data.get("logged_at")
    if logged_at_str:
        try:
            logged_at = datetime.fromisoformat(logged_at_str.replace("Z", "+00:00"))
            if logged_at.tzinfo is not None:
                logged_at = logged_at.replace(tzinfo=None) + (
                    logged_at.utcoffset() or timedelta(0)
                )
                logged_at = logged_at.replace(tzinfo=None)
        except ValueError:
            return jsonify({"error": "Invalid logged_at format. Use ISO 8601 (e.g. 2026-11-07T14:00:00Z)"}), 400
    else:
        logged_at = utc_now().replace(tzinfo=None)

    log = WaterLog(
        user_id=user.id,
        quantity=quantity,
        unit=unit,
        notes=notes,
        logged_at=logged_at,
    )
    db.session.add(log)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": f"Water intake of {quantity} {unit} logged successfully.",
        "log": _serialize_log(log),
    }), 201


@water_bp.route("", methods=["GET"])
@water_bp.route("/", methods=["GET"])
@jwt_required()
def get_water_logs():
    """Get the authenticated student's water logs for today (or a specific date)."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    tz_offset_min = request.args.get("tz_offset", type=int, default=330)
    date_str = request.args.get("date")

    if date_str:
        try:
            from datetime import date as dt_date
            client_today = datetime.strptime(date_str, "%Y-%m-%d").date()
            start_local = datetime.combine(client_today, datetime.min.time())
            start_utc = start_local.replace(tzinfo=timezone.utc) - timedelta(minutes=tz_offset_min)
            end_utc = start_utc + timedelta(days=1)
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400
    else:
        start_utc, end_utc, client_today = _get_today_window(tz_offset_min)

    logs = (
        WaterLog.query
        .filter(
            WaterLog.user_id == user.id,
            WaterLog.logged_at >= start_utc.replace(tzinfo=None),
            WaterLog.logged_at < end_utc.replace(tzinfo=None),
        )
        .order_by(WaterLog.logged_at.asc())
        .all()
    )

    total_ml = sum(log.quantity for log in logs if log.unit == "ml")

    return jsonify({
        "status": "success",
        "date": client_today.isoformat(),
        "total_ml": total_ml,
        "entry_count": len(logs),
        "logs": [_serialize_log(log) for log in logs],
    }), 200


@water_bp.route("/today", methods=["GET"])
@jwt_required()
def get_today_summary():
    """Return a quick summary of today's total water logged (ml) and target."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    tz_offset_min = request.args.get("tz_offset", type=int, default=330)
    start_utc, end_utc, client_today = _get_today_window(tz_offset_min)

    logs = (
        WaterLog.query
        .filter(
            WaterLog.user_id == user.id,
            WaterLog.logged_at >= start_utc.replace(tzinfo=None),
            WaterLog.logged_at < end_utc.replace(tzinfo=None),
        )
        .all()
    )

    total_ml = sum(log.quantity for log in logs if log.unit == "ml")

    return jsonify({
        "status": "success",
        "date": client_today.isoformat(),
        "total_ml": total_ml,
        "target_ml": 2500.0,  # Illustrative default; configurable in future profile settings
        "entry_count": len(logs),
    }), 200
