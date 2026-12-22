import subprocess

from app.analyzer.git_utils import is_git_repository


def test_valid_git_repository(tmp_path):

    subprocess.run(
        ["git", "init", str(tmp_path)],
        check=True,
        capture_output=True
    )

    assert is_git_repository(tmp_path) is True


def test_non_git_directory(tmp_path):

    assert is_git_repository(tmp_path) is False


def test_nonexistent_directory(tmp_path):

    path = tmp_path / "missing"

    assert is_git_repository(path) is False
