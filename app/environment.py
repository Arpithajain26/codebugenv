import uuid
import time
from typing import Optional
from app.models import State, StepResult, ActionType
from app.tasks import TASKS
from app.graders import grade_response

class CodeBugEnvironment:
    def __init__(self):
        self.current_task = None
        self.current_task_id = None
        self.episode_id = None
        self.step_count = 0
        self.max_steps = 5
        self.done = False
        self.total_reward = 0.0
        self.history = []

    def reset(self, task_id: Optional[str] = None) -> State:
        self.episode_id = str(uuid.uuid4())
        self.step_count = 0
        self.done = False
        self.total_reward = 0.0
        self.history = []

        if task_id and task_id in TASKS:
            self.current_task_id = task_id
        else:
            import random
            self.current_task_id = random.choice(list(TASKS.keys()))

        self.current_task = TASKS[self.current_task_id]

        return State(
            episode_id=self.episode_id,
            task_id=self.current_task_id,
            task_description=self.current_task["description"],
            buggy_code=self.current_task["buggy_code"],
            language=self.current_task["language"],
            difficulty=self.current_task["difficulty"],
            step=self.step_count,
            max_steps=self.max_steps,
            done=self.done,
            total_reward=self.total_reward,
            hints=self.current_task.get("hints", []),
            context=self.current_task.get("context", ""),
        )

    def step(self, action: str, action_type: ActionType = ActionType.SUBMIT_FIX) -> StepResult:
        if self.done:
            return StepResult(
                state=self.state(),
                reward=0.0,
                done=True,
                info={"error": "Episode already done. Call reset()."},
            )

        self.step_count += 1
        reward = 0.0
        info = {}

        if action_type == ActionType.SUBMIT_FIX:
            score = grade_response(self.current_task_id, action)
            reward = score
            self.total_reward += reward
            info["score"] = score
            info["feedback"] = self._get_feedback(score)
            self.done = True  # one attempt per episode for SUBMIT

        elif action_type == ActionType.REQUEST_HINT:
            hints = self.current_task.get("hints", [])
            hint_index = min(self.step_count - 1, len(hints) - 1)
            info["hint"] = hints[hint_index] if hints else "No hints available."
            reward = -0.05  # small penalty for using hints

        elif action_type == ActionType.ANALYZE:
            reward = 0.01
            info["analysis_accepted"] = True

        if self.step_count >= self.max_steps:
            self.done = True

        self.history.append({
            "step": self.step_count,
            "action_type": action_type,
            "action": action[:200],
            "reward": reward,
        })

        return StepResult(
            state=self.state(),
            reward=reward,
            done=self.done,
            info=info,
        )

    def state(self) -> State:
        if self.current_task is None:
            raise ValueError("No active episode. Call reset() first.")
        return State(
            episode_id=self.episode_id,
            task_id=self.current_task_id,
            task_description=self.current_task["description"],
            buggy_code=self.current_task["buggy_code"],
            language=self.current_task["language"],
            difficulty=self.current_task["difficulty"],
            step=self.step_count,
            max_steps=self.max_steps,
            done=self.done,
            total_reward=self.total_reward,
            hints=self.current_task.get("hints", []),
            context=self.current_task.get("context", ""),
        )

    def _get_feedback(self, score: float) -> str:
        if score >= 0.9:
            return "Excellent! The fix is correct and clean."
        elif score >= 0.7:
            return "Good fix! Minor issues remain."
        elif score >= 0.5:
            return "Partial fix. Some bugs still present."
        elif score >= 0.3:
            return "Attempted but significant issues remain."
        else:
            return "Fix is incorrect or introduced new bugs."
