from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import or_, exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from session_sqlite import get_sqlite_db as get_db

from models import (
    MovieModel,
    StarModel,
    DirectorModel,
    StarsMoviesModel,
    DirectorsMoviesModel,
)


async def validate_movie(
        movie_id: int,
        db: AsyncSession,
) -> Any:
    stmt = select(MovieModel).where(MovieModel.id == movie_id)
    result = await db.execute(stmt)
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID was not found."
        )
    return movie


def apply_movie_filters(
        stmt,
        release_year: int | None = None,
        imdb_rating: float | None = None,
        search: str | None = None,
):
    """
    Apply common movie filters to a SQLAlchemy statement.
    Works for MovieModel queries and joined queries (e.g., favourites).
    """

    if release_year:
        stmt = stmt.where(MovieModel.year == release_year)

    if imdb_rating:
        stmt = stmt.where(MovieModel.imdb == imdb_rating)

    if search:
        pattern = f"%{search}%"

        star_match = exists(
            select(StarModel.id)
            .join(StarsMoviesModel, StarModel.id == StarsMoviesModel.c.star_id)
            .where(StarsMoviesModel.c.movie_id == MovieModel.id)
            .where(StarModel.name.ilike(pattern))
        )

        director_match = exists(
            select(DirectorModel.id)
            .join(DirectorsMoviesModel, DirectorModel.id == DirectorsMoviesModel.c.director_id)
            .where(DirectorsMoviesModel.c.movie_id == MovieModel.id)
            .where(DirectorModel.name.ilike(pattern))
        )

        stmt = stmt.where(
            or_(
                MovieModel.name.ilike(pattern),
                MovieModel.description.ilike(pattern),
                star_match,
                director_match,
            )
        )

    return stmt
