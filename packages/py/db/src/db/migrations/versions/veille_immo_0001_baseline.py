"""Veille immobilière: baseline tables.

Revision ID: veille_immo_0001
Revises:
Create Date: 2025-12-17

"""
from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "veille_immo_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = "veille_immo"
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "zone",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nom", sqlmodel.sql.sqltypes.AutoString(), nullable=False, unique=True),
        sa.Column("type_zone", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("code_insee", sqlmodel.sql.sqltypes.AutoString(), nullable=True, index=True),
        sa.Column("adresse", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lon", sa.Float(), nullable=True),
        sa.Column("rayon_km", sa.Float(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "critere",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cle", sqlmodel.sql.sqltypes.AutoString(), nullable=False, unique=True, index=True),
        sa.Column("valeur", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    )
    op.create_table(
        "annonce",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fingerprint", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("source", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("id_source", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("titre", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("type_bien", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("surface_m2", sa.Float(), nullable=True),
        sa.Column("terrain_m2", sa.Float(), nullable=True),
        sa.Column("nb_pieces", sa.Integer(), nullable=True),
        sa.Column("dpe", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("prix_eur", sa.Float(), nullable=False),
        sa.Column("prix_m2", sa.Float(), nullable=True),
        sa.Column("rue", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("code_insee", sqlmodel.sql.sqltypes.AutoString(), nullable=True, index=True),
        sa.Column("ville", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lon", sa.Float(), nullable=True),
        sa.Column("url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("statut", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("premiere_observation", sa.DateTime(), nullable=False),
        sa.Column("derniere_observation", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "historique_prix",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fingerprint", sqlmodel.sql.sqltypes.AutoString(), nullable=False, index=True),
        sa.Column("source", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("prix_eur", sa.Float(), nullable=False),
        sa.Column("variation_eur", sa.Float(), nullable=True),
        sa.Column("variation_pct", sa.Float(), nullable=True),
        sa.Column("date_observation", sa.DateTime(), nullable=False, index=True),
    )
    op.create_table(
        "vente_dvf",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("id_mutation", sqlmodel.sql.sqltypes.AutoString(), nullable=True, index=True),
        sa.Column("date_mutation", sa.Date(), nullable=False, index=True),
        sa.Column("type_bien", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("surface_batie_m2", sa.Float(), nullable=True),
        sa.Column("surface_terrain_m2", sa.Float(), nullable=True),
        sa.Column("nb_pieces", sa.Integer(), nullable=True),
        sa.Column("prix_eur", sa.Float(), nullable=False),
        sa.Column("prix_m2", sa.Float(), nullable=True),
        sa.Column("rue", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("code_insee", sqlmodel.sql.sqltypes.AutoString(), nullable=True, index=True),
        sa.Column("ville", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lon", sa.Float(), nullable=True),
    )
    op.create_table(
        "indicateur_marche",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("zone_id", sa.Integer(), nullable=False, index=True),
        sa.Column("date_snapshot", sa.Date(), nullable=False, index=True),
        sa.Column("nb_offres_actives", sa.Integer(), nullable=False),
        sa.Column("nb_nouveautes", sa.Integer(), nullable=False),
        sa.Column("nb_baisses_prix_7j", sa.Integer(), nullable=False),
        sa.Column("nb_sorties_7j", sa.Integer(), nullable=False),
        sa.Column("prix_m2_median_annonces", sa.Float(), nullable=True),
        sa.Column("prix_m2_median_dvf", sa.Float(), nullable=True),
        sa.Column("nb_ventes_dvf_12m", sa.Integer(), nullable=False),
        sa.Column("taux_15_ans", sa.Float(), nullable=True),
        sa.Column("taux_20_ans", sa.Float(), nullable=True),
        sa.Column("taux_25_ans", sa.Float(), nullable=True),
    )
    op.create_table(
        "synthese_journaliere",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date_synthese", sa.Date(), nullable=False, unique=True),
        sa.Column("resume_md", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("donnees_json", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("nb_nouveautes", sa.Integer(), nullable=False),
        sa.Column("nb_baisses_prix", sa.Integer(), nullable=False),
        sa.Column("sources_ok", sa.Integer(), nullable=False),
        sa.Column("sources_total", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("synthese_journaliere")
    op.drop_table("indicateur_marche")
    op.drop_table("vente_dvf")
    op.drop_table("historique_prix")
    op.drop_table("annonce")
    op.drop_table("critere")
    op.drop_table("zone")
