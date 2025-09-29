from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.agent_orch.graph_builder import build_graph
from src.agent_orch.agents.notification import NotificationAgent
from src.agent_orch.agents.action_executor import ScalingAgent

# Initialize FastAPI app
app = FastAPI(title="Agent Orchestrator API")

# Build workflow from graph_builder
workflow = build_graph()

# Initialize agents
notification_agent = NotificationAgent()
scaling_agent = ScalingAgent()  

# In-memory state storage for manual approvals
state_store = {}

# Request schemas
class PipelineRequest(BaseModel):
    server_id: str
    resource_type: str

class ApprovalRequest(BaseModel):
    server_id: str
    resource_type: str
    approval: str  # 'yes' or 'no'
    scale_percent: int = 0  # percentage to scale if approved

# Root endpoint (health check)
@app.get("/")
def health_check():
    return {"status": "ok", "message": "Agent Orchestrator API is running"}

# Run full pipeline
@app.post("/pipeline")
async def run_pipeline(req: PipelineRequest):
    state = {"server_id": req.server_id, "resource_type": req.resource_type}
    result = await workflow.ainvoke(state)  # async invoke

    # Save state for manual approval API
    key = f"{req.server_id}_{req.resource_type}"
    state_store[key] = state
    return result

# Manual approval endpoint
@app.post("/approve_scaling/")
def approve_scaling(request: ApprovalRequest):
    key = f"{request.server_id}_{request.resource_type}"
    
    # Get existing state
    if key not in state_store:
        raise HTTPException(status_code=404, detail="State not found for this server/resource")

    state = state_store[key]

    # Update recommendation with scale_percent if approved
    if request.approval.lower() == "yes":
        state["manual_proceed"] = True
        state["recommendation"]["scale_percent"] = request.scale_percent
    else:
        state["manual_proceed"] = False

    # Optional: log/manual approve in notification agent
    state = notification_agent.manual_approve(
        state=state,
        server_id=request.server_id,
        resource_type=request.resource_type,
        approval=request.approval
    )

    # Trigger scaling agent if approved
    if state.get("manual_proceed", False) and state["recommendation"]["decision"] != "no_change":
        # Placeholder for actual scaling; implement VMware connection here
        # scaling_agent.run(state)
        state["scaling_triggered"] = True
    else:
        state["scaling_triggered"] = False

    # Update state store
    state_store[key] = state
    return {"message": "Approval processed", "state": state}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run('main:app', host="0.0.0.0", port=8000, log_level="info")
