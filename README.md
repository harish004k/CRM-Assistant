# AI CRM Workflow Automation

A local Streamlit prototype for lead prioritization, duplicate review, follow-up reminders, AI note analysis, and activity logging.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then add a Groq API key:

```text
GROQ_API_KEY=your_real_groq_api_key
```

Run:

```powershell
streamlit run app.py
```

The app uses 4 December 2026 as the fixed review date specified in the assignment.

## AI provider

The app uses Groq's OpenAI-compatible chat completions API with `llama-3.1-8b-instant`. The key is read from `GROQ_API_KEY` only. Missing keys, unavailable APIs, and rate limits show a clear error while rule-based checks continue.

## Safety and approvals

Duplicate records are only flagged. The app never deletes or merges records. Existing follow-up dates are not overwritten automatically. A user must approve a suggested date before it is changed. Updates and CRM check runs are logged in `activity_log.json`.

## Tests

```powershell
pytest -q
```

Tests cover duplicate detection, overdue follow-ups, missing follow-up dates, low-urgency leads, missing AI keys, and approved follow-up updates.

## Sample data

Fictional CRM records are in `data/leads.csv`. No real CRM or email service is connected.
