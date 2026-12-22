import os
import re
from uuid import UUID

import httpx
from fastapi import HTTPException, Request

from app.database.database import postgres, tenant


def local():
    return (
        os.getenv("APP_MODE", "local") == "local"
        and not os.getenv("SUPABASE_URL")
        and not postgres()
    )


def check_release():
    origins = os.getenv("CORS_ORIGINS", "").split(",")
    if any(not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+", origin.strip())
           or origin.strip().endswith((".localhost", ".local", ".invalid"))
           or origin.strip()[-1].isdigit() for origin in origins):
        raise RuntimeError("Set CORS_ORIGINS to explicit HTTPS web origins.")
    url = os.environ["SUPABASE_URL"].rstrip("/")
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", url):
        raise RuntimeError("Check the Supabase project URL.")
    response = httpx.get(
        url + "/auth/v1/settings",
        headers={"apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"]},
        timeout=10,
    )
    response.raise_for_status()
    settings = response.json()
    if settings.get("mailer_autoconfirm") is not False:
        raise RuntimeError("Enable email confirmation in Supabase before public release.")
    if not settings.get("external", {}).get("email"):
        raise RuntimeError("Enable the email provider before public release.")


def check_config():
    release = os.getenv("PUBLIC_RELEASE") == "1"
    if (release or not local()) and not (
        postgres()
        and os.getenv("SUPABASE_URL", "").startswith("https://")
        and os.getenv("SUPABASE_PUBLISHABLE_KEY")
    ):
        raise RuntimeError(
            "Cloud mode needs DATABASE_URL, HTTPS SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY"
        )

    if release:
        check_release()


async def authorize(request: Request):
    if request.url.path in {"/","/health/live","/health/ready"}:
        return
    if local():
        if request.client.host not in (
            "127.0.0.1",
            "::1",
            "testclient",
        ) or request.url.hostname not in (
            "127.0.0.1",
            "localhost",
            "testserver",
            "::1",
        ):
            raise HTTPException(403, "Local demo is loopback only.")
        owner = "local"
    else:
        token = request.headers.get("authorization", "")
        if not token.startswith("Bearer ") or not token[7:].strip():
            raise HTTPException(401, "Sign in to continue.")
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.get(
                    os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/user",
                    headers={
                        "Authorization": token,
                        "apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"],
                    },
                )
            if response.status_code >= 500 or response.status_code == 429:
                raise HTTPException(503, "Identity provider unavailable.")
            if response.status_code != 200:
                raise HTTPException(401, "Session expired. Sign in again.")
            user = response.json()
            owner = str(UUID(user["id"]))
            if user.get("is_anonymous"):
                raise HTTPException(403, "Use a registered account.")
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            raise HTTPException(503, "Could not verify session.") from None
    tenant.set(owner)
