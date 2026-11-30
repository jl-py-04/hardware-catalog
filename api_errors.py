"""Safe API validation responses without exposing submitted values."""

from fastapi import Request
from fastapi.responses import JSONResponse


async def request_validation_error_handler(
    _request: Request,
    _error: Exception,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": ["request"],
                    "msg": "Invalid request data.",
                    "type": "value_error",
                }
            ]
        },
        headers={"Cache-Control": "no-store"},
    )