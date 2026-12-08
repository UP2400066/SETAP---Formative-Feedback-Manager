from flask import Blueprint, abort, jsonify, request
from flask_login import current_user

from ..extensions import db
from ..models import Assessment, Submission
from ..services import assessments as assessment_service
from ..services import marking
from .helpers import login_needed, role_required

api_bp = Blueprint("api", __name__)


def _assessment_json(assessment):
    return {
        "id": assessment.id,
        "title": assessment.title,
        "description": assessment.description,
        "status": assessment.status,
        "deadline": assessment.deadline.isoformat(),
        "late_deadline": assessment.late_deadline.isoformat() if assessment.late_deadline else None,
        "total_marks": assessment.total_marks,
        "criteria": [{"id": c.id, "name": c.name, "max_mark": c.max_mark} for c in assessment.criteria],
    }


def _submission_json(submission, viewer):
    is_coordinator = viewer.role == "coordinator"
    result = {
        "id": submission.id,
        "assessment_id": submission.assessment_id,
        "attempt": submission.attempt,
        "url": submission.url,
        "status": submission.status,
        "late": submission.late,
        "created_at": submission.created_at.isoformat(),
    }
    if is_coordinator or submission.status == "released":
        total, maximum = marking.submission_totals(submission)
        result["marks"] = {str(mark.criterion_id): mark.value for mark in submission.marks}
        result["total"] = total
        result["max_total"] = maximum
        result["percentage"] = marking.percentage(total, maximum)
        comments = submission.comments if is_coordinator else [
            comment for comment in submission.comments if comment.released
        ]
        result["comments"] = [
            {"id": c.id, "criterion_id": c.criterion_id, "text": c.text, "released": c.released}
            for c in comments
        ]
    return result


def _owned_assessment(assessment_id):
    assessment = db.session.get(Assessment, assessment_id) or abort(404)
    if assessment.coordinator_id != current_user.id:
        abort(403)
    return assessment


def _owned_submission(submission_id):
    submission = db.session.get(Submission, submission_id) or abort(404)
    if submission.assessment.coordinator_id != current_user.id:
        abort(403)
    return submission


@api_bp.get("/assessments")
@login_needed
def list_assessments():
    if current_user.role == "coordinator":
        assessments = Assessment.query.filter_by(coordinator_id=current_user.id).order_by(Assessment.id).all()
    else:
        assessments = Assessment.query.filter_by(status="open").order_by(Assessment.id).all()
    return jsonify([_assessment_json(item) for item in assessments])


@api_bp.post("/assessments")
@role_required("coordinator")
def create_assessment():
    data = request.get_json(silent=True) or {}
    assessment = assessment_service.create_assessment(current_user, data)
    return jsonify(_assessment_json(assessment)), 201


@api_bp.get("/assessments/<int:assessment_id>")
@login_needed
def get_assessment(assessment_id):
    assessment = db.session.get(Assessment, assessment_id) or abort(404)
    is_owner = current_user.role == "coordinator" and assessment.coordinator_id == current_user.id
    if not is_owner and not (current_user.role == "student" and assessment.status == "open"):
        abort(403)
    return jsonify(_assessment_json(assessment))


@api_bp.post("/assessments/<int:assessment_id>/open")
@role_required("coordinator")
def open_assessment(assessment_id):
    assessment = _owned_assessment(assessment_id)
    assessment_service.open_assessment(assessment)
    return jsonify(_assessment_json(assessment))


@api_bp.post("/assessments/<int:assessment_id>/submissions")
@role_required("student")
def submit(assessment_id):
    assessment = db.session.get(Assessment, assessment_id) or abort(404)
    data = request.get_json(silent=True) or {}
    submission = assessment_service.submit_work(assessment, current_user, data.get("url"))
    return jsonify(_submission_json(submission, current_user)), 201


@api_bp.get("/assessments/<int:assessment_id>/submissions")
@role_required("coordinator")
def list_submissions(assessment_id):
    assessment = _owned_assessment(assessment_id)
    found = Submission.query.filter_by(assessment_id=assessment.id).order_by(Submission.id).all()
    return jsonify([_submission_json(s, current_user) for s in found])


@api_bp.get("/submissions/<int:submission_id>")
@login_needed
def get_submission(submission_id):
    submission = db.session.get(Submission, submission_id) or abort(404)
    is_owner = submission.student_id == current_user.id
    is_coordinator = (
        current_user.role == "coordinator" and submission.assessment.coordinator_id == current_user.id
    )
    if not is_owner and not is_coordinator:
        abort(403)
    return jsonify(_submission_json(submission, current_user))


@api_bp.put("/submissions/<int:submission_id>/marks")
@role_required("coordinator")
def put_marks(submission_id):
    submission = _owned_submission(submission_id)
    data = request.get_json(silent=True) or {}
    total, maximum = marking.award_marks(submission, data.get("marks"))
    return jsonify(total=total, max_total=maximum, percentage=marking.percentage(total, maximum))


@api_bp.post("/submissions/<int:submission_id>/comments")
@role_required("coordinator")
def post_comment(submission_id):
    submission = _owned_submission(submission_id)
    data = request.get_json(silent=True) or {}
    comment = marking.add_comment(submission, current_user, data.get("text"), data.get("criterion_id"))
    return jsonify(id=comment.id, text=comment.text, released=comment.released), 201


@api_bp.post("/submissions/<int:submission_id>/release")
@role_required("coordinator")
def release(submission_id):
    submission = _owned_submission(submission_id)
    marking.release_feedback(submission)
    return jsonify(_submission_json(submission, current_user))
