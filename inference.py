"""
inference.py — Baseline agent for CodeBugEnv

Uses an LLM (via OpenAI-compatible API) to detect and fix bugs in code.
Runs all 3 tasks and reports scores.

Usage:
    export API_BASE_URL="https://api.openai.com/v1"
    export MODEL_NAME="gpt-4o-mini"
    export HF_TOKEN="your_token_here"
    python inference.py

Or against a local server:
    export API_BASE_URL="http://localhost:7860/v1"
    python inference.py
"""

import os
import json
import time
import requests
from openai import OpenAI

# ── Configuration ────────────────────────────────────────────────────────────
API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME   = os.environ.get("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN     = os.environ.get("HF_TOKEN", "")
import os

ENV_URL = os.environ.get("ENV_URL", "http://localhost:7860")

# ── OpenAI client ─────────────────────────────────────────────────────────────
client = OpenAI(
    api_key=HF_TOKEN or "dummy-key",
    base_url=API_BASE_URL,
)

SYSTEM_PROMPT = """\
You are an expert software engineer specializing in code review and bug fixing.
You will be given buggy code and must produce a corrected version.

Rules:
1. Fix ALL bugs present in the code.
2. Do not add new functionality — only fix bugs.
3. Return ONLY the fixed code inside a Python code block.
4. Add brief inline comments for each fix using # Fix N: explanation format.
5. Do not include any explanation outside the code block.

Format your response as:
```python
# your fixed code here
```
"""

def call_llm(buggy_code: str, task_description: str, difficulty: str) -> str:
    """Call the LLM to fix the buggy code."""
    user_message = f"""Task ({difficulty.upper()}): {task_description}

Buggy code to fix:
```python
{buggy_code}
```

Return the complete fixed code."""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.0,
        max_tokens=1500,
    )
    return response.choices[0].message.content


def run_task(task_id: str) -> dict:
    """Run one full episode for a given task."""
    print(f"\n{'='*60}")
    print(f"  Task: {task_id}")
    print(f"{'='*60}")

    # 1. Reset environment
    reset_resp = requests.post(
        f"{ENV_URL}/reset",
        json={"task_id": task_id},
        timeout=30,
    )
    reset_resp.raise_for_status()
    state = reset_resp.json()

    print(f"  Difficulty : {state['difficulty']}")
    print(f"  Language   : {state['language']}")
    print(f"  Episode ID : {state['episode_id']}")
    print(f"\n  Buggy Code:\n{'-'*40}")
    print(state["buggy_code"])
    print(f"{'-'*40}")

    # 2. Call LLM
    t0 = time.time()
    fixed_code = call_llm(
        buggy_code=state["buggy_code"],
        task_description=state["task_description"],
        difficulty=state["difficulty"],
    )
    elapsed = time.time() - t0
    print(f"\n  LLM Response ({elapsed:.1f}s):\n{'-'*40}")
    print(fixed_code[:600] + ("..." if len(fixed_code) > 600 else ""))
    print(f"{'-'*40}")

    # 3. Submit fix
    step_resp = requests.post(
        f"{ENV_URL}/step",
        json={"action": fixed_code, "action_type": "submit_fix"},
        timeout=30,
    )
    step_resp.raise_for_status()
    result = step_resp.json()

    score = result["info"].get("score", 0.0)
    feedback = result["info"].get("feedback", "")
    reward = result["reward"]

    print(f"\n  Score    : {score:.4f}")
    print(f"  Reward   : {reward:.4f}")
    print(f"  Feedback : {feedback}")
    print(f"  Done     : {result['done']}")

    return {
        "task_id": task_id,
        "difficulty": state["difficulty"],
        "score": score,
        "reward": reward,
        "feedback": feedback,
        "llm_time_sec": round(elapsed, 2),
    }


def main():
    print("\n" + "="*60)
    print("  CodeBugEnv — Baseline Inference")
    print(f"  Model    : {MODEL_NAME}")
    print(f"  Env URL  : {ENV_URL}")
    print("="*60)

    # Health check
    try:
        health = requests.get(f"{ENV_URL}/health", timeout=10)
        health.raise_for_status()
        print(f"\n  Environment health: {health.json()['status']}")
        tasks_available = health.json()["tasks_available"]
        print(f"  Tasks available: {tasks_available}")
    except Exception as e:
        print(f"\n  ERROR: Cannot reach environment at {ENV_URL}")
        print(f"  {e}")
        print("  Make sure the server is running: uvicorn app.main:app --host 0.0.0.0 --port 7860")
        return

    # Run all tasks
    task_ids = ["task_easy", "task_medium", "task_hard"]
    results = []

    for task_id in task_ids:
        try:
            result = run_task(task_id)
            results.append(result)
        except Exception as e:
            print(f"\n  ERROR on {task_id}: {e}")
            results.append({"task_id": task_id, "score": 0.0, "error": str(e)})

    # Summary
    print("\n" + "="*60)
    print("  RESULTS SUMMARY")
    print("="*60)
    total_score = 0.0
    for r in results:
        score = r.get("score", 0.0)
        total_score += score
        difficulty = r.get("difficulty", "?")
        print(f"  {r['task_id']:20s} [{difficulty:6s}]  score={score:.4f}")

    avg_score = total_score / len(results) if results else 0.0
    print(f"\n  Average Score : {avg_score:.4f}")
    print(f"  Total Tasks   : {len(results)}")
    print("="*60)

    # Save results to JSON
    output = {
        "model": MODEL_NAME,
        "env_url": ENV_URL,
        "results": results,
        "average_score": round(avg_score, 4),
    }
    with open("inference_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n  Results saved to inference_results.json")


if __name__ == "__main__":
    main()
