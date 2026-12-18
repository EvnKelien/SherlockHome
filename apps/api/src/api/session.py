"""The dependency that yields an AsyncSession, shared by every route module."""

from collections.abc import AsyncGenerator
from typing import Annotated

from db import get_session_maker
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with get_session_maker()() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
