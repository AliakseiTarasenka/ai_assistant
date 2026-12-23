from enum import StrEnum
from functools import cache

from langchain.embeddings import init_embeddings
from langfuse import observe

from app.core.config import settings
from app.core.tracing import tracing_enabled


class EmbeddingTaskType(StrEnum):
    RETRIEVAL_DOCUMENT = "RETRIEVAL_DOCUMENT"
    RETRIEVAL_QUERY = "RETRIEVAL_QUERY"


@cache
def get_embeddings():
    return init_embeddings(
        settings.embedding_model,
        provider="google_genai",
        api_key=settings.chat_model_api_key,
        output_dimensionality=settings.embedding_dimensions,
    )


@(observe() if tracing_enabled else lambda fn: fn)
def embed(texts: list[str], task_type: EmbeddingTaskType) -> list[list[float]]:
    embeddings = get_embeddings()

    if task_type == EmbeddingTaskType.RETRIEVAL_QUERY:
        return [embeddings.embed_query(text) for text in texts]

    return embeddings.embed_documents(texts)
