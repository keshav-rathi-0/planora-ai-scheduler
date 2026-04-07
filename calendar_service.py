import uuid
from datetime import datetime, timedelta
from googleapiclient.discovery import build
from auth import get_credentials

TIMEZONE = "Asia/Kolkata"
# IST offset as string for freebusy queries
IST_OFFSET = "+05:30"


def _get_service():
    """Build and return the Google Calendar API service."""
    creds = get_credentials()
    return build("calendar", "v3", credentials=creds)


def _to_ist_rfc3339(dt: datetime) -> str:
    """Convert a naive datetime to IST RFC3339 string for API calls."""
    return dt.isoformat() + IST_OFFSET


def check_conflict(date_str: str, time_str: str) -> bool:
    """
    Check if the user already has an event in the 30-minute window
    starting at the given date/time.

    Returns True if there is a conflict, False otherwise.
    """
    service = _get_service()

    start_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    end_dt = start_dt + timedelta(minutes=30)

    body = {
        "timeMin": _to_ist_rfc3339(start_dt),
        "timeMax": _to_ist_rfc3339(end_dt),
        "items": [{"id": "primary"}],
    }

    try:
        result = service.freebusy().query(body=body).execute()
        busy_slots = result.get("calendars", {}).get("primary", {}).get("busy", [])
        return len(busy_slots) > 0
    except Exception as e:
        print(f"[Calendar] Could not check conflicts (skipping): {e}")
        return False  # Fail open — don't block user on API errors


def find_next_slot(date_str: str, time_str: str) -> str:
    """
    Starting from (date_str, time_str), scan forward in 30-minute
    increments to find the next free slot.

    Returns the available time as "HH:MM" string.
    Tries up to 8 slots (4 hours). Falls back to original + 30 mins.
    """
    service = _get_service()
    current_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")

    for _ in range(8):
        current_dt += timedelta(minutes=30)
        end_dt = current_dt + timedelta(minutes=30)

        body = {
            "timeMin": _to_ist_rfc3339(current_dt),
            "timeMax": _to_ist_rfc3339(end_dt),
            "items": [{"id": "primary"}],
        }

        try:
            result = service.freebusy().query(body=body).execute()
            busy_slots = result.get("calendars", {}).get("primary", {}).get("busy", [])
            if not busy_slots:
                return current_dt.strftime("%H:%M")
        except Exception:
            break

    # Fallback — just add 30 mins to the original slot
    original_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    return (original_dt + timedelta(minutes=30)).strftime("%H:%M")


def create_event(
    event_type: str,
    title: str,
    date_str: str,
    time_str: str,
    attendee_email: str = None,
    reminder_minutes: int = 10,
    recurrence: str = "none",
) -> dict:
    """
    Create a Google Calendar event.

    - event_type "meeting"  → adds attendee + Google Meet link
    - event_type "reminder" or "task" → basic event with reminders only
    - recurrence "daily" / "weekly" → adds RRULE
    - reminder_minutes → email + popup reminders

    Returns dict with "event_link" and "meet_link".
    """
    service = _get_service()

    start_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    end_dt = start_dt + timedelta(minutes=30)

    event_body = {
        "summary": title,
        "start": {
            "dateTime": start_dt.isoformat(),
            "timeZone": TIMEZONE,
        },
        "end": {
            "dateTime": end_dt.isoformat(),
            "timeZone": TIMEZONE,
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email", "minutes": reminder_minutes},
                {"method": "popup", "minutes": reminder_minutes},
            ],
        },
    }

    # ── Recurring events ──────────────────────────────────────────────────────
    if recurrence == "daily":
        event_body["recurrence"] = ["RRULE:FREQ=DAILY"]
    elif recurrence == "weekly":
        event_body["recurrence"] = ["RRULE:FREQ=WEEKLY"]

    # ── Meeting-only: attendees + Google Meet ─────────────────────────────────
    if event_type == "meeting" and attendee_email:
        event_body["attendees"] = [{"email": attendee_email}]
        event_body["conferenceData"] = {
            "createRequest": {
                "requestId": str(uuid.uuid4()),
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        }

    # ── Build API call kwargs ─────────────────────────────────────────────────
    kwargs = {
        "calendarId": "primary",
        "body": event_body,
        # Send calendar invitations only for meetings
        "sendUpdates": "all" if event_type == "meeting" else "none",
    }
    if event_type == "meeting":
        kwargs["conferenceDataVersion"] = 1

    event = service.events().insert(**kwargs).execute()

    meet_link = event.get("hangoutLink", "N/A")
    event_link = event.get("htmlLink", "N/A")

    print(f"[Calendar] Event created: {event_link}")
    if event_type == "meeting":
        print(f"[Calendar] Google Meet:    {meet_link}")

    return {
        "event_link": event_link,
        "meet_link": meet_link,
    }
