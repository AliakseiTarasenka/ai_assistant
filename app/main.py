from contextlib import asynccontextmanager

from fastapi import FastAPI
from langfuse import get_client

from app.api.ask import router as ask_router
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        try:
            get_client().flush()
        finally:
            engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(ask_router)
