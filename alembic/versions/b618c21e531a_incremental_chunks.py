"""Track document sources, positions and content hashes."""

from alembic import op
import sqlalchemy as sa

revision = "b618c21e531a"
down_revision = "60dcdd548e05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chunks", sa.Column("source", sa.Text()))
    op.add_column("chunks", sa.Column("chunk_index", sa.Integer()))
    op.add_column("chunks", sa.Column("content_hash", sa.Text()))
    # Keep old vectors searchable and reusable until the first full sync.
    op.execute("""
        UPDATE chunks SET source = 'legacy/' || id, chunk_index = 0,
            content_hash = encode(sha256(convert_to(content, 'UTF8')), 'hex')
    """)
    for name in ("source", "chunk_index", "content_hash"):
        op.alter_column("chunks", name, nullable=False)
    op.create_unique_constraint("uq_chunks_source_index", "chunks", ["source", "chunk_index"])


def downgrade() -> None:
    op.drop_constraint("uq_chunks_source_index", "chunks", type_="unique")
    for name in ("content_hash", "chunk_index", "source"):
        op.drop_column("chunks", name)
