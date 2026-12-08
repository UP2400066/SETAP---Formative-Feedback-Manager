"""Database models"""
from datetime import UTC, datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


def utcnow():
    return datetime.now(UTC).replace(tzinfo=None)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(12), nullable=False, default="student")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    status = db.Column(db.String(10), nullable=False, default="draft")
    deadline = db.Column(db.DateTime, nullable=False)
    late_deadline = db.Column(db.DateTime, nullable=True)
    coordinator_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    criteria = db.relationship(
        "Criterion", backref="assessment", cascade="all, delete-orphan", order_by="Criterion.id"
    )

    @property
    def total_marks(self):
        return sum(c.max_mark for c in self.criteria)


class Criterion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    max_mark = db.Column(db.Integer, nullable=False)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessment.id"), nullable=False, index=True)


class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessment.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    attempt = db.Column(db.Integer, nullable=False)
    url = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="submitted")
    late = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    assessment = db.relationship("Assessment")
    marks = db.relationship("Mark", backref="submission", cascade="all, delete-orphan")
    comments = db.relationship(
        "Comment", backref="submission", cascade="all, delete-orphan", order_by="Comment.id"
    )


class Mark(db.Model):
    __table_args__ = (db.UniqueConstraint("submission_id", "criterion_id"),)
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submission.id"), nullable=False, index=True)
    criterion_id = db.Column(db.Integer, db.ForeignKey("criterion.id"), nullable=False)
    value = db.Column(db.Integer, nullable=False)


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submission.id"), nullable=False, index=True)
    criterion_id = db.Column(db.Integer, db.ForeignKey("criterion.id"), nullable=True)
    author_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    text = db.Column(db.String(1000), nullable=False)
    released = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
