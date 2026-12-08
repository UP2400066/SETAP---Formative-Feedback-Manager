"""Account registration, login and logout tests."""
from app.extensions import db
from app.models import User

REGISTER = {"username": "newstudent", "email": "new@example.com", "password": "password123"}


def test_register_creates_student(client):
    response = client.post("/api/register", json=REGISTER)
    assert response.status_code == 201
    assert response.get_json()["role"] == "student"


def test_register_ignores_requested_role(client, app):
    """A person cannot make themselves a coordinator by sending a role."""
    response = client.post("/api/register", json={**REGISTER, "role": "coordinator"})
    assert response.status_code == 201
    assert response.get_json()["role"] == "student"


def test_register_stores_only_a_password_hash(client, app):
    client.post("/api/register", json=REGISTER)
    with app.app_context():
        user = User.query.filter_by(username="newstudent").one()
        assert user.password_hash != REGISTER["password"]
        assert REGISTER["password"] not in user.password_hash


def test_register_rejects_duplicate_username(client):
    client.post("/api/register", json=REGISTER)
    response = client.post("/api/register", json={**REGISTER, "email": "other@example.com"})
    assert response.status_code == 400


def test_register_rejects_duplicate_email(client):
    client.post("/api/register", json=REGISTER)
    response = client.post("/api/register", json={**REGISTER, "username": "anotherone"})
    assert response.status_code == 400


def test_register_rejects_short_password(client):
    response = client.post("/api/register", json={**REGISTER, "password": "short"})
    assert response.status_code == 400


def test_login_with_correct_credentials(client):
    client.post("/api/register", json=REGISTER)
    response = client.post("/api/login", json={"username": "newstudent", "password": "password123"})
    assert response.status_code == 200
    assert client.get("/api/me").get_json()["username"] == "newstudent"


def test_login_with_wrong_password(client):
    client.post("/api/register", json=REGISTER)
    response = client.post("/api/login", json={"username": "newstudent", "password": "wrongpass1"})
    assert response.status_code == 401


def test_login_with_unknown_user(client):
    response = client.post("/api/login", json={"username": "nobody1", "password": "password123"})
    assert response.status_code == 401


def test_logout_ends_session(student):
    assert student.post("/api/logout").status_code == 200
    assert student.get("/api/me").status_code == 401


def test_logout_when_not_logged_in(client):
    assert client.post("/api/logout").status_code == 401


def test_protected_route_needs_login(client):
    assert client.get("/api/assessments").status_code == 401


def test_users_table_unaffected_by_failed_registration(client, app):
    client.post("/api/register", json={**REGISTER, "password": "short"})
    with app.app_context():
        assert db.session.query(User).count() == 0
