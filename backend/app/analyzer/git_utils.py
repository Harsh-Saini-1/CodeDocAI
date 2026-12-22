import subprocess
from pathlib import Path


def is_git_repository(repo_path):
    """Check whether a directory is a valid Git repository."""

    path = Path(repo_path).resolve()

    if not path.exists() or not path.is_dir():
        return False

    try:
        result = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0 and result.stdout.strip() == "true"

    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
