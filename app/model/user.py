"""Database models for user authentication."""

from app import db


class Users(db.Model):
    """Registered API user."""

    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    admin = db.Column(db.Boolean, default=False, nullable=False)

    @classmethod
    def find_by_username(cls, username: str):
        """Return the first user matching the given username, or None."""
        return cls.query.filter_by(name=username).first()
