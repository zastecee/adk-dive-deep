"""
ADK Workshop — setup_check.py
==============================
Run this script before the session to verify your environment is ready.

Usage:
    python setup_check.py

Each check prints PASS or FAIL. Fix any FAILs before the session starts.
"""

import sys

# Load .env first so BEDROCK_MODEL_ID is available for all checks
from dotenv import load_dotenv
load_dotenv()

PASS = "PASS"
FAIL = "FAIL"
results = []


def check(label: str, ok: bool, detail: str = "") -> bool:
    status = PASS if ok else FAIL
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    results.append(ok)
    return ok


# ── 1. Python version ─────────────────────────────────────────────────────────
print("\n── Python version ───────────────────────────────────────────")
v = sys.version_info
check(
    f"Python >= 3.11  (found {v.major}.{v.minor}.{v.micro})",
    v >= (3, 11),
)

# ── 2. Package imports ────────────────────────────────────────────────────────
print("\n── Package imports ──────────────────────────────────────────")
packages = [
    ("google.adk",  "google-adk"),
    ("litellm",     "litellm"),
    ("boto3",       "boto3"),
    ("dotenv",      "python-dotenv"),
    ("fastmcp",     "fastmcp"),
    ("oracledb",    "oracledb"),
    ("pandas",      "pandas"),
    ("numpy",       "numpy"),
    ("plotly",      "plotly"),
]
for module, pkg in packages:
    try:
        __import__(module)
        check(f"import {module}", True)
    except ImportError:
        check(f"import {module}", False, f"run: uv add {pkg}")

# ── 3. .env file and BEDROCK_MODEL_ID ────────────────────────────────────────
print("\n── Environment configuration ────────────────────────────────")
import os
from pathlib import Path

env_file = Path(".env")
check(".env file exists", env_file.exists(), "copy .env.example to .env and fill in values")

model_id = os.getenv("BEDROCK_MODEL_ID", "")
check(
    "BEDROCK_MODEL_ID is set",
    bool(model_id),
    "set BEDROCK_MODEL_ID in your .env file",
)

# ── 4. Bedrock API call ───────────────────────────────────────────────────────
print("\n── Bedrock API call ─────────────────────────────────────────")
if not model_id:
    check("Bedrock call skipped — BEDROCK_MODEL_ID not set", False)
else:
    try:
        import litellm
        litellm.suppress_debug_info = True

        response = litellm.completion(
            model=f"bedrock/converse/{model_id}",
            messages=[{"role": "user", "content": "Reply with just the word OK"}],
        )
        reply = response.choices[0].message.content.strip()
        check("Bedrock API call succeeded", True, f"model replied: {reply!r}")
    except Exception as e:
        check("Bedrock API call", False, str(e))

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n── Summary ──────────────────────────────────────────────────")
passed = sum(results)
total = len(results)
all_ok = passed == total

if all_ok:
    print(f"  All {total} checks passed. You are ready for the workshop!")
else:
    failed = total - passed
    print(f"  {passed}/{total} checks passed. Fix the {failed} FAIL(s) above before the session.")

print()
sys.exit(0 if all_ok else 1)
