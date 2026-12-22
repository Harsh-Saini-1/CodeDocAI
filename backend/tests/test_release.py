import httpx
import pytest

from app import access


@pytest.mark.parametrize("origin,confirm,passes", [
    ("https://app.example.org", False, True),
    ("https://app.example.org", True, False),
    ("https://app.example.org", None, False),
    ("*", False, False),
    ("http://127.0.0.1:5173", False, False),
])
def test_public_release(monkeypatch, origin, confirm, passes):
    monkeypatch.setenv("PUBLIC_RELEASE", "1")
    monkeypatch.setenv("DATABASE_URL", "postgresql://example")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    monkeypatch.setenv("CORS_ORIGINS", origin)

    def settings(url, **kwargs):
        return httpx.Response(200, request=httpx.Request("GET", url), json={
            "external": {"email": True}, "mailer_autoconfirm": confirm
        })

    monkeypatch.setattr(httpx, "get", settings)
    if passes:
        access.check_config()
    else:
        with pytest.raises(RuntimeError):
            access.check_config()
