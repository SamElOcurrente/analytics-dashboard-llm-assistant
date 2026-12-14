from __future__ import annotations

from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .settings import settings

bearer = HTTPBearer(auto_error=False)


@lru_cache
def jwks_client() -> jwt.PyJWKClient:
    url = settings.keycloak_jwks_url or (
        f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/certs"
    )
    return jwt.PyJWKClient(url, cache_keys=True)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if not settings.auth_enabled:
        return {"preferred_username": "dev"}
    if creds is None:
        raise HTTPException(401, "missing bearer token")
    try:
        key = jwks_client().get_signing_key_from_jwt(creds.credentials)
        claims = jwt.decode(
            creds.credentials, key.key, algorithms=["RS256"], options={"verify_aud": False}
        )
    except jwt.PyJWTError as e:
        raise HTTPException(401, f"invalid token: {e}") from e
    if claims.get("azp") != settings.keycloak_client_id:
        raise HTTPException(401, "token issued for another client")
    return claims
