from functools import wraps

from flask import jsonify
from flask_login import current_user


def login_needed(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify(error="login required"), 401
        return view(*args, **kwargs)

    return wrapper


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify(error="login required"), 401
            if current_user.role != role:
                return jsonify(error="forbidden"), 403
            return view(*args, **kwargs)

        return wrapper

    return decorator
