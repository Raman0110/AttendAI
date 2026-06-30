from typing import Any


class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(AppException):
    def __init__(
        self,
        message: str = "Resource not found",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 404, details)


class ConflictException(AppException):
    def __init__(
        self,
        message: str = "Resource already exists",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 409, details)


class BadRequestException(AppException):
    def __init__(
        self,
        message: str = "Bad request",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 400, details)


class UnauthorizedException(AppException):
    def __init__(
        self,
        message: str = "Unauthorized",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 401, details)


class RecordNotFound(AppException):
    """Exception raised when a record is not found."""
    def __init__(
        self,
        message: str = "Record not found",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 404, details)


class DuplicateRecord(AppException):
    """Exception raised when a duplicate record already exists."""
    def __init__(
        self,
        message: str = "Record already exists",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, 409, details)
