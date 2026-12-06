"""Service registry and simple JWT auth for V91 modules.
Provides:
- `register_service(name)` – registers a service name.
- `issue_token(service_name, ttl_seconds=3600)` – returns a signed JWT.
- `verify_token(token, expected_service)` – raises if invalid.
Uses a secret from the env var `V91_JWT_SECRET`. If missing, falls back to a static dev key (not for prod).
"""

import os
import time
import jwt  # pyjwt
from typing import Dict

# In‑memory registry (could be persisted later)
_registered_services: Dict[str, float] = {}

def register_service(name: str) -> None:
    """Register a service name with the current timestamp."""
    _registered_services[name] = time.time()

def _get_secret() -> str:
    return os.getenv("V91_JWT_SECRET", "dev-secret-key-do-not-use-in-prod")

def issue_token(service_name: str, ttl_seconds: int = 3600) -> str:
    """Issue a JWT for a registered service.

    Args:
        service_name: Name previously registered via `register_service`.
        ttl_seconds: Token validity period.
    """
    if service_name not in _registered_services:
        raise ValueError(f"Service {service_name!r} not registered")
    payload = {
        "sub": service_name,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
    }
    token = jwt.encode(payload, _get_secret(), algorithm="HS256")
    return token

def verify_token(token: str, expected_service: str) -> Dict:
    """Verify a JWT and return its payload.
    Raises jwt exceptions on failure.
    """
    payload = jwt.decode(token, _get_secret(), algorithms=["HS256"])
    if payload.get("sub") != expected_service:
        raise jwt.InvalidTokenError("Service name mismatch")
    return payload
