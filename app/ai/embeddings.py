from functools import cache

from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.core.tracing import observe_if_enabled


@cache
def get_embeddings() -> Embeddings:
    return init_embeddings(
        settings.embedding_model,
        provider="google_genai",
        api_key=settings.chat_model_api_key,
        output_dimensionality=settings.embedding_dimensions,
    )


@observe_if_enabled
def embed_query(text: str) -> list[float]:
    return get_embeddings().embed_query(text)


@observe_if_enabled
def embed_documents(texts: list[str]) -> list[list[float]]:
    return get_embeddings().embed_documents(texts)
