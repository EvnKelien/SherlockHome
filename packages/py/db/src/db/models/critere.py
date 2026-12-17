"""A buyer criterion, as a key/value pair the dashboard edits and the synthesis reads."""

from sqlmodel import Field, SQLModel


class Critere(SQLModel, table=True):
    __tablename__ = "critere"

    id: int | None = Field(default=None, primary_key=True)
    cle: str = Field(unique=True, index=True)
    valeur: str
