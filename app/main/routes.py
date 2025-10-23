from __future__ import annotations

from datetime import date
import re
import unicodedata

from sqlalchemy import func

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.orm import joinedload

from . import main_bp
from .forms import (
    AssignDayForm,
    DayProductionStatusForm,
    CreateNextYearForm,
    LoginForm,
    PhaseSelectionForm,
    UserCreateForm,
    UserDeleteForm,
    UserEditForm,
    UnassignDayForm,
)
from ..extensions import db
from ..mail_service import notify_new_user_async, notify_phase_change_async
from ..initial_data import ensure_year_exists
from ..models import AdventDay, AppSetting, Role, User


PHASES = [
    {
        "name": "Planungsphase",
        "description": "Teilnehmende finden und Tage vergeben.",
        "starts": "August",
        "ends": "September",
    },
    {
        "name": "Umsetzungsphase",
        "description": "Ideen ausarbeiten und 24 Geschenke vorbereiten.",
        "starts": "Oktober",
        "ends": "November",
    },
    {
        "name": "Verteilung",
        "description": "Alle Beiträge einsammeln und auf die Kalender verteilen.",
        "starts": "Ende November",
        "ends": "Anfang Dezember",
    },
    {
        "name": "Auspacken",
        "description": "Vom 1. bis 24. Dezember jeden Tag gemeinsam öffnen.",
        "starts": "1. Dezember",
        "ends": "24. Dezember",
    },
]


def _current_phase_name() -> str:
    return AppSetting.get("current_phase", PHASES[0]["name"])


def _is_admin() -> bool:
    return (
        current_user.is_authenticated
        and getattr(current_user.role, "name", None) == "Admin"
    )


def _available_years() -> list[int]:
    rows = (
        db.session.query(AdventDay.season_year)
        .distinct()
        .order_by(AdventDay.season_year)
        .all()
    )
    return [year for (year,) in rows]


def _select_display_year(years: list[int]) -> int | None:
    if not years:
        return None
    current_year = date.today().year
    if current_year in years:
        return current_year
    return years[-1]


def _next_year_to_initialize(years: list[int]) -> int:
    if years:
        return max(years) + 1
    return date.today().year


def _normalize_for_username(value: str) -> str:
    sanitized = (value or "").strip().lower()
    sanitized = (
        sanitized.replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )
    normalized = unicodedata.normalize("NFKD", sanitized)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", ascii_only)


def _generate_unique_username(first_name: str, last_name: str) -> str:
    base_first = _normalize_for_username(first_name)[:1]
    base_last = _normalize_for_username(last_name)
    base = (base_first + base_last) or "user"

    candidate = base
    suffix = 2
    while User.query.filter_by(username=candidate).first():
        candidate = f"{base}{suffix}"
        suffix += 1
    return candidate


@main_bp.app_context_processor
def inject_globals() -> dict[str, int]:
    return {
        "current_year": date.today().year,
        "is_admin": _is_admin(),
    }


@main_bp.route("/")
def index():
    years = _available_years()
    active_year = _select_display_year(years)
    advent_days = []
    if active_year is not None:
        advent_days = (
            AdventDay.query.filter_by(season_year=active_year)
            .order_by(AdventDay.day_number)
            .all()
        )

    assigned = sum(1 for day in advent_days if day.is_assigned())
    available = len(advent_days) - assigned

    return render_template(
        "index.html",
        advent_days=advent_days,
        assigned=assigned,
        available=available,
        current_phase=_current_phase_name(),
        active_year=active_year,
    )

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Erfolgreich angemeldet.', 'success')
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('main.index')
            return redirect(next_page)
        flash('Ungültige Anmeldedaten.', 'danger')

    return render_template('login.html', form=form)

@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Du wurdest abgemeldet.', 'info')
    return redirect(url_for('main.index'))


@main_bp.route("/status")
def status():
    current_phase = _current_phase_name()
    return render_template("status.html", phases=PHASES, current_phase=current_phase)


@main_bp.route("/profil")
@login_required
def profile():
    forms: dict[int, DayProductionStatusForm] = {}
    for day in current_user.advent_days:
        form = DayProductionStatusForm(prefix=f"day-{day.id}")
        form.day_id.data = str(day.id)
        form.production_done.data = day.production_ready
        forms[day.id] = form

    return render_template("profile.html", user=current_user, production_forms=forms)


@main_bp.post("/profil/tag/<int:day_id>/herstellung")
@login_required
def update_production_status(day_id: int):
    day = AdventDay.query.get_or_404(day_id)
    if day.participant_id != current_user.id:
        abort(403)

    form = DayProductionStatusForm(prefix=f"day-{day.id}")
    if not form.validate_on_submit():
        flash("Ungültige Eingabe.", "danger")
        return redirect(url_for("main.profile"))

    try:
        submitted_day_id = int(form.day_id.data)
    except (TypeError, ValueError):
        flash("Ungültige Eingabe.", "danger")
        return redirect(url_for("main.profile"))

    if submitted_day_id != day_id:
        flash("Ungültige Eingabe.", "danger")
        return redirect(url_for("main.profile"))

    day.production_ready = bool(form.production_done.data)
    db.session.commit()
    flash("Herstellungsstatus aktualisiert.", "success")
    return redirect(url_for("main.profile"))


@main_bp.route("/admin", methods=["GET", "POST"])
@login_required
def admin_dashboard():
    if not _is_admin():
        abort(403)

    phase_form = PhaseSelectionForm(prefix="phase")
    next_year_form = CreateNextYearForm(prefix="next")

    phase_form.phase.choices = [(phase["name"], phase["name"]) for phase in PHASES]

    if phase_form.submit.data and phase_form.validate_on_submit():
        selected_phase = phase_form.phase.data
        AppSetting.set("current_phase", selected_phase)
        recipients = [
            user.email
            for user in User.query.filter(
                User.notify_by_email.is_(True),
                User.email.isnot(None),
            ).all()
        ]
        notify_phase_change_async(selected_phase, recipients)
        flash("Phase wurde aktualisiert.", "success")
        return redirect(url_for("main.admin_dashboard"))

    years = _available_years()
    next_year_to_initialize = _next_year_to_initialize(years)
    next_year_exists = next_year_to_initialize in years

    if next_year_form.submit.data and next_year_form.validate_on_submit():
        created = ensure_year_exists(next_year_to_initialize)
        if created:
            flash(f"Kalendertage für {next_year_to_initialize} wurden angelegt.", "success")
        else:
            flash(f"Kalendertage für {next_year_to_initialize} existieren bereits.", "info")
        return redirect(url_for("main.admin_dashboard"))

    if request.method == "GET":
        phase_form.phase.data = _current_phase_name()

    return render_template(
        "admin_dashboard.html",
        phase_form=phase_form,
        next_year_form=next_year_form,
        phases=PHASES,
        current_phase=_current_phase_name(),
        years=years,
        next_year_to_initialize=next_year_to_initialize,
        next_year_exists=next_year_exists,
    )


@main_bp.route("/admin/uebersicht")
@login_required
def admin_overview_redirect():
    if not _is_admin():
        abort(403)
    return redirect(url_for("main.admin_dashboard"))


@main_bp.route("/admin/benutzer", methods=["GET", "POST"])
@login_required
def admin_users():
    if not _is_admin():
        abort(403)

    form = UserCreateForm()
    roles = Role.query.order_by(Role.name).all()
    form.role_id.choices = [(role.id, role.name) for role in roles]

    default_role = next((role for role in roles if role.name.lower() == "benutzer"), None)
    if default_role:
        form.role_id.default = default_role.id
        if request.method == "GET":
            form.role_id.data = default_role.id

    if form.validate_on_submit():
        username_value = (form.username.data or "").strip()
        first_name_value = form.first_name.data.strip()
        last_name_value = form.last_name.data.strip()
        email_value = (form.email.data or "").strip()
        mobile_value = (form.mobile_number.data or "").strip()
        notify_value = bool(form.notify_by_email.data) and bool(email_value)
        raw_password = form.password.data

        form.username.data = username_value
        form.first_name.data = first_name_value
        form.last_name.data = last_name_value
        form.email.data = email_value
        form.mobile_number.data = mobile_value

        provided_username = bool(username_value)

        if provided_username and User.query.filter_by(username=username_value).first():
            flash("Benutzername ist bereits vergeben.", "danger")
        elif email_value and User.query.filter_by(email=email_value).first():
            flash("E-Mail ist bereits vergeben.", "danger")
        else:
            role = Role.query.get(form.role_id.data)
            if role is None:
                flash("Ausgewählte Rolle existiert nicht.", "danger")
            else:
                if not username_value:
                    username_value = _generate_unique_username(first_name_value, last_name_value)

                new_user = User(
                    username=username_value,
                    first_name=first_name_value,
                    last_name=last_name_value,
                    email=email_value or None,
                    mobile_number=mobile_value or None,
                    notify_by_email=notify_value,
                    created_by=current_user if current_user.is_authenticated else None,
                    role=role,
                )
                new_user.set_password(raw_password)
                db.session.add(new_user)
                db.session.commit()
                notify_new_user_async(new_user.username, raw_password, new_user.email, new_user.notify_by_email)
                flash(f"Benutzer {new_user.username} wurde erstellt.", "success")
                return redirect(url_for("main.admin_users"))

    users = (
        User.query.options(
            joinedload(User.role),
            joinedload(User.created_by),
        )
        .order_by(User.username)
        .all()
    )
    delete_form = UserDeleteForm()

    return render_template(
        "admin_users.html",
        form=form,
        delete_form=delete_form,
        users=users,
    )


@main_bp.post("/admin/benutzer/<int:user_id>/loeschen")
@login_required
def admin_delete_user(user_id: int):
    if not _is_admin():
        abort(403)

    form = UserDeleteForm()
    if not form.validate_on_submit() or int(form.user_id.data) != user_id:
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_users"))

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("Du kannst dein eigenes Konto nicht löschen.", "danger")
        return redirect(url_for("main.admin_users"))
    if user.role.name == "Admin" and User.query.join(Role).filter(Role.name == "Admin").count() == 1:
        flash("Der letzte Administrator kann nicht gelöscht werden.", "danger")
        return redirect(url_for("main.admin_users"))

    db.session.delete(user)
    db.session.commit()
    flash(f"Benutzer {user.username} wurde gelöscht.", "success")
    return redirect(url_for("main.admin_users"))


@main_bp.route("/admin/benutzer/<int:user_id>/bearbeiten", methods=["GET", "POST"])
@login_required
def admin_edit_user(user_id: int):
    if not _is_admin():
        abort(403)

    user = User.query.get_or_404(user_id)

    form = UserEditForm()
    roles = Role.query.order_by(Role.name).all()
    form.role_id.choices = [(role.id, role.name) for role in roles]

    if request.method == "GET":
        form.username.data = user.username
        form.first_name.data = user.first_name
        form.last_name.data = user.last_name
        form.email.data = user.email or ""
        form.mobile_number.data = user.mobile_number or ""
        form.role_id.data = user.role_id
        form.notify_by_email.data = user.notify_by_email

    if form.validate_on_submit():
        email_value = (form.email.data or "").strip()
        mobile_value = (form.mobile_number.data or "").strip()
        notify_value = bool(form.notify_by_email.data)
        form.email.data = email_value
        form.mobile_number.data = mobile_value

        existing_user = User.query.filter(User.username == form.username.data, User.id != user.id).first()
        if existing_user:
            form.username.errors.append("Benutzername ist bereits vergeben.")
        else:
            existing_mail = None
            if email_value:
                existing_mail = User.query.filter(User.email == email_value, User.id != user.id).first()
            if existing_mail:
                form.email.errors.append("E-Mail ist bereits vergeben.")
            else:
                role = Role.query.get(form.role_id.data)
                if role is None:
                    flash("Ausgewählte Rolle existiert nicht.", "danger")
                else:
                    user.username = form.username.data
                    user.first_name = form.first_name.data
                    user.last_name = form.last_name.data
                    user.email = email_value or None
                    user.mobile_number = mobile_value or None
                    user.notify_by_email = notify_value and bool(email_value)
                    user.role = role
                    password_value = form.password.data or ""
                    if password_value.strip():
                        user.set_password(password_value)

                    db.session.commit()
                    flash("Benutzerdaten wurden aktualisiert.", "success")
                    return redirect(url_for("main.admin_users"))

    return render_template("admin_user_edit.html", form=form, user=user)


@main_bp.route("/admin/kalender/")
@main_bp.route("/admin/kalender/<int:year>")
@login_required
def admin_calendar(year: int | None = None):
    if not _is_admin():
        abort(403)

    years = _available_years()

    if not years:
        return render_template(
            "admin_calendar.html",
            years=[],
            selected_year=None,
            advent_days=[],
        )

    if year is None:
        selected_year = _select_display_year(years)
    else:
        if year not in years:
            flash("Für dieses Jahr liegen keine Daten vor.", "warning")
            return redirect(url_for("main.admin_calendar"))
        selected_year = year

    advent_days = (
        AdventDay.query.filter_by(season_year=selected_year)
        .order_by(AdventDay.day_number)
        .all()
    )

    users = User.query.order_by(User.username).all()
    user_choices = [
        (user.id, f"{user.get_full_name()} ({user.username})") for user in users
    ]

    assign_forms: dict[int, AssignDayForm] = {}
    unassign_forms: dict[int, UnassignDayForm] = {}

    for day in advent_days:
        assign_form = AssignDayForm(prefix=f"assign-{day.id}")
        assign_form.user_id.choices = user_choices
        assign_form.day_id.data = day.id
        if day.participant_id:
            assign_form.user_id.data = day.participant_id
        assign_forms[day.id] = assign_form

        if day.participant_id:
            unassign_form = UnassignDayForm(prefix=f"unassign-{day.id}")
            unassign_form.day_id.data = day.id
            unassign_forms[day.id] = unassign_form

    assignment_counts = dict(
        db.session.query(AdventDay.participant_id, func.count())
        .filter(AdventDay.participant_id.isnot(None))
        .group_by(AdventDay.participant_id)
        .all()
    )

    return render_template(
        "admin_calendar.html",
        years=years,
        selected_year=selected_year,
        advent_days=advent_days,
        assign_forms=assign_forms,
        unassign_forms=unassign_forms,
        assignment_counts=assignment_counts,
    )


@main_bp.post("/admin/kalender/<int:year>/tag/<int:day_id>/zuweisen")
@login_required
def admin_assign_day(year: int, day_id: int):
    if not _is_admin():
        abort(403)

    form = AssignDayForm(prefix=f"assign-{day_id}", meta={"csrf": False})
    users = User.query.order_by(User.username).all()
    form.user_id.choices = [
        (user.id, f"{user.get_full_name()} ({user.username})") for user in users
    ]

    if not form.validate_on_submit():
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    try:
        submitted_day_id = int(form.day_id.data)
    except (TypeError, ValueError):
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    if submitted_day_id != day_id:
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    day = AdventDay.query.filter_by(id=day_id, season_year=year).first()
    if day is None:
        flash("Kalendertag wurde nicht gefunden.", "danger")
        return redirect(url_for("main.admin_calendar"))

    user = User.query.get(form.user_id.data)
    if user is None:
        flash("Benutzer wurde nicht gefunden.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))
    if user.username == "admin":
        flash("Der Standard-Admin kann nicht zugewiesen werden.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    previous_participant_id = day.participant_id
    day.participant = user
    if previous_participant_id != user.id:
        day.production_ready = False
    db.session.commit()
    flash(f"Tag {day.day_number} ist jetzt {user.get_full_name()} zugewiesen.", "success")
    return redirect(url_for("main.admin_calendar", year=year))


@main_bp.post("/admin/kalender/<int:year>/tag/<int:day_id>/freigeben")
@login_required
def admin_unassign_day(year: int, day_id: int):
    if not _is_admin():
        abort(403)

    form = UnassignDayForm(prefix=f"unassign-{day_id}", meta={"csrf": False})
    if not form.validate_on_submit():
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    try:
        submitted_day_id = int(form.day_id.data)
    except (TypeError, ValueError):
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    if submitted_day_id != day_id:
        flash("Ungültige Anfrage.", "danger")
        return redirect(url_for("main.admin_calendar", year=year))

    day = AdventDay.query.filter_by(id=day_id, season_year=year).first()
    if day is None:
        flash("Kalendertag wurde nicht gefunden.", "danger")
        return redirect(url_for("main.admin_calendar"))

    if not day.is_assigned():
        flash("Dieser Tag ist bereits frei.", "info")
        return redirect(url_for("main.admin_calendar", year=year))

    previous_user = day.participant.get_full_name() if day.participant else "jemandem"
    day.participant = None
    day.production_ready = False
    db.session.commit()
    flash(f"Zuweisung für Tag {day.day_number} ({previous_user}) wurde entfernt.", "success")
    return redirect(url_for("main.admin_calendar", year=year))
