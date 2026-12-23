from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError

from sky_leap.core.config import Settings, get_settings

security = HTTPBearer(auto_error=False)


@lru_cache(maxsize=8)
def get_jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, timeout=5)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    if not settings.user_pool_id or not settings.client_id:
        raise HTTPException(
            status_code=503, detail="Authentication service unavailable"
        )

    issuer = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.user_pool_id}"
    jwks_url = settings.jwks_url or f"{issuer}/.well-known/jwks.json"
    token = credentials.credentials
    try:
        signing_key = get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=issuer,
            options={"require": ["exp", "iss", "sub", "client_id", "token_use"]},
        )
    except PyJWKClientConnectionError as exc:
        raise HTTPException(
            status_code=503, detail="Authentication service unavailable"
        ) from exc
    except (jwt.InvalidTokenError, PyJWKClientError) as exc:
        raise unauthorized from exc

    if payload["token_use"] != "access" or payload["client_id"] != settings.client_id:
        raise unauthorized
    return payload


def require_admin(
    user: Annotated[dict[str, Any], Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    groups = user.get("cognito:groups")
    if not isinstance(groups, list) or settings.cognito_admin_group not in groups:
        raise HTTPException(status_code=403, detail="Administrator access required")
