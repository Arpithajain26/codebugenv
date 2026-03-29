from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.models import (
    State, StepResult, StepRequest, ResetRequest,
    TaskInfo, HealthResponse, ActionType
)
from app.environment import CodeBugEnvironment
from app.tasks import TASKS

app = FastAPI(
    title="CodeBugEnv",
    description="OpenEnv environment for AI agents to detect and fix real-world code bugs.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# One environment instance per server (stateful for demo; in prod use sessions)
env = CodeBugEnvironment()


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        version="1.0.0",
        tasks_available=list(TASKS.keys()),
    )


@app.post("/reset", response_model=State)
def reset(req: ResetRequest = ResetRequest()):
    """Start a new episode. Optionally specify a task_id."""
    return env.reset(task_id=req.task_id)


@app.post("/step", response_model=StepResult)
def step(req: StepRequest):
    """
    Take an action in the environment.
    
    action_type options:
    - submit_fix: Submit your fixed code (ends episode, returns score)
    - request_hint: Get a hint (small reward penalty)
    - analyze: Signal you're analyzing the code (tiny positive reward)
    """
    if env.current_task is None:
        raise HTTPException(status_code=400, detail="No active episode. Call /reset first.")
    return env.step(action=req.action, action_type=req.action_type)


@app.get("/state", response_model=State)
def state():
    """Get the current environment state without taking an action."""
    if env.current_task is None:
        raise HTTPException(status_code=400, detail="No active episode. Call /reset first.")
    return env.state()


@app.get("/tasks", response_model=list[TaskInfo])
def list_tasks():
    """List all available tasks with metadata."""
    return [
        TaskInfo(
            task_id=tid,
            description=t["description"][:120] + "...",
            difficulty=t["difficulty"],
            language=t["language"],
        )
        for tid, t in TASKS.items()
    ]


@app.get("/tasks/{task_id}", response_model=TaskInfo)
def get_task(task_id: str):
    """Get metadata for a specific task."""
    if task_id not in TASKS:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
    t = TASKS[task_id]
    return TaskInfo(
        task_id=task_id,
        description=t["description"],
        difficulty=t["difficulty"],
        language=t["language"],
    )
