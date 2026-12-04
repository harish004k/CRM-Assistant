
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from crm import (
    ACTIVITY_LOG,
    DATA_FILE,
    TODAY,
    append_activity,
    approve_follow_up,
    load_leads,
    reversible_approvals,
    reverse_follow_up,
    run_crm_checks,
)

st.set_page_config(page_title="AI CRM Assistant", page_icon="🤖", layout="wide")

st.title("🤖 AI CRM Assistant")
st.caption("Today: 4 December 2026 | Human approval is required before CRM follow-up dates change.")

try:
    df = load_leads()
except Exception as exc:
    st.error(f"Could not load CRM data: {exc}")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Leads", len(df))
col2.metric("New", len(df[df["status"] == "New"]))
col3.metric("Qualified", len(df[df["status"] == "Qualified"]))
col4.metric("Contacted", len(df[df["status"] == "Contacted"]))

st.divider()

with st.sidebar:
    st.subheader("Run checks")
    ai_enabled = st.toggle("Use Groq AI for lead notes", value=True)
    run_button = st.button("Run CRM checks", type="primary", use_container_width=True)

if "crm_results" not in st.session_state:
    st.session_state.crm_results = run_crm_checks(df, today=TODAY, ai_enabled=False)

if run_button:
    with st.spinner("Checking priorities, duplicates and follow-ups..."):
        st.session_state.crm_results = run_crm_checks(df, today=TODAY, ai_enabled=ai_enabled)
    append_activity("Ran CRM checks", log_path=ACTIVITY_LOG)

results = st.session_state.crm_results

if results["ai_error"]:
    st.warning(f"AI check unavailable: {results['ai_error']} The rule-based CRM checks still ran.")

priority_map = {item["id"]: item for item in results["priorities"]}
ai_map = results["ai"]

st.subheader("Lead review")
for _, lead in df.iterrows():
    priority = priority_map[lead["id"]]
    ai = ai_map.get(lead["id"], {
        "summary": "Run CRM checks to generate an AI summary.",
        "intent": priority["priority"],
        "next_action": "Review the lead manually.",
    })
    with st.container(border=True):
        title = f"{lead['id']} — {lead['name']} ({lead['company']})"
        st.markdown(f"### {title}")
        left, right = st.columns([1, 2])
        with left:
            st.metric("Priority", priority["priority"])
            st.caption(priority["reason"])
            st.write(f"**Status:** {lead['status']}")
            st.write(f"**Latest note:** {lead['need_note']}")
        with right:
            st.write(f"**AI summary:** {ai['summary']}")
            st.write(f"**Buying intent:** {ai['intent']}")
            st.write(f"**Suggested next action:** {ai['next_action']}")

st.divider()

left, right = st.columns(2)
with left:
    st.subheader("Possible duplicates")
    if results["duplicates"]:
        for duplicate in results["duplicates"]:
            st.error(f"{' + '.join(duplicate['lead_ids'])}: {duplicate['reason']} Records are not merged or deleted.")
    else:
        st.success("No duplicate leads found.")

with right:
    st.subheader("Follow-up reminders")
    for reminder in results["follow_ups"]:
        if reminder["status"] == "Overdue":
            st.error(f"{reminder['id']} — Overdue. Suggested action: {reminder['action']}")
        elif reminder["status"] == "No follow-up":
            st.warning(
                f"{reminder['id']} — No follow-up date. "
                f"Suggested: {reminder['suggested_date'].isoformat()}. {reminder['action']}"
            )
        else:
            st.info(f"{reminder['id']} — Scheduled for {reminder['suggested_date'].isoformat()}.")

st.divider()
st.subheader("Approve a follow-up date")
needs_date = [
    item["id"] for item in results["follow_ups"]
    if item["status"] in ("No follow-up", "Overdue")
]
if needs_date:
    selected_id = st.selectbox("Lead", needs_date)
    reminder = next(item for item in results["follow_ups"] if item["id"] == selected_id)
    proposed = st.date_input(
        "Proposed follow-up date",
        value=pd.Timestamp(reminder["suggested_date"]).date(),
        key=f"date_{selected_id}",
    )
    if st.button("Approve and update this lead", key=f"approve_{selected_id}"):
        approve_follow_up(selected_id, proposed.isoformat())
        df = load_leads()
        st.success(f"{selected_id} follow-up updated to {proposed.isoformat()}.")
        st.session_state.crm_results = run_crm_checks(df, today=TODAY, ai_enabled=ai_enabled)
else:
    st.success("No follow-up dates need approval.")

st.divider()
st.subheader("Reverse an approved follow-up")
reversible = reversible_approvals()
if reversible:
    reverse_options = {
        f"{item['lead_id']} — approved {item['approved_date']}":
        item["lead_id"]
        for item in reversible
    }
    reverse_label = st.selectbox(
        "Approved follow-up to reverse",
        list(reverse_options),
        key="reverse_follow_up",
    )
    selected_reverse_id = reverse_options[reverse_label]
    selected_approval = next(
        item for item in reversible
        if item["lead_id"] == selected_reverse_id
    )
    previous = selected_approval["previous_date"] or "no follow-up date"
    st.caption(f"This will restore the previous value: {previous}.")
    if st.button("Reverse approval", type="secondary", key=f"reverse_{selected_reverse_id}"):
        reverse_follow_up(selected_reverse_id)
        df = load_leads()
        st.success(f"{selected_reverse_id} follow-up approval reversed.")
        st.session_state.crm_results = run_crm_checks(df, today=TODAY, ai_enabled=ai_enabled)
        st.rerun()
else:
    st.caption("No active approved follow-up changes are available to reverse.")

st.divider()
st.subheader("Activity log")
if ACTIVITY_LOG.exists():
    try:
        activity = json.loads(ACTIVITY_LOG.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        activity = []
else:
    activity = []
if activity:
    st.dataframe(pd.DataFrame(activity), use_container_width=True)
else:
    st.caption("No CRM activity has been logged yet.")

