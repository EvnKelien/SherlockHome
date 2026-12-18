"""The veille's tables: zone, critere, source, annonce, historique_prix, vente_dvf,
taux_pret and collecte_run.

Revision ID: a3f6c9d21b74
Revises:
Create Date: 2026-12-18

"""
from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "a3f6c9d21b74"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "zone",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("type_zone", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("code_insee", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("adresse", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("rayon_m", sa.Integer(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "critere",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("type_bien", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("prix_max_eur", sa.Integer(), nullable=False),
        sa.Column("surface_min_m2", sa.Double(), nullable=False),
        sa.Column("terrain_min_m2", sa.Double(), nullable=True),
        sa.Column("neuf_autorise", sa.Boolean(), nullable=False),
        sa.Column("date_modification", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "source",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("scraper", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("url_recherche", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("dernier_etat", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("dernier_message", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("derniere_collecte", sa.DateTime(), nullable=True),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "annonce",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("reference_externe", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("url", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("titre", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("commune", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("type_bien", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("prix_eur", sa.Integer(), nullable=True),
        sa.Column("surface_m2", sa.Double(), nullable=True),
        sa.Column("terrain_m2", sa.Double(), nullable=True),
        sa.Column("nb_pieces", sa.Integer(), nullable=True),
        sa.Column("neuf", sa.Boolean(), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("precision_geo", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("premiere_vue", sa.Date(), nullable=False),
        sa.Column("dernier_vue", sa.Date(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["source.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "reference_externe"),
    )
    op.create_index(op.f("ix_annonce_source_id"), "annonce", ["source_id"])
    op.create_index(op.f("ix_annonce_reference_externe"), "annonce", ["reference_externe"])
    op.create_table(
        "historique_prix",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("annonce_id", sa.Integer(), nullable=False),
        sa.Column("date_observation", sa.Date(), nullable=False),
        sa.Column("prix_eur", sa.Integer(), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["annonce_id"], ["annonce.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("annonce_id", "date_observation"),
    )
    op.create_index(op.f("ix_historique_prix_annonce_id"), "historique_prix", ["annonce_id"])
    op.create_index(op.f("ix_historique_prix_date_observation"), "historique_prix", ["date_observation"])
    op.create_table(
        "vente_dvf",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("id_mutation", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("source_dvf", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("date_mutation", sa.Date(), nullable=False),
        sa.Column("commune", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("code_insee", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("adresse", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("type_bien", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("surface_m2", sa.Double(), nullable=True),
        sa.Column("prix_eur", sa.Integer(), nullable=True),
        sa.Column("prix_m2", sa.Double(), nullable=True),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_dvf", "id_mutation"),
    )
    op.create_index(op.f("ix_vente_dvf_id_mutation"), "vente_dvf", ["id_mutation"])
    op.create_index(op.f("ix_vente_dvf_date_mutation"), "vente_dvf", ["date_mutation"])
    op.create_index(op.f("ix_vente_dvf_commune"), "vente_dvf", ["commune"])
    op.create_index(op.f("ix_vente_dvf_code_insee"), "vente_dvf", ["code_insee"])
    op.create_table(
        "taux_pret",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date_observation", sa.Date(), nullable=False),
        sa.Column("taux_15_ans", sa.Double(), nullable=True),
        sa.Column("taux_20_ans", sa.Double(), nullable=True),
        sa.Column("taux_25_ans", sa.Double(), nullable=True),
        sa.Column("source", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date_observation"),
    )
    op.create_index(op.f("ix_taux_pret_date_observation"), "taux_pret", ["date_observation"])
    op.create_table(
        "collecte_run",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("statut", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("nb_annonces_vues", sa.Integer(), nullable=False),
        sa.Column("nb_annonces_nouvelles", sa.Integer(), nullable=False),
        sa.Column("nb_annonces_filtrees", sa.Integer(), nullable=False),
        sa.Column("details_sources", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("resume", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("collecte_run")
    op.drop_index(op.f("ix_taux_pret_date_observation"), table_name="taux_pret")
    op.drop_table("taux_pret")
    op.drop_index(op.f("ix_vente_dvf_code_insee"), table_name="vente_dvf")
    op.drop_index(op.f("ix_vente_dvf_commune"), table_name="vente_dvf")
    op.drop_index(op.f("ix_vente_dvf_date_mutation"), table_name="vente_dvf")
    op.drop_index(op.f("ix_vente_dvf_id_mutation"), table_name="vente_dvf")
    op.drop_table("vente_dvf")
    op.drop_index(op.f("ix_historique_prix_date_observation"), table_name="historique_prix")
    op.drop_index(op.f("ix_historique_prix_annonce_id"), table_name="historique_prix")
    op.drop_table("historique_prix")
    op.drop_index(op.f("ix_annonce_reference_externe"), table_name="annonce")
    op.drop_index(op.f("ix_annonce_source_id"), table_name="annonce")
    op.drop_table("annonce")
    op.drop_table("source")
    op.drop_table("critere")
    op.drop_table("zone")
