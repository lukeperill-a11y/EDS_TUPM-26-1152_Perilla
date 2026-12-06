from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Account model continued from Laboratory Activity 10 (Student model removed: no longer needed)."""
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)  # werkzeug password hash, never plaintext

    def __repr__(self):
        return f'<User {self.email}>'
