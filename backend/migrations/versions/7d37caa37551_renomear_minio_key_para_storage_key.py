"""renomear minio_key para storage_key

Revision ID: 7d37caa37551
Revises: a3c051964f61
Create Date: 2026-12-01 02:41:04.455451

"""
from alembic import op
import sqlalchemy as sa


revision = '7d37caa37551'
down_revision = 'a3c051964f61'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename de verdade (não add+drop) — preserva dados caso a tabela já tenha linhas.
    op.alter_column('documentos', 'minio_key', new_column_name='storage_key')


def downgrade() -> None:
    op.alter_column('documentos', 'storage_key', new_column_name='minio_key')
