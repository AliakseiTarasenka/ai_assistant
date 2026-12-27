from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import select, text

from app.db.models import Chunk
from app.db.session import SessionLocal
from scripts.index_documents import sync_chunks


class IndexTests(TestCase):
    @patch("scripts.index_documents.embed_documents")
    def test_incremental_sync(self, embed):
        embed.side_effect = lambda texts: [[float(len(t))] * 768 for t in texts]
        with TemporaryDirectory() as folder, SessionLocal() as db:
            db.execute(text("""
                CREATE TEMPORARY TABLE chunks (
                    id serial PRIMARY KEY, source text NOT NULL, chunk_index int NOT NULL,
                    content text NOT NULL, content_hash text NOT NULL,
                    embedding vector(768) NOT NULL, UNIQUE(source, chunk_index)
                ) ON COMMIT DROP
            """))
            directory = Path(folder)
            path = directory / "a.md"
            first, second = "a" * 800, "b" * 700
            path.write_text(first + "\n\n" + second)
            self.assertEqual(sync_chunks(db, directory), (2, 0, 2))
            embed.reset_mock()
            self.assertEqual(sync_chunks(db, directory), (0, 0, 0))
            path.write_text(second + "\n\n" + first)
            self.assertEqual(sync_chunks(db, directory), (2, 0, 0))
            embed.assert_not_called()
            self.assertEqual(
                db.scalar(select(Chunk.embedding).where(Chunk.chunk_index == 0))[0], 700
            )
            path.write_text("changed")
            (directory / "copy.md").write_text("changed")
            self.assertEqual(sync_chunks(db, directory), (2, 1, 1))
            self.assertEqual(embed.call_args.args[0], ["changed"])
            path.unlink()
            self.assertEqual(sync_chunks(db, directory), (0, 1, 0))
            self.assertEqual(db.scalars(select(Chunk.source)).all(), ["copy.md"])
