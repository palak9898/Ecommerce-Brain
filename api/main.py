from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from graph.runner import run_turn, get_thread_state
from workflows.client import start_approval_workflow, submit_decisions, get_workflow_result, get_workflow_status

app = FastAPI(title="AI E-commerce Operations Brain")


class AskRequest(BaseModel):
    thread_id: str
    question: str
    target_date: str


class StartWorkflowRequest(BaseModel):
    incident_id: str
    proposed_actions: list[dict]
    synthesis: dict


class DecideRequest(BaseModel):
    decisions: dict[str, bool]  # JSON object keys arrive as strings; cast to int internally


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest):
    try:
        return run_turn(req.thread_id, req.question, req.target_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/history/{thread_id}")
def history(thread_id: str):
    return get_thread_state(thread_id)


@app.post("/workflows/start")
async def workflows_start(req: StartWorkflowRequest):
    workflow_id = await start_approval_workflow(req.incident_id, req.proposed_actions, req.synthesis)
    return {"workflow_id": workflow_id}


@app.post("/workflows/{workflow_id}/decide")
async def workflows_decide(workflow_id: str, req: DecideRequest):
    decisions_int = {int(k): v for k, v in req.decisions.items()}
    await submit_decisions(workflow_id, decisions_int)
    return {"status": "submitted"}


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

from observability.langfuse_client import flush

@app.on_event("shutdown")
def shutdown_event():
    flush()

@app.post("/ask")
def ask(req: AskRequest):
    try:
        response = run_turn(req.thread_id, req.question, req.target_date)
        flush()  # immediate visibility in Langfuse UI during live demos
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))