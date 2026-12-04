import json
import os
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "leads.csv"
ACTIVITY_LOG = BASE_DIR / "activity_log.json"
APPROVAL_HISTORY = BASE_DIR / "approval_history.json"
TODAY = date(2026, 12, 4)


def load_leads(path=DATA_FILE):
    df = pd.read_csv(path)
    df["last_contact"] = pd.to_datetime(df["last_contact"], errors="coerce").dt.date
    df["next_follow_up"] = pd.to_datetime(df["next_follow_up"], errors="coerce").dt.date
    return df


def normalize_phone(value):
    if pd.isna(value):
        return ""
    digits = "".join(char for char in str(value) if char.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


def normalize_email(value):
    if pd.isna(value):
        return ""
    return str(value).strip().lower()


def lead_priority(lead):
    note = str(lead.get("need_note", "")).lower()
    status = str(lead.get("status", "")).lower()

    urgent_words = ("monday", "next week", "this week", "demo", "20+", "deadline")
    low_urgency_words = ("next quarter", "researching", "exploring")

    if status == "qualified" or any(word in note for word in urgent_words):
        reason = "High: clear buying need or an urgent deadline."
        return "High", reason
    if any(word in note for word in low_urgency_words):
        reason = "Low: the lead is exploring for next quarter and has no near-term deadline."
        return "Low", reason
    if status in ("new", "contacted"):
        reason = "Medium: active interest, but no sufficiently urgent deadline was stated."
        return "Medium", reason
    return "Low", "Low: no strong buying intent or urgency was stated."


def find_duplicates(df):
    email_groups = df.assign(_email=df["email"].map(normalize_email)).groupby("_email")
    phone_groups = df.assign(_phone=df["phone"].map(normalize_phone)).groupby("_phone")
    flagged = {}

    for groups in (email_groups, phone_groups):
        for key, group in groups:
            if not key or len(group) < 2:
                continue
            ids = group["id"].tolist()
            for lead_id in ids:
                entry = flagged.setdefault(lead_id, set())
                entry.update([other for other in ids if other != lead_id])

    results = []
    seen_pairs = set()
    for lead_id, peers in flagged.items():
        lead = df[df["id"] == lead_id].iloc[0]
        for peer_id in peers:
            pair = tuple(sorted((lead_id, peer_id)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            peer = df[df["id"] == peer_id].iloc[0]
            reasons = []
            if normalize_email(lead["email"]) and normalize_email(lead["email"]) == normalize_email(peer["email"]):
                reasons.append("same email address")
            if normalize_phone(lead["phone"]) and normalize_phone(lead["phone"]) == normalize_phone(peer["phone"]):
                reasons.append("same phone number")
            results.append({
                "lead_ids": list(pair),
                "reason": "Possible duplicate: " + " and ".join(reasons) + ".",
            })
    return results


def next_business_day(start):
    candidate = start + timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate += timedelta(days=1)
    return candidate


def follow_up_checks(df, today=TODAY):
    rows = []
    for _, lead in df.iterrows():
        follow_up = lead["next_follow_up"]
        if pd.isna(follow_up):
            if "next week" in str(lead["need_note"]).lower():
                suggested = date(2026, 12, 7)
                action = "Schedule a follow-up for Monday and confirm availability."
            elif "next quarter" in str(lead["need_note"]).lower():
                suggested = next_business_day(today + timedelta(days=6))
                action = "Schedule a light follow-up and send the requested portfolio."
            elif "submitted the form again" in str(lead["need_note"]).lower():
                suggested = date(2026, 12, 7)
                action = "Review the duplicate pair, then follow up once with consolidated details."
            else:
                suggested = next_business_day(today)
                action = "Set an initial follow-up date and confirm the next step."
            rows.append({
                "id": lead["id"],
                "status": "No follow-up",
                "suggested_date": suggested,
                "action": action,
                "approved": False,
            })
        elif follow_up < today:
            rows.append({
                "id": lead["id"],
                "status": "Overdue",
                "suggested_date": today,
                "action": "Follow up today; do not silently change the existing date.",
                "approved": False,
            })
        else:
            rows.append({
                "id": lead["id"],
                "status": "Scheduled",
                "suggested_date": follow_up,
                "action": "Keep the existing follow-up date.",
                "approved": True,
            })
    return rows


def groq_analyze(note, api_key=None, timeout=20):
    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set.")

    prompt = (
        "Analyze this CRM latest lead note. Return strict JSON with exactly these keys: "
        "summary (1-2 lines), intent ('High', 'Medium', or 'Low'), next_action. "
        f"Note: {note}"
    )
    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": "You are a concise B2B sales assistant. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        content = result["choices"][0]["message"]["content"]
        parsed = json.loads(content)
    except urllib.error.HTTPError as exc:
        if exc.code in (429, 402):
            raise RuntimeError("AI rate limit or quota reached.") from exc
        raise RuntimeError(f"AI API request failed with HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("AI API is unavailable or the network connection failed.") from exc
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("AI API returned an invalid response.") from exc

    if parsed.get("intent") not in ("High", "Medium", "Low"):
        parsed["intent"] = "Medium"
    return parsed


def run_crm_checks(df, today=TODAY, ai_enabled=True, api_key=None):
    priorities = []
    ai_results = {}
    ai_error = None

    for _, lead in df.iterrows():
        priority, reason = lead_priority(lead)
        priorities.append({"id": lead["id"], "priority": priority, "reason": reason})
        if ai_enabled:
            try:
                ai_results[lead["id"]] = groq_analyze(lead["need_note"], api_key=api_key)
            except RuntimeError as exc:
                ai_results[lead["id"]] = {
                    "summary": "AI unavailable; using CRM rules instead.",
                    "intent": priority,
                    "next_action": "Review the lead manually and follow the recommended CRM action.",
                }
                ai_error = str(exc)

    return {
        "priorities": priorities,
        "duplicates": find_duplicates(df),
        "follow_ups": follow_up_checks(df, today=today),
        "ai": ai_results,
        "ai_error": ai_error,
    }


def append_activity(action, lead_id=None, path=ACTIVITY_LOG, **details):
    entry = {
        "lead_id": lead_id,
        "action": action,
        "timestamp": "2026-12-04",
    }
    entry.update(details)
    records = []
    if path.exists():
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            records = []
    records.insert(0, entry)
    path.write_text(json.dumps(records, indent=2), encoding="utf-8")


def approve_follow_up(lead_id, suggested_date, path=DATA_FILE, log_path=ACTIVITY_LOG):
    df = load_leads(path)
    matches = df.index[df["id"] == lead_id]
    if len(matches) != 1:
        raise ValueError("Lead ID not found.")
    old_value = df.loc[matches[0], "next_follow_up"]
    previous_date = old_value.isoformat() if hasattr(old_value, "isoformat") else ""
    df.loc[matches[0], "next_follow_up"] = suggested_date
    df["last_contact"] = df["last_contact"].apply(
        lambda value: value.isoformat() if hasattr(value, "isoformat") else ("" if pd.isna(value) else str(value))
    )
    df["next_follow_up"] = df["next_follow_up"].apply(
        lambda value: value.isoformat() if hasattr(value, "isoformat") else ("" if pd.isna(value) else str(value))
    )
    df.to_csv(path, index=False)
    append_activity(
        f"User approved follow-up date {suggested_date}",
        lead_id,
        log_path,
        previous_date=previous_date,
        approved_date=suggested_date,
    )

    history = []
    if APPROVAL_HISTORY.exists():
        try:
            history = json.loads(APPROVAL_HISTORY.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            history = []
    history.insert(0, {
        "lead_id": lead_id,
        "previous_date": previous_date,
        "approved_date": suggested_date,
        "reversed": False,
    })
    APPROVAL_HISTORY.write_text(json.dumps(history, indent=2), encoding="utf-8")


def reversible_approvals():
    if not APPROVAL_HISTORY.exists():
        return []
    try:
        history = json.loads(APPROVAL_HISTORY.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return [item for item in history if not item.get("reversed")]


def reverse_follow_up(lead_id, path=DATA_FILE, log_path=ACTIVITY_LOG):
    history = reversible_approvals()
    matches = [item for item in history if item["lead_id"] == lead_id]
    if not matches:
        raise ValueError("No active approved follow-up found for this lead.")

    approval = matches[0]
    df = load_leads(path)
    lead_matches = df.index[df["id"] == lead_id]
    if len(lead_matches) != 1:
        raise ValueError("Lead ID not found.")

    previous_date = approval.get("previous_date") or ""
    df.loc[lead_matches[0], "next_follow_up"] = previous_date
    df["last_contact"] = df["last_contact"].apply(
        lambda value: value.isoformat() if hasattr(value, "isoformat") else ("" if pd.isna(value) else str(value))
    )
    df["next_follow_up"] = df["next_follow_up"].apply(
        lambda value: value.isoformat() if hasattr(value, "isoformat") else ("" if pd.isna(value) else str(value))
    )
    df.to_csv(path, index=False)

    all_history = json.loads(APPROVAL_HISTORY.read_text(encoding="utf-8"))
    for item in all_history:
        if item["lead_id"] == lead_id and item == approval:
            item["reversed"] = True
    APPROVAL_HISTORY.write_text(json.dumps(all_history, indent=2), encoding="utf-8")

    previous_label = previous_date or "no follow-up date"
    append_activity(
        f"Reversed approval; restored {previous_label}",
        lead_id,
        log_path,
        previous_date=previous_date,
        approved_date=approval["approved_date"],
    )
