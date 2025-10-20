from app.extensions import db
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
