from fastapi import FastAPI
from sqlalchemy import select

from routes import (
    accounts_router,
    profiles_router,
    movies_router
)

from contextlib import asynccontextmanager

from session_sqlite import sqlite_engine, AsyncSQLiteSessionLocal
from models.base import Base

import models.accounts


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create all tables
    async with sqlite_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Shutdown (optional cleanup)

    async with AsyncSQLiteSessionLocal() as session:
        for group_enum in models.accounts.UserGroupEnum:
            result = await session.execute(
                select(models.accounts.UserGroupModel).where(models.accounts.UserGroupModel.name == group_enum)
            )
            if not result.scalar_one_or_none():
                session.add(models.accounts.UserGroupModel(name=group_enum))
        await session.commit()

    yield
app = FastAPI(lifespan=lifespan)

app.include_router(accounts_router, prefix="/accounts", tags=["accounts"])
app.include_router(profiles_router, prefix="/profiles", tags=["profiles"])
app.include_router(movies_router, prefix="/movies", tags=["movies"])


@app.get("/")
async def read_root():
    return {"message": "Hello, World!"}
