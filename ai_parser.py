import os
import re
import json
import requests
from datetime import date, timedelta
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "mistralai/mixtral-8x7b-instruct"


def extract_details(user_input: str) -> dict:
    """
    Send user input to OpenRouter and extract structured scheduling details.

    Returns a dict with keys:
        type, title, date, time, person_name, reminder_minutes, recurrence
    OR:
        { "error": "..." }
    """
    today = date.today()
    today_str = today.strftime("%Y-%m-%d")
    tomorrow_str = (today + timedelta(days=1)).strftime("%Y-%m-%d")

    prompt = f"""Today's date is {today_str} (tomorrow is {tomorrow_str}).

You are a scheduling AI. Extract details from the user input and return ONLY a valid JSON object.
No markdown. No explanation. JSON only.

Return this exact structure:
{{
  "type": "meeting" | "reminder" | "task",
  "title": "short descriptive title of the event",
  "date": "YYYY-MM-DD",
  "time": "HH:MM",
  "person_name": "name of person to meet (empty string if not applicable)",
  "reminder_minutes": <integer, default 10>,
  "recurrence": "none" | "daily" | "weekly"
}}

OR if extraction fails:
{{"error": "reason"}}

Rules:
- Resolve relative dates: "tomorrow" = {tomorrow_str}, compute "next Monday", "this Friday", etc.
- Convert 12-hour to 24-hour: "5 PM" → "17:00", "10 AM" → "10:00"
- type = "meeting" if the user mentions meeting a specific person
- type = "reminder" if the user wants to be reminded of something
- type = "task" if it is a recurring activity (gym, study, etc.) with no specific person
- "daily" / "every day" / "everyday" → recurrence = "daily"
- "weekly" / "every week" / "every Monday" etc. → recurrence = "weekly"
- If user specifies reminder time (e.g. "remind me 30 mins before"), use that value for reminder_minutes
- person_name must be empty string for reminders and tasks
- Return ONLY the JSON. No extra text. No code fences.

User input: "{user_input}"
"""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }

    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        return {"error": f"OpenRouter request failed: {e}"}

    try:
        raw = response.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as e:
        return {"error": f"Unexpected API response structure: {e}"}

    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1]).strip()

    # Extract the first JSON object using regex (handles trailing model commentary)
    match = re.search(r'\{.*?\}', raw, re.DOTALL)
    if not match:
        return {"error": f"No JSON object found in AI response: {raw}"}

    try:
        data = json.loads(match.group())
    except json.JSONDecodeError:
        return {"error": f"AI returned malformed JSON: {match.group()}"}

    # Apply safe defaults for optional fields
    if "error" not in data:
        data.setdefault("reminder_minutes", 10)
        data.setdefault("recurrence", "none")
        data.setdefault("person_name", "")

        # Coerce reminder_minutes to int
        try:
            data["reminder_minutes"] = int(data["reminder_minutes"])
        except (ValueError, TypeError):
            data["reminder_minutes"] = 10

    return data
