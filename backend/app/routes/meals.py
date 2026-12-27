"""GutGuard Mobile — Meal Logging Blueprint.

Endpoints:
- POST   /api/meals/     : Log a new meal/snack with constituent items and context tags
- GET    /api/meals/     : List authenticated student's logged meals (with date/type filtering)
- GET    /api/meals/<id> : Get details of a specific meal
- PUT    /api/meals/<id> : Update a specific meal
- DELETE /api/meals/<id> : Delete a specific meal

Security: Strict ownership isolation on every endpoint (user_id == current_user.id).
"""
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import (
    User,
    Meal,
    MealItem,
    MealContextTag,
    FoodCatalogue,
    CustomFood,
    utc_now,
)

meals_bp = Blueprint("meals", __name__, url_prefix="/api/meals")

VALID_MEAL_TYPES = {"breakfast", "lunch", "dinner", "snack"}


@meals_bp.route("", methods=["POST"])
@meals_bp.route("/", methods=["POST"])
@jwt_required()
def create_meal():
    """Create a new meal or snack log with items and optional context reflection tags."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}

    meal_type = (data.get("meal_type") or "").strip().lower()
    if meal_type not in VALID_MEAL_TYPES:
        return jsonify({
            "error": f"Invalid meal_type '{meal_type}'. Allowed: {sorted(VALID_MEAL_TYPES)}"
        }), 400

    # Parse meal_date (stored in UTC). Accepts meal_date or meal_time
    meal_date_raw = data.get("meal_date") or data.get("meal_time")
    if meal_date_raw:
        try:
            meal_date = datetime.fromisoformat(meal_date_raw.replace("Z", "+00:00"))
            if meal_date.tzinfo is None:
                meal_date = meal_date.replace(tzinfo=timezone.utc)
        except ValueError:
            return jsonify({"error": "Invalid meal_date ISO format. Expected YYYY-MM-DDTHH:MM:SSZ"}), 400
    else:
        meal_date = utc_now()

    if meal_date > utc_now() + timedelta(minutes=5):
        return jsonify({"error": "Meal time cannot be in the future"}), 400

    # Validate ratings (1 to 5 if provided)
    hunger_before = data.get("hunger_before")
    if hunger_before is not None:
        try:
            hunger_before = int(hunger_before)
            if not (1 <= hunger_before <= 5):
                return jsonify({"error": "hunger_before must be an integer between 1 and 5"}), 400
        except ValueError:
            return jsonify({"error": "hunger_before must be an integer"}), 400

    fullness_after = data.get("fullness_after")
    if fullness_after is not None:
        try:
            fullness_after = int(fullness_after)
            if not (1 <= fullness_after <= 5):
                return jsonify({"error": "fullness_after must be an integer between 1 and 5"}), 400
        except ValueError:
            return jsonify({"error": "fullness_after must be an integer"}), 400

    # Validate items
    items_data = data.get("items")
    if not items_data or not isinstance(items_data, list):
        return jsonify({"error": "At least one food item must be included in the meal"}), 400

    notes = data.get("notes")

    # Create Meal record
    meal = Meal(
        user_id=user.id,
        meal_type=meal_type,
        meal_date=meal_date,
        notes=notes,
        hunger_before=hunger_before,
        fullness_after=fullness_after,
    )
    db.session.add(meal)
    db.session.flush()

    # Process constituent food items
    for idx, item_dict in enumerate(items_data):
        food_id = item_dict.get("food_id")
        custom_food_id = item_dict.get("custom_food_id")
        snapshot = item_dict.get("food_name_snapshot")

        # Resolve snapshot and validity
        if food_id:
            catalogue_item = db.session.get(FoodCatalogue, food_id)
            if not catalogue_item:
                db.session.rollback()
                return jsonify({"error": f"Catalogue food with id {food_id} not found"}), 404
            snapshot = snapshot or catalogue_item.name
            custom_food_id = None  # Ensure mutual exclusion
        elif custom_food_id:
            custom_item = db.session.get(CustomFood, custom_food_id)
            if not custom_item:
                db.session.rollback()
                return jsonify({"error": f"Custom food with id {custom_food_id} not found"}), 404
            snapshot = snapshot or custom_item.name
            food_id = None
        else:
            db.session.rollback()
            return jsonify({
                "error": f"Item #{idx+1} must reference either food_id (catalogue) or custom_food_id (custom)"
            }), 400

        try:
            qty = float(item_dict.get("quantity", 1.0))
            if qty <= 0:
                db.session.rollback()
                return jsonify({"error": f"Quantity for item #{idx+1} must be greater than 0"}), 400
        except (ValueError, TypeError):
            db.session.rollback()
            return jsonify({"error": f"Invalid quantity for item #{idx+1}"}), 400

        unit = (item_dict.get("unit") or "serving").strip()
        item_notes = item_dict.get("notes")

        meal_item = MealItem(
            meal_id=meal.id,
            food_id=food_id,
            custom_food_id=custom_food_id,
            food_name_snapshot=snapshot,
            quantity=qty,
            unit=unit,
            notes=item_notes,
        )
        db.session.add(meal_item)

    # Process optional context tags
    context_tags_data = data.get("context_tags") or []
    if isinstance(context_tags_data, list):
        for tag_str in context_tags_data:
            tag_raw = str(tag_str).strip()
            cleaned_tag = tag_raw.lower()
            if cleaned_tag in MealContextTag.ALLOWED_TAGS or tag_raw in MealContextTag.ALLOWED_TAGS:
                tag_record = MealContextTag(meal_id=meal.id, tag=tag_raw)
                db.session.add(tag_record)

    db.session.commit()
    return jsonify({
        "message": "Meal logged successfully",
        "meal": _serialize_meal(meal),
    }), 201


@meals_bp.route("", methods=["GET"])
@meals_bp.route("/", methods=["GET"])
@jwt_required()
def list_meals():
    """List authenticated student's meals with optional date or type filtering.
    
    Query params:
    - date: YYYY-MM-DD (filters meals logged on that date in UTC)
    - meal_type: breakfast, lunch, dinner, snack
    - limit: default 50
    """
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    query = Meal.query.filter_by(user_id=user.id)

    date_str = request.args.get("date")
    if date_str:
        try:
            # Parse start and end of that date
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            start_dt = datetime.combine(target_date, datetime.min.time(), tzinfo=timezone.utc)
            end_dt = datetime.combine(target_date, datetime.max.time(), tzinfo=timezone.utc)
            query = query.filter(Meal.meal_date >= start_dt, Meal.meal_date <= end_dt)
        except ValueError:
            return jsonify({"error": "Invalid date format. Expected YYYY-MM-DD"}), 400

    meal_type = request.args.get("meal_type")
    if meal_type:
        query = query.filter_by(meal_type=meal_type.strip().lower())

    limit = min(int(request.args.get("limit", 50)), 100)
    meals = query.order_by(Meal.meal_date.desc()).limit(limit).all()

    return jsonify({
        "meals": [_serialize_meal(m) for m in meals],
        "total": len(meals),
    }), 200


@meals_bp.route("/<int:meal_id>", methods=["GET"])
@jwt_required()
def get_meal(meal_id: int):
    """Retrieve a single meal by ID. Enforces strict user ownership."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    meal = db.session.get(Meal, meal_id)
    if not meal or meal.user_id != user.id:
        return jsonify({"error": "Meal record not found"}), 404

    return jsonify({"meal": _serialize_meal(meal)}), 200


@meals_bp.route("/<int:meal_id>", methods=["PUT"])
@jwt_required()
def update_meal(meal_id: int):
    """Update an existing meal record. Enforces strict user ownership."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    meal = db.session.get(Meal, meal_id)
    if not meal or meal.user_id != user.id:
        return jsonify({"error": "Meal record not found"}), 404

    data = request.get_json() or {}

    if "meal_type" in data:
        meal_type = str(data["meal_type"]).strip().lower()
        if meal_type not in VALID_MEAL_TYPES:
            return jsonify({"error": f"Invalid meal_type. Allowed: {sorted(VALID_MEAL_TYPES)}"}), 400
        meal.meal_type = meal_type

    if "meal_date" in data or "meal_time" in data:
        raw_date = data.get("meal_date") or data.get("meal_time")
        if raw_date:
            try:
                md = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                if md.tzinfo is None:
                    md = md.replace(tzinfo=timezone.utc)
                meal.meal_date = md
            except ValueError:
                return jsonify({"error": "Invalid meal_date ISO format"}), 400

    if "notes" in data:
        meal.notes = data["notes"]

    if "hunger_before" in data:
        h = data["hunger_before"]
        if h is not None and not (1 <= int(h) <= 5):
            return jsonify({"error": "hunger_before must be 1 to 5"}), 400
        meal.hunger_before = h

    if "fullness_after" in data:
        f = data["fullness_after"]
        if f is not None and not (1 <= int(f) <= 5):
            return jsonify({"error": "fullness_after must be 1 to 5"}), 400
        meal.fullness_after = f

    db.session.commit()
    return jsonify({
        "message": "Meal updated successfully",
        "meal": _serialize_meal(meal),
    }), 200


@meals_bp.route("/<int:meal_id>", methods=["DELETE"])
@jwt_required()
def delete_meal(meal_id: int):
    """Delete a meal record. Constituent items and context tags are cascade deleted."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    meal = db.session.get(Meal, meal_id)
    if not meal or meal.user_id != user.id:
        return jsonify({"error": "Meal record not found"}), 404

    db.session.delete(meal)
    db.session.commit()

    return jsonify({"message": "Meal record deleted successfully", "id": meal_id}), 200


def _serialize_meal(meal: Meal) -> dict:
    """Helper to serialize a Meal object and its constituent items and tags."""
    return {
        "id": meal.id,
        "user_id": meal.user_id,
        "meal_type": meal.meal_type,
        "meal_date": meal.meal_date.isoformat() if meal.meal_date else None,
        "notes": meal.notes,
        "hunger_before": meal.hunger_before,
        "fullness_after": meal.fullness_after,
        "created_at": meal.created_at.isoformat() if meal.created_at else None,
        "items": [
            {
                "id": item.id,
                "food_id": item.food_id,
                "custom_food_id": item.custom_food_id,
                "food_name_snapshot": item.food_name_snapshot,
                "quantity": item.quantity,
                "unit": item.unit,
                "notes": item.notes,
                "nutrient_tags": (
                    item.food.get_nutrient_tags_list() if item.food is not None else []
                ),
            }
            for item in meal.items
        ],
        "context_tags": [t.tag for t in meal.context_tags],
    }
