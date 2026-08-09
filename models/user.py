"""
User model with authentication helpers.
"""

from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from database import query_db, execute_db


class User(UserMixin):
    """Flask-Login user wrapper backed by the users table."""

    def __init__(self, id, name, email, password_hash, role, is_active,
                 is_verified, profile_picture, theme_preference,
                 created_at, last_login):
        self.id = id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.is_active_flag = bool(is_active)
        self.is_verified = bool(is_verified)
        self.profile_picture = profile_picture
        self.theme_preference = theme_preference
        self.created_at = created_at
        self.last_login = last_login

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return self.is_active_flag

    def get_id(self):
        return str(self.id)

    def is_admin(self):
        return self.role == "admin"

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)
        execute_db(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (self.password_hash, self.id),
        )

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    @staticmethod
    def get(user_id):
        row = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
        return User.from_row(row) if row else None

    @staticmethod
    def get_by_email(email):
        row = query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)
        return User.from_row(row) if row else None

    @staticmethod
    def all():
        rows = query_db("SELECT * FROM users ORDER BY created_at DESC")
        return [User.from_row(r) for r in rows]

    @staticmethod
    def from_row(row):
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=row["is_active"],
            is_verified=row["is_verified"],
            profile_picture=row["profile_picture"],
            theme_preference=row["theme_preference"],
            created_at=row["created_at"],
            last_login=row["last_login"],
        )

    @staticmethod
    def create(name, email, password, role="user"):
        return execute_db(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password), role),
        )

    def update_last_login(self):
        execute_db(
            "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
            (self.id,),
        )

    def update_profile(self, name, profile_picture=None, theme_preference=None):
        if profile_picture:
            execute_db(
                "UPDATE users SET name = ?, profile_picture = ?, theme_preference = ? WHERE id = ?",
                (name, profile_picture, theme_preference or self.theme_preference, self.id),
            )
            self.profile_picture = profile_picture
        else:
            execute_db(
                "UPDATE users SET name = ?, theme_preference = ? WHERE id = ?",
                (name, theme_preference or self.theme_preference, self.id),
            )
        self.name = name
        if theme_preference:
            self.theme_preference = theme_preference

    def set_role(self, role):
        execute_db("UPDATE users SET role = ? WHERE id = ?", (role, self.id))
        self.role = role

    def set_active(self, active):
        execute_db("UPDATE users SET is_active = ? WHERE id = ?", (int(active), self.id))
        self.is_active_flag = active
