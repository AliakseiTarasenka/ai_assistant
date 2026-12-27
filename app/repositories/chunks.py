from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from app.core.config import settings
from app.db.models import Chunk


def search_chunks(db: Session, vector: list[float], top_k: int = 3):
    distance = Chunk.embedding.cosine_distance(vector)
    stmt = (
        select(Chunk.id, Chunk.content, distance)
        .where(distance <= settings.max_distance)  # similarity threshold
        .order_by(distance)
        .limit(top_k)
    )
    return db.execute(stmt).all()


def load_chunk_metadata(db: Session):
    return db.scalars(
        select(Chunk).options(defer(Chunk.embedding), defer(Chunk.content))
    ).all()
