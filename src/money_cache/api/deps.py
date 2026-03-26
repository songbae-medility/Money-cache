from __future__ import annotations

from fastapi import Header, HTTPException, Request, status

from money_cache.infra.db import Database
from money_cache.infra.settings import Settings


def get_db(request: Request) -> Database:
    return request.app.state.db  # type: ignore[no-any-return]


def get_settings_from_request(request: Request) -> Settings:
    return request.app.state.settings  # type: ignore[no-any-return]


def require_admin_token(
    request: Request,
    x_admin_token: str | None = Header(default=None),
) -> str:
    settings = get_settings_from_request(request)
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid admin token")
    return x_admin_token

