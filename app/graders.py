"""
Graders for each task. Each grader returns a float in [0.0, 1.0].
Graders are deterministic and reproducible.
"""

import ast
import re
import sys
import io
import contextlib
from typing import Any


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _safe_exec(code: str, test_globals: dict) -> tuple[bool, str]:
    """Execute code safely, return (success, error_message)."""
    try:
        exec(compile(code, "<submitted>", "exec"), test_globals)
        return True, ""
    except SyntaxError as e:
        return False, f"SyntaxError: {e}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _extract_code_block(text: str) -> str:
    """Extract code from markdown code fences if present."""
    # Try ```python ... ``` or ``` ... ```
    pattern = r"```(?:python)?\n?(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


# ---------------------------------------------------------------------------
# Task Easy Grader — factorial function
# ---------------------------------------------------------------------------

def grade_easy(submitted_code: str) -> float:
    code = _extract_code_block(submitted_code)
    score = 0.0

    # Step 1: Must parse as valid Python (20%)
    try:
        ast.parse(code)
        score += 0.20
    except SyntaxError:
        return 0.0  # unparseable = 0

    # Step 2: Run test cases (60% total, 15% each)
    test_cases = [
        (0, 1),
        (1, 1),
        (5, 120),
        (7, 5040),
    ]

    g = {}
    ok, err = _safe_exec(code, g)
    if not ok or "factorial" not in g:
        return score  # syntax ok but no callable

    for inp, expected in test_cases:
        try:
            result = g["factorial"](inp)
            if result == expected:
                score += 0.15
        except Exception:
            pass

    # Step 3: Code quality — fixed the == vs = bug (10%)
    if "n == 0" in code or "n==0" in code:
        score += 0.05
    # Fixed range to include n
    if "n + 1" in code or "n+1" in code:
        score += 0.05

    return min(round(score, 4), 1.0)


# ---------------------------------------------------------------------------
# Task Medium Grader — Stack class
# ---------------------------------------------------------------------------

def grade_medium(submitted_code: str) -> float:
    code = _extract_code_block(submitted_code)
    score = 0.0

    # Step 1: Parseable (10%)
    try:
        ast.parse(code)
        score += 0.10
    except SyntaxError:
        return 0.0

    g = {}
    ok, err = _safe_exec(code, g)
    if not ok or "Stack" not in g:
        return score

    Stack = g["Stack"]

    # Step 2: Functional tests (70% total)
    tests = [
        ("is_empty on new stack returns True", lambda: Stack().is_empty() is True, 0.10),
        ("push then is_empty returns False", lambda: (lambda s: (s.push(1), s.is_empty())[1])(Stack()) is False, 0.10),
        ("push/pop LIFO order", lambda: (lambda s: (s.push(1), s.push(2), s.pop())[-1])(Stack()) == 2, 0.15),
        ("peek does not remove item", lambda: (lambda s: (s.push(42), s.peek(), s.peek())[-1])(Stack()) == 42, 0.15),
        ("pop empty raises IndexError", _test_stack_pop_empty(Stack), 0.10),
        ("peek empty raises IndexError", _test_stack_peek_empty(Stack), 0.10),
    ]

    for desc, test_fn, weight in tests:
        try:
            if callable(test_fn):
                result = test_fn()
            else:
                result = test_fn
            if result:
                score += weight
        except Exception:
            pass

    # Step 3: Uses list not dict (10%)
    if "self.data = []" in code or "self.data=[]" in code:
        score += 0.10

    # Step 4: Correct is_empty logic (10%)
    if "== 0" in code and "is_empty" in code:
        score += 0.10

    return min(round(score, 4), 1.0)


def _test_stack_pop_empty(Stack):
    def _test():
        s = Stack()
        try:
            s.pop()
            return False  # should have raised
        except IndexError:
            return True
        except Exception:
            return False
    return _test


def _test_stack_peek_empty(Stack):
    def _test():
        s = Stack()
        try:
            s.peek()
            return False
        except IndexError:
            return True
        except Exception:
            return False
    return _test


# ---------------------------------------------------------------------------
# Task Hard Grader — Security vulnerability fixes
# ---------------------------------------------------------------------------

HARD_CHECKS = [
    # (description, pattern_must_be_present, weight)
    ("Parameterized query used", r"execute\s*\(\s*[\"']SELECT.*\?\s*[\"']\s*,", 0.20),
    ("No f-string SQL", r"f[\"'].*SELECT.*username.*[\"']", 0.15),  # must NOT match
    ("Input validation present", r"(strip|len\s*\(|re\.|match|fullmatch|validate)", 0.15),
    ("No query leaked in error", r"No user found for query.*{query}", 0.10),  # must NOT match
    ("Password hash not exposed", r"password_hash.*user\[", 0.10),  # must NOT match
    ("Internal notes not exposed", r"internal_notes.*user\[", 0.10),  # must NOT match
    ("debug=False or no debug", r"debug\s*=\s*True", 0.10),  # must NOT match
    ("Generic error messages", r"(\"error\".*\"(Invalid|Internal|not found)\")", 0.10),
]

def grade_hard(submitted_code: str) -> float:
    code = _extract_code_block(submitted_code)
    score = 0.0

    # Must be parseable Python (base check)
    try:
        ast.parse(code)
    except SyntaxError:
        return 0.0

    for desc, pattern, weight in HARD_CHECKS:
        is_negative_check = desc.startswith("No ") or "not exposed" in desc or "no debug" in desc.lower()

        found = bool(re.search(pattern, code, re.IGNORECASE | re.DOTALL))

        if is_negative_check:
            # These patterns must NOT be present for full marks
            if not found:
                score += weight
        else:
            if found:
                score += weight

    # Bonus: uses parameterized query AND removes sensitive fields (up to 1.0)
    return min(round(score, 4), 1.0)


# ---------------------------------------------------------------------------
# Main dispatch
# ---------------------------------------------------------------------------

GRADER_MAP = {
    "task_easy": grade_easy,
    "task_medium": grade_medium,
    "task_hard": grade_hard,
}


def grade_response(task_id: str, submitted_code: str) -> float:
    """Return a score in [0.0, 1.0] for the submitted fix."""
    grader = GRADER_MAP.get(task_id)
    if grader is None:
        raise ValueError(f"Unknown task_id: {task_id}")
    try:
        score = grader(submitted_code)
        return float(max(0.0, min(1.0, score)))
    except Exception:
        return 0.0
