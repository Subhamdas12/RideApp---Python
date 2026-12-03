"""The {timeStamp, data, apiError} envelope every REST response is wrapped in,
and the handlers that turn exceptions into it."""

import logging
from datetime import datetime
from http import HTTPStatus
from typing import Generic, TypeVar

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.exceptions import AppException
from app.schemas import CamelModel

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ApiError(CamelModel):
    http_status: str  # the status name, e.g. "NOT_FOUND"
    message: str | None = None
    sub_errors: list[str] | None = None


class ApiResponse(CamelModel, Generic[T]):
    time_stamp: datetime = Field(default_factory=datetime.now)
    data: T | None = None
    api_error: ApiError | None = None


def error_response(status: int, message: str | None, sub_errors: list[str] | None = None) -> JSONResponse:
    body = ApiResponse(
        api_error=ApiError(
            http_status=HTTPStatus(status).name, message=message, sub_errors=sub_errors
        )
    )
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


def _validation_message(error: dict) -> str:
    field = str(error["loc"][-1]) if error.get("loc") else "body"
    if error["type"] == "invalid":  # our own messages, e.g. "Email is required"
        return error["msg"]
    if error["type"] == "missing":
        return f"{field} is required"
    return f"{field}: {error['msg']}"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException):
        return error_response(exc.status_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        errors = [_validation_message(error) for error in exc.errors()]
        return error_response(400, "Argument not valid", errors)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException):
        return error_response(exc.status_code, str(exc.detail), None)


class CatchAllMiddleware:
    """Turns unexpected errors into a 500 ApiResponse.

    Registered inside the CORS middleware so the browser can read the error,
    which a plain Exception handler (run outside CORS) would not allow.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def send_wrapper(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as exc:
            logger.exception("Unhandled error on %s %s", scope.get("method"), scope.get("path"))
            if response_started:
                raise
            await error_response(500, str(exc) or exc.__class__.__name__)(scope, receive, send)
