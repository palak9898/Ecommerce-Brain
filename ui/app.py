import uuid
import requests
import streamlit as st
from datetime import date, timedelta

API_URL = "http://localhost:8000"
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

st.set_page_config(page_title="AI E-commerce Operations Brain", layout="wide")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"st-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_actions" not in st.session_state:
    st.session_state.pending_actions = None
if "pending_synthesis" not in st.session_state:
    st.session_state.pending_synthesis = None

with st.sidebar:
    st.header("AI Ops Brain")
    st.caption(f"Session: {st.session_state.thread_id}")
    target_date = st.text_input("Date in question", value=YESTERDAY)
    if st.button("🔄 Reset Demo Data", use_container_width=True):
        with st.spinner("Resetting Postgres + Qdrant to Day-0..."):
            resp = requests.post(f"{API_URL}/admin/reset")
        if resp.status_code == 200:
            st.success("Demo state reset.")
            st.session_state.messages = []
            st.session_state.pending_actions = None
        else:
            st.error(resp.text)

st.title("📊 AI E-commerce Operations Brain")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Ask about yesterday's performance, request a fix, or recall past incidents...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.spinner("Investigating..."):
        resp = requests.post(f"{API_URL}/ask", json={
            "thread_id": st.session_state.thread_id, "question": question, "target_date": target_date,
        })

    if resp.status_code != 200:
        st.session_state.messages.append({"role": "assistant", "content": f"Error: {resp.text}"})
    else:
        data = resp.json()
        summary_md = (
            f"**Intent:** {data['intent']}  \n"
            f"**Root cause:** {data['root_cause_category']} (confidence: {data['confidence']:.2f})  \n\n"
            f"{data['root_cause_summary']}"
        )
        if data.get("contributing_factors"):
            summary_md += "\n\n**Contributing factors:**\n" + "\n".join(f"- {f}" for f in data["contributing_factors"])
        if data.get("historical_context"):
            summary_md += f"\n\n**Historical context:** {data['historical_context'].get('summary', '')}"

        st.session_state.messages.append({"role": "assistant", "content": summary_md})

        if data.get("requires_approval"):
            st.session_state.pending_actions = data["proposed_actions"]
            st.session_state.pending_synthesis = {
                "root_cause_summary": data["root_cause_summary"],
                "root_cause_category": data["root_cause_category"],
            }
    st.rerun()

if st.session_state.pending_actions:
    st.divider()
    st.subheader("⚠️ Proposed Actions — Approval Required")
    decisions = {}
    for i, a in enumerate(st.session_state.pending_actions):
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"**[{i}] {a['action_type']}**({a['params']})  \n_{a['rationale']}_")
        with col2:
            decisions[str(i)] = st.checkbox("Approve", key=f"approve_{i}", value=True)

    if st.button("✅ Submit Decisions", type="primary"):
        with st.spinner("Starting approval workflow..."):
            start_resp = requests.post(f"{API_URL}/workflows/start", json={
                "incident_id": "INC-LIVE",
                "proposed_actions": st.session_state.pending_actions,
                "synthesis": st.session_state.pending_synthesis,
            })
            workflow_id = start_resp.json()["workflow_id"]
            requests.post(f"{API_URL}/workflows/{workflow_id}/decide", json={"decisions": decisions})
            result = requests.get(f"{API_URL}/workflows/{workflow_id}/result").json()

        st.success("Actions processed.")
        st.json(result)
        st.session_state.pending_actions = None
        st.session_state.pending_synthesis = None
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"Executed {len(result['executed'])} action(s), skipped {len(result['skipped'])}.",
        })