import secrets
import smtplib
from datetime import date as Date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import FRONTEND_URL, SENDER_EMAIL, SENDER_PASSWORD, quiz_close_at
from db import db, sha


def _send(to: str, subject: str, html: str) -> None:
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(html, "html"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, to, msg.as_string())


def create_magic_link(student_id: str, quiz_date: str) -> str:
    token = secrets.token_urlsafe(32)
    db.collection("magic_links").document(sha(token)).set({
        "student_id": student_id,
        "quiz_date": quiz_date,
        "expires_at": quiz_close_at(Date.fromisoformat(quiz_date)),
    })
    return f"{FRONTEND_URL}/start?token={token}"


def _button(url: str, label: str) -> str:
    return (
        f'<a href="{url}" style="background:#E06A9A;color:#fff;padding:12px 24px;'
        f'border-radius:14px;text-decoration:none;font-weight:bold;display:inline-block">{label}</a>'
    )


def send_quiz_email(to: str, name: str, subject_text: str, link: str) -> None:
    button = _button(link, "Buka Kuis")
    html = (
        '<html><body style="font-family:Arial,sans-serif;padding:20px">'
        f"<h2>Hai {name}! Kuis {subject_text} kamu sudah siap.</h2>"
        "<p>Buka sebelum 01.00 WIB. Yuk jaga streak-nya hari ini!</p>"
        f"{button}</body></html>"
    )
    _send(to, f"Kuis {subject_text} malam ini sudah siap! 🌸", html)


def send_reminder_email(to: str, name: str, subject_text: str, slot: str, link: str) -> None:
    if slot == "midnight":
        subject = "1 jam lagi! Streak kamu terancam 🔥"
        body = f"Gawat {name}, kuis {subject_text} belum dikerjakan. Gas sekarang sebelum jam 1 pagi!"
    else:
        subject = "Kuis kamu nungguin nih ✨"
        body = f"Malam {name}! Kuis {subject_text} hari ini belum dibuka. Yuk kerjain sekarang."
    button = _button(link, "Buka Kuis")
    html = f'<html><body style="font-family:Arial,sans-serif;padding:20px"><p>{body}</p>{button}</body></html>'
    _send(to, subject, html)