"""Refresh-token sessions. A user keeps at most SESSION_LIMIT of them; the least recently used goes first."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions import AuthenticationException
from app.models import User, UserSession

SESSION_LIMIT = 1


def generate_new_session(db: Session, user: User, refresh_token: str) -> None:
    sessions = db.scalars(
        select(UserSession)
        .where(UserSession.user_id == user.id)
        .order_by(UserSession.last_used_at.asc().nulls_first(), UserSession.id)
    ).all()
    for old_session in sessions[: max(0, len(sessions) - SESSION_LIMIT + 1)]:
        db.delete(old_session)
    db.add(UserSession(user_id=user.id, refresh_token=refresh_token))


def _find_session(db: Session, refresh_token: str) -> UserSession:
    session = db.scalars(
        select(UserSession).where(UserSession.refresh_token == refresh_token).limit(1)
    ).first()
    if session is None:
        raise AuthenticationException("No Session found for refresh token")
    return session


def validate_session(db: Session, refresh_token: str) -> None:
    _find_session(db, refresh_token).last_used_at = datetime.now()


def invalidate_session(db: Session, refresh_token: str) -> None:
    db.delete(_find_session(db, refresh_token))
