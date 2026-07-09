from typing import Any, Callable, Optional
from fastapi import APIRouter as FastAPIRouter


class ApiRouter(FastAPIRouter):
    """
    Custom APIRouter that strips `status_code` from route decorators.
    This prevents FastAPI from overriding the response status code set by
    ResponseHandler methods (e.g. 201 Created, 400 Bad Request, 404 Not Found).
    `response_model` is preserved so FastAPI handles serialization of
    UUIDs, datetimes, and other types before they reach the response.
    """

    def add_api_route(
        self,
        path: str,
        endpoint: Callable[..., Any],
        *,
        status_code: Optional[int] = None,
        **kwargs: Any,
    ) -> None:
        super().add_api_route(path, endpoint, status_code=None, **kwargs)