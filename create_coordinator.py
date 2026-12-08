"""Create a coordinator account (self-registration only makes students).

Usage on cli:  python create_coordinator.py username email password
Uses DATABASE_URL if is set, otherwise the local SQLite file
"""
import sys

from app import create_app
from app.extensions import db
from app.models import User
from app.services.validation import (
    ValidationError,
    validate_email,
    validate_password,
    validate_username,
)


def main():
    if len(sys.argv) != 4:
        sys.exit("Usage: python create_coordinator.py username email password")
    try:
        username = validate_username(sys.argv[1])
        email = validate_email(sys.argv[2])
        password = validate_password(sys.argv[3])
    except ValidationError as error:
        sys.exit(f"Invalid input: {error}")

    app = create_app()
    with app.app_context():
        if User.query.filter((User.username == username) | (User.email == email)).first():
            sys.exit("That username or email already exists.")
        user = User(username=username, email=email, role="coordinator")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
    print(f"Created coordinator '{username}'.")


if __name__ == "__main__":
    main()
