"""Error responses: one JSON shape for every failure the API returns.

Every error body looks like:

    {"error": {"code": "conversation_not_found", "message": "...", "details": [...]}}

- `code` is a stable snake_case string that clients branch on; it is part of the
  API contract. `message` is English text for developers and may change.
- `details` lists per-field problems (validation errors only), each with its own
  `field`, `code` and `message`.

Where errors come from:

- Our code raises a subclass of `AppError`, which carries its own `code`.
- The framework raises Starlette's `HTTPException` (unknown path, wrong method);
  those get a default `code` from the HTTP status.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorDetail(BaseModel):
    field: str
    code: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody


# Default error code per HTTP status.
DEFAULT_ERROR_CODES: dict[int, str] = {
    404: "not_found",
    405: "method_not_allowed",
    422: "validation_error",
    500: "internal_error",
}


class AppError(Exception):
    status_code: int = 500
    code: str = DEFAULT_ERROR_CODES[500]
    message: str = "Internal server error"

    def __init__(self) -> None:
        super().__init__(self.message)


class ConversationNotFoundError(AppError):
    status_code = 404
    code = "conversation_not_found"
    message = "Conversation not found"


def error_response(
    status_code: int, body: ErrorBody, headers: dict[str, str] | None = None
) -> JSONResponse:
    content = ErrorResponse(error=body).model_dump(exclude_none=True)
    return JSONResponse(status_code=status_code, content=content, headers=headers)


def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    fallback = "client_error" if exc.status_code < 500 else "server_error"
    code = DEFAULT_ERROR_CODES.get(exc.status_code, fallback)
    return error_response(exc.status_code, ErrorBody(code=code, message=exc.detail), exc.headers)


def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, ErrorBody(code=exc.code, message=exc.message))


def add_exception_handlers(app: FastAPI) -> None:
    """Attach every exception handler to `app`.

    Takes the app as an argument instead of importing it, so this module never
    depends on `main` and the import only goes one way.
    """
    # Starlette's HTTPException, not FastAPI's: the router raises it for unknown
    # paths (404) and methods (405), and FastAPI's HTTPException is a subclass.
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(AppError, app_error_handler)
