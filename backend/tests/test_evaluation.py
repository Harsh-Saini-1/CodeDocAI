import json
from pathlib import Path
import pytest
from app.analyzer.parser import analyze_repository
from evaluate import summarize

CASES = json.loads((Path(__file__).parents[1] / "evaluation/cases.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_label_and_parameters(tmp_path, case):
    (tmp_path / case["file"]).write_text(case["source"], encoding="utf8")
    result = analyze_repository(tmp_path)
    assert not result["errors"]
    assert len(result["functions"]) == 1
    fn = result["functions"][0]
    assert fn["parameters"] == case["parameters"]
    assert fn["issue"] == case["issue"]


def test_unreviewed_not_counted():
    row = dict(
        correct=True,
        documentation="hello",
        valid=True,
        revisions=0,
        approved=True,
        elapsed_ms=20,
        parameter_match=True,
    )
    assert summarize([row])["human_semantic_correctness"]["percent"] is None
    assert summarize([row])["revision_success"]["percent"] is None
    assert (
        summarize([row, dict(row, human_verdict=False)])["human_semantic_correctness"][
            "denominator"
        ]
        == 1
    )
