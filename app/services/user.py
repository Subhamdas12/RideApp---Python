from sqlalchemy.orm import Session

from app.exceptions import ResourceNotFoundException
from app.models import User


def get_user_by_id(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException(f"User not found with id: {user_id}")
    return user
