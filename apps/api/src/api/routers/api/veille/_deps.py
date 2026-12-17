"""Shared plumbing for the veille API routers."""

from collections.abc import AsyncGenerator
from typing import Annotated

from db.engine import get_session_maker
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession


async def session() -> AsyncGenerator[AsyncSession]:
    async with get_session_maker()() as db_session:
        yield db_session


SessionDep = Annotated[AsyncSession, Depends(session)]
