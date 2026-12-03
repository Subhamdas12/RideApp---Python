from fastapi import APIRouter, Request, Response

from app.api_response import ApiResponse
from app.database import DbSession
from app.exceptions import AuthenticationException
from app.schemas import DriverDTO, LoginRequestDTO, OnBoardNewDriverDTO, SignupDTO, UserDTO
from app.security import ACCESS_TOKEN_COOKIE, ACCESS_TOKEN_TTL, REFRESH_TOKEN_COOKIE, REFRESH_TOKEN_TTL
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

ACCESS_MAX_AGE = int(ACCESS_TOKEN_TTL.total_seconds())
REFRESH_MAX_AGE = int(REFRESH_TOKEN_TTL.total_seconds())


def _set_cookie(response: Response, name: str, value: str, max_age: int | None = None) -> None:
    response.set_cookie(name, value, max_age=max_age, path="/", httponly=True, samesite="lax")


def _refresh_token_from(request: Request) -> str:
    if not request.cookies:
        raise AuthenticationException("No cookies present in the request")
    token = request.cookies.get(REFRESH_TOKEN_COOKIE)
    if not token:
        raise AuthenticationException("Refresh token not found inside the Cookies")
    return token


@router.post("/signup", status_code=201, response_model=ApiResponse[UserDTO])
def signup(body: SignupDTO, response: Response, db: DbSession):
    result = auth_service.signup(db, body)
    # No max-age: session cookies, kept until the browser is closed
    _set_cookie(response, ACCESS_TOKEN_COOKIE, result.access_token)
    _set_cookie(response, REFRESH_TOKEN_COOKIE, result.refresh_token)
    return ApiResponse(data=result.user)


@router.post("/login", response_model=ApiResponse[UserDTO])
def login(body: LoginRequestDTO, response: Response, db: DbSession):
    result = auth_service.login(db, body)
    _set_cookie(response, ACCESS_TOKEN_COOKIE, result.access_token, ACCESS_MAX_AGE)
    _set_cookie(response, REFRESH_TOKEN_COOKIE, result.refresh_token, REFRESH_MAX_AGE)
    return ApiResponse(data=result.user)


@router.post("/onBoardNewDriver/{user_id}", status_code=201, response_model=ApiResponse[DriverDTO])
def on_board_new_driver(user_id: int, body: OnBoardNewDriverDTO, db: DbSession):
    return ApiResponse(data=auth_service.on_board_new_driver(db, user_id, body))


@router.post("/refresh", response_model=ApiResponse[UserDTO])
def refresh_access_token(request: Request, response: Response, db: DbSession):
    result = auth_service.refresh_access_token(db, _refresh_token_from(request))
    _set_cookie(response, ACCESS_TOKEN_COOKIE, result.access_token, ACCESS_MAX_AGE)
    return ApiResponse(data=result.user)


@router.post("/logout", response_model=ApiResponse[None])
def logout(request: Request, response: Response, db: DbSession):
    auth_service.logout(db, _refresh_token_from(request))
    response.delete_cookie(ACCESS_TOKEN_COOKIE, path="/", httponly=True, samesite="lax")
    response.delete_cookie(REFRESH_TOKEN_COOKIE, path="/", httponly=True, samesite="lax")
    return ApiResponse()
