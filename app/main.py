from contextlib import asynccontextmanager

from fastapi import FastAPI
from google.genai.errors import ServerError
from langfuse import get_client

from app.api.ask import router as ask_router
from app.api.errors import handle_provider_error
from app.core.tracing import tracing_enabled
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        try:
            if tracing_enabled:
                get_client().flush()
        finally:
            engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(ask_router)
app.add_exception_handler(ServerError, handle_provider_error)
