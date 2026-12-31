"""GutGuard Mobile — Food Catalogue Blueprint.

Endpoints:
- GET  /api/catalogue/search     : Search & autocomplete across foods and regional aliases
- GET  /api/catalogue/categories : Browse food categories
- GET  /api/catalogue/<id>       : Get specific catalogue food details
- POST /api/catalogue/custom     : Submit a custom student food item (JWT required)
- GET  /api/catalogue/custom     : List custom foods submitted by authenticated student (JWT required)
"""
from difflib import SequenceMatcher
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_

from ..extensions import db
from ..models import FoodCategory, FoodCatalogue, FoodAlias, CustomFood, User

catalogue_bp = Blueprint("catalogue", __name__, url_prefix="/api/catalogue")

FUZZY_MIN_LENGTH = 3
FUZZY_CUTOFF = 0.72


def _fuzzy_score(query: str, candidate: str) -> float:
    """Return best similarity ratio between query and candidate (full string or word)."""
    best = SequenceMatcher(None, query, candidate).ratio()
    for token in candidate.split():
        if len(token) >= FUZZY_MIN_LENGTH:
            score = SequenceMatcher(None, query, token).ratio()
            if score > best:
                best = score
    return best


@catalogue_bp.route("/search", methods=["GET"])
def search_foods():
    """Autocomplete and search across Indian food catalogue and aliases.
    
    Query params:
    - q: search term (min 1 char)
    - limit: maximum results (default 25, max 50)
    - category_id: optional filter
    """
    query_str = (request.args.get("q") or "").strip().lower()
    limit = min(int(request.args.get("limit", 25)), 50)
    category_id = request.args.get("category_id", type=int)

    if not query_str:
        # Return popular/standard items if search query is empty
        base_query = FoodCatalogue.query.filter_by(status="active")
        if category_id:
            base_query = base_query.filter_by(category_id=category_id)
        foods = base_query.order_by(FoodCatalogue.name).limit(limit).all()
        return jsonify({
            "results": [_serialize_food(f) for f in foods],
            "total": len(foods),
        }), 200

    # 1. Direct food name match
    food_query = FoodCatalogue.query.filter(
        FoodCatalogue.status == "active",
        FoodCatalogue.name_normalized.like(f"%{query_str}%")
    )
    if category_id:
        food_query = food_query.filter(FoodCatalogue.category_id == category_id)
    food_matches = food_query.limit(limit).all()

    # 2. Alias match
    alias_query = (
        db.session.query(FoodCatalogue)
        .join(FoodAlias, FoodAlias.food_id == FoodCatalogue.id)
        .filter(
            FoodCatalogue.status == "active",
            FoodAlias.alias_normalized.like(f"%{query_str}%")
        )
    )
    if category_id:
        alias_query = alias_query.filter(FoodCatalogue.category_id == category_id)
    alias_matches = alias_query.limit(limit).all()

    # Deduplicate while preserving order
    seen_ids = set()
    combined_results = []
    for f in food_matches + alias_matches:
        if f.id not in seen_ids:
            seen_ids.add(f.id)
            combined_results.append(f)
            if len(combined_results) >= limit:
                break

    # 3. Typo-tolerant fuzzy fallback (when direct/alias results are empty)
    if not combined_results and len(query_str) >= FUZZY_MIN_LENGTH:
        cand_query = FoodCatalogue.query.filter_by(status="active")
        if category_id:
            cand_query = cand_query.filter_by(category_id=category_id)
        scored = []
        for food in cand_query.all():
            best = _fuzzy_score(query_str, food.name_normalized)
            for alias in food.aliases:
                score = _fuzzy_score(query_str, alias.alias_normalized)
                if score > best:
                    best = score
            if best >= FUZZY_CUTOFF:
                scored.append((best, food))
        scored.sort(key=lambda pair: (-pair[0], pair[1].name))
        for _, food in scored[:limit]:
            if food.id not in seen_ids:
                seen_ids.add(food.id)
                combined_results.append(food)

    return jsonify({
        "query": query_str,
        "results": [_serialize_food(f) for f in combined_results],
        "total": len(combined_results),
    }), 200


@catalogue_bp.route("/categories", methods=["GET"])
def get_categories():
    """List all food classification categories."""
    categories = FoodCategory.query.order_by(FoodCategory.sort_order).all()
    return jsonify({
        "categories": [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "sort_order": c.sort_order,
                "food_count": c.foods.count(),
            }
            for c in categories
        ]
    }), 200


@catalogue_bp.route("/<int:food_id>", methods=["GET"])
def get_food_detail(food_id: int):
    """Retrieve details for a single catalogue food."""
    food = db.session.get(FoodCatalogue, food_id)
    if not food:
        return jsonify({"error": "Food item not found"}), 404

    return jsonify({"food": _serialize_food(food, include_aliases=True)}), 200


@catalogue_bp.route("/custom", methods=["POST"])
@catalogue_bp.route("/custom-food", methods=["POST"])
@jwt_required()
def submit_custom_food():
    """Submit a custom food item not present in the verified catalogue."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    category_name = (data.get("category_name") or "").strip()
    serving_unit = (data.get("serving_unit") or "serving").strip()
    notes = (data.get("notes") or "").strip() or None

    if not name or len(name) < 2:
        return jsonify({"error": "Food name must be at least 2 characters long"}), 400

    custom = CustomFood(
        submitted_by_id=user.id,
        name=name,
        name_normalized=name.lower(),
        notes=notes or (f"Category: {category_name}" if category_name else None),
        review_status="pending",
    )
    db.session.add(custom)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Custom food submitted successfully",
        "custom_food": {
            "id": custom.id,
            "name": custom.name,
            "category_name": category_name or "Custom",
            "serving_unit": serving_unit,
            "is_custom": True,
            "nutrient_tags": [],
            "notes": custom.notes,
            "review_status": custom.review_status,
            "submitted_at": custom.submitted_at.isoformat() if custom.submitted_at else None,
        }
    }), 201


@catalogue_bp.route("/custom", methods=["GET"])
@catalogue_bp.route("/custom-food", methods=["GET"])
@jwt_required()
def list_my_custom_foods():
    """List custom food items submitted by the authenticated student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    customs = user.custom_foods.order_by(CustomFood.submitted_at.desc()).all()
    return jsonify({
        "status": "success",
        "custom_foods": [
            {
                "id": c.id,
                "name": c.name,
                "serving_unit": "serving",
                "is_custom": True,
                "nutrient_tags": [],
                "notes": c.notes,
                "review_status": c.review_status,
                "submitted_at": c.submitted_at.isoformat() if c.submitted_at else None,
            }
            for c in customs
        ]
    }), 200


def _serialize_food(food: FoodCatalogue, include_aliases: bool = True) -> dict:
    """Helper to serialize a FoodCatalogue model into JSON format."""
    cat_name = food.category.name if food.category else ""
    if "Beverages" in cat_name:
        serving_unit = "cup"
    elif "Breads" in cat_name or "Dosa" in food.name or "Idli" in food.name or "Vada" in food.name or "Roti" in food.name or "Paratha" in food.name:
        serving_unit = "piece"
    elif "Rice" in cat_name or "Meals" in cat_name or "Biryani" in food.name:
        serving_unit = "plate"
    elif "Curries" in cat_name or "Dals" in cat_name or "Sambar" in food.name or "Rasam" in food.name:
        serving_unit = "bowl"
    else:
        serving_unit = "serving"

    data = {
        "id": food.id,
        "name": food.name,
        "category_id": food.category_id,
        "category_name": cat_name,
        "region": food.region,
        "is_vegetarian": food.is_vegetarian,
        "is_verified": food.is_verified,
        "status": food.status,
        "serving_unit": serving_unit,
        "is_custom": False,
        "nutrient_tags": food.get_nutrient_tags_list(),
        "aliases": [a.alias for a in food.aliases],
    }
    return data
