"""Input checks used by the app and kept separate from the Flask routes."""
import re
import typing as t

class ValidationError(ValueError):
    """Raised when input breaks a rule. The message is safe to show the user."""


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
URL_RE = re.compile(r"^https?://\S+$")


def _text(value, label, min_len, max_len):
    if not isinstance(value, str):
        raise ValidationError(f"{label} must be text")
    value = value.strip()
    if not min_len <= len(value) <= max_len:
        raise ValidationError(f"{label} must be {min_len} to {max_len} characters")
    return value


def validate_username(value):
    return _text(value, "username", 5, 30)


def validate_email(value):
    value = _text(value, "email", 3, 254).lower()
    if not EMAIL_RE.match(value):
        raise ValidationError("email is not in a valid format")
    return value


def validate_password(value):
    if not isinstance(value, str) or len(value) < 8:
        raise ValidationError("password must be at least 8 characters")
    return value


def validate_title(value):
    return _text(value, "title", 3, 100)


def validate_description(value):
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > 1000:
        raise ValidationError("description must be at most 1000 characters")
    return value


def validate_whole_number(value, label, low, high):
    # bool is a sub class of int in Python, so exclude it explicitly
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} must be a whole number")
    if not low <= value <= high:
        raise ValidationError(f"{label} must be between {low} and {high}")
    return value


def validate_criterion_name(value):
    return _text(value, "criterion name", 3, 100)


def validate_criterion_max(value):
    return validate_whole_number(value, "maximum mark", 1, 100)


def validate_mark(value, max_mark):
    return validate_whole_number(value, "mark", 0, max_mark)


def validate_comment(value):
    return _text(value, "comment", 1, 1000)


def validate_url(value):
    value = _text(value, "url", 8, 500)
    if not URL_RE.match(value):
        raise ValidationError("url must start with http:// or https://")
    return value


def validate_deadlines(deadline, late_deadline, now):
    """Deadline must be in the future; the late deadline must not be before it."""
    if deadline <= now:
        raise ValidationError("deadline must be in the future")
    if late_deadline is not None and late_deadline < deadline:
        raise ValidationError("late deadline must not be before the deadline")
