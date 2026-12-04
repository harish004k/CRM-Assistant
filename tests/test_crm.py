from datetime import date

import pandas as pd
import crm

from crm import (
    APPROVAL_HISTORY,
    approve_follow_up,
    find_duplicates,
    follow_up_checks,
    groq_analyze,
    lead_priority,
    load_leads,
    reverse_follow_up,
)


def test_duplicate_pair_is_flagged_by_email_and_phone():
    duplicates = find_duplicates(load_leads())
    pair = next(item for item in duplicates if item["lead_ids"] == ["L-104", "L-105"])
    assert "same email address" in pair["reason"]
    assert "same phone number" in pair["reason"]


def test_overdue_follow_up_is_detected():
    reminders = follow_up_checks(load_leads(), today=date(2026, 12, 4))
    l101 = next(item for item in reminders if item["id"] == "L-101")
    assert l101["status"] == "Overdue"
    assert l101["suggested_date"] == date(2026, 12, 4)


def test_no_follow_up_gets_sensible_suggestion():
    reminders = follow_up_checks(load_leads(), today=date(2026, 12, 4))
    l102 = next(item for item in reminders if item["id"] == "L-102")
    assert l102["status"] == "No follow-up"
    assert l102["suggested_date"] == date(2026, 12, 7)


def test_future_low_urgency_lead_is_low_priority():
    df = load_leads()
    lead = df[df["id"] == "L-103"].iloc[0]
    priority, reason = lead_priority(lead)
    assert priority == "Low"
    assert "next quarter" in reason.lower()


def test_missing_ai_key_returns_clear_error(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    try:
        groq_analyze("Wants a demo.", api_key="")
    except RuntimeError as exc:
        assert "GROQ_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing API key error")


def test_approve_follow_up_updates_one_lead_only(tmp_path, monkeypatch):
    source = tmp_path / "leads.csv"
    log = tmp_path / "activity.json"
    monkeypatch.setattr(crm, "APPROVAL_HISTORY", tmp_path / "approval_history.json")
    pd.read_csv("data/leads.csv").to_csv(source, index=False)
    approve_follow_up("L-102", "2026-12-07", source, log)
    updated = pd.read_csv(source)
    assert updated[updated["id"] == "L-102"].iloc[0]["next_follow_up"] == "2026-12-07"
    other_date = str(updated[updated["id"] == "L-103"].iloc[0]["next_follow_up"])
    assert other_date in ("", "nan", "NaN", "NaT")


def test_reverse_restores_previous_follow_up(tmp_path, monkeypatch):
    source = tmp_path / "leads.csv"
    log = tmp_path / "activity.json"
    history = tmp_path / "approval_history.json"
    monkeypatch.setattr(crm, "APPROVAL_HISTORY", history)
    pd.read_csv("data/leads.csv").to_csv(source, index=False)

    approve_follow_up("L-102", "2026-12-07", source, log)
    reverse_follow_up("L-102", source, log)

    updated = pd.read_csv(source)
    reversed_date = str(updated[updated["id"] == "L-102"].iloc[0]["next_follow_up"])
    assert reversed_date in ("", "nan", "NaN", "NaT")
