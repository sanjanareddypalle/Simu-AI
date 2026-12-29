"""Consistent domain exceptions and API error helpers."""

from fastapi import Request, status
from fastapi.responses import JSONResponse


class SimuVerseError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = "BAD_REQUEST") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class NotFoundError(SimuVerseError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "NOT_FOUND")


class ForbiddenError(SimuVerseError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "FORBIDDEN")


class ConflictError(SimuVerseError):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "CONFLICT")


class UnauthorizedError(SimuVerseError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED")


class PolicyViolationError(SimuVerseError):
    def __init__(self, message: str = "Input blocked by content safety policy") -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_CONTENT, "POLICY_VIOLATION")


async def simuverse_exception_handler(_request: Request, exc: SimuVerseError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )
