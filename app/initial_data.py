from __future__ import annotations

from datetime import date

from sqlalchemy import inspect

from .extensions import db
from .models import AdventDay, AppSetting, Role, User


def ensure_initial_data() -> None:
    """Populate the database with default roles, users, and advent days."""
    inspector = inspect(db.engine)
    required_tables = {"roles", "users", "advent_days", "app_settings"}

    existing_tables = set(inspector.get_table_names())
    if not required_tables.issubset(existing_tables):
        # On first start create all tables based on the current models.
        db.create_all()
        inspector = inspect(db.engine)
        existing_tables = set(inspector.get_table_names())

    if not required_tables.issubset(existing_tables):
        # Abort seeding if tables are still missing (e.g. wrong database backend).
        return

    _ensure_roles()
    _ensure_admin()
    _ensure_advent_days()
    _ensure_phase_setting()


def _ensure_roles() -> None:
    if Role.query.count() == 0:
        db.session.add_all([Role(name="Admin"), Role(name="Benutzer")])
        db.session.commit()


def _ensure_admin() -> None:
    admin_role = Role.query.filter_by(name="Admin").first()
    if admin_role is None:
        admin_role = Role(name="Admin")
        db.session.add(admin_role)
        db.session.commit()

    if User.query.filter_by(username="admin").first() is None:
        admin = User(
            username="admin",
            first_name="Admin",
            last_name="Standard",
            email="admin@example.com",
            mobile_number=None,
            notify_by_email=False,
            role=admin_role,
        )
        admin.set_password("admin")
        db.session.add(admin)
        db.session.commit()


def _ensure_advent_days() -> None:
    initial_year = _determine_initial_year()
    if AdventDay.query.filter_by(season_year=initial_year).count() == 0:
        _create_advent_days_for_year(initial_year)


def _ensure_phase_setting() -> None:
    AppSetting.set_default("current_phase", "Planungsphase")


def _determine_initial_year() -> int:
    today = date.today()
    december_18 = date(today.year, 12, 18)
    return today.year if today < december_18 else today.year + 1


def _create_advent_days_for_year(year: int) -> None:
    days = [
        AdventDay(
            day_number=day,
            day_date=date(year, 12, day),
            season_year=year,
        )
        for day in range(1, 25)
    ]

    db.session.add_all(days)
    db.session.commit()


def ensure_year_exists(year: int) -> bool:
    """Ensure advent days for the given year exist. Returns True if created."""
    if AdventDay.query.filter_by(season_year=year).count() > 0:
        return False

    _create_advent_days_for_year(year)
    return True
