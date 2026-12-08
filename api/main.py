import json
from time import perf_counter
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

from graph.runner import run_turn, get_thread_state
from workflows.client import (
    start_approval_workflow,
    submit_decisions,
    get_workflow_result,
    get_workflow_status,
)
from data.generators.db_helpers import get_connection
from pydantic import BaseModel, Field, field_validator
from observability.logging_config import logger
app = FastAPI(title="AI E-commerce Operations Brain")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started_at = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "HTTP request failed method=%s path=%s",
            request.method,
            request.url.path,
        )
        raise

    logger.info(
        "HTTP request completed method=%s path=%s status_code=%d duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        (perf_counter() - started_at) * 1000,
    )
    return response


class AskRequest(BaseModel):
    thread_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    target_date: str

    @field_validator("question")
    @classmethod
    def validate_non_empty_question(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty or contain only whitespace.")
        if len(cleaned) < 2:
            raise ValueError("Question is too short to process.")
        return cleaned


class CreateSessionRequest(BaseModel):
    session_id: str
    title: Optional[str] = "New Conversation"


class StartWorkflowRequest(BaseModel):
    incident_id: str
    proposed_actions: list[dict]
    synthesis: dict


class DecideRequest(BaseModel):
    decisions: dict[str, bool]


@app.get("/health")
def health():
    return {"status": "ok"}


# --- CHAT SESSION MANAGEMENT ---

@app.get("/sessions")
def list_sessions():
    """List all previous conversation sessions for the sidebar."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT session_id, title, created_at, updated_at 
        FROM chat_sessions 
        ORDER BY updated_at DESC;
    """)
    rows = cur.fetchall()
    conn.close()
    return [{"session_id": r[0], "title": r[1], "created_at": str(r[2]), "updated_at": str(r[3])} for r in rows]


@app.post("/sessions")
def create_session(req: CreateSessionRequest):
    """Create a new chat session."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO chat_sessions (session_id, title, created_at, updated_at)
        VALUES (%s, %s, now(), now())
        ON CONFLICT (session_id) DO UPDATE SET title = EXCLUDED.title;
    """, (req.session_id, req.title))
    conn.commit()
    conn.close()
    return {"status": "created", "session_id": req.session_id}


@app.get("/sessions/{session_id}/messages")
def get_session_messages(session_id: str):
    """Load message history for a specific conversation thread."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT role, content, raw_data, created_at 
        FROM chat_messages 
        WHERE session_id = %s 
        ORDER BY message_id ASC;
    """, (session_id,))
    rows = cur.fetchall()
    conn.close()
    return [
        {"role": r[0], "content": r[1], "raw_data": r[2], "created_at": str(r[3])}
        for r in rows
    ]


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    """Delete a conversation thread."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM chat_sessions WHERE session_id = %s", (session_id,))
    conn.commit()
    conn.close()
    return {"status": "deleted"}


# --- ASK ENDPOINT WITH PERSISTENCE & ERROR RECOVERY ---

@app.post("/ask")
def ask(req: AskRequest):
    conn = get_connection()
    cur = conn.cursor()

    # 1. Update session title to the user's question preview (first 40 characters)
    question_title = (req.question[:38] + "...") if len(req.question) > 38 else req.question
    
    cur.execute("SELECT title FROM chat_sessions WHERE session_id = %s", (req.thread_id,))
    existing = cur.fetchone()
    if not existing:
        cur.execute(
            "INSERT INTO chat_sessions (session_id, title, created_at, updated_at) VALUES (%s, %s, now(), now())",
            (req.thread_id, question_title)
        )
    elif existing[0] in ("New Conversation", "New Chat", "Draft"):
        cur.execute(
            "UPDATE chat_sessions SET title = %s, updated_at = now() WHERE session_id = %s",
            (question_title, req.thread_id)
        )
    else:
        cur.execute("UPDATE chat_sessions SET updated_at = now() WHERE session_id = %s", (req.thread_id,))

    # 2. Record User Message
    cur.execute(
        "INSERT INTO chat_messages (session_id, role, content) VALUES (%s, 'user', %s)",
        (req.thread_id, req.question)
    )
    conn.commit()

    # 3. Run Multi-Agent Graph Turn with Error Persistence
    try:
        response = run_turn(req.thread_id, req.question, req.target_date)

        summary_md = (
            f"**Intent:** {response['intent']}  \n"
            f"**Root cause:** {response['root_cause_category']} (confidence: {response['confidence']:.2f})  \n\n"
            f"{response['root_cause_summary']}"
        )
        if response.get("contributing_factors"):
            summary_md += "\n\n**Contributing factors:**\n" + "\n".join(f"- {f}" for f in response["contributing_factors"])
        if response.get("historical_context"):
            summary_md += f"\n\n**Historical context:** {response['historical_context'].get('summary', '')}"

        cur.execute(
            "INSERT INTO chat_messages (session_id, role, content, raw_data) VALUES (%s, 'assistant', %s, %s)",
            (req.thread_id, summary_md, json.dumps(response))
        )
        conn.commit()
        conn.close()
        return response

    except Exception as e:
        logger.exception("Ask request failed thread_id=%s", req.thread_id)
        # Save error message to DB so history retains the error state
        error_msg = f"⚠️ **Error during investigation:** {str(e)}"
        cur.execute(
            "INSERT INTO chat_messages (session_id, role, content, raw_data) VALUES (%s, 'assistant', %s, %s)",
            (req.thread_id, error_msg, json.dumps({"error": str(e)}))
        )
        conn.commit()
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))


# --- WORKFLOW ENDPOINTS ---

@app.get("/history/{thread_id}")
def history(thread_id: str):
    return get_thread_state(thread_id)


@app.post("/workflows/start")
async def workflows_start(req: StartWorkflowRequest):
    try:
        workflow_id = await start_approval_workflow(req.incident_id, req.proposed_actions, req.synthesis)
        logger.info(
            "Approval workflow started workflow_id=%s incident_id=%s action_count=%d",
            workflow_id,
            req.incident_id,
            len(req.proposed_actions),
        )
        return {"workflow_id": workflow_id}
    except Exception as e:
        logger.exception("Unable to start approval workflow incident_id=%s", req.incident_id)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/workflows/{workflow_id}/decide")
async def workflows_decide(workflow_id: str, req: DecideRequest):
    try:
        decisions_int = {int(k): v for k, v in req.decisions.items()}
        await submit_decisions(workflow_id, decisions_int)
        return {"status": "submitted"}
    except Exception as e:
        logger.exception("Unable to submit workflow decisions workflow_id=%s", workflow_id)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/workflows/{workflow_id}/status")
async def workflows_status(workflow_id: str):
    return {"status": await get_workflow_status(workflow_id)}


@app.get("/workflows/{workflow_id}/result")
async def workflows_result(workflow_id: str):
    return await get_workflow_result(workflow_id)


@app.post("/admin/reset")
def admin_reset():
    from scripts.reset_demo import main as reset_main
    try:
        reset_main()
        return {"status": "reset_complete"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))