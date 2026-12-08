"""Checks for user input and validation boundaries."""
from datetime import datetime, timedelta

import pytest

from app.services.validation import (
    ValidationError,
    validate_comment,
    validate_criterion_max,
    validate_deadlines,
    validate_description,
    validate_email,
    validate_mark,
    validate_password,
    validate_title,
    validate_url,
    validate_username,
)


def accepts(validator, *args):
    try:
        validator(*args)
    except ValidationError:
        return False
    return True


@pytest.mark.parametrize(
    "value, ok",
    [
        ("a" * 4, False),  # below lower boundary
        ("a" * 5, True),  # lower boundary
        ("a" * 17, True),  # in range
        ("a" * 30, True),  # upper boundary
        ("a" * 31, False),  # above upper boundary
        ("    ab    ", False),  # spaces are trimmed first
        (None, False),  # wrong type
        (12345, False),  # wrong type
    ],
)
def test_username_length_partitions(value, ok):
    """Usernames have to contain 5 to 30 characters."""
    assert accepts(validate_username, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [
        ("a@b.co", True),
        ("student@example.com", True),
        ("no-at-sign.com", False),
        ("two@@example.com", False),
        ("missing@dot", False),
        ("spaces in@example.com", False),
        ("", False),
    ],
)
def test_email_format(value, ok):
    """Email addresses need a valid basic format."""
    assert accepts(validate_email, value) is ok


def test_email_is_lowercased():
    assert validate_email("Student@Example.COM") == "student@example.com"


@pytest.mark.parametrize(
    "value, ok",
    [("a" * 7, False), ("a" * 8, True), ("a" * 40, True), (None, False)],
)
def test_password_length(value, ok):
    """Passwords need at least eight characters."""
    assert accepts(validate_password, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [("ab", False), ("abc", True), ("a" * 100, True), ("a" * 101, False)],
)
def test_title_length(value, ok):
    """Titles have to contain 3 to 100 characters."""
    assert accepts(validate_title, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [(None, True), ("", True), ("a" * 1000, True), ("a" * 1001, False)],
)
def test_description_length(value, ok):
    """Descriptions can contain up to 1000 characters."""
    assert accepts(validate_description, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [
        (0, False),  # below range
        (1, True),  # lower boundary
        (50, True),  # in range
        (100, True),  # upper boundary
        (101, False),  # above range
        (-5, False),  # negative
        (1.5, False),  # not a whole number
        (True, False),  # bool is not a mark
        ("10", False),  # wrong type
    ],
)
def test_criterion_max_partitions(value, ok):
    """Criterion maxima are whole numbers from 1 to 100."""
    assert accepts(validate_criterion_max, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [
        (-1, False),  # below range
        (0, True),  # lower boundary
        (7, True),  # in range
        (15, True),  # upper boundary (criterion maximum)
        (16, False),  # above range
        (7.5, False),  # not a whole number
        (None, False),  # wrong type
    ],
)
def test_mark_partitions_for_criterion_max_15(value, ok):
    """Marks are whole numbers within the criterion maximum."""
    assert accepts(validate_mark, value, 15) is ok


@pytest.mark.parametrize(
    "value, ok",
    [("", False), ("x", True), ("a" * 1000, True), ("a" * 1001, False), (None, False)],
)
def test_comment_length(value, ok):
    """Comments contain 1 to 1000 characters."""
    assert accepts(validate_comment, value) is ok


@pytest.mark.parametrize(
    "value, ok",
    [
        ("https://example.com/work", True),
        ("http://example.com/work", True),
        ("ftp://example.com/work", False),
        ("example.com/work", False),
        ("https://has space.com", False),
    ],
)
def test_url_format(value, ok):
    """Submission links have to start with HTTP or HTTPS."""
    assert accepts(validate_url, value) is ok


NOW = datetime(2026, 12, 8, 12, 0, 0)


@pytest.mark.parametrize(
    "deadline, late, ok",
    [
        (NOW + timedelta(days=1), None, True),  # future deadline, no late deadline
        (NOW + timedelta(days=1), NOW + timedelta(days=1), True),  # late equals deadline
        (NOW + timedelta(days=1), NOW + timedelta(days=15), True),  # late after deadline
        (NOW, None, False),  # deadline is now, not the future
        (NOW - timedelta(days=1), None, False),  # deadline in the past
        (NOW + timedelta(days=2), NOW + timedelta(days=1), False),  # late before deadline
    ],
)
def test_deadline_rules(deadline, late, ok):
    """The main deadline is in the future and the late deadline is not earlier."""
    assert accepts(validate_deadlines, deadline, late, NOW) is ok


def test_percentage_handles_zero_maximum():
    from app.services.marking import percentage

    assert percentage(0, 0) == 0.0
    assert percentage(16, 20) == 80.0
