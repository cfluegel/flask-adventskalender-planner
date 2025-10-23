from __future__ import annotations

from contextlib import contextmanager
from email.message import EmailMessage
import smtplib
from typing import List

from flask import current_app


class Message:
    def __init__(self, subject: str = "", recipients: List[str] | None = None, body: str = "", sender: str | None = None):
        self.subject = subject
        self.recipients = list(recipients or [])
        self.body = body
        self.sender = sender


class Mail:
    def __init__(self, app=None):
        self.app = None
        self._recorders: list[list[Message]] = []
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self.app = app
        app.extensions["mail"] = self
        app.extensions["simple_mail"] = self

    def send(self, message: Message) -> None:
        app = self.app or current_app
        self._store(message)
        if app.config.get("MAIL_SUPPRESS_SEND", False):
            return

        sender = message.sender or app.config.get("MAIL_DEFAULT_SENDER") or app.config.get("MAIL_USERNAME")
        if sender:
            from_address = sender
        else:
            from_address = "noreply@example.com"

        email = EmailMessage()
        email["Subject"] = message.subject
        email["From"] = from_address
        email["To"] = ", ".join(message.recipients)
        email.set_content(message.body)

        server = app.config.get("MAIL_SERVER", "localhost")
        port = int(app.config.get("MAIL_PORT", 25))
        use_tls = app.config.get("MAIL_USE_TLS", False)
        use_ssl = app.config.get("MAIL_USE_SSL", False)
        username = app.config.get("MAIL_USERNAME")
        password = app.config.get("MAIL_PASSWORD")

        if use_ssl:
            smtp = smtplib.SMTP_SSL(server, port)
        else:
            smtp = smtplib.SMTP(server, port)
            if use_tls:
                smtp.starttls()

        try:
            if username and password:
                smtp.login(username, password)
            smtp.send_message(email)
        finally:
            smtp.quit()

    def _store(self, message: Message) -> None:
        for outbox in list(self._recorders):
            outbox.append(message)

    @contextmanager
    def record_messages(self):
        outbox: list[Message] = []
        self._recorders.append(outbox)
        try:
            yield outbox
        finally:
            self._recorders.remove(outbox)


__all__ = ["Mail", "Message"]
