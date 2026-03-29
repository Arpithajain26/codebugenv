from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from enum import Enum


class ActionType(str, Enum):
    SUBMIT_FIX = "submit_fix"
    REQUEST_HINT = "request_hint"
    ANALYZE = "analyze"


class State(BaseModel):
    episode_id: str
    task_id: str
    task_description: str
    buggy_code: str
    language: str
    difficulty: str
    step: int
    max_steps: int
    done: bool
    total_reward: float
    hints: List[str] = []
    context: str = ""


class StepResult(BaseModel):
    state: State
    reward: float
    done: bool
    info: Dict[str, Any] = {}


class StepRequest(BaseModel):
    action: str
    action_type: ActionType = ActionType.SUBMIT_FIX


class ResetRequest(BaseModel):
    task_id: Optional[str] = None


class TaskInfo(BaseModel):
    task_id: str
    description: str
    difficulty: str
    language: str


class HealthResponse(BaseModel):
    status: str
    version: str
    tasks_available: List[str]
