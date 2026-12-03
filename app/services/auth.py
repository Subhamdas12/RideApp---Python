from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import Role
from app.exceptions import AuthenticationException, ResourceNotFoundException, RuntimeConflictException
from app.models import Driver, User
from app.schemas import DriverDTO, LoginRequestDTO, OnBoardNewDriverDTO, SignupDTO, UserDTO
from app.security import (
    generate_access_token,
    generate_refresh_token,
    get_user_id_from_token,
    hash_password,
    verify_password,
)
from app.services import rider as rider_service
from app.services import session as session_service
from app.services import user as user_service
from app.services import wallet as wallet_service


@dataclass
class LoginResult:
    access_token: str
    refresh_token: str
    user: UserDTO


def _start_session(db: Session, user: User) -> LoginResult:
    access_token = generate_access_token(user)
    refresh_token = generate_refresh_token(user)
    session_service.generate_new_session(db, user, refresh_token)
    db.commit()
    return LoginResult(access_token, refresh_token, UserDTO.model_validate(user))


def signup(db: Session, signup_dto: SignupDTO) -> LoginResult:
    if db.scalars(select(User).where(User.email == signup_dto.email)).first() is not None:
        raise RuntimeConflictException(
            f"Cannot signup, user already exists with email {signup_dto.email}"
        )

    user = User(name=signup_dto.name, email=signup_dto.email, password=hash_password(signup_dto.password))
    user.roles.add(Role.RIDER)
    db.add(user)
    db.flush()  # assigns user.id, which goes into the tokens

    rider_service.create_new_rider(db, user)
    wallet_service.create_new_wallet(db, user)
    return _start_session(db, user)


def login(db: Session, login_dto: LoginRequestDTO) -> LoginResult:
    user = db.scalars(select(User).where(User.email == login_dto.email)).first()
    if user is None:
        raise AuthenticationException(f"No user found with email {login_dto.email}")
    if not verify_password(login_dto.password, user.password):
        raise AuthenticationException("Bad credentials")
    return _start_session(db, user)


def on_board_new_driver(db: Session, user_id: int, dto: OnBoardNewDriverDTO) -> DriverDTO:
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException(f"User not found with id {user_id}")
    if Role.DRIVER in user.roles:
        raise RuntimeConflictException(f"User with id {user_id} is already a driver")

    user.roles.add(Role.DRIVER)
    driver = Driver(user=user, rating=0.0, vehicle_id=dto.vehicle_id, is_available=True)
    db.add(driver)
    db.commit()
    return DriverDTO.model_validate(driver)


def refresh_access_token(db: Session, refresh_token: str) -> LoginResult:
    user_id = get_user_id_from_token(refresh_token)
    session_service.validate_session(db, refresh_token)
    user = user_service.get_user_by_id(db, user_id)
    db.commit()
    return LoginResult(generate_access_token(user), refresh_token, UserDTO.model_validate(user))


def logout(db: Session, refresh_token: str) -> None:
    session_service.invalidate_session(db, refresh_token)
    db.commit()
