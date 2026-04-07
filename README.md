# Planora – AI Personal Scheduling Assistant

Planora is an AI-powered scheduling assistant that understands natural language (text or voice) to automate meetings, tasks, and reminders. It leverages LLMs via OpenRouter to extract actionable intents and intelligently manage and reschedule events in your calendar.

---

## 🚀 Features

* **Natural Language Scheduling:** Create events using commands like “Schedule a meeting with John tomorrow at 3 PM”
* **Voice & Text Interaction:** Supports both typed input and real-time voice-based scheduling
* **Voice-Driven Rescheduling:** Modify or reschedule events using voice commands with intelligent conflict handling
* **Smart Categorization:** Automatically distinguishes between meetings, tasks, and reminders
* **Google Calendar Integration:** Creates events with Google Meet links and attendee management
* **Conflict Detection & Auto-Rescheduling:** Detects overlapping events and suggests optimal time slots
* **Automated Email Notifications:** Sends invites and updates via SMTP
* **Recurring Scheduling:** Supports daily and weekly recurring events

---

## 🛠️ Tech Stack

* **Python 3.x**
* **LLM Processing:** OpenRouter API (Mixtral-8x7B)
* **Scheduling:** Google Calendar API (OAuth 2.0)
* **Email:** smtplib (SMTP)
* **Voice:** SpeechRecognition, PyAudio

---

## 📦 Prerequisites

* Python 3.8+
* OpenRouter API Key
* Google Cloud Project with Calendar API enabled
* `credentials.json` (OAuth)
* Email App Password (for SMTP)

---

## ⚙️ Setup

```bash id="setup1"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

---

## ▶️ Run the Application

```bash id="run1"
python main.py
```

---

## 💡 Example Commands

* "Schedule a meeting with John tomorrow at 3 PM"
* "Move my 3 PM meeting to 5 PM"
* "Remind me to call mom at 6 PM"
* "Gym every day at 7 AM"

---

## 📁 Project Structure

* `main.py` – Orchestrates workflow
* `ai_parser.py` – NLP & intent extraction
* `calendar_service.py` – Google Calendar integration
* `email_service.py` – Email notifications
* `voice_input.py` – Voice processing
* `auth.py` – OAuth handling

---

## 🔐 Security Note

Sensitive files such as `.env`, `credentials.json`, and `token.json` are excluded using `.gitignore` to ensure secure handling of API keys and authentication data.
