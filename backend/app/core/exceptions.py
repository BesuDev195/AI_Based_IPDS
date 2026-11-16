"""Custom domain exceptions and FastAPI exception handlers.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from app.core.logging import logger


class AI_NIDPSException(Exception):
    """Base exception for all domain-specific errors."""
    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ModelNotFoundError(AI_NIDPSException):
    """Raised when an ML model artifact is missing and required."""
    def __init__(self, message: str = "ML model artifact not found."):
        super().__init__(message=message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


class InferenceError(AI_NIDPSException):
    """Raised when an error occurs during model prediction."""
    def __init__(self, message: str = "Failed to run ML inference on provided traffic data."):
        super().__init__(message=message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


class PreventionError(AI_NIDPSException):
    """Raised when firewall or IP blocking operation fails."""
    def __init__(self, message: str = "Firewall prevention operation failed."):
        super().__init__(message=message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EntityNotFoundError(AI_NIDPSException):
    """Raised when a requested resource (e.g. Alert, Blocked IP) is not found."""
    def __init__(self, message: str = "Requested resource was not found."):
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND)


class AuthenticationError(AI_NIDPSException):
    """Raised when authentication credentials are invalid or missing."""
    def __init__(self, message: str = "Authentication failed."):
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED)


def register_exception_handlers(app: FastAPI) -> None:
    """Registers global exception handlers to format uniform JSON error responses."""
    @app.exception_handler(AI_NIDPSException)
    async def custom_exception_handler(request: Request, exc: AI_NIDPSException):
        logger.error(f"Domain Exception on {request.url.path}: {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "message": exc.message,
                "status_code": exc.status_code,
                "path": request.url.path,
            },
        )
