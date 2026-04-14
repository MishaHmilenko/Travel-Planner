import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import settings

security = HTTPBasic()


def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    """
    Validate HTTP Basic Auth credentials against the configured username and password.

    Uses constant-time comparison via secrets.compare_digest to prevent
    timing attacks. Raises a 401 response with a WWW-Authenticate header
    on any mismatch, prompting the client to re-authenticate.

    :param HTTPBasicCredentials credentials: Username and password extracted
        from the Authorization header by FastAPI's HTTPBasic scheme

    :raises HTTPException: 401 Unauthorized if the credentials do not match
        the values in application settings

    :return str: The authenticated username
    """
    correct_username = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        settings.basic_auth_username.encode("utf-8"),
    )
    correct_password = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        settings.basic_auth_password.encode("utf-8"),
    )
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username
