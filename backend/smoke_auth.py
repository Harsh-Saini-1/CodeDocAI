"""Verify Supabase password sign-in against the local API without printing tokens."""

import re
from pathlib import Path

import httpx
from dotenv import dotenv_values


def check():
    env = dotenv_values(Path(__file__).with_name(".env"), interpolate=False)
    url = env["SUPABASE_URL"].rstrip("/")
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", url):
        raise ValueError("Unexpected auth host")
    headers = {"apikey": env["SUPABASE_PUBLISHABLE_KEY"]}
    api = "http://127.0.0.1:8000/api/workspace"
    with httpx.Client(timeout=15, follow_redirects=False) as client:
        public = client.get(url + "/auth/v1/settings", headers=headers)
        public.raise_for_status()
        print("Email provider enabled:", public.json()["external"]["email"])
        for h in [{}, {"Authorization": "Bearer invalid-test-session"}]:
            if client.get(api, headers=h).status_code != 401:
                raise RuntimeError("Expected unauthorized request to fail")
        print("Missing and invalid sessions rejected.")
        if not env.get("TEST_AUTH_EMAIL") or not env.get("TEST_AUTH_PASSWORD"):
            raise SystemExit(
                "No test credentials. Positive sign-in and sign-out pending."
            )
        response = client.post(
            url + "/auth/v1/token?grant_type=password",
            headers=headers,
            json={
                "email": env["TEST_AUTH_EMAIL"],
                "password": env["TEST_AUTH_PASSWORD"],
            },
        )
        response.raise_for_status()
        data = response.json()
        session = {"Authorization": "Bearer " + data["access_token"]}
        try:
            workspace = client.get(api, headers=session)
            workspace.raise_for_status()
            if not isinstance(workspace.json(), list):
                raise ValueError("Workspace unavailable")
            print("Authenticated session accepted by workspace.")
        finally:
            logout = client.post(
                url + "/auth/v1/logout?scope=local", headers={**headers, **session}
            )
            logout.raise_for_status()
        print("Test session logout accepted.")
        revoked = client.post(
            url + "/auth/v1/token?grant_type=refresh_token",
            headers=headers,
            json={"refresh_token": data["refresh_token"]},
        )
        if revoked.status_code not in (400, 401, 403):
            raise RuntimeError("Could not confirm refresh token revocation.")
        print("Signed-out session cannot refresh.")


if __name__ == "__main__":
    try:
        check()
    except httpx.HTTPStatusError as exc:
        raise SystemExit(
            f"Auth test failed with HTTP {exc.response.status_code}. No credentials logged."
        ) from None
    except Exception as exc:
        raise SystemExit(
            f"Auth test stopped ({type(exc).__name__}). No credentials logged."
        ) from None
