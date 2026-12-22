import os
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


def check_config():
    if not local() and not (
        postgres()
        and os.getenv("SUPABASE_URL", "").startswith("https://")
        and os.getenv("SUPABASE_PUBLISHABLE_KEY")
    ):
        raise RuntimeError(
            "Cloud mode needs DATABASE_URL, HTTPS SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY"
        )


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
