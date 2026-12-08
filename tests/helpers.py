from datetime import UTC, datetime, timedelta

from app.extensions import db
from app.models import Assessment


def iso_in(days):
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


def assessment_payload(**overrides):
    payload = {
        "title": "Specification chapter",
        "description": "Formative feedback on the problem specification.",
        "deadline": iso_in(7),
        "criteria": [
            {"name": "Elicitation process", "max_mark": 15},
            {"name": "User requirements", "max_mark": 5},
        ],
    }
    payload.update(overrides)
    return payload


def create_assessment(client, **overrides):
    response = client.post("/api/assessments", json=assessment_payload(**overrides))
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def create_open_assessment(client, **overrides):
    assessment = create_assessment(client, **overrides)
    response = client.post(f"/api/assessments/{assessment['id']}/open")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def submit(client, assessment_id, url="https://example.com/work"):
    return client.post(f"/api/assessments/{assessment_id}/submissions", json={"url": url})


def set_deadlines(app, assessment_id, deadline_delta_days, late_delta_days):
    """Move deadlines directly in the database so lateness rules can be tested."""
    now = datetime.now(UTC).replace(tzinfo=None)
    with app.app_context():
        assessment = db.session.get(Assessment, assessment_id)
        assessment.deadline = now + timedelta(days=deadline_delta_days)
        assessment.late_deadline = now + timedelta(days=late_delta_days)
        db.session.commit()


def criterion_ids(assessment):
    return [c["id"] for c in assessment["criteria"]]
