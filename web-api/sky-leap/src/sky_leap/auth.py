from typing import Annotated, Any
import jwt
# from sky_leap.main import app
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sky_leap.core.config import get_settings
from jwt.exceptions import PyJWKClientError, PyJWKClientConnectionError



settings = get_settings()
jwks_client = jwt.PyJWKClient(settings.jwks_url, timeout=5)
security = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]
    
) -> dict[str, Any]:
    
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if credentials is None:
        raise unauthorized
    
    token = credentials.credentials
    try:
        
        signing_key = jwks_client.get_signing_key_from_jwt(token)
    
        payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.user_pool_id}",
                options={
                    "require": [
                        "exp",
                        "iss",
                        "sub",
                        "client_id",
                        "token_use",
                    ]
                },
            )
        
    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable",
        )
        
    except (jwt.InvalidTokenError, PyJWKClientError):
        raise unauthorized
    
    if payload["token_use"] != "access":
        raise unauthorized
    
    if payload["client_id"] != settings.client_id:
        raise unauthorized
    
    return payload