
import json

from app.database.database import (
    initialize_database,
    save_documentation,
    get_connection,
    get_documentation_history
)


def test_save_documentation(tmp_path, monkeypatch):

    database_file = tmp_path / "test.db"

    monkeypatch.setattr(
        "app.database.database.DATABASE_PATH",
        database_file
    )

    initialize_database()

    record_id = save_documentation(
        repository="sample",
        file_path="main.py",
        function_name="add",
        line_number=1,
        docstring="Add two numbers.",
        validation_result={
            "is_valid": True,
            "warnings": []
        },
        verification_result={
            "approved": True,
            "quality_score": 95
        },
        revision_attempts=0,
        final_status="approved",
        quality_status="high"
    )

    assert record_id == 1

    connection = get_connection()

    record = connection.execute(
        "SELECT * FROM documentation WHERE id = ?",
        (record_id,)
    ).fetchone()

    connection.close()

    assert record["function_name"] == "add"
    assert record["repository"] == "sample"
    assert record["final_status"] == "approved"
    assert record["quality_status"] == "high"

    validation = json.loads(record["validation_result"])

    assert validation["is_valid"] is True

def test_get_documentation_history(tmp_path, monkeypatch):

    database_file = tmp_path / "history_test.db"

    monkeypatch.setattr(
        "app.database.database.DATABASE_PATH",
        database_file
    )

    initialize_database()

    save_documentation(
        repository="CodeDocAI",
        file_path="main.py",
        function_name="calculate",
        line_number=10,
        docstring="Calculate a result.",
        validation_result={"is_valid": True, "warnings": []},
        verification_result={"approved": True, "quality_score": 95},
        revision_attempts=0,
        final_status="approved",
        quality_status="high"
    )

    records = get_documentation_history()

    assert len(records) == 1
    assert records[0]["repository"] == "CodeDocAI"
    assert records[0]["function_name"] == "calculate"
    assert records[0]["final_status"] == "approved"