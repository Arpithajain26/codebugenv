# 🐛 CodeBugEnv — OpenEnv Code Bug Detection Environment

An OpenEnv-compliant environment where AI agents detect and fix real-world Python bugs —
from simple syntax errors to critical security vulnerabilities.

---

## 🎯 What This Environment Does

CodeBugEnv presents agents with **buggy Python code** and asks them to produce a corrected version.
Graders evaluate fixes automatically and return a score between **0.0 and 1.0**.

### Three Tasks (Easy → Hard)

| Task | Difficulty | What to Fix | Expected Score |
|------|-----------|-------------|----------------|
| `task_easy` | 🟢 Easy | 3 bugs in a factorial function (syntax, base case, off-by-one) | ~0.85 |
| `task_medium` | 🟡 Medium | 7 bugs in a Stack class (wrong structure, LIFO semantics, exceptions) | ~0.65 |
| `task_hard` | 🔴 Hard | 5+ security vulnerabilities in a Flask API endpoint | ~0.40 |

---

## 🔌 API Reference

### `POST /reset`
Start a new episode.
```json
{ "task_id": "task_easy" }   // optional — omit for random task
```

### `POST /step`
Take an action.
```json
{
  "action": "def factorial(n):\n    ...",
  "action_type": "submit_fix"   // or "request_hint" / "analyze"
}
```

### `GET /state`
Get the current environment state without taking an action.

### `GET /health`
Health check — returns available tasks.

---

## 🚀 Quick Start

### Run Locally

```bash
git clone https://github.com/your-username/code-bug-env
cd code-bug-env
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 7860
```

Visit: http://localhost:7860/docs for the interactive Swagger UI.

### Run with Docker

```bash
docker build -t code-bug-env .
docker run -p 7860:7860 code-bug-env
```

---

## 🤖 Run the Baseline Agent

```bash
export API_BASE_URL="https://api.openai.com/v1"
export MODEL_NAME="gpt-4o-mini"
export HF_TOKEN="your_openai_key_here"
export ENV_URL="http://localhost:7860"

python inference.py
```

Results are saved to `inference_results.json`.

---

## 📊 Observation Space

| Field | Type | Description |
|-------|------|-------------|
| `episode_id` | string | Unique episode identifier |
| `task_id` | string | Active task name |
| `task_description` | string | What the agent needs to fix |
| `buggy_code` | string | The code with bugs |
| `language` | string | Programming language (python) |
| `difficulty` | string | easy / medium / hard |
| `step` | int | Current step number |
| `max_steps` | int | Maximum steps per episode (5) |
| `done` | bool | Whether episode has ended |
| `total_reward` | float | Cumulative reward so far |
| `hints` | list[str] | Available hints |
| `context` | string | Real-world use case context |

## ⚡ Action Space

| Action Type | Description | Reward |
|-------------|-------------|--------|
| `submit_fix` | Submit fixed code for grading | 0.0 – 1.0 |
| `request_hint` | Get a hint | -0.05 |
| `analyze` | Signal analysis step | +0.01 |

---

## 🏗️ Project Structure

```
code-bug-env/
├── app/
│   ├── main.py          # FastAPI server & endpoints
│   ├── environment.py   # Episode management & step logic
│   ├── tasks.py         # All 3 task definitions
│   ├── graders.py       # Deterministic scoring functions
│   └── models.py        # Pydantic typed models
├── inference.py         # Baseline LLM agent
├── openenv.yaml         # OpenEnv spec file
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 🔧 Environment Variables

| Variable | Description |
|----------|-------------|
| `API_BASE_URL` | OpenAI-compatible API base URL |
| `MODEL_NAME` | Model identifier (e.g. `gpt-4o-mini`) |
| `HF_TOKEN` | Hugging Face / API key |
| `ENV_URL` | CodeBugEnv server URL (default: `http://localhost:7860`) |

---

## 📄 License

MIT
