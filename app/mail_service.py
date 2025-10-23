from __future__ import annotations

from threading import Thread
from typing import Iterable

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


def _build_phase_change_message(phase_name: str, recipient: str) -> Message:
    subject = f"Phasewechsel: {phase_name}"
    body_lines = [
        "Hallo,\n",
        "der Adventskalender befindet sich nun in einer neuen Phase.",
        f"Aktuelle Phase: {phase_name}",
    ]
    if phase_name.strip().lower() == "auspacken":
        body_lines.append("\nWir wünschen euch viel Freude beim Auspacken!")
    body_lines.append("\nViele Grüße\nEuer Adventskalender-Team")
    body = "\n".join(body_lines)
    return Message(subject=subject, recipients=[recipient], body=body)


def notify_phase_change_async(phase_name: str, recipients: Iterable[str]) -> None:
    recipient_list = [email for email in recipients if email]
    if not recipient_list:
        return

    app = current_app._get_current_object()
    messages = [_build_phase_change_message(phase_name, email) for email in recipient_list]

    def _send_bulk(app_obj, msgs: list[Message]) -> None:
        with app_obj.app_context():
            for msg in msgs:
                mail.send(msg)

    if app.config.get("MAIL_SUPPRESS_SEND", False):
        _send_bulk(app, messages)
        return

    thread = Thread(target=_send_bulk, args=(app, messages), daemon=True)
    thread.start()
