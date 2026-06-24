import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import Settings, get_settings


security = HTTPBasic(auto_error=False)


def require_dashboard_auth(
    credentials: Annotated[HTTPBasicCredentials | None, Depends(security)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    if not settings.dashboard_username and not settings.dashboard_password:
        return
    if not credentials:
        raise _auth_error()

    username_ok = secrets.compare_digest(credentials.username, settings.dashboard_username or "")
    password_ok = secrets.compare_digest(credentials.password, settings.dashboard_password or "")
    if not (username_ok and password_ok):
        raise _auth_error()


def _auth_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Basic"},
    )
