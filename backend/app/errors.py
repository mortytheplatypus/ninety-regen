"""Errors services raise, free of HTTP. The handler registered in main.py maps each kind to a status code."""
from enum import Enum

from fastapi import Request
from fastapi.responses import JSONResponse


class ErrorKind(Enum):
    UNAUTHENTICATED = 401
    NOT_FOUND = 404
    FORBIDDEN = 403
    CONFLICT = 409
    INVALID = 422


class ServiceError(Exception):
    def __init__(self, kind: ErrorKind, message: str):
        super().__init__(message)

        self.kind = kind

        self.message = message


async def service_error_handler(request: Request, exc: ServiceError) -> JSONResponse:
    return JSONResponse({"detail": exc.message}, status_code=exc.kind.value)
