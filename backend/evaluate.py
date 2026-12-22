"""Evaluate fixed synthetic cases. A live run consumes provider quota."""

import argparse, json, os, re, tempfile, time
from pathlib import Path
from statistics import mean
from app.analyzer.parser import analyze_repository
from app.analyzer.languages import tag_names, language_of
from app.database import database
from app.services.orchestrator import orchestrate_repository_docs
from app.services.llm_client import metrics, configured_model, LLMError

OUT = Path(__file__).parent / "evaluation"


def ratio(n, d):
    return {
        "numerator": n,
        "denominator": d,
        "percent": round(n * 100 / d, 2) if d else None,
    }


def summarize(rows):
    fresh = [r for r in rows if "documentation" in r]
    revised = [r for r in fresh if r["revisions"]]
    reviewed = [r for r in fresh if type(r.get("human_verdict")) is bool]
    return dict(
        detection=ratio(sum(r["correct"] for r in rows), len(rows)),
        exact_parameter_sets=ratio(
            sum(r["parameter_match"] for r in fresh), len(fresh)
        ),
        static_pass=ratio(sum(r["valid"] for r in fresh), len(fresh)),
        human_semantic_correctness=ratio(
            sum(r["human_verdict"] for r in reviewed), len(reviewed)
        ),
        revision_success=ratio(sum(r["approved"] for r in revised), len(revised)),
        mean_fresh_ms=round(mean(r["elapsed_ms"] for r in fresh)) if fresh else None,
        reported_tokens=sum(r.get("tokens", 0) for r in rows),
        replay_hits=ratio(
            sum(r.get("hit", False) for r in fresh), sum("hit" in r for r in fresh)
        ),
    )


def run(live):
    rows = []
    os.environ.pop("DATABASE_URL", None)
    stopped = False
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        database.DATABASE_PATH = root / "eval.db"
        database.initialize_database()
        for case in json.loads((OUT / "cases.json").read_text()):
            folder = root / case["id"]
            folder.mkdir()
            path = folder / case["file"]
            path.write_text(case["source"], encoding="utf8")
            fn = analyze_repository(folder)["functions"][0]
            row = dict(
                id=case["id"],
                language=language_of(path),
                correct=fn["issue"] == case["issue"],
                detected=fn["issue"],
            )
            rows.append(row)
            if not live or stopped or not case["issue"]:
                continue
            totals = dict(calls=0, tokens=0, latency_ms=0)
            metrics.set(totals)

            def review():
                return orchestrate_repository_docs(
                    folder, model=configured_model(), max_items=1, include_existing=True
                )

            try:
                start = time.monotonic()
                result = review()
                row.update(totals)
                if not result["suggestions"]:
                    row["error"] = result["errors"]
                    continue
                s = result["suggestions"][0]
                doc = s["docstring"]
                names = (
                    tag_names(doc)
                    if path.suffix != ".py"
                    else re.findall(
                        r"^    (\w+)(?: \([^)]*\))?:",
                        doc.split("Args:")[-1].split("\n\n")[0],
                        re.M,
                    )
                )
                row.update(
                    documentation=doc,
                    parameter_match=sorted(names) == sorted(case["parameters"]),
                    valid=s["validation"]["is_valid"],
                    approved=s["final_status"] == "approved",
                    revisions=s["revision_attempts"],
                    elapsed_ms=round((time.monotonic() - start) * 1000),
                    model_score=s["verification"]["quality_score"],
                    human_verdict=None,
                )
                if row["approved"]:
                    second = review()["suggestions"][0]
                    row["hit"] = second["cached"] and second["usage"]["calls"] == 0
                print(row["id"], row["approved"], row["tokens"], flush=True)
            except LLMError as exc:
                row.update(totals)
                row["error"] = str(exc)
                failures += 1
                stopped = "timed out" not in str(exc) or failures >= 2
                print(str(exc), flush=True)
    report = {
        "model": configured_model() if live else None,
        "aggregate": summarize(rows),
        "languages": {
            lang: summarize([r for r in rows if r["language"] == lang])
            for lang in sorted({r["language"] for r in rows})
        },
        "cases": rows,
    }
    if live:
        (OUT / "results.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report["aggregate"])
    if not all(r["correct"] for r in rows):
        raise SystemExit("Detection regression")
    if live and sum("documentation" in r for r in rows) != 8:
        raise SystemExit("Partial evaluation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument(
        "--reviewed",
        type=Path,
        help="Summarize a human-labeled copy of results.json without contacting Gemini.",
    )
    args = parser.parse_args()
    if args.reviewed:
        print(summarize(json.loads(args.reviewed.read_text(encoding="utf8"))["cases"]))
    else:
        run(args.live)
