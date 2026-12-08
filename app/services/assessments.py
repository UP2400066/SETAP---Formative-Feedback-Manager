"""Assessment creation, submission handling"""
from datetime import UTC, datetime

from ..extensions import db
from ..models import Assessment, Criterion, Submission, utcnow
from .validation import (
    ValidationError,
    validate_criterion_max,
    validate_criterion_name,
    validate_deadlines,
    validate_description,
    validate_title,
    validate_url,
)


def read_date(value, label):
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} must be an ISO date and time") from None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return parsed


def create_assessment(coordinator, data):
    title = validate_title(data.get("title"))
    description = validate_description(data.get("description"))
    deadline = read_date(data.get("deadline"), "deadline")
    if deadline is None:
        raise ValidationError("deadline is required")
    late_deadline = read_date(data.get("late_deadline"), "late deadline")
    validate_deadlines(deadline, late_deadline, utcnow())

    entries = data.get("criteria", [])
    if not isinstance(entries, list):
        raise ValidationError("criteria must be a list")
    marking_items, names_used = [], set()
    for item in entries:
        if not isinstance(item, dict):
            raise ValidationError("each criterion must be an object")
        name = validate_criterion_name(item.get("name"))
        if name.lower() in names_used:
            raise ValidationError(f"duplicate criterion name: {name}")
        names_used.add(name.lower())
        marking_items.append(Criterion(name=name, max_mark=validate_criterion_max(item.get("max_mark"))))

    assessment = Assessment(
        title=title,
        description=description,
        deadline=deadline,
        late_deadline=late_deadline,
        coordinator_id=coordinator.id,
        criteria=marking_items,
    )
    db.session.add(assessment)
    db.session.commit()
    return assessment


def open_assessment(assessment):
    if assessment.status == "open":
        raise ValidationError("assessment is already open")
    if not assessment.criteria:
        raise ValidationError("an assessment needs a marking scheme before it can be opened")
    assessment.status = "open"
    db.session.commit()


def submit_work(assessment, student, url):
    if assessment.status != "open":
        raise ValidationError("assessment is not open for submissions")
    url = validate_url(url)
    now = utcnow()
    cutoff = assessment.late_deadline or assessment.deadline
    if now > cutoff:
        raise ValidationError("the late deadline has passed")
    attempt = Submission.query.filter_by(assessment_id=assessment.id, student_id=student.id).count() + 1
    submission = Submission(
        assessment_id=assessment.id,
        student_id=student.id,
        attempt=attempt,
        url=url,
        late=now > assessment.deadline,
    )
    db.session.add(submission)
    db.session.commit()
    return submission
