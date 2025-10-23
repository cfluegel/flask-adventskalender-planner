from __future__ import annotations

from threading import Thread

from flask import current_app
from flask_mail import Message

from .extensions import mail


def _send_async(app, message: Message) -> None:
    with app.app_context():
        mail.send(message)


def _build_new_user_message(username: str, password: str, recipient: str) -> Message:
    subject = "Zugangsdaten Adventskalender"
    body = (
        "Hallo,\n\n"
        f"dein Zugang zum Adventskalender-Planer wurde soeben erstellt.\n"
        f"Benutzername: {username}\n"
        f"Passwort: {password}\n\n"
        "Bitte ändere das Passwort nach dem ersten Anmelden.\n"
    )
    return Message(subject=subject, recipients=[recipient], body=body)


def notify_new_user_async(username: str, password: str, recipient: str | None, enabled: bool) -> None:
    if not enabled or not recipient:
        return

    app = current_app._get_current_object()
    message = _build_new_user_message(username, password, recipient)

    if app.config.get("MAIL_SUPPRESS_SEND", False):
        with app.app_context():
            mail.send(message)
        return

    thread = Thread(target=_send_async, args=(app, message), daemon=True)
    thread.start()
