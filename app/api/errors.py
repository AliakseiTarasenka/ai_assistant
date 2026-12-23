from fastapi import Request
from fastapi.responses import JSONResponse
from google.genai.errors import ServerError


def provider_error(exc: ServerError) -> tuple[int, str]:
    if exc.code == 504:
        return 504, "AI provider request timed out."
    return 502, "AI provider request failed."


async def handle_provider_error(request: Request, exc: ServerError):
    status, detail = provider_error(exc)
    return JSONResponse(status_code=status, content={"detail": detail})
