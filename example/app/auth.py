"""One place that verifies bearer tokens.

Every service verifies JWTs through a helper like this one, never by calling
``jwt.decode`` inline, so the rules (expiry, audience, issuer, pinned
algorithms) cannot be skipped and a key change is a one-file change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import jwt


class TokenError(Exception):
    """The token is missing, malformed, expired or not for this service."""


@dataclass(frozen=True)
class TokenSettings:
    issuer: str
    audience: str
    # Asymmetric tokens: the issuer's JWKS URL. Keys are fetched and cached.
    jwks_url: str | None = None
    # Symmetric tokens (legacy): the shared secret. Never logged.
    hs256_secret: str | None = None
    leeway_seconds: int = 30


class TokenVerifier:
    def __init__(self, settings: TokenSettings) -> None:
        if not settings.jwks_url and not settings.hs256_secret:
            raise ValueError("configure jwks_url or hs256_secret")
        self._settings = settings
        self._jwks = (
            jwt.PyJWKClient(settings.jwks_url, cache_keys=True) if settings.jwks_url else None
        )

    def verify(self, token: str) -> dict[str, Any]:
        s = self._settings
        try:
            if self._jwks is not None:
                key: Any = self._jwks.get_signing_key_from_jwt(token).key
                algorithms = ["ES256", "RS256"]
            else:
                key = s.hs256_secret
                algorithms = ["HS256"]
            claims: dict[str, Any] = jwt.decode(  # noqa: TID251 - this is the helper
                token,
                key,
                algorithms=algorithms,
                audience=s.audience,
                issuer=s.issuer,
                leeway=s.leeway_seconds,
                options={"require": ["exp", "iat", "sub"]},
            )
        except jwt.PyJWTError as e:
            # The reason is safe to log; the token is not.
            raise TokenError(type(e).__name__) from e
        return claims
