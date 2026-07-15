from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, exists
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from config.dependencies import get_accounts_email_notificator
from config.auth_dependencies import get_current_user, require_moderator
from models.movies import StarsMoviesModel, DirectorsMoviesModel, MoviesGenresModel
from notifications import EmailSenderInterface
from routes.helpers import validate_movie, apply_movie_filters
from schemas.movies import CommentRequestSchema, RatingRequestSchema, GenreOneResponseSchema
from security.http import get_token
from session_sqlite import get_sqlite_db as get_db
from models import (
    GenreModel,
    StarModel,
    DirectorModel,
    CertificationModel,
    MovieLikeModel,
    CommentLikeModel,
    MovieCommentModel,
    MovieFavoriteModel,
    MovieRatingModel,
    MovieModel, UserModel
)
from schemas import (
    GenreSchema,
    StarSchema,
    DirectorSchema,
    CertificationSchema,
    CommentSchema,
    MovieBaseSchema,
    MovieDetailSchema,
    MovieListItemSchema,
    MovieListResponseSchema,
    MovieCreateSchema,
    MovieUpdateSchema
)

router = APIRouter()


@router.get(
    "/",
    response_model=MovieListResponseSchema,
    summary="Get a paginated list of movies",
    description=(
            "<h3>This endpoint retrieves a paginated list of movies from the database. "
            "Clients can specify the `page` number and the number of items per page using `per_page`. "
            "Clients can filter movies by `release_year` or/and `imdb_rating`. "
            "Clients can search across title, star, and director using `search`. "
            "Clients can also sort movies by release year, imdb rating or price in ascending or descending order. "
            "The response includes details about the movies, total pages, and total items, "
            "along with links to the previous and next pages if applicable.</h3>"
    ),
    responses={
        404: {
            "description": "No movies found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movies found."}
                }
            },
        }
    }
)
async def get_movie_list(
        page: int = Query(1, ge=1, description="Page number (1-based index)"),
        per_page: int = Query(10, ge=1, le=20, description="Number of items per page"),
        release_year: int = Query(None, description="Release year"),
        imdb_rating: float = Query(None, description="IMDB rating"),
        sort_by: str = Query("release_year", description="Field to sort by: release_year, imdb_rating or price"),
        sort_order: str = Query("asc", description="Sort order: asc or desc"),
        search: str = Query(None, description="Search by name, star, or director"),
        db: AsyncSession = Depends(get_db),
) -> MovieListResponseSchema:
    """
    Fetch a paginated list of movies from the database (asynchronously).

    This function retrieves a paginated list of movies, allowing the client to specify
    the page number and the number of items per page. It calculates the total pages
    and provides links to the previous and next pages when applicable.

    :param page: The page number to retrieve (1-based index, must be >= 1).
    :type page: int
    :param per_page: The number of items to display per page (must be between 1 and 20).
    :type per_page: int
    :param release_year: Filter movies by release year.
    :param imdb_rating: Filter movies by imdb rating.
    :param sort_by: Field to sort by (release_year, imdb_rating or price).
    :param sort_order: Field to define a sort order (asc or desc).
    :param search: Field to define a search parameter (title, star, or director).
    :param db: The async SQLAlchemy database session (provided via dependency injection).
    :type db: AsyncSession

    :return: A response containing the paginated list of movies and metadata.
    :rtype: MovieListResponseSchema

    :raises HTTPException: Raises a 404 error if no movies are found for the requested page.
    """
    offset = (page - 1) * per_page

    valid_sort_orders = {"asc", "desc"}

    sort_field_map = {
        "release_year": MovieModel.year,
        "imdb_rating": MovieModel.imdb,
        "price": MovieModel.price
    }

    if sort_by not in sort_field_map:
        raise HTTPException(status_code=400, detail="Invalid sort_by value.")

    if sort_order.lower() not in valid_sort_orders:
        raise HTTPException(status_code=400, detail="Invalid sort_order value.")

    base_stmt = apply_movie_filters(
        select(MovieModel),
        release_year=release_year,
        imdb_rating=imdb_rating,
        search=search,
    )

    count_stmt = select(func.count()).select_from(base_stmt.subquery())

    result_count = await db.execute(count_stmt)
    total_items = result_count.scalar() or 0

    if not total_items:
        raise HTTPException(status_code=404, detail="No movies found.")

    sort_column = sort_field_map[sort_by]
    order_fn = sort_column.desc() if sort_order.lower() == "desc" else sort_column.asc()

    stmt = (
        base_stmt
        .options(
            joinedload(MovieModel.certification),
            selectinload(MovieModel.stars),
            selectinload(MovieModel.directors),
        )
    ).order_by(order_fn).offset(offset).limit(per_page)

    result_movies = await db.execute(stmt)
    movies = result_movies.scalars().all()

    if not movies:
        raise HTTPException(status_code=404, detail="No movies found.")

    movie_list = [MovieListItemSchema.model_validate(movie) for movie in movies]

    total_pages = (total_items + per_page - 1) // per_page

    response = MovieListResponseSchema(
        movies=movie_list,
        prev_page=f"/movies/?page={page - 1}&per_page={per_page}" if page > 1 else None,
        next_page=f"/movies/?page={page + 1}&per_page={per_page}" if page < total_pages else None,
        total_pages=total_pages,
        total_items=total_items,
    )
    return response


@router.get(
    "/favourites/",
    response_model=MovieListResponseSchema,
    summary="Get a paginated list of favourite movies",
    description=(
            "<h3>This endpoint retrieves a paginated list of favourite movies from the database. "
            "Clients can specify the `page` number and the number of items per page using `per_page`. "
            "Clients can filter movies by `release_year` or/and `imdb_rating`. "
            "Clients can search across title, star, and director using `search`. "
            "Clients can also sort movies by release year, imdb rating or price in ascending or descending order. "
            "The response includes details about the movies, total pages, and total items, "
            "along with links to the previous and next pages if applicable.</h3>"
    ),
    responses={
        404: {
            "description": "No movies found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movies found."}
                }
            },
        }
    }
)
async def get_favourites_movie_list(
        page: int = Query(1, ge=1, description="Page number (1-based index)"),
        per_page: int = Query(10, ge=1, le=20, description="Number of items per page"),
        release_year: int = Query(None, description="Release year"),
        imdb_rating: float = Query(None, description="IMDB rating"),
        sort_by: str = Query("release_year", description="Field to sort by: release_year, imdb_rating or price"),
        sort_order: str = Query("asc", description="Sort order: asc or desc"),
        search: str = Query(None, description="Search by name, star, or director"),
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
) -> MovieListResponseSchema:
    """
    Fetch a paginated list of favourite movies from the database (asynchronously).

    This function retrieves a paginated list of favourite movies, allowing the client to specify
    the page number and the number of items per page. It calculates the total pages
    and provides links to the previous and next pages when applicable.

    :param page: The page number to retrieve (1-based index, must be >= 1).
    :type page: int
    :param per_page: The number of items to display per page (must be between 1 and 20).
    :type per_page: int
    :param release_year: Filter movies by release year.
    :param imdb_rating: Filter movies by imdb rating.
    :param sort_by: Field to sort by (release_year, imdb_rating or price).
    :param sort_order: Field to define a sort order (asc or desc).
    :param search: Field to define a search parameter (title, star, or director).
    :param db: The async SQLAlchemy database session (provided via dependency injection).
    :type db: AsyncSession
    :param user: UserModel = Depends(get_current_user)

    :return: A response containing the paginated list of movies and metadata.
    :rtype: MovieListResponseSchema

    :raises HTTPException: Raises a 404 error if no movies are found for the requested page.
    """

    offset = (page - 1) * per_page

    valid_sort_orders = {"asc", "desc"}

    sort_field_map = {
        "release_year": MovieModel.year,
        "imdb_rating": MovieModel.imdb,
        "price": MovieModel.price
    }

    if sort_by not in sort_field_map:
        raise HTTPException(status_code=400, detail="Invalid sort_by value.")

    if sort_order.lower() not in valid_sort_orders:
        raise HTTPException(status_code=400, detail="Invalid sort_order value.")

    sort_column = sort_field_map[sort_by]
    order_fn = sort_column.desc() if sort_order.lower() == "desc" else sort_column.asc()

    base_stmt = (
        select(MovieModel)
        .join(MovieFavoriteModel, MovieFavoriteModel.movie_id == MovieModel.id)
        .where(MovieFavoriteModel.user_id == user.id)
    )

    base_stmt = apply_movie_filters(
        base_stmt,
        release_year=release_year,
        imdb_rating=imdb_rating,
        search=search,
    )

    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total_items = (await db.execute(count_stmt)).scalar() or 0

    if not total_items:
        raise HTTPException(status_code=404, detail="No movies found.")

    stmt = (
        base_stmt
        .options(
            joinedload(MovieModel.certification),
            selectinload(MovieModel.stars),
            selectinload(MovieModel.directors),
        )
        .order_by(order_fn)
        .offset(offset)
        .limit(per_page)
    )

    result_movies = await db.execute(stmt)
    movies = result_movies.scalars().all()

    if not movies:
        raise HTTPException(status_code=404, detail="No movies found.")

    movie_list = [MovieListItemSchema.model_validate(movie) for movie in movies]

    total_pages = (total_items + per_page - 1) // per_page

    response = MovieListResponseSchema(
        movies=movie_list,
        prev_page=f"/favourites/?page={page - 1}&per_page={per_page}" if page > 1 else None,
        next_page=f"/favourites/?page={page + 1}&per_page={per_page}" if page < total_pages else None,
        total_pages=total_pages,
        total_items=total_items,
    )
    return response


@router.get(
    "/genres/",
    response_model=List[GenreOneResponseSchema],
    summary="Get a list of genres",
    description=(
            "<h3>This endpoint retrieves a list of genres from the database "
            "with the count of movies in each genre.</h3>"
    ),
    responses={
        404: {
            "description": "No genres found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No genres found."}
                }
            },
        }
    }
)
async def get_genres(
        db: AsyncSession = Depends(get_db)
):
    """
    Fetch a list of genres from the database (asynchronously).

    This function retrieves a list of genres.
    It calculates the total count of movies in each genre.

    :param db: The async SQLAlchemy database session (provided via dependency injection).
    :type db: AsyncSession

    :return: A response containing the list of genres and count of movies.
    :rtype: List[GenreOneResponseSchema]

    :raises HTTPException: Raises a 404 error if no genres are found.
    """

    stmt = (
        select(
            GenreModel.id,
            GenreModel.name,
            func.count(MovieModel.id).label("movie_count")
        )
        .join(MoviesGenresModel, MoviesGenresModel.c.genre_id == GenreModel.id)
        .join(MovieModel, MovieModel.id == MoviesGenresModel.c.movie_id)
        .group_by(GenreModel.id)
        .order_by(GenreModel.name)
    )

    result = await db.execute(stmt)
    rows = result.all()

    if not rows:
        raise HTTPException(status_code=404, detail="No genres found.")

    genres = [
        GenreOneResponseSchema(
            name=row.name,
            count=row.movie_count
        )
        for row in rows
    ]

    return genres


@router.get(
    "/genres/{genre_id}/",
    response_model=List[MovieListItemSchema],
    summary="Get a list of movies of a specified genre",
    description=(
            "<h3>This endpoint retrieves a list of movies "
            "of a specified genre from the database.</h3>"
    ),
    responses={
        404: {
            "description": "No movies found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movies found."}
                }
            },
        }
    }
)
async def get_movies_by_genre(
        genre_id: int,
        db: AsyncSession = Depends(get_db),
):
    """
        Fetch a list of movies in a specified genre from the database (asynchronously).

        :param genre_id: The unique identifier of the genre to retrieve.
        :type genre_id: int
        :param db: The async SQLAlchemy database session (provided via dependency injection).
        :type db: AsyncSession

        :return: A response containing the list of movies in a specified genre.
        :rtype: List[MovieListItemSchema]

        :raises HTTPException: Raises a 404 error if no genre or no movies are found.
    """

    stmt = select(GenreModel).where(GenreModel.id == genre_id)
    result = await db.execute(stmt)
    genre = result.scalars().first()

    if not genre:
        raise HTTPException(status_code=404, detail="Genre not found.")

    stmt = (
        select(MovieModel)
        .join(MoviesGenresModel, MoviesGenresModel.c.movie_id == MovieModel.id)
        .where(MoviesGenresModel.c.genre_id == genre_id)
        .options(
            joinedload(MovieModel.certification),
            selectinload(MovieModel.stars),
            selectinload(MovieModel.directors))
        .order_by(MovieModel.name)
    )

    result = await db.execute(stmt)
    movies = result.scalars().all()

    if not movies:
        raise HTTPException(status_code=404, detail="No movies found for this genre.")

    return [MovieListItemSchema.model_validate(movie) for movie in movies]


@router.post(
    "/comments/{comment_id}/like/",
    summary="Like comment",
    description=(
            "<h3>This endpoint enables logged in user to like a comment.</h3>"
    ),
    responses={
        401: {
            "description": "Unauthorized - User not found or not active.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User not found or not active."
                    }
                }
            }
        },
        400: {
            "description": "Comment was already liked.",
            "content": {
                "application/json": {
                    "example": {"detail": "Comment was already liked."}
                }
            }
        },
        404: {
            "description": "No comment found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No comment found."}
                }
            }
        }
    }
)
async def like_comment(
        comment_id: int,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        email_sender: EmailSenderInterface = Depends(get_accounts_email_notificator)
):
    """
        Like a comment.

        :param comment_id: The unique identifier of the comment to retrieve.
        :type comment_id: int
        :param user: auth dependency to validate that user is authenticated and active
        :type user: UserModel
        :param db: The async SQLAlchemy database session (provided via dependency injection).
        :type db: AsyncSession
        :param email_sender: EmailSenderInterface = Depends(get_accounts_email_notificator)

        :return: A message that the comment was liked.
        :rtype: message

        :raises 401 HTTPException: Raises a 404 error if User not found or not active.
        :raises 404 HTTPException: Raises a 404 error if no comment was found.
        :raises 400 HTTPException: Raises a 400 error if comment was already liked.
        :raises 400 HTTPException: Raises a 400 error if input data was invalid.
    """
    stmt = (select(MovieCommentModel)
            .options(
        joinedload(MovieCommentModel.movie),
        joinedload(MovieCommentModel.user)
    )
            .where(MovieCommentModel.id == comment_id))

    result = await db.execute(stmt)
    existing_comment = result.scalars().first()

    if not existing_comment:
        raise HTTPException(
            status_code=404,
            detail="Comment with the given ID not found."
        )

    stmt = select(CommentLikeModel).where(
        CommentLikeModel.user_id == user.id,
        CommentLikeModel.comment_id == existing_comment.id
    )
    result = await db.execute(stmt)
    existing_like = result.scalars().first()

    if existing_like:
        raise HTTPException(
            status_code=400,
            detail="You have already liked this comment."
        )

    try:
        comment_like = CommentLikeModel(
            user_id=user.id,
            comment_id=existing_comment.id,
        )
        db.add(comment_like)
        await db.commit()
        await db.refresh(comment_like)
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    login_link = "http://127.0.0.1/accounts/login/"
    movie = existing_comment.movie

    await email_sender.send_comment_like_notification_email(
        email=str(existing_comment.user.email),
        comment_content=str(existing_comment.content),
        movie_name=str(movie.name),
        login_link=login_link
    )

    return {"detail": "Comment liked successfully."}


@router.post("/{movie_id}/favourites/")
async def add_favourite_movie(
        movie_id: int,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    movie = await validate_movie(movie_id, db)

    stmt = select(MovieFavoriteModel).where(
        MovieFavoriteModel.user_id == user.id,
        MovieFavoriteModel.movie_id == movie.id
    )
    result = await db.execute(stmt)
    existing_favourite = result.scalars().first()

    if existing_favourite:
        raise HTTPException(
            status_code=409,
            detail="Movie with the given ID has been already added to favourites."
        )
    else:
        try:
            favourite = MovieFavoriteModel(
                user_id=user.id,
                movie_id=movie.id,
            )
            db.add(favourite)
            await db.commit()
            await db.refresh(favourite)
        except IntegrityError as e:
            await db.rollback()
            raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    return {"detail": f"Movie {movie.name} has been added to favourites."}


@router.delete("/{movie_id}/favourites/")
async def remove_favourite_movie(
        movie_id: int,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    movie = await validate_movie(movie_id, db)

    stmt = select(MovieFavoriteModel).where(
        MovieFavoriteModel.user_id == user.id,
        MovieFavoriteModel.movie_id == movie.id
    )
    result = await db.execute(stmt)
    existing_favourite = result.scalars().first()

    if not existing_favourite:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID has been already removed from favourites."
        )
    else:
        try:
            await db.delete(existing_favourite)
            await db.commit()
        except IntegrityError as e:
            await db.rollback()
            raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    return {"detail": f"Movie {movie.name} has been removed from favourites."}


@router.post(
    "/",
    response_model=MovieDetailSchema,
    summary="Add a new movie",
    description=(
            "<h3>This endpoint allows clients to add a new movie to the database. "
            "It accepts details such as name, year, certification, genres, stars, directors, and "
            "other attributes. The associated certification, genres, stars, and directors "
            "will be created or linked automatically. "
            "Accessible only for moderators.</h3>"
    ),
    responses={
        201: {
            "description": "Movie created successfully.",
        },
        400: {
            "description": "Invalid input.",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid input data."}
                }
            },
        }
    },
    status_code=201
)
async def create_movie(
        movie_data: MovieCreateSchema,
        current_user: UserModel = Depends(require_moderator),
        db: AsyncSession = Depends(get_db)
) -> MovieDetailSchema:
    """
    Add a new movie to the database.

    This endpoint allows the creation of a new movie with details such as
    name, release date, genres, stars, and languages. It automatically
    handles linking or creating related entities.

    :param movie_data: The data required to create a new movie.
    :type movie_data: MovieCreateSchema
    :param db: The SQLAlchemy async database session (provided via dependency injection).
    :param current_user: UserModel = Depends(require_moderator)
    :type db: AsyncSession

    :return: The created movie with all details.
    :rtype: MovieDetailSchema

    :raises HTTPException:
        - 409 if a movie with the same name and date already exists.
        - 400 if input data is invalid (e.g., violating a constraint).
    """
    existing_stmt = select(MovieModel).where(
        (MovieModel.name == movie_data.name),
        (MovieModel.year == movie_data.year),
        (MovieModel.time == movie_data.time),
    )
    existing_result = await db.execute(existing_stmt)
    existing_movie = existing_result.scalars().first()

    if existing_movie:
        raise HTTPException(
            status_code=409,
            detail=(
                f"A movie with the name '{movie_data.name}', release year '{movie_data.year}' "
                f"and duration '{movie_data.time}' min already exists."
            )
        )

    try:
        certification_stmt = (select(CertificationModel)
                              .where(CertificationModel.name == movie_data.certification))
        certification_result = await db.execute(certification_stmt)
        certification = certification_result.scalars().first()
        if not certification:
            certification = CertificationModel(name=movie_data.certification)
            db.add(certification)
            await db.flush()

        genres = []
        for genre_name in movie_data.genres:
            genre_stmt = select(GenreModel).where(GenreModel.name == genre_name)
            genre_result = await db.execute(genre_stmt)
            genre = genre_result.scalars().first()

            if not genre:
                genre = GenreModel(name=genre_name)
                db.add(genre)
                await db.flush()
            genres.append(genre)

        stars = []
        for star_name in movie_data.stars:
            star_stmt = select(StarModel).where(StarModel.name == star_name)
            star_result = await db.execute(star_stmt)
            star = star_result.scalars().first()

            if not star:
                star = StarModel(name=star_name)
                db.add(star)
                await db.flush()
            stars.append(star)

        directors = []
        for director_name in movie_data.directors:
            director_stmt = select(DirectorModel).where(DirectorModel.name == director_name)
            director_result = await db.execute(director_stmt)
            director = director_result.scalars().first()

            if not director:
                director = DirectorModel(name=director_name)
                db.add(director)
                await db.flush()
            directors.append(director)

        movie = MovieModel(
            name=movie_data.name,
            year=movie_data.year,
            time=movie_data.time,
            imdb=movie_data.imdb,
            certification=certification,
            votes=movie_data.votes,
            price=movie_data.price,
            description=movie_data.description,
            meta_score=movie_data.meta_score,
            gross=movie_data.gross,
            genres=genres,
            stars=stars,
            directors=directors,
        )
        db.add(movie)
        await db.commit()
        await db.refresh(movie, ["certification", "genres", "stars", "directors", "movie_likes", "ratings", "comments"])

        movie.likes = 0
        movie.dislikes = 0
        movie.rating = 0.0

        return MovieDetailSchema.model_validate(movie)

    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")


@router.get(
    "/{movie_id}/",
    response_model=MovieDetailSchema,
    summary="Get movie details by ID",
    description=(
            "<h3>Fetch detailed information about a specific movie by its unique ID. "
            "This endpoint retrieves all available details for the movie."
            "If the movie with the given ID is not found, a 404 error will be returned.</h3>"
    ),
    responses={
        404: {
            "description": "Movie not found.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie with the given ID was not found."}
                }
            },
        }
    }
)
async def get_movie_by_id(
        movie_id: int,
        db: AsyncSession = Depends(get_db),
) -> MovieDetailSchema:
    """
    Retrieve detailed information about a specific movie by its ID.

    This function fetches detailed information about a movie identified by its unique ID.
    If the movie does not exist, a 404 error is returned.

    :param movie_id: The unique identifier of the movie to retrieve.
    :type movie_id: int
    :param db: The SQLAlchemy database session (provided via dependency injection).
    :type db: AsyncSession

    :return: The details of the requested movie.
    :rtype: MovieDetailResponseSchema

    :raises HTTPException: Raises a 404 error if the movie with the given ID is not found.
    """
    stmt = (
        select(MovieModel)
        .options(
            joinedload(MovieModel.certification),
            selectinload(MovieModel.genres),
            selectinload(MovieModel.stars),
            selectinload(MovieModel.directors),
            selectinload(MovieModel.movie_likes),
            selectinload(MovieModel.ratings),
            selectinload(MovieModel.comments)
            .selectinload(MovieCommentModel.replies),
            selectinload(MovieModel.comments)
            .selectinload(MovieCommentModel.comment_likes)
        )
        .where(MovieModel.id == movie_id)
    )

    result = await db.execute(stmt)
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID was not found."
        )

    movie.likes = sum(1 for like in movie.movie_likes if like.is_like)
    movie.dislikes = sum(1 for like in movie.movie_likes if not like.is_like)
    movie.rating = sum(r.rating for r in movie.ratings) / len(movie.ratings) if movie.ratings else 0.0

    return MovieDetailSchema.model_validate(movie)


@router.delete(
    "/{movie_id}/",
    summary="Delete a movie by ID",
    description=(
            "<h3>Delete a specific movie from the database by its unique ID.</h3>"
            "<p>If the movie exists, it will be deleted. If it does not exist, "
            "a 404 error will be returned. "
            "Accessible only for moderators.</p>"
    ),
    responses={
        204: {
            "description": "Movie deleted successfully."
        },
        404: {
            "description": "Movie not found.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie with the given ID was not found."}
                }
            },
        },
    },
    status_code=204
)
async def delete_movie(
        movie_id: int,
        current_user: UserModel = Depends(require_moderator),
        db: AsyncSession = Depends(get_db),
):
    """
    Delete a specific movie by its ID.

    This function deletes a movie identified by its unique ID.
    If the movie does not exist, a 404 error is raised.

    :param movie_id: The unique identifier of the movie to delete.
    :type movie_id: int
    :param db: The SQLAlchemy database session (provided via dependency injection).
    :current_user: UserModel = Depends(require_moderator)
    :type db: AsyncSession

    :raises HTTPException: Raises a 404 error if the movie with the given ID is not found.

    :return: A response indicating the successful deletion of the movie.
    :rtype: None
    """
    stmt = select(MovieModel).where(MovieModel.id == movie_id)
    result = await db.execute(stmt)
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID was not found."
        )

    await db.delete(movie)
    await db.commit()

    return {"detail": "Movie deleted successfully."}


@router.patch(
    "/{movie_id}/",
    summary="Update a movie by ID",
    description=(
            "<h3>Update details of a specific movie by its unique ID.</h3>"
            "<p>This endpoint updates the details of an existing movie. If the movie with "
            "the given ID does not exist, a 404 error is returned. "
            "Accessible only for moderators.</p>"
    ),
    responses={
        200: {
            "description": "Movie updated successfully.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie updated successfully."}
                }
            },
        },
        404: {
            "description": "Movie not found.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie with the given ID was not found."}
                }
            },
        },
    }
)
async def update_movie(
        movie_id: int,
        movie_data: MovieUpdateSchema,
        current_user: UserModel = Depends(require_moderator),
        db: AsyncSession = Depends(get_db),
):
    """
    Update a specific movie by its ID.

    This function updates a movie identified by its unique ID.
    If the movie does not exist, a 404 error is raised.

    :param movie_id: The unique identifier of the movie to update.
    :type movie_id: int
    :param movie_data: The updated data for the movie.
    :type movie_data: MovieUpdateSchema
    :current_user: UserModel = Depends(require_moderator)
    :param db: The SQLAlchemy database session (provided via dependency injection).
    :type db: AsyncSession

    :raises HTTPException: Raises a 404 error if the movie with the given ID is not found.

    :return: A response indicating the successful update of the movie.
    :rtype: None
    """
    stmt = select(MovieModel).where(MovieModel.id == movie_id)
    result = await db.execute(stmt)
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID was not found."
        )

    for field, value in movie_data.model_dump(exclude_unset=True).items():
        setattr(movie, field, value)

    try:
        await db.commit()
        await db.refresh(movie)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid input data.")

    return {"detail": "Movie updated successfully."}


@router.post(
    "/{movie_id}/like/",
    summary="Like movie",
    description=(
            "<h3>This endpoint enables logged in user to like a movie.</h3>"
    ),
    responses={
        401: {
            "description": "Unauthorized - User not found or not active.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User not found or not active."
                    }
                }
            }
        },
        400: {
            "description": "Movie was already liked.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie was already liked."}
                }
            }
        },
        404: {
            "description": "No movie found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movie found."}
                }
            }
        }
    }
)
async def like_movie(
        movie_id: int,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    """
        Like a movie.

        :param movie_id: The unique identifier of the movie to retrieve.
        :type movie_id: int
        :param user: auth dependency to validate that user is authenticated and active
        :type user: UserModel
        :param db: The async SQLAlchemy database session (provided via dependency injection).
        :type db: AsyncSession

        :return: A message that the movie was liked.
        :rtype: message

        :raises 401 HTTPException: Raises a 404 error if User not found or not active.
        :raises 404 HTTPException: Raises a 404 error if no movie was found.
        :raises 400 HTTPException: Raises a 400 error if movie was already liked.
    """
    movie = await validate_movie(movie_id, db)

    stmt = select(MovieLikeModel).where(
        MovieLikeModel.user_id == user.id,
        MovieLikeModel.movie_id == movie.id
    )
    result = await db.execute(stmt)
    existing_like = result.scalars().first()

    if existing_like:
        raise HTTPException(
            status_code=404,
            detail="Movie with the given ID was already liked."
        )
    else:
        try:
            like = MovieLikeModel(
                user_id=user.id,
                movie_id=movie.id,
                is_like=True
            )
            db.add(like)
            await db.commit()
            await db.refresh(like)
        except IntegrityError as e:
            await db.rollback()
            raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    return {"detail": f"Movie {movie.name} liked successfully."}


@router.delete(
    "/{movie_id}/like/",
    summary="Dislike movie",
    description=(
            "<h3>This endpoint enables logged in user to dislike a movie.</h3>"
    ),
    responses={
        401: {
            "description": "Unauthorized - User not found or not active.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User not found or not active."
                    }
                }
            }
        },
        400: {
            "description": "Movie was already disliked.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie was already liked."}
                }
            }
        },
        404: {
            "description": "No movie found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movie found."}
                }
            }
        }
    }
)
async def dislike_movie(
        movie_id: int,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    """
        Disike a movie.

        :param movie_id: The unique identifier of the movie to retrieve.
        :type movie_id: int
        :param user: auth dependency to validate that user is authenticated and active
        :type user: UserModel
        :param db: The async SQLAlchemy database session (provided via dependency injection).
        :type db: AsyncSession

        :return: A message that the movie was disliked.
        :rtype: message

        :raises 401 HTTPException: Raises a 404 error if User not found or not active.
        :raises 404 HTTPException: Raises a 404 error if no movie was found.
        :raises 400 HTTPException: Raises a 400 error if movie was already disliked.
    """
    movie = await validate_movie(movie_id, db)

    try:
        stmt = select(MovieLikeModel).where(
            MovieLikeModel.user_id == user.id,
            MovieLikeModel.movie_id == movie.id
        )
        result = await db.execute(stmt)
        like = result.scalars().first()

        if like:
            like.is_like = False
        else:
            like = MovieLikeModel(
                user_id=user.id,
                movie_id=movie.id,
                is_like=False
            )
            db.add(like)
            await db.commit()
            await db.refresh(like)
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    return {"detail": f"Movie {movie.name} disliked successfully."}


@router.post(
    "/{movie_id}/comment/",
    summary="Comment movie",
    description=(
            "<h3>This endpoint enables logged in user to comment a movie.</h3>"
    ),
    responses={
        401: {
            "description": "Unauthorized - User not found or not active.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User not found or not active."
                    }
                }
            }
        },
        400: {
            "description": "Movie was already commented.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie was already commented."}
                }
            }
        },
        404: {
            "description": "No movie found.",
            "content": {
                "application/json": {
                    "example": {"detail": "No movie found."}
                }
            }
        }
    }
)
async def comment_movie(
        movie_id: int,
        comment: CommentRequestSchema,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        email_sender: EmailSenderInterface = Depends(get_accounts_email_notificator)
):
    """
        Comment a movie.

        :param movie_id: The unique identifier of the movie to retrieve.
        :type movie_id: int
        :param comment: comment data
        :type comment: CommentRequestSchema
        :param user: auth dependency to validate that user is authenticated and active
        :type user: UserModel
        :param db: The async SQLAlchemy database session (provided via dependency injection).
        :type db: AsyncSession
        :email_sender: EmailSenderInterface = Depends(get_accounts_email_notificator)

        :return: A message that the movie was commented.
        :rtype: message

        :raises 401 HTTPException: Raises a 404 error if User not found or not active.
        :raises 404 HTTPException: Raises a 404 error if no movie was found.
        :raises 400 HTTPException: Raises a 400 error if provided data is invalid.
    """
    movie = await validate_movie(movie_id, db)

    existing_parent = None
    if comment.parent_id:
        stmt = select(MovieCommentModel).where(
            MovieCommentModel.id == comment.parent_id
        )
        result = await db.execute(stmt)
        existing_parent = result.scalars().first()

        if not existing_parent:
            raise HTTPException(
                status_code=404,
                detail="Parent comment not found."
            )

        if existing_parent.movie_id != movie.id:
            raise HTTPException(
                status_code=400,
                detail="Parent comment belongs to a different movie."
            )

    try:
        new_comment = MovieCommentModel(
            user_id=user.id,
            movie_id=movie.id,
            content=comment.content,
            parent_id=comment.parent_id
        )
        db.add(new_comment)
        await db.commit()
        await db.refresh(new_comment)
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    if existing_parent:
        login_link = "http://127.0.0.1/accounts/login/"

        await email_sender.send_comment_reply_notification_email(
            email=str(existing_parent.user.email),
            comment_content=str(existing_parent.content),
            reply_content=str(new_comment.content),
            movie_name=str(movie.name),
            login_link=login_link
        )

    return {"detail": "New comment added successfully."}


@router.post("/{movie_id}/rate/")
async def rate_movie(
        movie_id: int,
        rating: RatingRequestSchema,
        user: UserModel = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
):
    movie = await validate_movie(movie_id, db)

    stmt = select(MovieRatingModel).where(
        MovieRatingModel.user_id == user.id,
        MovieFavoriteModel.movie_id == movie.id
    )
    result = await db.execute(stmt)
    existing_rating = result.scalars().first()

    if existing_rating:
        raise HTTPException(
            status_code=409,
            detail="You have already rated this movie."
        )

    try:
        new_rating = MovieRatingModel(
            user_id=user.id,
            movie_id=movie_id,
            rating=rating.rating,
        )
        db.add(new_rating)
        await db.commit()
        await db.refresh(new_rating)
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    return {"detail": "Rating added successfully."}
