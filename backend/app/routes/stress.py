"""GutGuard Mobile — Stress Journal Blueprint.

Privacy: Strictly personal student diary. No admin access to individual entries.

Endpoints:
- POST /api/stress      : Log a stress entry (level 1-5, optional tags and note)
- GET  /api/stress      : List stress entries (paginated, most recent first)
- GET  /api/stress/<id> : Get a single stress entry
- DELETE /api/stress/<id>: Delete a personal stress entry
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import User, StressEntry, utc_now

stress_bp = Blueprint("stress", __name__, url_prefix="/api/stress")


def _serialize_entry(entry: StressEntry) -> dict:
    """Serialize a StressEntry record to a JSON-safe dict."""
    return {
        "id": entry.id,
        "level": entry.level,
        "tags": entry.tag_list,
        "note": entry.note,
        "meal_id": entry.meal_id,
        "logged_at": entry.logged_at.isoformat() if entry.logged_at else None,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }


@stress_bp.route("", methods=["POST"])
@stress_bp.route("/", methods=["POST"])
@jwt_required()
def log_stress():
    """Log a stress level entry for the authenticated student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}

    # Validate level
    level = data.get("level")
    if level is None:
        return jsonify({"error": "level (1–5) is required"}), 400
    try:
        level = int(level)
    except (TypeError, ValueError):
        return jsonify({"error": "level must be an integer between 1 and 5"}), 400
    if not (1 <= level <= 5):
        return jsonify({"error": "level must be between 1 (Very Low) and 5 (Very High)"}), 400

    # Validate tags
    tags_input = data.get("tags") or []
    if isinstance(tags_input, str):
        tags_input = [t.strip() for t in tags_input.split(",") if t.strip()]
    try:
        tags_str = StressEntry.format_and_validate_tags(tags_input)
    except ValueError as e:
        return jsonify({"error": str(e), "allowed_tags": sorted(StressEntry.ALLOWED_TAGS)}), 400

    note = (data.get("note") or "").strip() or None
    meal_id = data.get("meal_id") or None

    # Parse logged_at or default to now
    logged_at_str = data.get("logged_at")
    if logged_at_str:
        try:
            logged_at = datetime.fromisoformat(logged_at_str.replace("Z", "+00:00"))
            logged_at = logged_at.replace(tzinfo=None)
        except ValueError:
            return jsonify({"error": "Invalid logged_at format. Use ISO 8601"}), 400
    else:
        logged_at = utc_now().replace(tzinfo=None)

    entry = StressEntry(
        user_id=user.id,
        level=level,
        tags=tags_str,
        note=note,
        meal_id=meal_id,
        logged_at=logged_at,
    )
    db.session.add(entry)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Stress entry logged successfully.",
        "entry": _serialize_entry(entry),
    }), 201


@stress_bp.route("", methods=["GET"])
@stress_bp.route("/", methods=["GET"])
@jwt_required()
def list_stress_entries():
    """List the authenticated student's stress entries, most recent first."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    page = request.args.get("page", type=int, default=1)
    per_page = min(request.args.get("per_page", type=int, default=20), 50)
    date_str = request.args.get("date")

    query = StressEntry.query.filter_by(user_id=user.id)

    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            day_start = datetime.combine(target_date, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            query = query.filter(
                StressEntry.logged_at >= day_start,
                StressEntry.logged_at < day_end,
            )
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    query = query.order_by(StressEntry.logged_at.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "status": "success",
        "entries": [_serialize_entry(e) for e in paginated.items],
        "total": paginated.total,
        "page": page,
        "per_page": per_page,
        "has_next": paginated.has_next,
        "allowed_tags": sorted(StressEntry.ALLOWED_TAGS),
    }), 200


@stress_bp.route("/<int:entry_id>", methods=["GET"])
@jwt_required()
def get_stress_entry(entry_id: int):
    """Get a single stress entry by ID (private to owner)."""
    identity = get_jwt_identity()
    entry = db.session.get(StressEntry, entry_id)
    if not entry or entry.user_id != int(identity):
        return jsonify({"error": "Stress entry not found"}), 404
    return jsonify({"status": "success", "entry": _serialize_entry(entry)}), 200


@stress_bp.route("/<int:entry_id>", methods=["PUT"])
@jwt_required()
def update_stress_entry(entry_id: int):
    """Update a personal stress entry (private to owner)."""
    identity = get_jwt_identity()
    entry = db.session.get(StressEntry, entry_id)
    if not entry or entry.user_id != int(identity):
        return jsonify({"error": "Stress entry not found"}), 404

    data = request.get_json() or {}

    if "level" in data:
        level = data.get("level")
        try:
            level = int(level)
            if not (1 <= level <= 5):
                return jsonify({"error": "level must be between 1 and 5"}), 400
            entry.level = level
        except (TypeError, ValueError):
            return jsonify({"error": "level must be an integer between 1 and 5"}), 400

    if "tags" in data:
        tags_input = data.get("tags") or []
        if isinstance(tags_input, str):
            tags_input = [t.strip() for t in tags_input.split(",") if t.strip()]
        try:
            entry.tags = StressEntry.format_and_validate_tags(tags_input)
        except ValueError as e:
            return jsonify({"error": str(e), "allowed_tags": sorted(StressEntry.ALLOWED_TAGS)}), 400

    if "note" in data:
        entry.note = (data.get("note") or "").strip() or None

    if "logged_at" in data:
        logged_at_str = data.get("logged_at")
        if logged_at_str:
            try:
                logged_at = datetime.fromisoformat(logged_at_str.replace("Z", "+00:00"))
                entry.logged_at = logged_at.replace(tzinfo=None)
            except ValueError:
                return jsonify({"error": "Invalid logged_at format. Use ISO 8601"}), 400

    db.session.commit()
    return jsonify({
        "status": "success",
        "message": "Stress entry updated successfully.",
        "entry": _serialize_entry(entry),
    }), 200


@stress_bp.route("/<int:entry_id>", methods=["DELETE"])
@jwt_required()
def delete_stress_entry(entry_id: int):
    """Delete a personal stress entry (private to owner)."""
    identity = get_jwt_identity()
    entry = db.session.get(StressEntry, entry_id)
    if not entry or entry.user_id != int(identity):
        return jsonify({"error": "Stress entry not found"}), 404
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"status": "success", "message": "Stress entry deleted."}), 200
