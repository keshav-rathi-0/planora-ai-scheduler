import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")


def send_meeting_email(
    to_email: str,
    person_name: str,
    title: str,
    date_str: str,
    time_str: str,
    meet_link: str,
) -> bool:
    """
    Send a meeting invitation email via Gmail SMTP.
    Only called for event_type == 'meeting'.

    Returns True on success, False on failure.
    """
    if not SMTP_USER or not SMTP_PASSWORD:
        print("[Email] SMTP credentials not configured in .env — skipping.")
        return False

    subject = f"Meeting Scheduled - {title}"

    body = f"""Hi {person_name},

A meeting has been scheduled for you.

  📋 Topic     : {title}
  📅 Date/Time : {date_str} at {time_str} IST
  🔗 Join Link : {meet_link}

Please join the meeting at the scheduled time using the link above.

Best regards,
AI Meeting Scheduler
"""

    msg = MIMEMultipart()
    msg["From"] = SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, to_email, msg.as_string())
        print(f"[Email] Invitation sent to {to_email}")
        return True
    except smtplib.SMTPAuthenticationError:
        print("[Email] Authentication failed. Check SMTP_USER and SMTP_PASSWORD in .env")
        return False
    except smtplib.SMTPException as e:
        print(f"[Email] Failed to send: {e}")
        return False
