"""Veille immobilière: per-source collection outcome table.

Revision ID: veille_immo_0002
Revises: veille_immo_0001
Create Date: 2026-12-18

"""
from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "veille_immo_0002"
down_revision: str | Sequence[str] | None = "veille_immo_0001"
branch_labels: str | Sequence[str] | None = "veille_immo"
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "etat_source",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date_collecte", sa.Date(), nullable=False, index=True),
        sa.Column("source", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("nb_annonces", sa.Integer(), nullable=False),
        sa.Column("erreur", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("etat_source")
