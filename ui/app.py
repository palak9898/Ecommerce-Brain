import uuid
import requests
import streamlit as st
from datetime import date, timedelta

API_URL = "http://localhost:8000"
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="AI E-commerce Operations Brain",
    layout="wide",
    page_icon="🧠",
    initial_sidebar_state="expanded",
)

# --- MINIMAL ENTERPRISE CSS ---
st.markdown(
    """
    <style>
        /* Clean Enterprise Tables */
    table {
        width: 100% !important;
        border-collapse: collapse !important;
        margin: 1rem 0 !important;
        font-size: 0.88rem !important;
    }
    th {
        background-color: rgba(128, 128, 128, 0.08) !important;
        color: inherit !important;
        font-weight: 600 !important;
        text-align: left !important;
        padding: 10px 14px !important;
        border-bottom: 2px solid rgba(128, 128, 128, 0.25) !important;
    }
    td {
        padding: 9px 14px !important;
        border-bottom: 1px solid rgba(128, 128, 128, 0.15) !important;
    }
    tr:hover td {
        background-color: rgba(128, 128, 128, 0.04) !important;
    }
    /* Global clean typography & margins */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    
    /* Header layout */
    .app-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-bottom: 0.75rem;
        border-bottom: 1px solid rgba(128, 128, 128, 0.2);
        margin-bottom: 1.5rem;
    }
    .app-title {
        font-size: 1.4rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .app-subtitle {
        font-size: 0.85rem;
        color: gray;
        margin-top: 0.2rem;
    }

    /* Tag / Pill badges */
    .badge {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-right: 0.35rem;
        margin-bottom: 0.35rem;
    }
    .badge-primary { background: rgba(59, 130, 246, 0.12); color: #2563EB; border: 1px solid rgba(59, 130, 246, 0.3); }
    .badge-success { background: rgba(16, 185, 129, 0.12); color: #059669; border: 1px solid rgba(16, 185, 129, 0.3); }
    .badge-warning { background: rgba(245, 158, 11, 0.12); color: #D97706; border: 1px solid rgba(245, 158, 11, 0.3); }
    .badge-neutral { background: rgba(107, 114, 128, 0.12); color: #4B5563; border: 1px solid rgba(107, 114, 128, 0.3); }

    /* Action & Summary Card Aesthetics */
    .section-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: gray;
        margin-bottom: 0.4rem;
    }
    
    /* Clean chat adjustments */
    [data-testid="stChatMessage"] {
        padding: 1rem;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- STATE INITIALIZATION ---
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"session-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_actions" not in st.session_state:
    st.session_state.pending_actions = None
if "pending_synthesis" not in st.session_state:
    st.session_state.pending_synthesis = None


def load_conversation(session_id: str):
    """Switch active thread and retrieve persistent chat records."""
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
    """Start an empty conversation thread."""
    new_id = f"session-{uuid.uuid4().hex[:8]}"
    st.session_state.thread_id = new_id
    st.session_state.messages = []
    st.session_state.pending_actions = None
    st.session_state.pending_synthesis = None


# --- SIDEBAR: MINIMAL NAVIGATION & CONTROLS ---
with st.sidebar:
    st.markdown("### 🧠 Operations Brain")
    st.caption("Multi-Agent Diagnostic & Autonomous Operations Engine")

    if st.button("➕ **New Session**", use_container_width=True, type="primary"):
        create_new_chat()
        st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    target_date = st.text_input("Analysis Target Date", value=YESTERDAY, help="Operational anchor date for signals (YYYY-MM-DD)")

    st.markdown("---")
    st.markdown("<div class='section-label'>Recent Sessions</div>", unsafe_allow_html=True)

    try:
        sessions_resp = requests.get(f"{API_URL}/sessions", timeout=4)
        sessions = sessions_resp.json() if sessions_resp.status_code == 200 else []
    except Exception:
        sessions = []

    if sessions:
        for s in sessions:
            col_nav, col_del = st.columns([5, 1])
            is_active = s["session_id"] == st.session_state.thread_id
            label = f"▸ {s['title']}" if is_active else s["title"]

            with col_nav:
                if st.button(label, key=f"sess_{s['session_id']}", use_container_width=True):
                    load_conversation(s["session_id"])
                    st.rerun()
            with col_del:
                if st.button("×", key=f"del_{s['session_id']}", help="Delete thread"):
                    requests.delete(f"{API_URL}/sessions/{s['session_id']}")
                    if is_active:
                        create_new_chat()
                    st.rerun()
    else:
        st.caption("No stored sessions found.")

    st.markdown("---")
    with st.expander("System Administration", expanded=False):
        st.caption("Reset Postgres & Qdrant to baseline Day-0 state.")
        if st.button("Restore Seed Baseline", use_container_width=True):
            with st.spinner("Restoring clean state..."):
                requests.post(f"{API_URL}/admin/reset")
                create_new_chat()
                st.success("State reset complete.")
                st.rerun()


# --- TOP BAR / HEADER ---
st.markdown(
    f"""
    <div class="app-header">
        <div>
            <div class="app-title">AI E-commerce Operations Brain</div>
            <div class="app-subtitle">Cross-Domain Root Cause Analysis • Human-in-the-Loop Remediation • Temporal Workflows</div>
        </div>
        <div style="text-align: right;">
            <span class="badge badge-neutral">THREAD: {st.session_state.thread_id[:16]}</span>
            <span class="badge badge-success">SYSTEM ACTIVE</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --- FORMATTER HELPERS ---
def render_assistant_structured_message(raw: dict):
    """Render rich structured response cards without raw JSON dumps."""
    intent = raw.get("intent", "diagnostic").upper()
    category = raw.get("root_cause_category", "unknown").upper()
    confidence = raw.get("confidence", 0.0)
    agents = raw.get("agents_invoked", [])
    summary = raw.get("root_cause_summary", "")
    factors = raw.get("contributing_factors", [])
    history = raw.get("historical_context")

    # 1. Metadata Chips Row
    chips_html = f"""
    <div style="margin-bottom: 0.8rem;">
        <span class="badge badge-primary">INTENT: {intent}</span>
        <span class="badge badge-warning">CAUSE: {category}</span>
        <span class="badge badge-success">CONFIDENCE: {int(confidence * 100)}%</span>
    """
    for a in agents:
        chips_html += f'<span class="badge badge-neutral">{a.upper()} AGENT</span>'
    chips_html += "</div>"
    st.markdown(chips_html, unsafe_allow_html=True)

    # 2. Executive Root Cause Summary
    with st.container(border=True):
        st.markdown("<div class='section-label'>Executive Diagnosis & Summary</div>", unsafe_allow_html=True)
        st.markdown(summary)

        # Contributing factors list
        if factors:
            st.markdown("<br><div class='section-label'>Observed Contributing Factors</div>", unsafe_allow_html=True)
            for f in factors:
                st.markdown(f"- {f}")

    # 3. Historical Playbook Context (If available)
    if history and isinstance(history, dict) and history.get("summary"):
        with st.container(border=True):
            st.markdown("<div class='section-label'>Historical Precedent & Incident Memory</div>", unsafe_allow_html=True)
            st.markdown(history.get("summary", ""))

            inc_id = history.get("most_similar_incident_id")
            recs = history.get("recommended_actions_from_history", [])
            if inc_id or recs:
                meta_cols = st.columns(2)
                if inc_id:
                    meta_cols[0].caption(f"Matched Incident: `{inc_id}`")
                if recs:
                    meta_cols[1].caption(f"Past Playbook Actions: {', '.join(recs)}")

    # 4. Domain Agent Findings Deep-Dive (Collapsible)
    has_deep_dive = any(
        raw.get(k)
        for k in [
            "sales_findings",
            "inventory_findings",
            "marketing_findings",
            "support_findings",
            "reflection_notes",
        ]
    )

    if has_deep_dive:
        with st.expander("Inspect Multi-Agent Evidence & Verification Trace", expanded=False):
            tab_names = []
            tab_keys = []
            if raw.get("sales_findings"):
                tab_names.append("Sales Analysis")
                tab_keys.append("sales_findings")
            if raw.get("inventory_findings"):
                tab_names.append("Inventory State")
                tab_keys.append("inventory_findings")
            if raw.get("marketing_findings"):
                tab_names.append("Campaign Signals")
                tab_keys.append("marketing_findings")
            if raw.get("support_findings"):
                tab_names.append("Customer Support")
                tab_keys.append("support_findings")
            if raw.get("reflection_notes"):
                tab_names.append("Reflection & Critique")
                tab_keys.append("reflection_notes")

            tabs = st.tabs(tab_names)
            for tab, key in zip(tabs, tab_keys):
                with tab:
                    findings = raw[key]
                    if isinstance(findings, dict):
                        # Display clean text summary first if present
                        if "summary" in findings:
                            st.markdown(f"**Analysis:** {findings['summary']}")
                        if "critique" in findings:
                            st.markdown(f"**Critique:** {findings['critique']}")

                        # Metrics overview
                        sub_cols = st.columns(3)
                        col_idx = 0
                        for k, v in findings.items():
                            if k not in ["summary", "critique", "evidence_used"]:
                                if isinstance(v, (int, float, str, bool)) and v is not None:
                                    sub_cols[col_idx % 3].metric(label=k.replace("_", " ").title(), value=str(v))
                                    col_idx += 1
                    else:
                        st.write(findings)


# --- CHAT HISTORY STREAM ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        raw_data = msg.get("raw_data")
        if msg["role"] == "assistant" and isinstance(raw_data, dict) and "root_cause_summary" in raw_data:
            render_assistant_structured_message(raw_data)
        else:
            st.markdown(msg["content"])


# --- USER INPUT SECTION ---
question = st.chat_input("Ask a business question (e.g., 'Why did sales drop yesterday?', 'Fix the problem', 'Has this happened before?')...")

if question and question.strip():
    question = question.strip()
    st.session_state.messages.append({"role": "user", "content": question})

    with st.spinner("Coordinating domain agents & synthesizing root cause..."):
        try:
            resp = requests.post(
                f"{API_URL}/ask",
                json={
                    "thread_id": st.session_state.thread_id,
                    "question": question,
                    "target_date": target_date,
                },
                timeout=600,
            )

            if resp.status_code == 200:
                data = resp.json()

                # Build clean fallback markdown for persistent storage
                summary_md = f"**{data.get('intent', '').upper()}**: {data.get('root_cause_summary', '')}"
                st.session_state.messages.append(
                    {"role": "assistant", "content": summary_md, "raw_data": data}
                )

                if data.get("requires_approval") and data.get("proposed_actions"):
                    st.session_state.pending_actions = data["proposed_actions"]
                    st.session_state.pending_synthesis = {
                        "root_cause_summary": data["root_cause_summary"],
                        "root_cause_category": data["root_cause_category"],
                    }
            else:
                st.session_state.messages.append(
                    {"role": "assistant", "content": f"⚠️ Operational Error ({resp.status_code}): {resp.text}"}
                )
        except requests.exceptions.Timeout:
            st.session_state.messages.append(
                {"role": "assistant", "content": "⚠️ Execution timeout exceeded (600s). Check proxy connection."}
            )
        except Exception as e:
            st.session_state.messages.append(
                {"role": "assistant", "content": f"⚠️ Failed to reach API backend: {e}"}
            )

    st.rerun()


# --- HUMAN-IN-THE-LOOP APPROVAL STATION ---
if st.session_state.pending_actions:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### ⚠️ Action Execution Checkpoint")
    st.caption("The Ops Brain formulated the following corrective actions. Review and authorize before database execution.")

    decisions = {}

    for i, a in enumerate(st.session_state.pending_actions):
        action_type = a.get("action_type", "Action").upper()
        params = a.get("params", {})
        rationale = a.get("rationale", "")
        priority = a.get("priority", 1)

        with st.container(border=True):
            col_info, col_decision = st.columns([4, 1.2])

            with col_info:
                st.markdown(f"**Action {i+1}: `{action_type}`** &nbsp; <span class='badge badge-neutral'>PRIORITY {priority}</span>", unsafe_allow_html=True)
                st.markdown(f"**Rationale:** {rationale}")

                # Clean structured parameters layout
                if params and isinstance(params, dict):
                    param_chips = " ".join([f"`{k}: {v}`" for k, v in params.items()])
                    st.markdown(f"**Parameters:** {param_chips}")

            with col_decision:
                st.markdown("<div class='section-label'>Authorization</div>", unsafe_allow_html=True)
                choice = st.selectbox(
                    label=f"Auth {i}",
                    options=["Approve", "Reject"],
                    index=0,
                    key=f"select_auth_{i}",
                    label_visibility="collapsed",
                )
                decisions[str(i)] = (choice == "Approve")

    st.markdown("<br>", unsafe_allow_html=True)
    col_submit, _ = st.columns([2, 5])
    with col_submit:
        if st.button("🚀 Commit Authorized Actions", type="primary", use_container_width=True):
            with st.spinner("Transmitting signals to Temporal Workflow orchestrator..."):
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

                    if start_resp.status_code != 200:
                        st.error(f"Failed to initiate workflow: {start_resp.text}")
                    else:
                        workflow_id = start_resp.json().get("workflow_id")
                        requests.post(
                            f"{API_URL}/workflows/{workflow_id}/decide",
                            json={"decisions": decisions},
                            timeout=30,
                        )
                        result = requests.get(
                            f"{API_URL}/workflows/{workflow_id}/result",
                            timeout=60,
                        ).json()

                        # Clear pending state
                        st.session_state.pending_actions = None
                        st.session_state.pending_synthesis = None

                        # Build a clean markdown notification
                        n_exec = len(result.get("executed", []))
                        n_skip = len(result.get("skipped", []))
                        exec_summary = f"✅ **Temporal Workflow Complete (`{workflow_id}`):** Executed **{n_exec}** authorized action(s), skipped **{n_skip}**."

                        st.session_state.messages.append({"role": "assistant", "content": exec_summary})
                        st.rerun()

                except Exception as e:
                    st.error(f"Error executing Temporal workflow: {e}")