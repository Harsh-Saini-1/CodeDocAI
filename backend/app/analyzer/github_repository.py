"""Download bounded public GitHub ZIP snapshots, without executing repository code."""

from contextlib import contextmanager
from io import BytesIO
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener
import zipfile
from app.analyzer.languages import language_of, IGNORED as SOURCE_IGNORED

MAX_DOWNLOAD = 20 * 1024 * 1024
MAX_FILE = 256 * 1024
MAX_SOURCE = 12 * 1024 * 1024
MAX_FILES = 500
IGNORED = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build"}
URL_RE = re.compile(
    r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})/?\Z",
    re.I,
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def parse_repository_url(value):
    match = URL_RE.fullmatch(value.strip())
    if not match:
        raise ValueError(
            "Enter a public repository URL: https://github.com/owner/repository"
        )
    owner, repo = match.groups()
    if repo.lower().endswith(".git"):
        repo = repo[:-4]
    if not repo or repo in {".", ".."}:
        raise ValueError("Invalid repository name.")
    return owner, repo


def download_snapshot(owner, repo):
    url = f"https://codeload.github.com/{owner}/{repo}/zip/HEAD"
    req = Request(url, headers={"User-Agent": "CodeDocAI-Cloud"})
    try:
        with build_opener(NoRedirect).open(req, timeout=30) as response:
            if (
                response.headers.get("Content-Length")
                and int(response.headers["Content-Length"]) > MAX_DOWNLOAD
            ):
                raise ValueError("Repository archive is larger than 20 MB.")
            data = response.read(MAX_DOWNLOAD + 1)
    except HTTPError:
        raise ValueError(
            "Public GitHub repository could not be downloaded (check URL and visibility)."
        ) from None
    except (URLError, TimeoutError, OSError):
        raise ValueError("GitHub could not be reached. Try again later.") from None
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("Repository archive is larger than 20 MB.")
    return data


def extract_source_snapshot(data, destination):
    count = total = 0
    seen = set()
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            if len(archive.infolist()) > 20_000:
                raise ValueError("Repository archive contains too many entries.")
            for item in archive.infolist():
                parts = PurePosixPath(item.filename).parts
                if (
                    item.is_dir()
                    or len(parts) < 2
                    or ".." in parts
                    or item.filename.startswith(("/", "\\"))
                    or "\\" in item.filename
                    or any(
                        ":" in part
                        or any(ord(c) < 32 for c in part)
                        or part.endswith((" ", "."))
                        or PureWindowsPath(part).is_reserved()
                        for part in parts
                    )
                    or stat.S_ISLNK(item.external_attr >> 16)
                ):
                    continue
                relative = parts[1:]
                if (
                    any(p in SOURCE_IGNORED for p in relative)
                    or not language_of(relative[-1])
                    or relative[-1].endswith((".min.js", ".d.ts"))
                ):
                    continue
                if relative in seen:
                    raise ValueError("Duplicate file in repository archive.")
                seen.add(relative)
                if (
                    item.file_size > MAX_FILE
                    or count >= MAX_FILES
                    or total + item.file_size > MAX_SOURCE
                ):
                    raise ValueError(
                        "Repository exceeds scan limits (500 source files, 256 KB/file, 12 MB source)."
                    )
                with archive.open(item) as source:
                    content = source.read(MAX_FILE + 1)
                if len(content) > MAX_FILE:
                    raise ValueError("Source file exceeds scan size limit.")
                target = Path(destination).joinpath(*relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                count += 1
                total += len(content)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
        raise ValueError(
            "GitHub returned an invalid or unsupported ZIP archive."
        ) from None
    if not count:
        raise ValueError("No supported source files were found.")
    return count


@contextmanager
def public_repository(url):
    owner, repo = parse_repository_url(url)
    archive = download_snapshot(owner, repo)
    with tempfile.TemporaryDirectory(prefix="codedocai-") as temp:
        root = Path(temp) / repo
        root.mkdir()
        extract_source_snapshot(archive, root)
        yield root, f"{owner}/{repo}"


# Compatibility for checkpoint clients.
extract_python_snapshot = extract_source_snapshot
