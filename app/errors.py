from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class AppError(HTTPException):
    def __init__(self, status_code: int, error: str, message: str) -> None:
        self.error = error
        super().__init__(status_code=status_code, detail={"error": error, "message": message})


def forbidden(message: str = "You do not have permission to access this resource") -> AppError:
    return AppError(status_code=403, error="FORBIDDEN", message=message)


def unauthorized(message: str = "Invalid or missing credentials") -> AppError:
    return AppError(status_code=401, error="UNAUTHORIZED", message=message)


def not_found(message: str = "Resource not found") -> AppError:
    return AppError(status_code=404, error="NOT_FOUND", message=message)


def bad_request(message: str) -> AppError:
    return AppError(status_code=400, error="BAD_REQUEST", message=message)


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.detail)
