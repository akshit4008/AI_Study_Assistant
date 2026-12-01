"""Authentication, registration, demo login, and student profile/settings endpoints."""

import re
from flask import Blueprint, jsonify, request, session
from database import db
from database.models import User
from database.seed import ensure_demo_user, seed_sample_data_for_user
from routes.helpers import get_current_user, login_required, parse_float

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_STUDY_TIMES = {"morning", "afternoon", "evening", "flexible"}
VALID_LEARNING_STYLES = {"balanced", "pomodoro", "deep_work"}


@auth_bp.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    program = str(data.get("academic_program", "B.Tech Computer Science")).strip() or "B.Tech Computer Science"
    semester = str(data.get("semester", "Semester 5")).strip() or "Semester 5"
    load_sample = bool(data.get("load_sample", False))

    if len(name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not EMAIL_REGEX.match(email):
        return jsonify({"error": "Please provide a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(
        name=name,
        email=email,
        academic_program=program,
        semester=semester,
        daily_target_hours=5.0,
        preferred_study_time="evening",
        learning_style="balanced",
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    if load_sample:
        seed_sample_data_for_user(user, clear_existing=False)

    session["user_id"] = user.id
    return jsonify({"message": "Account created successfully.", "user": user.to_dict()}), 201


@auth_bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = user.id
    return jsonify({"message": "Logged in successfully.", "user": user.to_dict()}), 200


@auth_bp.post("/auth/demo-login")
def demo_login():
    user = ensure_demo_user()
    session["user_id"] = user.id
    return jsonify({"message": "Signed in as demo student.", "user": user.to_dict()}), 200


@auth_bp.post("/auth/logout")
def logout():
    session.pop("user_id", None)
    return jsonify({"message": "Logged out."}), 200


@auth_bp.get("/auth/me")
def me():
    user = get_current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify({"authenticated": True, "user": user.to_dict()}), 200


@auth_bp.put("/profile")
@login_required
def update_profile(user: User):
    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data["name"]).strip()
        if len(name) < 2:
            return jsonify({"error": "Name must be at least 2 characters."}), 400
        user.name = name

    if "academic_program" in data:
        user.academic_program = str(data["academic_program"]).strip() or user.academic_program

    if "semester" in data:
        user.semester = str(data["semester"]).strip() or user.semester

    if "daily_target_hours" in data:
        hrs, err = parse_float(data["daily_target_hours"], "Daily target hours", 1.0, 14.0)
        if err:
            return jsonify({"error": err}), 400
        user.daily_target_hours = hrs

    if "preferred_study_time" in data:
        pref = str(data["preferred_study_time"]).strip().lower()
        if pref not in VALID_STUDY_TIMES:
            return jsonify({"error": f"Preferred study time must be one of {sorted(VALID_STUDY_TIMES)}."}), 400
        user.preferred_study_time = pref

    if "learning_style" in data:
        style = str(data["learning_style"]).strip().lower()
        if style not in VALID_LEARNING_STYLES:
            return jsonify({"error": f"Learning style must be one of {sorted(VALID_LEARNING_STYLES)}."}), 400
        user.learning_style = style

    db.session.commit()
    return jsonify({"message": "Profile and study preferences saved.", "user": user.to_dict()}), 200


@auth_bp.put("/profile/password")
@login_required
def update_password(user: User):
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get("current_password", ""))
    new_pw = str(data.get("new_password", ""))

    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect."}), 400
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400

    user.set_password(new_pw)
    db.session.commit()
    return jsonify({"message": "Password updated successfully."}), 200


@auth_bp.post("/profile/load-sample")
@login_required
def load_sample_dataset(user: User):
    seed_sample_data_for_user(user, clear_existing=True)
    return jsonify({"message": "Sample B.Tech academic dataset loaded successfully."}), 200
