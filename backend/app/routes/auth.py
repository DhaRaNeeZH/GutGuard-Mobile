"""GutGuard Mobile — Authentication Blueprint.

Endpoints:
- POST /api/auth/register : Register a new student account (role locked to 'student')
- POST /api/auth/login    : Authenticate student and issue access & refresh JWTs
- POST /api/auth/refresh  : Issue new access token using valid refresh token
- POST /api/auth/logout   : Revoke all user tokens server-side via token_version increment
- GET  /api/auth/profile  : Retrieve authenticated user profile
"""
import re
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    jwt_required,
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    get_jwt,
    current_user,
)

from ..extensions import db
from ..models import User, Role, ReminderSetting

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_REGEX = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new student account. Role is strictly locked to 'student'."""
    data = request.get_json() or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    display_name = (data.get("display_name") or "").strip()
    student_id = (data.get("student_id") or "").strip() or None

    # Validation
    if not email or not EMAIL_REGEX.match(email):
        return jsonify({"error": "A valid email address is required"}), 400

    if not display_name or len(display_name) < 2:
        return jsonify({"error": "Display name must be at least 2 characters long"}), 400

    if not password or len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters long"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists"}), 409

    if student_id and User.query.filter_by(student_id=student_id).first():
        return jsonify({"error": "An account with this student ID already exists"}), 409

    # Enforce role = 'student' (security rule: cannot register as admin via public API)
    student_role = Role.query.filter_by(name="student").first()
    if not student_role:
        student_role = Role(name="student")
        db.session.add(student_role)
        db.session.flush()

    user = User(
        email=email,
        display_name=display_name,
        student_id=student_id,
        role=student_role,
        token_version=1,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    # Create default reminder preferences for the student
    reminder = ReminderSetting(
        user_id=user.id,
        breakfast_time="08:00",
        lunch_time="13:00",
        dinner_time="20:00",
        snack_time="17:00",
        is_enabled=True,
    )
    db.session.add(reminder)
    db.session.commit()

    # Generate JWT tokens
    claims = {"token_version": user.token_version, "role": user.role.name}
    access_token = create_access_token(identity=str(user.id), additional_claims=claims)
    refresh_token = create_refresh_token(identity=str(user.id), additional_claims=claims)

    return jsonify({
        "status": "success",
        "message": "Registration successful",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "tokens": {
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "student_id": user.student_id,
            "role": user.role.name,
        }
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate student or admin and issue JWT tokens."""
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"error": "This account has been deactivated"}), 403

    claims = {"token_version": user.token_version, "role": user.role.name}
    access_token = create_access_token(identity=str(user.id), additional_claims=claims)
    refresh_token = create_refresh_token(identity=str(user.id), additional_claims=claims)

    return jsonify({
        "status": "success",
        "message": "Login successful",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "tokens": {
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "student_id": user.student_id,
            "role": user.role.name,
        }
    }), 200


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh_token():
    """Issue a new access token using a valid refresh token with token_version validation."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 401

    claims = {"token_version": user.token_version, "role": user.role.name}
    new_access_token = create_access_token(identity=identity, additional_claims=claims)
    return jsonify({"access_token": new_access_token}), 200


@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """Server-side token invalidation.
    
    Increments user's token_version by 1.
    All previously issued access and refresh tokens are immediately rendered invalid.
    """
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if user:
        user.token_version += 1
        db.session.commit()

    return jsonify({"message": "Successfully logged out. All sessions invalidated."}), 200


@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def profile():
    """Retrieve authenticated user's profile."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "student_id": user.student_id,
            "role": user.role.name,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
    }), 200
