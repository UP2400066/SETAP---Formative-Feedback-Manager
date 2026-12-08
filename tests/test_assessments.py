"""Assessment API tests."""
from helpers import (
    assessment_payload,
    create_assessment,
    create_open_assessment,
    iso_in,
)


def test_coordinator_creates_assessment_with_marking_scheme(coordinator):
    created = create_assessment(coordinator)
    assert created["status"] == "draft"
    assert created["total_marks"] == 20
    assert [c["max_mark"] for c in created["criteria"]] == [15, 5]


def test_student_cannot_create_assessment(student):
    response = student.post("/api/assessments", json=assessment_payload())
    assert response.status_code == 403


def test_anonymous_cannot_create_assessment(client):
    response = client.post("/api/assessments", json=assessment_payload())
    assert response.status_code == 401


def test_assessment_rejects_past_deadline(coordinator):
    response = coordinator.post("/api/assessments", json=assessment_payload(deadline=iso_in(-1)))
    assert response.status_code == 400


def test_assessment_rejects_late_deadline_before_deadline(coordinator):
    payload = assessment_payload(deadline=iso_in(5), late_deadline=iso_in(2))
    assert coordinator.post("/api/assessments", json=payload).status_code == 400


def test_assessment_accepts_late_deadline_after_deadline(coordinator):
    payload = assessment_payload(deadline=iso_in(5), late_deadline=iso_in(19))
    assert coordinator.post("/api/assessments", json=payload).status_code == 201


def test_assessment_rejects_missing_deadline(coordinator):
    payload = assessment_payload()
    del payload["deadline"]
    assert coordinator.post("/api/assessments", json=payload).status_code == 400


def test_assessment_rejects_bad_deadline_text(coordinator):
    assert coordinator.post("/api/assessments", json=assessment_payload(deadline="tomorrow")).status_code == 400


def test_assessment_rejects_short_title(coordinator):
    assert coordinator.post("/api/assessments", json=assessment_payload(title="ab")).status_code == 400


def test_assessment_rejects_duplicate_criterion_names(coordinator):
    criteria = [{"name": "Same name", "max_mark": 5}, {"name": "same NAME", "max_mark": 5}]
    assert coordinator.post("/api/assessments", json=assessment_payload(criteria=criteria)).status_code == 400


def test_assessment_rejects_out_of_range_criterion_max(coordinator):
    criteria = [{"name": "Too big", "max_mark": 101}]
    assert coordinator.post("/api/assessments", json=assessment_payload(criteria=criteria)).status_code == 400


def test_assessment_rejects_criteria_that_are_not_a_list(coordinator):
    assert coordinator.post("/api/assessments", json=assessment_payload(criteria="nope")).status_code == 400


def test_cannot_open_assessment_without_marking_scheme(coordinator):
    assessment = create_assessment(coordinator, criteria=[])
    response = coordinator.post(f"/api/assessments/{assessment['id']}/open")
    assert response.status_code == 400


def test_open_assessment_twice_is_rejected(coordinator):
    assessment = create_open_assessment(coordinator)
    assert coordinator.post(f"/api/assessments/{assessment['id']}/open").status_code == 400


def test_students_only_see_open_assessments(coordinator, student):
    """Draft assessments stay hidden from students."""
    create_assessment(coordinator, title="Draft one")
    create_open_assessment(coordinator, title="Open one")
    titles = [a["title"] for a in student.get("/api/assessments").get_json()]
    assert titles == ["Open one"]


def test_student_cannot_view_draft_assessment(coordinator, student):
    draft = create_assessment(coordinator)
    assert student.get(f"/api/assessments/{draft['id']}").status_code == 403


def test_student_can_view_marking_scheme_of_open_assessment(coordinator, student):
    opened = create_open_assessment(coordinator)
    response = student.get(f"/api/assessments/{opened['id']}")
    assert response.status_code == 200
    assert len(response.get_json()["criteria"]) == 2


def test_coordinators_only_see_their_own_assessments(coordinator, other_coordinator):
    """Coordinators do not see work from another coordinator."""
    create_assessment(coordinator, title="Mine")
    assert other_coordinator.get("/api/assessments").get_json() == []


def test_other_coordinator_cannot_open_assessment(coordinator, other_coordinator):
    assessment = create_assessment(coordinator)
    assert other_coordinator.post(f"/api/assessments/{assessment['id']}/open").status_code == 403


def test_unknown_assessment_returns_not_found(coordinator):
    assert coordinator.get("/api/assessments/9999").status_code == 404


def test_index_page_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Formative Feedback Manager" in response.data


def test_assessment_rejects_criterion_that_is_not_an_object(coordinator):
    assert coordinator.post("/api/assessments", json=assessment_payload(criteria=["text"])).status_code == 400
