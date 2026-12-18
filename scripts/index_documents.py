from hashlib import sha256
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingTaskType, embed
from app.config import BASE_DIR
from app.db.models import Chunk
from app.db.session import SessionLocal
from app.repositories.chunks import load_chunk_metadata


def sync_chunks(db: Session, directory: Path) -> tuple[int, int, int]:
    """Synchronize the complete Markdown collection inside one transaction."""
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext('chunks.index'))"))
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    existing = {(row.source, row.chunk_index): row for row in load_chunk_metadata(db)}
    by_hash = {row.content_hash: row.id for row in existing.values()}
    changes = []
    missing = {}
    paths = sorted(path for path in directory.iterdir() if path.suffix == ".md")
    for path in paths:
        chunks = splitter.split_text(path.read_text(encoding="utf-8"))
        for index, content in enumerate(chunks):
            digest = sha256(content.encode("utf-8")).hexdigest()
            row = existing.pop((path.name, index), None)
            if row is not None and row.content_hash == digest:
                continue
            if row is None:
                row = Chunk(source=path.name, chunk_index=index)
            changes.append((row, content, digest))
            if digest not in by_hash:
                missing[digest] = content

    # Fetch reused vectors before overwriting or deleting their original rows.
    reused = {by_hash[digest] for _, _, digest in changes if digest in by_hash}
    vectors = {}
    if reused:
        vectors.update(
            db.execute(
                select(Chunk.content_hash, Chunk.embedding).where(Chunk.id.in_(reused))
            ).all()
        )
    if missing:
        generated = embed(list(missing.values()), EmbeddingTaskType.RETRIEVAL_DOCUMENT)
        vectors.update(zip(missing, generated, strict=True))

    for row, content, digest in changes:
        row.content = content
        row.content_hash = digest
        row.embedding = vectors[digest]
        db.add(row)
    for row in existing.values():
        db.delete(row)
    db.flush()
    return len(changes), len(existing), len(missing)


def main() -> None:
    with SessionLocal.begin() as db:
        # Keep the standalone CLI usable on a fresh PostgreSQL database.
        db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Chunk.__table__.create(db.connection(), checkfirst=True)
        changed, deleted, generated = sync_chunks(db, BASE_DIR / "data" / "docs")
    print(
        f"Добавлено или обновлено фрагментов: {changed}, удалено: {deleted}, "
        f"новых векторов: {generated}"
    )


if __name__ == "__main__":
    main()
