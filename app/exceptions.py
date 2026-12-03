"""Application exceptions. Each maps to an HTTP status in app.api_response."""


class AppException(Exception):
    status_code = 500

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class BadRequestException(AppException):
    status_code = 400


class AuthenticationException(AppException):
    status_code = 401


class ResourceNotFoundException(AppException):
    status_code = 404


class RuntimeConflictException(AppException):
    status_code = 409


class ExternalServiceException(AppException):
    """An outside service (e.g. the OSRM routing API) failed."""

    status_code = 502
