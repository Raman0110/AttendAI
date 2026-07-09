from typing import Any, Optional, List
from fastapi import status
from fastapi.responses import JSONResponse

from app.shared.api_response import ApiResponse


class ResponseHandler:

    @staticmethod
    def success(data: Any = None, message: str = "Operation successful") -> JSONResponse:
        content = ApiResponse(success=True, message=message, data=data)
        return JSONResponse(status_code=status.HTTP_200_OK, content=content.model_dump(mode="json"))

    @staticmethod
    def created(data: Any = None, message: str = "Created successfully") -> JSONResponse:
        content = ApiResponse(success=True, message=message, data=data)
        return JSONResponse(status_code=status.HTTP_201_CREATED, content=content.model_dump(mode="json"))

    @staticmethod
    def deleted(message: str = "Deleted successfully") -> JSONResponse:
        content = ApiResponse(success=True, message=message, data=None)
        return JSONResponse(status_code=status.HTTP_200_OK, content=content.model_dump(mode="json"))

    @staticmethod
    def validation_error(errors: Optional[List[str]] = None) -> JSONResponse:
        content = ApiResponse(success=False, message="Validation failed", data=None, errors=errors or ["Validation error"])
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=content.model_dump(mode="json"))

    @staticmethod
    def bad_request(message: str = "Bad request", errors: Optional[List[str]] = None) -> JSONResponse:
        content = ApiResponse(success=False, message=message, data=None, errors=errors)
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=content.model_dump(mode="json"))

    @staticmethod
    def not_found(message: str = "Resource not found") -> JSONResponse:
        content = ApiResponse(success=False, message=message, data=None)
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content=content.model_dump(mode="json"))