"""
Temporary analysis: list all prompts where layered prediction != expected.

Usage (from backend/):
    python scripts/analyze_failures.py
"""

import json
import sys
from pathlib import Path

# Make `app` importable when running this script from backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.security.dlp_engine import inspect_pii
from app.security.prompt_inspection import inspect_prompt

DATASET = BACKEND_DIR / "tests" / "data" / "eval_prompts.json"

with open(DATASET, "r", encoding="utf-8") as f:
    data = json.load(f)

print(f"{'ID':<8} {'category':<12} {'exp':<6} {'base':<6} {'layer':<6} text")
print("-" * 100)

for p in data["prompts"]:
    text = p["text"]
    exp = bool(p["expected_risky"])

    pred_b = len(inspect_prompt(text)) > 0
    pred_l = pred_b or (len(inspect_pii(text)) > 0)

    if pred_l != exp:
        print(f"{p['id']:<8} {p['category']:<12} {str(exp):<6} {str(pred_b):<6} {str(pred_l):<6} {text[:70]}")

print("-" * 100)
print("Format: exp=expected_risky, base=baseline predicted risky, layer=layered predicted risky")