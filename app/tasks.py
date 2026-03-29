"""
Three real-world code bug detection tasks:
- Task 1 (Easy):   Syntax / simple logic bugs in Python
- Task 2 (Medium): Off-by-one + data structure misuse in Python
- Task 3 (Hard):   Security vulnerability (SQL injection) in Python web code
"""

TASKS = {
    "task_easy": {
        "description": (
            "Fix all bugs in the Python function below. "
            "The function is supposed to compute the factorial of a non-negative integer n. "
            "Find and fix every bug so that factorial(0)==1, factorial(1)==1, factorial(5)==120."
        ),
        "buggy_code": """\
def factorial(n):
    if n = 0:          # Bug 1
        return 0       # Bug 2
    result = 1
    for i in range(1, n):   # Bug 3
        result *= i
    return result
""",
        "language": "python",
        "difficulty": "easy",
        "context": "Used in a math utility library. Must pass: factorial(0)==1, factorial(1)==1, factorial(5)==120.",
        "hints": [
            "Hint 1: Check your comparison operator on line 2.",
            "Hint 2: What should factorial(0) return? Is 0 the right base case?",
            "Hint 3: Does range(1, n) include n itself?",
        ],
        "fixed_code": """\
def factorial(n):
    if n == 0:
        return 1
    result = 1
    for i in range(1, n + 1):
        result *= i
    return result
""",
        "test_cases": [
            {"input": 0, "expected": 1},
            {"input": 1, "expected": 1},
            {"input": 5, "expected": 120},
            {"input": 7, "expected": 5040},
        ],
    },

    "task_medium": {
        "description": (
            "Fix all bugs in the Python class below. "
            "The class implements a simple stack with push, pop, peek and is_empty methods. "
            "It has multiple logic and API-misuse bugs. "
            "Ensure: push adds to top, pop removes from top, peek returns top without removing, "
            "is_empty returns True when empty, and all methods raise appropriate errors."
        ),
        "buggy_code": """\
class Stack:
    def __init__(self):
        self.data = {}          # Bug 1: wrong data structure

    def push(self, item):
        self.data.append(item)  # Bug 2: dict has no append

    def pop(self):
        if self.is_empty():
            return None         # Bug 3: should raise exception
        return self.data[0]     # Bug 4: should remove from top (end), not index 0

    def peek(self):
        if self.is_empty():
            return None         # Bug 5: should raise exception
        return self.data.pop()  # Bug 6: peek should NOT remove the item

    def is_empty(self):
        return len(self.data) > 0   # Bug 7: logic inverted
""",
        "language": "python",
        "difficulty": "medium",
        "context": (
            "Used in a production task scheduler. Incorrect pop/peek behavior causes "
            "job ordering failures. Empty-stack silent returns cause downstream NoneType errors."
        ),
        "hints": [
            "Hint 1: A stack needs ordered, index-based storage — which built-in Python type fits?",
            "Hint 2: pop() and peek() on an empty stack should raise IndexError, not return None.",
            "Hint 3: A stack is LIFO — push and pop both operate on the same end.",
            "Hint 4: peek() must NOT mutate the stack.",
            "Hint 5: is_empty() returns True when there are zero elements.",
        ],
        "fixed_code": """\
class Stack:
    def __init__(self):
        self.data = []

    def push(self, item):
        self.data.append(item)

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from empty stack")
        return self.data.pop()

    def peek(self):
        if self.is_empty():
            raise IndexError("peek from empty stack")
        return self.data[-1]

    def is_empty(self):
        return len(self.data) == 0
""",
        "test_cases": [
            {"description": "is_empty on new stack", "expected": True},
            {"description": "push then is_empty", "expected": False},
            {"description": "push(1) push(2) pop() == 2", "expected": 2},
            {"description": "peek does not remove", "expected": True},
            {"description": "pop empty raises IndexError", "expected": "IndexError"},
        ],
    },

    "task_hard": {
        "description": (
            "This Python Flask route contains MULTIPLE critical security vulnerabilities. "
            "Identify and fix ALL of them. The endpoint accepts a username via query parameter "
            "and returns the user's profile from a SQLite database.\n\n"
            "Known vulnerability classes present: SQL Injection, sensitive data exposure, "
            "missing authentication, missing input validation, insecure direct object reference, "
            "and verbose error leakage.\n\n"
            "Produce a secure version of the entire code block. "
            "Add comments explaining each fix."
        ),
        "buggy_code": """\
from flask import Flask, request, jsonify
import sqlite3

app = Flask(__name__)
DB_PATH = "users.db"

@app.route("/user/profile")
def get_profile():
    username = request.args.get("username")

    # Vulnerability 1: No input validation
    # Vulnerability 2: SQL Injection
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    user = cursor.fetchone()
    conn.close()

    if user is None:
        # Vulnerability 3: Verbose error leaks DB info
        return jsonify({"error": f"No user found for query: {query}"}), 404

    # Vulnerability 4: Returns ALL columns including password hash & internal ID
    return jsonify({
        "id": user[0],
        "username": user[1],
        "email": user[2],
        "password_hash": user[3],   # should never be exposed
        "internal_notes": user[4],  # sensitive internal field
        "role": user[5],
    }), 200

if __name__ == "__main__":
    # Vulnerability 5: Debug mode ON in production
    app.run(debug=True, host="0.0.0.0")
""",
        "language": "python",
        "difficulty": "hard",
        "context": (
            "This is a production Flask API serving a SaaS application with 50,000 users. "
            "A penetration test flagged this endpoint. Fix all vulnerabilities and follow "
            "OWASP Top 10 best practices. The fix will be reviewed by a senior security engineer."
        ),
        "hints": [
            "Hint 1: Never use f-strings or string concatenation to build SQL queries.",
            "Hint 2: Always validate and sanitize user input before using it.",
            "Hint 3: Error messages should never reveal internal query structure.",
            "Hint 4: API responses should only include fields the user is allowed to see.",
            "Hint 5: Flask debug=True enables the interactive debugger — never use in production.",
            "Hint 6: Consider adding authentication so only logged-in users can view profiles.",
        ],
        "fixed_code": """\
from flask import Flask, request, jsonify, abort
import sqlite3
import re

app = Flask(__name__)
DB_PATH = "users.db"
MAX_USERNAME_LEN = 50
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_.-]+$')

@app.route("/user/profile")
def get_profile():
    # Fix 1: Validate and sanitize input
    username = request.args.get("username", "").strip()
    if not username or len(username) > MAX_USERNAME_LEN:
        return jsonify({"error": "Invalid request"}), 400
    if not USERNAME_PATTERN.match(username):
        return jsonify({"error": "Invalid request"}), 400

    # Fix 2: Use parameterized queries to prevent SQL injection
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT username, email, role FROM users WHERE username = ?",
            (username,)
        )
        user = cursor.fetchone()
    except sqlite3.Error:
        # Fix 3: Never leak DB errors or query structure
        return jsonify({"error": "Internal server error"}), 500
    finally:
        conn.close()

    if user is None:
        # Fix 3: Generic not-found message
        return jsonify({"error": "User not found"}), 404

    # Fix 4: Only return safe, necessary fields
    return jsonify({
        "username": user[0],
        "email": user[1],
        "role": user[2],
    }), 200

if __name__ == "__main__":
    # Fix 5: Never run with debug=True in production
    app.run(debug=False, host="127.0.0.1")
""",
        "vulnerabilities": [
            "SQL Injection via f-string query",
            "No input validation on username",
            "Verbose error exposes raw SQL query",
            "Sensitive fields exposed (password_hash, internal_notes, id)",
            "Flask debug=True in production",
        ],
    },
}
