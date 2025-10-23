from __future__ import annotations

import hashlib
from flask_login import UserMixin

from .extensions import db, login_manager


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    users = db.relationship("User", back_populates="role")

    def __repr__(self) -> str:
        return f"<Role {self.name}>"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    first_name = db.Column(db.String(120), nullable=False)
    last_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=True)
    mobile_number = db.Column(db.String(32), nullable=True)
    password_hash = db.Column(db.String(64), nullable=False)
    notify_by_email = db.Column(db.Boolean, nullable=False, default=False)
    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)

    created_by = db.relationship(
        "User",
        foreign_keys=[created_by_id],
        remote_side=[id],
        backref="created_users",
    )
    role = db.relationship("Role", back_populates="users")
    advent_days = db.relationship(
        "AdventDay",
        back_populates="participant",
        order_by="AdventDay.day_number",
    )

    def set_password(self, password: str) -> None:
        """Store a SHA256 hash of the given password."""
        self.password_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()

    def check_password(self, password: str) -> bool:
        return self.password_hash == hashlib.sha256(password.encode("utf-8")).hexdigest()

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class AdventDay(db.Model):
    __tablename__ = "advent_days"
    __table_args__ = (
        db.UniqueConstraint(
            "season_year",
            "day_number",
            name="uq_advent_days_season_day",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    day_number = db.Column(db.Integer, nullable=False)
    day_date = db.Column(db.Date, nullable=False)
    season_year = db.Column(db.Integer, nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    production_ready = db.Column(db.Boolean, nullable=False, default=False)

    participant = db.relationship("User", back_populates="advent_days")

    def is_assigned(self) -> bool:
        return self.participant_id is not None

    def __repr__(self) -> str:
        return f"<AdventDay {self.season_year}-{self.day_number}>"


class AppSetting(db.Model):
    __tablename__ = "app_settings"

    key = db.Column(db.String(128), primary_key=True)
    value = db.Column(db.String(255), nullable=False)

    @classmethod
    def get(cls, key: str, default: str | None = None) -> str | None:
        setting = cls.query.filter_by(key=key).first()
        return setting.value if setting else default

    @classmethod
    def set(cls, key: str, value: str) -> None:
        setting = cls.query.filter_by(key=key).first()
        if setting:
            setting.value = value
        else:
            setting = cls(key=key, value=value)
            db.session.add(setting)
        db.session.commit()

    @classmethod
    def set_default(cls, key: str, value: str) -> None:
        if cls.query.filter_by(key=key).first() is None:
            cls.set(key, value)


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    return User.query.get(int(user_id))
