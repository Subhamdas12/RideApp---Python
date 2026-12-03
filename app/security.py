"""Password hashing, JWTs, and the current-user dependency."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, Request

from app.config import settings
from app.database import DbSession
from app.exceptions import AuthenticationException, ResourceNotFoundException
from app.models import User

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"
ACCESS_TOKEN_TTL = timedelta(minutes=10)
REFRESH_TOKEN_TTL = timedelta(days=180)

# Tokens are signed with HS256; HS384/HS512 signatures are accepted too.
_ACCEPTED_ALGORITHMS = ["HS256", "HS384", "HS512"]


# ---------------------------------------------------------------- passwords

def _bcrypt_input(raw_password: str) -> bytes:
    # bcrypt only uses the first 72 bytes; truncate so longer passwords still work
    return raw_password.encode("utf-8")[:72]


def hash_password(raw_password: str) -> str:
    # $2a$ prefix, cost 10: the format the stored password hashes use
    return bcrypt.hashpw(_bcrypt_input(raw_password), bcrypt.gensalt(rounds=10, prefix=b"2a")).decode()


def verify_password(raw_password: str, hashed_password: str | None) -> bool:
    if not hashed_password:
        return False
    try:
        return bcrypt.checkpw(_bcrypt_input(raw_password), hashed_password.encode())
    except ValueError:  # not a bcrypt hash
        return False


# ---------------------------------------------------------------- JWT

def _roles_claim(user: User) -> str:
    return "[" + ", ".join(sorted(user.roles)) + "]"  # e.g. "[DRIVER, RIDER]"


def _generate_token(user: User, ttl: timedelta) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user.id),
        "email": user.email,
        "roles": _roles_claim(user),
        "iat": now,
        "exp": now + ttl,
    }
    # No "typ" header: keeps refresh tokens short enough for the varchar(255) column
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256", headers={"typ": None})


def generate_access_token(user: User) -> str:
    return _generate_token(user, ACCESS_TOKEN_TTL)


def generate_refresh_token(user: User) -> str:
    return _generate_token(user, REFRESH_TOKEN_TTL)


def get_user_id_from_token(token: str) -> int:
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=_ACCEPTED_ALGORITHMS,
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.PyJWTError, ValueError) as exc:
        raise AuthenticationException(f"Invalid token: {exc}") from exc


# ---------------------------------------------------------------- current user

def get_current_user(request: Request, db: DbSession) -> User:
    """The signed-in user, from the access_token cookie. Every route outside /auth requires it."""
    token = request.cookies.get(ACCESS_TOKEN_COOKIE)
    if not token:
        raise AuthenticationException("Full authentication is required to access this resource")
    user_id = get_user_id_from_token(token)
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException(f"User not found with id: {user_id}")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
