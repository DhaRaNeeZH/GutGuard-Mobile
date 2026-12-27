"""GutGuard Mobile — Symptom Journal Blueprint.

Supportive routine awareness only. Strictly non-diagnostic.
Privacy: Strictly personal student diary. No admin access.

Endpoints:
- POST   /api/symptoms      : Log a digestive discomfort entry
- GET    /api/symptoms      : List symptom logs (paginated, most recent first)
- GET    /api/symptoms/<id> : Get a single symptom log
- DELETE /api/symptoms/<id> : Delete a personal symptom log
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import User, SymptomLog, utc_now

symptoms_bp = Blueprint("symptoms", __name__, url_prefix="/api/symptoms")

# Approved symptom types — beginner-friendly, non-clinical wording
ALLOWED_SYMPTOM_TYPES = {
    "bloating",
    "nausea",
    "stomach_pain",
    "acidity",
    "heartburn",
    "loss_of_appetite",
    "indigestion",
    "constipation",
    "diarrhea",
    "fatigue",
    "other",
}


def _serialize_log(log: SymptomLog) -> dict:
    """Serialize a SymptomLog record to a JSON-safe dict."""
    return {
        "id": log.id,
        "symptom_type": log.symptom_type,
        "severity": log.severity,
        "notes": log.notes,
        "logged_at": log.logged_at.isoformat() if log.logged_at else None,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


@symptoms_bp.route("", methods=["POST"])
@symptoms_bp.route("/", methods=["POST"])
@jwt_required()
def log_symptom():
    """Log a digestive discomfort awareness entry for the authenticated student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}

    # Validate symptom_type
    symptom_type = (data.get("symptom_type") or "").strip().lower().replace(" ", "_")
    if not symptom_type:
        return jsonify({
            "error": "symptom_type is required",
            "allowed_types": sorted(ALLOWED_SYMPTOM_TYPES),
        }), 400
    if symptom_type not in ALLOWED_SYMPTOM_TYPES:
        return jsonify({
            "error": f"Invalid symptom_type '{symptom_type}'.",
            "allowed_types": sorted(ALLOWED_SYMPTOM_TYPES),
        }), 400

    # Optional severity (1–5)
    severity = data.get("severity")
    if severity is not None:
        try:
            severity = int(severity)
        except (TypeError, ValueError):
            return jsonify({"error": "severity must be an integer between 1 and 5"}), 400
        if not (1 <= severity <= 5):
            return jsonify({"error": "severity must be between 1 (Mild) and 5 (Severe)"}), 400

    notes = (data.get("notes") or "").strip() or None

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

    log = SymptomLog(
        user_id=user.id,
        symptom_type=symptom_type,
        severity=severity,
        notes=notes,
        logged_at=logged_at,
    )
    db.session.add(log)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Symptom entry logged. This is a personal awareness record, not a diagnosis.",
        "log": _serialize_log(log),
    }), 201


@symptoms_bp.route("", methods=["GET"])
@symptoms_bp.route("/", methods=["GET"])
@jwt_required()
def list_symptom_logs():
    """List the authenticated student's symptom logs, most recent first."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    page = request.args.get("page", type=int, default=1)
    per_page = min(request.args.get("per_page", type=int, default=20), 50)
    date_str = request.args.get("date")
    symptom_filter = request.args.get("symptom_type")

    query = SymptomLog.query.filter_by(user_id=user.id)

    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            day_start = datetime.combine(target_date, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            query = query.filter(
                SymptomLog.logged_at >= day_start,
                SymptomLog.logged_at < day_end,
            )
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    if symptom_filter:
        query = query.filter(SymptomLog.symptom_type == symptom_filter.strip().lower())

    query = query.order_by(SymptomLog.logged_at.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "status": "success",
        "logs": [_serialize_log(log) for log in paginated.items],
        "total": paginated.total,
        "page": page,
        "per_page": per_page,
        "has_next": paginated.has_next,
        "allowed_types": sorted(ALLOWED_SYMPTOM_TYPES),
        "disclaimer": "These records are personal awareness entries, not medical diagnoses.",
    }), 200


@symptoms_bp.route("/<int:log_id>", methods=["GET"])
@jwt_required()
def get_symptom_log(log_id: int):
    """Get a single symptom log by ID (private to owner)."""
    identity = get_jwt_identity()
    log = db.session.get(SymptomLog, log_id)
    if not log or log.user_id != int(identity):
        return jsonify({"error": "Symptom log not found"}), 404
    return jsonify({"status": "success", "log": _serialize_log(log)}), 200


@symptoms_bp.route("/<int:log_id>", methods=["PUT"])
@jwt_required()
def update_symptom_log(log_id: int):
    """Update a personal symptom log (private to owner)."""
    identity = get_jwt_identity()
    log = db.session.get(SymptomLog, log_id)
    if not log or log.user_id != int(identity):
        return jsonify({"error": "Symptom log not found"}), 404

    data = request.get_json() or {}

    if "symptom_type" in data:
        st = (data.get("symptom_type") or "").strip().lower().replace(" ", "_")
        if st not in ALLOWED_SYMPTOM_TYPES:
            return jsonify({
                "error": f"Invalid symptom_type '{st}'.",
                "allowed_types": sorted(ALLOWED_SYMPTOM_TYPES),
            }), 400
        log.symptom_type = st

    if "severity" in data:
        sev = data.get("severity")
        if sev is not None:
            try:
                sev = int(sev)
                if not (1 <= sev <= 5):
                    return jsonify({"error": "severity must be between 1 and 5"}), 400
                log.severity = sev
            except (TypeError, ValueError):
                return jsonify({"error": "severity must be an integer between 1 and 5"}), 400
        else:
            log.severity = None

    if "notes" in data:
        log.notes = (data.get("notes") or "").strip() or None

    if "logged_at" in data:
        logged_at_str = data.get("logged_at")
        if logged_at_str:
            try:
                logged_at = datetime.fromisoformat(logged_at_str.replace("Z", "+00:00"))
                log.logged_at = logged_at.replace(tzinfo=None)
            except ValueError:
                return jsonify({"error": "Invalid logged_at format. Use ISO 8601"}), 400

    db.session.commit()
    return jsonify({
        "status": "success",
        "message": "Symptom entry updated.",
        "log": _serialize_log(log),
    }), 200


@symptoms_bp.route("/<int:log_id>", methods=["DELETE"])
@jwt_required()
def delete_symptom_log(log_id: int):
    """Delete a personal symptom log (private to owner)."""
    identity = get_jwt_identity()
    log = db.session.get(SymptomLog, log_id)
    if not log or log.user_id != int(identity):
        return jsonify({"error": "Symptom log not found"}), 404
    db.session.delete(log)
    db.session.commit()
    return jsonify({"status": "success", "message": "Symptom log deleted."}), 200
