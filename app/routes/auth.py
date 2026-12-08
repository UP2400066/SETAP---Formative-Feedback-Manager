from flask import Blueprint, jsonify, request
from flask_login import current_user, login_user, logout_user

from ..extensions import db
from ..models import User
from ..services.validation import (
    ValidationError,
    validate_email,
    validate_password,
    validate_username,
)
from .helpers import login_needed

auth_bp = Blueprint("auth", __name__)


def _user_json(user):
    return {"id": user.id, "username": user.username, "role": user.role}


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = validate_username(data.get("username"))
    email = validate_email(data.get("email"))
    password = validate_password(data.get("password"))
    if User.query.filter((User.username == username) | (User.email == email)).first():
        raise ValidationError("username or email is already in use")
    user = User(username=username, email=email, role="student")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify(_user_json(user)), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=str(data.get("username", ""))).first()
    if user is None or not user.check_password(str(data.get("password", ""))):
        return jsonify(error="invalid credentials"), 401
    login_user(user)
    return jsonify(_user_json(user))


@auth_bp.post("/logout")
@login_needed
def logout():
    logout_user()
    return jsonify(ok=True)


@auth_bp.get("/me")
@login_needed
def me():
    return jsonify(_user_json(current_user))
