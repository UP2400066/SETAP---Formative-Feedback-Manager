"""Submission, marking and feedback API tests."""
import pytest
from helpers import create_open_assessment, criterion_ids, set_deadlines, submit


@pytest.fixture
def setup(coordinator, student):
    """An open assessment (criteria worth 15 and 5) and one student submission."""
    assessment = create_open_assessment(coordinator)
    response = submit(student, assessment["id"])
    assert response.status_code == 201
    return {
        "assessment": assessment,
        "submission": response.get_json(),
        "criteria": criterion_ids(assessment),
    }


def put_marks(client, submission_id, marks):
    return client.put(f"/api/submissions/{submission_id}/marks", json={"marks": marks})


# --- submitting work -------------------------------------------------------


def test_student_can_submit_work(setup):
    assert setup["submission"]["attempt"] == 1
    assert setup["submission"]["late"] is False


def test_second_submission_is_attempt_two(setup, student):
    response = submit(student, setup["assessment"]["id"], "https://example.com/v2")
    assert response.get_json()["attempt"] == 2


def test_submission_needs_valid_url(setup, student):
    assert submit(student, setup["assessment"]["id"], "not a link").status_code == 400


def test_coordinator_cannot_submit(setup, coordinator):
    assert submit(coordinator, setup["assessment"]["id"]).status_code == 403


def test_cannot_submit_to_draft_assessment(coordinator, student):
    from helpers import create_assessment

    draft = create_assessment(coordinator)
    assert submit(student, draft["id"]).status_code == 400


def test_submission_after_deadline_before_late_deadline_is_flagged_late(app, setup, student):
    set_deadlines(app, setup["assessment"]["id"], -1, 5)
    response = submit(student, setup["assessment"]["id"])
    assert response.status_code == 201
    assert response.get_json()["late"] is True


def test_submission_after_late_deadline_is_rejected(app, setup, student):
    set_deadlines(app, setup["assessment"]["id"], -5, -1)
    assert submit(student, setup["assessment"]["id"]).status_code == 400


# --- awarding marks --------------------------------------------------------


def test_marks_give_correct_total(coordinator, setup):
    first, second = setup["criteria"]
    response = put_marks(coordinator, setup["submission"]["id"], {first: 12, second: 4})
    body = response.get_json()
    assert response.status_code == 200
    assert (body["total"], body["max_total"], body["percentage"]) == (16, 20, 80.0)


def test_full_marks_and_zero_marks_are_accepted(coordinator, setup):
    first, second = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 15, second: 0}).status_code == 200


def test_mark_above_criterion_maximum_is_rejected(coordinator, setup):
    first, _ = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 16}).status_code == 400


def test_negative_mark_is_rejected(coordinator, setup):
    first, _ = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: -1}).status_code == 400


def test_non_whole_mark_is_rejected(coordinator, setup):
    first, _ = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 7.5}).status_code == 400


def test_one_bad_mark_saves_nothing(coordinator, setup):
    """A bad mark prevents the whole update."""
    first, second = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 10, second: 99}).status_code == 400
    body = coordinator.get(f"/api/submissions/{setup['submission']['id']}").get_json()
    assert body["marks"] == {}
    assert body["status"] == "submitted"


def test_criterion_from_another_assessment_is_rejected(coordinator, setup):
    other = create_open_assessment(coordinator, title="A different one")
    foreign = criterion_ids(other)[0]
    assert put_marks(coordinator, setup["submission"]["id"], {foreign: 3}).status_code == 400


def test_marks_must_be_a_non_empty_object(coordinator, setup):
    assert put_marks(coordinator, setup["submission"]["id"], {}).status_code == 400
    response = coordinator.put(f"/api/submissions/{setup['submission']['id']}/marks", json={"marks": [1]})
    assert response.status_code == 400


def test_criterion_id_must_be_a_number(coordinator, setup):
    assert put_marks(coordinator, setup["submission"]["id"], {"abc": 3}).status_code == 400


def test_student_cannot_award_marks(setup, student):
    first, _ = setup["criteria"]
    assert put_marks(student, setup["submission"]["id"], {first: 5}).status_code == 403


def test_other_coordinator_cannot_award_marks(setup, other_coordinator):
    first, _ = setup["criteria"]
    assert put_marks(other_coordinator, setup["submission"]["id"], {first: 5}).status_code == 403


def test_status_becomes_marked_once_every_criterion_has_a_mark(coordinator, setup):
    first, second = setup["criteria"]
    put_marks(coordinator, setup["submission"]["id"], {first: 10})
    assert coordinator.get(f"/api/submissions/{setup['submission']['id']}").get_json()["status"] == "submitted"
    put_marks(coordinator, setup["submission"]["id"], {second: 3})
    assert coordinator.get(f"/api/submissions/{setup['submission']['id']}").get_json()["status"] == "marked"


def test_marks_can_be_updated_before_release(coordinator, setup):
    first, second = setup["criteria"]
    put_marks(coordinator, setup["submission"]["id"], {first: 10, second: 3})
    body = put_marks(coordinator, setup["submission"]["id"], {first: 14}).get_json()
    assert body["total"] == 17


# --- comments --------------------------------------------------------------


def comment(client, submission_id, text, criterion_id=None):
    payload = {"text": text}
    if criterion_id is not None:
        payload["criterion_id"] = criterion_id
    return client.post(f"/api/submissions/{submission_id}/comments", json=payload)


def test_coordinator_can_comment_on_a_criterion(coordinator, setup):
    response = comment(coordinator, setup["submission"]["id"], "Clear method.", setup["criteria"][0])
    assert response.status_code == 201
    assert response.get_json()["released"] is False


def test_comment_rejects_empty_text(coordinator, setup):
    assert comment(coordinator, setup["submission"]["id"], "").status_code == 400


def test_comment_rejects_text_over_1000_characters(coordinator, setup):
    assert comment(coordinator, setup["submission"]["id"], "a" * 1001).status_code == 400


def test_comment_rejects_criterion_from_another_assessment(coordinator, setup):
    other = create_open_assessment(coordinator, title="A different one")
    assert comment(coordinator, setup["submission"]["id"], "Hi", criterion_ids(other)[0]).status_code == 400


def test_student_cannot_post_feedback_comment(setup, student):
    assert comment(student, setup["submission"]["id"], "Nice").status_code == 403


# --- release and privacy ---------------------------------------------------


def mark_everything(coordinator, setup):
    first, second = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 12, second: 4}).status_code == 200


def test_student_does_not_see_marks_or_comments_before_release(coordinator, student, setup):
    mark_everything(coordinator, setup)
    comment(coordinator, setup["submission"]["id"], "Draft thoughts")
    body = student.get(f"/api/submissions/{setup['submission']['id']}").get_json()
    assert "marks" not in body
    assert "comments" not in body
    assert "total" not in body


def test_release_requires_every_criterion_marked(coordinator, setup):
    first, _ = setup["criteria"]
    put_marks(coordinator, setup["submission"]["id"], {first: 12})
    assert coordinator.post(f"/api/submissions/{setup['submission']['id']}/release").status_code == 400


def test_student_sees_marks_and_comments_after_release(coordinator, student, setup):
    mark_everything(coordinator, setup)
    comment(coordinator, setup["submission"]["id"], "Well argued.", setup["criteria"][0])
    assert coordinator.post(f"/api/submissions/{setup['submission']['id']}/release").status_code == 200
    body = student.get(f"/api/submissions/{setup['submission']['id']}").get_json()
    assert body["total"] == 16
    assert body["comments"][0]["text"] == "Well argued."


def test_release_twice_is_rejected(coordinator, setup):
    mark_everything(coordinator, setup)
    coordinator.post(f"/api/submissions/{setup['submission']['id']}/release")
    assert coordinator.post(f"/api/submissions/{setup['submission']['id']}/release").status_code == 400


def test_marks_and_comments_are_locked_after_release(coordinator, setup):
    mark_everything(coordinator, setup)
    coordinator.post(f"/api/submissions/{setup['submission']['id']}/release")
    first, _ = setup["criteria"]
    assert put_marks(coordinator, setup["submission"]["id"], {first: 1}).status_code == 400
    assert comment(coordinator, setup["submission"]["id"], "Too late").status_code == 400


def test_student_cannot_release_feedback(setup, student):
    assert student.post(f"/api/submissions/{setup['submission']['id']}/release").status_code == 403


def test_student_cannot_view_another_students_submission(setup, other_student):
    assert other_student.get(f"/api/submissions/{setup['submission']['id']}").status_code == 403


def test_other_coordinator_cannot_view_submission(setup, other_coordinator):
    assert other_coordinator.get(f"/api/submissions/{setup['submission']['id']}").status_code == 403


def test_unknown_submission_returns_not_found(coordinator):
    assert coordinator.get("/api/submissions/9999").status_code == 404


# --- coordinator overview --------------------------------------------------


def test_coordinator_lists_submissions_with_marking_status(coordinator, setup):
    mark_everything(coordinator, setup)
    listed = coordinator.get(f"/api/assessments/{setup['assessment']['id']}/submissions").get_json()
    assert [(s["id"], s["status"]) for s in listed] == [(setup["submission"]["id"], "marked")]


def test_other_coordinator_cannot_list_submissions(setup, other_coordinator):
    assert other_coordinator.get(f"/api/assessments/{setup['assessment']['id']}/submissions").status_code == 403
