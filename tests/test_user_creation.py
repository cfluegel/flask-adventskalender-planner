from app.extensions import db, mail
from app.models import AdventDay, Role, User


def login_admin(client) -> None:
    response = client.post(
        "/login",
        data={"username": "admin", "password": "admin"},
        follow_redirects=True,
    )
    assert response.status_code == 200


def _extract_row(html: str, username: str) -> str:
    start = html.index(username)
    row_start = html.rfind("<tr", 0, start)
    row_end = html.index("</tr>", start)
    return html[row_start:row_end]


def _create_standard_user(client, role_id: int, username: str, password: str = "Passw0rd!") -> None:
    client.post(
        "/admin/benutzer",
        data={
            "username": username,
            "first_name": "Vorname",
            "last_name": "Nachname",
            "email": "",
            "mobile_number": "",
            "password": password,
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )


def test_created_by_set_on_new_user(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    new_username = "emma.smith"
    response = client.post(
        "/admin/benutzer",
        data={
            "username": new_username,
            "first_name": "Emma",
            "last_name": "Smith",
            "email": "",
            "mobile_number": "",
            "password": "Passw0rd!",
            "role_id": role_id,
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        created_user = User.query.filter_by(username=new_username).first()
        assert created_user is not None
        assert created_user.created_by is not None
        assert created_user.created_by.username == "admin"


def test_admin_users_page_shows_creator_username(app, client):
    with app.app_context():
        admin_user = User.query.filter_by(username="admin").first()
        assert admin_user is not None
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None

        manual_user = User(
            username="laura",
            first_name="Laura",
            last_name="Tester",
            email="laura@example.com",
            mobile_number="12345678",
            role=role,
            created_by=admin_user,
        )
        manual_user.set_password("Another1!")
        db.session.add(manual_user)
        db.session.commit()

    login_admin(client)
    response = client.get("/admin/benutzer")
    assert response.status_code == 200

    html = response.get_data(as_text=True)
    assert "Erstellt von" in html

    laura_row = _extract_row(html, "laura")
    assert ">admin<" in laura_row


def test_create_standard_user_records_details(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    response = client.post(
        "/admin/benutzer",
        data={
            "username": "max",
            "first_name": "Max",
            "last_name": "Muster",
            "email": "",
            "mobile_number": "",
            "password": "TopSecret1!",
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        user = User.query.filter_by(username="max").first()
        assert user is not None
        assert user.email is None
        assert user.mobile_number is None
        assert user.role.name == "Benutzer"
        assert user.created_by is not None
        assert user.created_by.username == "admin"


def test_auto_generates_username_from_names(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None

    response = client.post(
        "/admin/benutzer",
        data={
            "username": "",
            "first_name": "Franz",
            "last_name": "Müller",
            "email": "",
            "mobile_number": "",
            "password": "Secret12!",
            "role_id": str(role.id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        user = User.query.filter_by(first_name="Franz", last_name="Müller").first()
        assert user is not None
        assert user.username == "fmueller"


def test_auto_generated_username_handles_duplicates(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    for _ in range(2):
        response = client.post(
            "/admin/benutzer",
            data={
                "username": "",
                "first_name": "Fiona",
                "last_name": "Müller",
                "email": "",
                "mobile_number": "",
                "password": "Secret12!",
                "role_id": str(role_id),
            },
            follow_redirects=True,
        )
        assert response.status_code == 200

    with app.app_context():
        usernames = {
            user.username
            for user in User.query.filter(User.first_name == "Fiona", User.last_name == "Müller").all()
        }
        assert usernames == {"fmueller", "fmueller2"}


def test_assign_day_to_participant(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None

        participant = User(
            username="participant",
            first_name="Paula",
            last_name="Teilnehmerin",
            email=None,
            mobile_number=None,
            role=role,
            created_by=None,
        )
        participant.set_password("StrongPass2!")
        db.session.add(participant)
        db.session.commit()

        day = (
            AdventDay.query.order_by(AdventDay.season_year, AdventDay.day_number)
            .first()
        )
        assert day is not None
        year = day.season_year
        day_id = day.id
        participant_id = participant.id

    prefix = f"assign-{day_id}"
    response = client.post(
        f"/admin/kalender/{year}/tag/{day_id}/zuweisen",
        data={
            f"{prefix}-day_id": str(day_id),
            f"{prefix}-user_id": str(participant_id),
            f"{prefix}-submit": "Speichern",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated_day = AdventDay.query.get(day_id)
        assert updated_day is not None
        assert updated_day.participant_id == participant_id


def test_edit_user_can_update_password(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    username = "change.me"
    client.post(
        "/admin/benutzer",
        data={
            "username": username,
            "first_name": "Change",
            "last_name": "Me",
            "email": "",
            "mobile_number": "",
            "password": "Initial1!",
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username=username).first()
        assert user is not None
        user_id = user.id
        assert user.check_password("Initial1!")

    new_password = "UpdatedPass2!"
    response = client.post(
        f"/admin/benutzer/{user_id}/bearbeiten",
        data={
            "username": username,
            "first_name": "Change",
            "last_name": "Me",
            "email": "",
            "mobile_number": "",
            "password": new_password,
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated_user = User.query.get(user_id)
        assert updated_user is not None
        assert updated_user.check_password(new_password)


def test_edit_user_without_password_keeps_existing(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    username = "keep.password"
    initial_password = "KeepMe1!"
    client.post(
        "/admin/benutzer",
        data={
            "username": username,
            "first_name": "Keep",
            "last_name": "Password",
            "email": "",
            "mobile_number": "",
            "password": initial_password,
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username=username).first()
        assert user is not None
        user_id = user.id
        assert user.check_password(initial_password)

    response = client.post(
        f"/admin/benutzer/{user_id}/bearbeiten",
        data={
            "username": username,
            "first_name": "Keep",
            "last_name": "Password",
            "email": "",
            "mobile_number": "",
            "password": "",
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        unchanged_user = User.query.get(user_id)
        assert unchanged_user is not None
        assert unchanged_user.check_password(initial_password)


def test_edit_user_updates_names(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    username = "rename.me"
    client.post(
        "/admin/benutzer",
        data={
            "username": username,
            "first_name": "Original",
            "last_name": "Name",
            "email": "",
            "mobile_number": "",
            "password": "ChangeIt2!",
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username=username).first()
        assert user is not None
        user_id = user.id

    response = client.post(
        f"/admin/benutzer/{user_id}/bearbeiten",
        data={
            "username": username,
            "first_name": "Geändert",
            "last_name": "Nachname",
            "email": "",
            "mobile_number": "",
            "password": "",
            "role_id": str(role_id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated_user = User.query.get(user_id)
        assert updated_user is not None
        assert updated_user.first_name == "Geändert"
        assert updated_user.last_name == "Nachname"


def test_admin_can_delete_user(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None

    response = client.post(
        "/admin/benutzer",
        data={
            "username": "",
            "first_name": "Lena",
            "last_name": "Loesch",
            "email": "",
            "mobile_number": "",
            "password": "DeleteMe3!",
            "role_id": str(role.id),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        user = User.query.filter_by(first_name="Lena", last_name="Loesch").first()
        assert user is not None
        user_id = user.id

    response = client.post(
        f"/admin/benutzer/{user_id}/loeschen",
        data={"user_id": str(user_id), "submit": "Löschen"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        assert User.query.get(user_id) is None


def test_admin_calendar_contains_assignment_warning(app, client):
    login_admin(client)
    response = client.get("/admin/kalender", follow_redirects=True)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "ist bereits einem anderen Tag zugewiesen" in html


def test_participant_can_update_production_status(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id
        day = AdventDay.query.filter_by(participant_id=None).first()
        assert day is not None
        day_id = day.id
        season_year = day.season_year

    username = "production.user"
    password = "SecurePass9!"
    _create_standard_user(client, role_id, username, password)

    with app.app_context():
        user = User.query.filter_by(username=username).first()
        assert user is not None
        day = AdventDay.query.get(day_id)
        assert day is not None
        day.participant = user
        day.production_ready = False
        db.session.commit()

    client.get("/logout", follow_redirects=True)
    login_response = client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
    assert login_response.status_code == 200

    response = client.post(
        f"/profil/tag/{day_id}/herstellung",
        data={
            f"day-{day_id}-day_id": str(day_id),
            f"day-{day_id}-production_done": "y",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated_day = AdventDay.query.get(day_id)
        assert updated_day is not None
        assert updated_day.production_ready is True

    client.get("/logout", follow_redirects=True)
    login_admin(client)
    calendar_response = client.get(f"/admin/kalender/{season_year}")
    assert calendar_response.status_code == 200
    html = calendar_response.get_data(as_text=True)
    assert "<th>Hergestellt</th>" in html
    row = _extract_row(html, username)
    assert row.count(">Ja<") >= 2


def test_new_user_notification_email(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id

    password = "InfoMail8!"
    with mail.record_messages() as outbox:
        response = client.post(
            "/admin/benutzer",
            data={
                "username": "mailuser",
                "first_name": "Mail",
                "last_name": "Tester",
                "email": "mail@example.com",
                "mobile_number": "",
                "notify_by_email": "y",
                "password": password,
                "role_id": str(role_id),
            },
            follow_redirects=True,
        )

    assert response.status_code == 200
    assert len(outbox) == 1
    message = outbox[0]
    assert message.recipients == ["mail@example.com"]
    assert "mailuser" in message.body
    assert password in message.body


def test_phase_change_sends_notifications(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        user = User(
            username="phase.notify",
            first_name="Phase",
            last_name="Notify",
            email="phase@example.com",
            notify_by_email=True,
            role=role,
        )
        user.set_password("SecretPhase1!")
        db.session.add(user)
        db.session.commit()

    with mail.record_messages() as outbox:
        response = client.post(
            "/admin",
            data={"phase-phase": "Umsetzungsphase", "phase-submit": "Phase übernehmen"},
            follow_redirects=True,
        )

    assert response.status_code == 200
    assert len(outbox) == 1
    message = outbox[0]
    assert message.recipients == ["phase@example.com"]
    assert message.subject == "Phasewechsel: Umsetzungsphase"
    assert "Umsetzungsphase" in message.body


def test_phase_change_to_auspacken_adds_greeting(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        user = User(
            username="phase.holiday",
            first_name="Phase",
            last_name="Holiday",
            email="holiday@example.com",
            notify_by_email=True,
            role=role,
        )
        user.set_password("SecretPhase2!")
        db.session.add(user)
        db.session.commit()

    with mail.record_messages() as outbox:
        response = client.post(
            "/admin",
            data={"phase-phase": "Auspacken", "phase-submit": "Phase übernehmen"},
            follow_redirects=True,
        )

    assert response.status_code == 200
    assert len(outbox) == 1
    message = outbox[0]
    assert message.recipients == ["holiday@example.com"]
    assert message.subject == "Phasewechsel: Auspacken"
    assert "Auspacken" in message.body
    assert "Freude" in message.body or "frohe" in message.body.lower()


def test_production_status_update_requires_assignment(app, client):
    login_admin(client)

    with app.app_context():
        role = Role.query.filter_by(name="Benutzer").first()
        assert role is not None
        role_id = role.id
        day = AdventDay.query.filter_by(participant_id=None).first()
        assert day is not None
        day_id = day.id

    assigned_username = "assigned.user"
    other_username = "other.user"
    password = "AnotherPass3!"
    _create_standard_user(client, role_id, assigned_username, password)
    _create_standard_user(client, role_id, other_username, password)

    with app.app_context():
        assigned_user = User.query.filter_by(username=assigned_username).first()
        assert assigned_user is not None
        day = AdventDay.query.get(day_id)
        assert day is not None
        day.participant = assigned_user
        day.production_ready = False
        db.session.commit()

    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"username": other_username, "password": password}, follow_redirects=True)

    response = client.post(
        f"/profil/tag/{day_id}/herstellung",
        data={
            f"day-{day_id}-day_id": str(day_id),
            f"day-{day_id}-production_done": "y",
        },
        follow_redirects=False,
    )
    assert response.status_code == 403
