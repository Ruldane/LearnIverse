"""The words of a web page are a document too, see ADR 0059."""

from alembic import op

revision = "0036"
down_revision = "0035"


def upgrade() -> None:
    # Letters that are not UTF-8, and the zero that PostgreSQL has no letter for, raise an error of their own.
    op.execute("""
        ALTER TABLE content.documents
            DROP CONSTRAINT real_kind,
            ADD CONSTRAINT real_kind CHECK (CASE kind
                WHEN 'image/jpeg' THEN substring(content FROM 1 FOR 3) = '\\xffd8ff'::bytea
                WHEN 'image/png' THEN substring(content FROM 1 FOR 8) = '\\x89504e470d0a1a0a'::bytea
                WHEN 'application/pdf' THEN substring(content FROM 1 FOR 5) = '%PDF-'::bytea
                WHEN 'text/plain' THEN octet_length(content) BETWEEN 1 AND 1000000
                    AND convert_from(content, 'UTF8') <> ''
                ELSE false END)
    """)
