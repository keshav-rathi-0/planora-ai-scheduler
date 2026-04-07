from ai_parser import extract_details
from calendar_service import create_event, check_conflict, find_next_slot
from email_service import send_meeting_email

DIVIDER = "=" * 60


def _print_header():
    print(f"\n{DIVIDER}")
    print("        🤖  AI Personal Assistant")
    print("   Meetings  |  Tasks  |  Reminders  |  Voice")
    print(DIVIDER)


def _get_user_input() -> str:
    """Prompt for text or voice input. Returns the raw user string."""
    print("\nInput method:  [1] Type   [2] Voice")
    choice = input("> ").strip()

    if choice == "2":
        try:
            from voice_input import get_voice_input
            text = get_voice_input()
            if text:
                return text
            print("[Fallback] Switching to text input.")
        except Exception as e:
            print(f"[Voice] Error: {e} — switching to text input.")

    return input("\nDescribe what you want to schedule:\n> ").strip()


def _validate_email(email: str) -> bool:
    """Basic format check: must contain @ with a domain that has a dot."""
    parts = email.split("@")
    return len(parts) == 2 and "." in parts[1]


def _handle_conflict(date_str: str, time_str: str) -> str | None:
    """
    Check for calendar conflict and offer the user options.

    Returns the final time_str to use, or None if the user cancels.
    """
    print("\n[Calendar] Checking for scheduling conflicts...")
    if not check_conflict(date_str, time_str):
        return time_str  # No conflict — use original time

    next_slot = find_next_slot(date_str, time_str)

    print(f"\n  ⚠️  Conflict: You already have something at {time_str}.")
    print(f"     Next free slot found: {next_slot}")
    print("\n  [1] Use suggested time ({})  [2] Keep original  [3] Cancel".format(next_slot))
    choice = input("  > ").strip()

    if choice == "1":
        print(f"[Calendar] Rescheduled to {next_slot}.")
        return next_slot
    elif choice == "3":
        return None
    else:
        return time_str  # Keep original


def main():
    _print_header()

    # ── Step 1: Get user input ────────────────────────────────────────────────
    user_input = _get_user_input()
    if not user_input:
        print("[ERROR] No input provided. Exiting.")
        return

    # ── Step 2: AI extraction ─────────────────────────────────────────────────
    print("\n[AI] Analyzing your request...")
    details = extract_details(user_input)

    if "error" in details:
        print(f"[ERROR] Could not understand request: {details['error']}")
        return

    event_type      = details.get("type", "").strip().lower()
    title           = details.get("title", "").strip()
    date_str        = details.get("date", "").strip()
    time_str        = details.get("time", "").strip()
    person_name     = details.get("person_name", "").strip()
    reminder_mins   = details.get("reminder_minutes", 10)
    recurrence      = details.get("recurrence", "none").strip().lower()

    # ── Step 3: Validate required fields ──────────────────────────────────────
    if event_type not in ("meeting", "reminder", "task"):
        print(f"[ERROR] Unknown event type: '{event_type}'. Exiting.")
        return

    missing = [f for f, v in [("title", title), ("date", date_str), ("time", time_str)] if not v]
    if missing:
        print(f"[ERROR] AI returned incomplete data. Missing: {', '.join(missing)}")
        return

    # ── Step 4: Display what was understood ───────────────────────────────────
    print(f"\n  ✅ Understood:")
    print(f"     Type       : {event_type.capitalize()}")
    print(f"     Title      : {title}")
    print(f"     Date       : {date_str}")
    print(f"     Time       : {time_str} IST")
    if person_name:
        print(f"     Person     : {person_name}")
    if recurrence != "none":
        print(f"     Recurrence : {recurrence.capitalize()}")
    print(f"     Reminder   : {reminder_mins} min before")

    # ── Step 5: Conflict detection ────────────────────────────────────────────
    time_str = _handle_conflict(date_str, time_str)
    if time_str is None:
        print("Cancelled by user.")
        return

    # ── Step 6: Email (meetings only) ─────────────────────────────────────────
    email = None
    if event_type == "meeting":
        if not person_name:
            print("\n[ERROR] Meeting requires a person name. Exiting.")
            return

        print(f"\nEnter email address for {person_name}: ", end="", flush=True)
        email = input().strip()

        if not email:
            print("[ERROR] Email cannot be empty. Exiting.")
            return

        if not _validate_email(email):
            print("[ERROR] Invalid email format. Exiting.")
            return

    # ── Step 7: Create Google Calendar event ──────────────────────────────────
    print("\n[Calendar] Creating event...")
    try:
        result = create_event(
            event_type=event_type,
            title=title,
            date_str=date_str,
            time_str=time_str,
            attendee_email=email,
            reminder_minutes=int(reminder_mins),
            recurrence=recurrence,
        )
    except Exception as e:
        print(f"[ERROR] Failed to create calendar event: {e}")
        return

    meet_link  = result.get("meet_link", "N/A")
    event_link = result.get("event_link", "N/A")

    # ── Step 8: Send email (meetings only) ────────────────────────────────────
    email_sent = False
    if event_type == "meeting" and email:
        print("\n[Email] Sending meeting invitation...")
        email_sent = send_meeting_email(
            to_email=email,
            person_name=person_name,
            title=title,
            date_str=date_str,
            time_str=time_str,
            meet_link=meet_link,
        )

    # ── Step 9: Final summary ─────────────────────────────────────────────────
    icon = {"meeting": "📅", "reminder": "🔔", "task": "✅"}.get(event_type, "📌")

    print(f"\n{DIVIDER}")
    print(f"   {icon}  {event_type.capitalize()} Scheduled Successfully!")
    print(DIVIDER)
    print(f"  Title      : {title}")
    print(f"  Date/Time  : {date_str} at {time_str} IST")
    if recurrence != "none":
        print(f"  Recurrence : {recurrence.capitalize()}")
    if person_name:
        suffix = f" <{email}>" if email else ""
        print(f"  Attendee   : {person_name}{suffix}")
    if event_type == "meeting":
        print(f"  Meet Link  : {meet_link}")
        print(f"  Email Sent : {'✅ Yes' if email_sent else '❌ Failed (check SMTP in .env)'}")
    print(f"  Reminder   : {reminder_mins} min before (email + popup)")
    print(f"  Calendar   : {event_link}")
    print(DIVIDER)


if __name__ == "__main__":
    main()
