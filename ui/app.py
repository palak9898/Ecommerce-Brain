import uuid
import requests
import streamlit as st
from datetime import date, timedelta

API_URL = "http://localhost:8000"
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

st.set_page_config(page_title="AI E-commerce Operations Brain", layout="wide", page_icon="🧠")

# --- INITIALIZE STATE ---
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"session-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_actions" not in st.session_state:
    st.session_state.pending_actions = None
if "pending_synthesis" not in st.session_state:
    st.session_state.pending_synthesis = None


def load_conversation(session_id: str):
    """Switch active thread and load history from API."""
    st.session_state.thread_id = session_id
    st.session_state.pending_actions = None
    st.session_state.pending_synthesis = None
    try:
        resp = requests.get(f"{API_URL}/sessions/{session_id}/messages", timeout=10)
        if resp.status_code == 200:
            st.session_state.messages = [
                {"role": m["role"], "content": m["content"], "raw_data": m.get("raw_data")}
                for m in resp.json()
            ]
        else:
            st.session_state.messages = []
    except Exception:
        st.session_state.messages = []


def create_new_chat():
    """Start a fresh chat thread."""
    new_id = f"session-{uuid.uuid4().hex[:8]}"
    st.session_state.thread_id = new_id
    st.session_state.messages = []
    st.session_state.pending_actions = None
    st.session_state.pending_synthesis = None


# --- SIDEBAR: CHAT HISTORY & CONTROLS ---
with st.sidebar:
    st.title("🧠 Ops Brain")
    
    # + NEW CHAT BUTTON
    if st.button("➕ **New Conversation**", use_container_width=True, type="primary"):
        create_new_chat()
        st.rerun()

    st.divider()
    target_date = st.text_input("📅 Date in question", value=YESTERDAY)

    st.subheader("💬 Past Conversations")
    try:
        sessions_resp = requests.get(f"{API_URL}/sessions", timeout=5)
        sessions = sessions_resp.json() if sessions_resp.status_code == 200 else []
    except Exception:
        sessions = []

    if sessions:
        for s in sessions:
            col1, col2 = st.columns([5, 1])
            is_active = (s["session_id"] == st.session_state.thread_id)
            btn_label = f"👉 {s['title']}" if is_active else f"💬 {s['title']}"
            
            with col1:
                if st.button(btn_label, key=f"sess_{s['session_id']}", use_container_width=True):
                    load_conversation(s["session_id"])
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"del_{s['session_id']}"):
                    requests.delete(f"{API_URL}/sessions/{s['session_id']}")
                    if is_active:
                        create_new_chat()
                    st.rerun()
    else:
        st.caption("No previous conversations yet.")

    st.divider()
    if st.button("🔄 Reset Demo Data", use_container_width=True):
        with st.spinner("Resetting to Day-0..."):
            requests.post(f"{API_URL}/admin/reset")
            create_new_chat()
            st.success("Demo restored to Day-0.")
            st.rerun()


# --- MAIN CHAT PANEL ---
st.title("📊 AI E-commerce Operations Manager")

# Display previous conversation messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat Input
question = st.chat_input("Ask a business question, fix an issue, or recall past incidents...")

if question:
    # 1. Append user question to UI
    st.session_state.messages.append({"role": "user", "content": question})
    
    # 2. Call Backend API with generous 180s timeout
    with st.spinner("Ops Brain investigating across domains..."):
        try:
            resp = requests.post(
                f"{API_URL}/ask",
                json={
                    "thread_id": st.session_state.thread_id,
                    "question": question,
                    "target_date": target_date,
                },
                timeout=180,  # 3 minutes for deep multi-agent cross-domain queries
            )
            if resp.status_code == 200:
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

                st.session_state.messages.append({"role": "assistant", "content": summary_md, "raw_data": data})

                # Check if approval is required
                if data.get("requires_approval") and data.get("proposed_actions"):
                    st.session_state.pending_actions = data["proposed_actions"]
                    st.session_state.pending_synthesis = {
                        "root_cause_summary": data["root_cause_summary"],
                        "root_cause_category": data["root_cause_category"],
                    }
            else:
                st.session_state.messages.append({"role": "assistant", "content": f"⚠️ Error: {resp.text}"})
        except requests.exceptions.Timeout:
            err_text = "⚠️ Request timed out after 180 seconds. Please verify your LLM proxy connection."
            st.session_state.messages.append({"role": "assistant", "content": err_text})
        except Exception as e:
            st.session_state.messages.append({"role": "assistant", "content": f"⚠️ Failed to reach API: {e}"})

    st.rerun()


# --- HUMAN APPROVAL SECTION ---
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
        with st.spinner("Submitting decisions to Temporal workflow..."):
            try:
                start_resp = requests.post(
                    f"{API_URL}/workflows/start",
                    json={
                        "incident_id": "INC-LIVE",
                        "proposed_actions": st.session_state.pending_actions,
                        "synthesis": st.session_state.pending_synthesis,
                    },
                    timeout=30,
                )
                workflow_id = start_resp.json()["workflow_id"]
                requests.post(f"{API_URL}/workflows/{workflow_id}/decide", json={"decisions": decisions}, timeout=30)
                result = requests.get(f"{API_URL}/workflows/{workflow_id}/result", timeout=60).json()

                st.success("Actions processed.")
                st.json(result)
                st.session_state.pending_actions = None
                st.session_state.pending_synthesis = None
                
                exec_msg = f"✅ **HITL Execution Complete:** Executed {len(result.get('executed', []))} action(s), skipped {len(result.get('skipped', []))}."
                st.session_state.messages.append({"role": "assistant", "content": exec_msg})
                st.rerun()
            except Exception as e:
                st.error(f"Error executing approval: {e}")