
import pytest
from app.services import orchestrator


def test_orchestrator_approves_valid_documentation(
    tmp_path, monkeypatch
):
    source_file = tmp_path / "sample.py"

    source_file.write_text(
        """
def add(a, b):
    return a + b
""",
        encoding="utf-8"
    )

    def mock_generate(*args, **kwargs):
        return """
Add two numbers.

Args:
    a (int): First number.
    b (int): Second number.

Returns:
    int: Sum of both numbers.
"""

    def mock_validate(*args, **kwargs):
        return {
            "is_valid": True,
            "warnings": []
        }

    def mock_verify(*args, **kwargs):
        return {
            "approved": True,
            "quality_score": 95,
            "issues": [],
            "reason": "Documentation is accurate."
        }

    monkeypatch.setattr(
        orchestrator, "generate_docstring", mock_generate
    )
    monkeypatch.setattr(
        orchestrator, "validate_docstring", mock_validate
    )
    monkeypatch.setattr(
        orchestrator, "verify_documentation", mock_verify
    )

    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    assert result["generated_count"] == 1

    suggestion = result["suggestions"][0]

    assert suggestion["function"] == "add"
    assert suggestion["final_status"] == "approved"
    assert suggestion["quality_status"] == "high"
    assert suggestion["revision_attempts"] == 0
    assert result["errors"] == []


def test_orchestrator_revises_rejected_documentation(
    tmp_path, monkeypatch
):
    source_file = tmp_path / "sample.py"

    source_file.write_text(
        """
def calculate(a, b):
    return a + b
""",
        encoding="utf-8"
    )

    revision_calls = []

    def mock_generate(*args, **kwargs):
        return "Initial incorrect documentation."

    def mock_validate(docstring, *args, **kwargs):
        if "Initial" in docstring:
            return {
                "is_valid": False,
                "warnings": ["Missing parameter documentation"]
            }

        return {
            "is_valid": True,
            "warnings": []
        }

    def mock_verify(*args, **kwargs):
        return {
            "approved": True,
            "quality_score": 95,
            "issues": [],
            "reason": "Documentation accurately describes the code."
        }

    def mock_revise(*args, **kwargs):
        revision_calls.append(1)
        return """
Calculate the sum of two numbers.

Args:
    a (int): First number.
    b (int): Second number.

Returns:
    int: Sum of both numbers.
"""

    monkeypatch.setattr(
        orchestrator, "generate_docstring", mock_generate
    )
    monkeypatch.setattr(
        orchestrator, "validate_docstring", mock_validate
    )
    monkeypatch.setattr(
        orchestrator, "verify_documentation", mock_verify
    )
    monkeypatch.setattr(
        orchestrator, "revise_documentation", mock_revise
    )

    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    suggestion = result["suggestions"][0]

    assert len(revision_calls) == 1
    assert suggestion["revision_attempts"] == 1
    assert suggestion["final_status"] == "approved"
    assert suggestion["validation"]["is_valid"] is True


def test_orchestrator_stops_after_two_revisions(
    tmp_path, monkeypatch
):
    source_file = tmp_path / "sample.py"

    source_file.write_text(
        """
def add(a, b):
    return a + b
""",
        encoding="utf-8"
    )

    revision_calls = []

    monkeypatch.setattr(
        orchestrator,
        "generate_docstring",
        lambda *args, **kwargs: "Incorrect documentation."
    )

    monkeypatch.setattr(
        orchestrator,
        "validate_docstring",
        lambda *args, **kwargs: {
            "is_valid": False,
            "warnings": ["Missing parameter documentation"]
        }
    )

    monkeypatch.setattr(
        orchestrator,
        "verify_documentation",
        lambda *args, **kwargs: {
            "approved": False,
            "quality_score": 20,
            "issues": ["Incorrect documentation"],
            "reason": "Documentation is inaccurate."
        }
    )

    def mock_revise(*args, **kwargs):
        revision_calls.append(1)
        return "Still incorrect documentation."

    monkeypatch.setattr(
        orchestrator, "revise_documentation", mock_revise
    )

    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    suggestion = result["suggestions"][0]

    assert len(revision_calls) == 2
    assert suggestion["revision_attempts"] == 2
    assert suggestion["final_status"] == "needs_revision"


def test_orchestrator_handles_empty_repository(tmp_path):
    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    assert result["repository"] == tmp_path.name
    assert result["generated_count"] == 0
    assert result["suggestions"] == []
    assert result["errors"] == []


def test_orchestrator_handles_invalid_python_syntax(tmp_path):
    source_file = tmp_path / "broken.py"

    source_file.write_text(
        "def broken_function(:\n    pass",
        encoding="utf-8"
    )

    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    assert result["generated_count"] == 0
    assert result["suggestions"] == []
    assert len(result["errors"]) == 1
    assert result["errors"][0]["file"] == "broken.py"
    assert "invalid syntax" in result["errors"][0]["error"].lower()


def test_orchestrator_handles_function_without_parameters(
    tmp_path, monkeypatch
):
    source_file = tmp_path / "sample.py"

    source_file.write_text(
        """
def get_status():
    return "running"
""",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        orchestrator,
        "generate_docstring",
        lambda *args, **kwargs: "Return the application status."
    )

    monkeypatch.setattr(
        orchestrator,
        "validate_docstring",
        lambda *args, **kwargs: {
            "is_valid": True,
            "warnings": []
        }
    )

    monkeypatch.setattr(
        orchestrator,
        "verify_documentation",
        lambda *args, **kwargs: {
            "approved": True,
            "quality_score": 95,
            "issues": [],
            "reason": "Documentation is accurate."
        }
    )

    result = orchestrator.orchestrate_repository_docs(
        str(tmp_path), max_items=10
    )

    assert result["generated_count"] == 1
    assert result["suggestions"][0]["function"] == "get_status"
    assert result["suggestions"][0]["final_status"] == "approved"
    assert result["errors"] == []


def test_orchestrator_handles_connection_failure(
    tmp_path, monkeypatch
):
    source_file = tmp_path / "sample.py"

    source_file.write_text(
        """
def add(a, b):
    return a + b
""",
        encoding="utf-8"
    )

    def mock_generate(*args, **kwargs):
        raise ConnectionError("Gemini service unavailable")

    monkeypatch.setattr(
        orchestrator,
        "generate_docstring",
        mock_generate
    )

    with pytest.raises(
        ConnectionError,
        match="Gemini service unavailable"
    ):
        orchestrator.orchestrate_repository_docs(
            str(tmp_path), max_items=10
        )
