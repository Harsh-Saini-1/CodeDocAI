"""Opt-in Gemini smoke test using synthetic source and disposable storage."""

import argparse
import os
import tempfile
from pathlib import Path

from app.database import database
from app.services.llm_client import configured_model, metrics
from app.services.orchestrator import orchestrate_repository_docs

SAMPLE = '''def double(x):
    return x * 2


def divide(a, b):
    """Divide two numbers.

    Args:
        numerator: Wrong name.
    """
    if b == 0:
        raise ValueError("Zero divisor")
    return a / b
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        required=True,
        help="Send two synthetic examples to the configured Gemini project",
    )
    parser.parse_args()
    os.environ.pop("DATABASE_URL", None)
    totals = {"calls": 0, "tokens": 0, "latency_ms": 0}
    metrics.set(totals)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        database.DATABASE_PATH = root / "smoke.db"
        database.initialize_database()
        (root / "sample.py").write_text(SAMPLE, encoding="utf-8")
        result = orchestrate_repository_docs(
            root, model=configured_model(), max_items=2, include_existing=True
        )
        print(configured_model(), totals)
        passed = set()
        for item in result["suggestions"]:
            print(item["function"], item["issue_type"], item["final_status"])
            print(item["docstring"])
            if item["final_status"] == "approved" and item["patch"]:
                passed.add((item["function"], item["issue_type"]))
        if passed != {("double", "missing"), ("divide", "stale")}:
            raise SystemExit(
                "Review incomplete. Inspect the suggestions and provider settings."
            )


if __name__ == "__main__":
    main()
