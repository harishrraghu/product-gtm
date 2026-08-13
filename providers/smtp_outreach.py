"""SMTP outreach adapter — sends via the founder's OWN mailbox (Gmail app
password / Outlook). No sending SaaS. Refuses anything a human hasn't
explicitly approved, in any phase."""

import json
import smtplib
from email.message import EmailMessage
from pathlib import Path

from models import Message, to_dict
from providers.base import env


class SmtpOutreachProvider:
    def __init__(self, pdir: Path, smtp=None):
        self.path = pdir / "drafts.json"
        self.smtp = smtp  # injectable for tests

    def create_draft(self, message: Message) -> Message:
        drafts = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []
        drafts.append(to_dict(message))
        self.path.write_text(json.dumps(drafts, indent=2), encoding="utf-8")
        return message

    def send(self, message: Message) -> None:
        if message.status != "approved":
            raise PermissionError("refusing to send: message.status must be 'approved' by a human "
                                  f"(got '{message.status}')")
        if not message.to_email:
            raise ValueError("approved message has no to_email")
        host = env("SMTP_HOST", "SMTP outreach")
        user = env("SMTP_USER", "SMTP outreach")
        password = env("SMTP_PASSWORD", "SMTP outreach")
        email = EmailMessage()
        email["From"], email["To"] = user, message.to_email
        email["Subject"] = message.subject or f"re: {message.account}"
        email.set_content(message.body)
        conn = self.smtp or smtplib.SMTP(host, 587)
        try:
            conn.starttls()
            conn.login(user, password)
            conn.send_message(email)
            message.status = "sent"
        finally:
            conn.quit()

    def get_message(self, account: str) -> list[Message]:
        drafts = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []
        return [Message(**d) for d in drafts if d["account"] == account]

    def get_replies(self, account: str) -> list[str]:
        return []  # replies live in the founder's inbox; IMAP polling is not worth it yet

    def stop_sequence(self, account: str) -> None:
        pass  # no sequences: every send is a single human-approved message
