import io
import json
import zipfile
from contextlib import contextmanager
from fastapi.testclient import TestClient
import pytest
from app.services import llm_client
from app.analyzer.github_repository import parse_repository_url, extract_python_snapshot
from app import main

def test_rejects_local_and_other_urls():
    for url in ("/etc", "C:\\Users", "https://example.com/a/b", "https://github.com/a/b/../c", "https://github.com/a/..", "https://github.com/a/b?x=1"):
        with pytest.raises(ValueError):
            parse_repository_url(url)
    assert parse_repository_url("https://github.com/octocat/demo.git") == ("octocat", "demo")

def test_extract_only_python_no_traversal(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("root/sub/main.py", "def f(): pass")
        z.writestr("root/../../outside.py", "bad")
        z.writestr("root/.env", "secret")
        z.writestr("root/venv/pkg.py", "ignored")
    root = tmp_path / "repo"
    root.mkdir()
    assert extract_python_snapshot(data.getvalue(), root) == 1
    assert list(root.rglob("*.py")) == [root / "sub/main.py"]
    assert not (tmp_path / "outside.py").exists()

def test_gemini_client_mock(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    captured = {}
    class Response(io.BytesIO):
        pass
    def fake_open(request, timeout):
        captured["body"] = json.loads(request.data)
        captured["url"] = request.full_url
        return Response(json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"{\"approved\":true}"}]}}]}).encode())
    monkeypatch.setattr(llm_client, "urlopen", fake_open)
    assert llm_client.generate_text("test", json_output=True) == '{"approved":true}'
    assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"
    assert "fake-test-key" not in captured["url"]

def test_api_requires_consent_and_public_url():
    with TestClient(main.app) as client:
        assert client.post("/api/documentation/generate", json={"repo_path":"https://github.com/a/b"}).status_code == 400
        assert client.post("/api/repository/analyze", json={"repo_path":"/etc"}).status_code == 400

def test_api_analyze_mock_snapshot(tmp_path, monkeypatch):
    (tmp_path / "main.py").write_text("def add(x, y):\n    return x+y\n")
    @contextmanager
    def fake_repo(url):
        yield tmp_path, "a/b"
    monkeypatch.setattr(main, "public_repository", fake_repo)
    with TestClient(main.app) as client:
        r = client.post("/api/repository/analyze", json={"repo_path":"https://github.com/a/b"})
        assert r.status_code == 200
        assert r.json()["repository"] == "a/b"
        assert r.json()["summary"]["undocumented_functions"] == 1


def test_timeout_does_not_retry(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    attempts = []

    def slow(request, timeout):
        attempts.append(timeout)
        raise TimeoutError()

    monkeypatch.setattr(llm_client, "urlopen", slow)
    with pytest.raises(llm_client.LLMError, match="timed out"):
        llm_client.generate_text("synthetic")
    assert attempts == [60]
