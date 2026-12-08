import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import User

PASSWORD = "password123"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


def _signed_in_client(app, username, role):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com", role=role)
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()
    client = app.test_client()
    response = client.post("/api/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    return client


@pytest.fixture
def coordinator(app):
    return _signed_in_client(app, "coord01", "coordinator")


@pytest.fixture
def other_coordinator(app):
    return _signed_in_client(app, "coord02", "coordinator")


@pytest.fixture
def student(app):
    return _signed_in_client(app, "student01", "student")


@pytest.fixture
def other_student(app):
    return _signed_in_client(app, "student02", "student")


@pytest.fixture
def client(app):
    """An anonymous (not logged in) client."""
    return app.test_client()
