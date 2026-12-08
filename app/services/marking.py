"""Marks and feedback."""
from ..extensions import db
from ..models import Comment, Mark
from .validation import ValidationError, validate_comment, validate_mark


def add_scores(values):
    return sum(values)


def percentage(total, maximum):
    if maximum <= 0:
        return 0.0
    return round(100 * total / maximum, 1)


def submission_totals(submission):
    total = add_scores(mark.value for mark in submission.marks)
    maximum = sum(c.max_mark for c in submission.assessment.criteria)
    return total, maximum


def award_marks(submission, scores):
    if submission.status == "released":
        raise ValidationError("feedback has already been released")
    if not isinstance(scores, dict) or not scores:
        raise ValidationError("marks must be a non-empty object")

    criteria = {c.id: c for c in submission.assessment.criteria}
    checked_scores = {}
    for raw_id, value in scores.items():
        try:
            criterion_id = int(raw_id)
        except (TypeError, ValueError):
            raise ValidationError("criterion id must be a number") from None
        if criterion_id not in criteria:
            raise ValidationError(f"criterion {criterion_id} does not belong to this assessment")
        checked_scores[criterion_id] = validate_mark(value, criteria[criterion_id].max_mark)

    existing = {m.criterion_id: m for m in submission.marks}
    for criterion_id, value in checked_scores.items():
        if criterion_id in existing:
            existing[criterion_id].value = value
        else:
            db.session.add(Mark(submission=submission, criterion_id=criterion_id, value=value))
    db.session.flush()
    all_marked = {m.criterion_id for m in submission.marks} == set(criteria)
    submission.status = "marked" if all_marked else "submitted"
    db.session.commit()
    return submission_totals(submission)


def add_comment(submission, author, text, criterion_id=None):
    if submission.status == "released":
        raise ValidationError("feedback has already been released")
    text = validate_comment(text)
    if criterion_id is not None:
        valid_ids = {c.id for c in submission.assessment.criteria}
        if criterion_id not in valid_ids:
            raise ValidationError("criterion does not belong to this assessment")
    comment = Comment(submission=submission, author_id=author.id, text=text, criterion_id=criterion_id)
    db.session.add(comment)
    db.session.commit()
    return comment


def release_feedback(submission):
    if submission.status == "released":
        raise ValidationError("feedback has already been released")
    required = {c.id for c in submission.assessment.criteria}
    marked = {m.criterion_id for m in submission.marks}
    if not required or required - marked:
        raise ValidationError("every criterion needs a mark before feedback is released")
    submission.status = "released"
    for comment in submission.comments:
        comment.released = True
    db.session.commit()
