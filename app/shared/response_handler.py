from typing import Any, Optional, List
from fastapi import status

from app.shared.api_response import ApiResponse


class ResponseHandler:

    @staticmethod
    def success(data: Any = None, message: str = "Operation successful") -> ApiResponse:
        return ApiResponse(success=True, message=message, data=data)

    @staticmethod
    def created(data: Any = None, message: str = "Created successfully") -> ApiResponse:
        return ApiResponse(success=True, message=message, data=data)

    @staticmethod
    def deleted(message: str = "Deleted successfully") -> ApiResponse:
        return ApiResponse(success=True, message=message, data=None)

    @staticmethod
    def validation_error(errors: Optional[List[str]] = None) -> ApiResponse:
        return ApiResponse(
            success=False,
            message="Validation failed",
            data=None,
            errors=errors or ["Validation error"],
        )

    @staticmethod
    def bad_request(message: str = "Bad request", errors: Optional[List[str]] = None) -> ApiResponse:
        return ApiResponse(success=False, message=message, data=None, errors=errors)

    @staticmethod
    def not_found(message: str = "Resource not found") -> ApiResponse:
        return ApiResponse(success=False, message=message, data=None)
