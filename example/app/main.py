"""An example worker API following the Burtson Labs Python standards."""

from __future__ import annotations

import logging
import os
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.auth import TokenError, TokenSettings, TokenVerifier

logger = logging.getLogger("acme.worker")

MAX_BODY_BYTES = 1 * 1024 * 1024


def get_verifier() -> TokenVerifier:
    return TokenVerifier(
        TokenSettings(
            issuer=os.environ.get("AUTH_ISSUER", "https://auth.example.com"),
            audience=os.environ.get("AUTH_AUDIENCE", "acme-worker"),
            jwks_url=os.environ.get("AUTH_JWKS_URL") or None,
            hs256_secret=os.environ.get("AUTH_HS256_SECRET") or None,
        )
    )


def current_user(
    authorization: Annotated[str | None, Header()] = None,
    verifier: TokenVerifier = Depends(get_verifier),  # noqa: B008 - FastAPI dependency
) -> dict[str, Any]:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    try:
        return verifier.verify(token)
    except TokenError as e:
        logger.info("token rejected", extra={"reason": str(e)})
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token") from e


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100_000)
    max_words: int = Field(default=50, ge=1, le=500)


class SummarizeResponse(BaseModel):
    summary: str


app = FastAPI(title="acme-worker")


@app.middleware("http")
async def limit_body(request: Request, call_next: Any) -> Any:
    declared = request.headers.get("content-length")
    if declared is not None and (not declared.isdigit() or int(declared) > MAX_BODY_BYTES):
        return JSONResponse({"detail": "body too large"}, status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    return await call_next(request)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/summarize")
def summarize(
    body: SummarizeRequest,
    user: Annotated[dict[str, Any], Depends(current_user)],
) -> SummarizeResponse:
    logger.info("summarize", extra={"sub": user["sub"], "chars": len(body.text)})
    words = body.text.split()
    return SummarizeResponse(summary=" ".join(words[: body.max_words]))
