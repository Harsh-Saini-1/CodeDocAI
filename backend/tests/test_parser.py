
from app.analyzer.parser import analyze_repository


def create_sample_repository(tmp_path):
    app_dir = tmp_path / "app"
    tests_dir = tmp_path / "tests"

    app_dir.mkdir()
    tests_dir.mkdir()

    (app_dir / "main.py").write_text(
        "def application_function():\n    return True\n",
        encoding="utf-8"
    )

    (tests_dir / "test_main.py").write_text(
        "def test_application_function():\n    assert True\n",
        encoding="utf-8"
    )

    return tmp_path


def test_analyze_all_files(tmp_path):
    repo = create_sample_repository(tmp_path)

    result = analyze_repository(repo, file_type="all")

    assert result["summary"]["total_files"] == 2
    assert result["summary"]["application_files"] == 1
    assert result["summary"]["test_files"] == 1


def test_analyze_application_files_only(tmp_path):
    repo = create_sample_repository(tmp_path)

    result = analyze_repository(repo, file_type="application")

    assert result["summary"]["total_files"] == 1
    assert result["summary"]["application_files"] == 1
    assert result["summary"]["test_files"] == 0

    assert all(
        function["file_type"] == "application"
        for function in result["functions"]
    )


def test_analyze_test_files_only(tmp_path):
    repo = create_sample_repository(tmp_path)

    result = analyze_repository(repo, file_type="tests")

    assert result["summary"]["total_files"] == 1
    assert result["summary"]["application_files"] == 0
    assert result["summary"]["test_files"] == 1

    assert all(
        function["file_type"] == "test"
        for function in result["functions"]
    )


def test_invalid_file_type_raises_error(tmp_path):
    repo = create_sample_repository(tmp_path)

    try:
        analyze_repository(repo, file_type="invalid")
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "file_type must be" in str(error)
