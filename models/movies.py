import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String,
    Float,
    Text,
    DECIMAL,
    UniqueConstraint,
    ForeignKey,
    Table,
    Column,
    CheckConstraint
)
from sqlalchemy.orm import mapped_column, Mapped, relationship
from sqlalchemy import DateTime, func
from models.base import Base


MoviesGenresModel = Table(
    "movie_genres",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True, nullable=False),
    Column(
        "genre_id",
        ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True, nullable=False),
)

StarsMoviesModel = Table(
    "movie_stars",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True, nullable=False),
    Column(
        "star_id",
        ForeignKey("stars.id", ondelete="CASCADE"), primary_key=True, nullable=False),
)

DirectorsMoviesModel = Table(
    "movie_directors",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True, nullable=False),
    Column(
        "director_id",
        ForeignKey("directors.id", ondelete="CASCADE"), primary_key=True, nullable=False),
)


class GenreModel(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=MoviesGenresModel,
        back_populates="genres"
    )

    def __repr__(self):
        return f"<Genre(name='{self.name}')>"


class StarModel(Base):
    __tablename__ = "stars"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=StarsMoviesModel,
        back_populates="stars"
    )

    def __repr__(self):
        return f"<Star(name='{self.name}')>"


class DirectorModel(Base):
    __tablename__ = "directors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=DirectorsMoviesModel,
        back_populates="directors"
    )

    def __repr__(self):
        return f"<Director(name='{self.name}')>"


class CertificationModel(Base):
    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        back_populates="certification"
    )

    def __repr__(self):
        return f"<Certification(name='{self.name}')>"


class MovieLikeModel(Base):
    __tablename__ = "movie_likes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped["UserModel"] = relationship(back_populates="movie_likes")

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    movie: Mapped["MovieModel"] = relationship(back_populates="movie_likes")

    is_like: Mapped[bool]  # True = like, False = dislike

    __table_args__ = (
        UniqueConstraint("user_id", "movie_id"),  # one vote per user per movie
    )


class CommentLikeModel(Base):
    __tablename__ = "comment_likes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    user: Mapped["UserModel"] = relationship(back_populates="comment_likes")

    comment_id: Mapped[int] = mapped_column(ForeignKey("movie_comments.id"), primary_key=True)
    comment: Mapped["MovieCommentModel"] = relationship(back_populates="comment_likes")


class MovieCommentModel(Base):
    __tablename__ = "movie_comments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped["UserModel"] = relationship(back_populates="comments")

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    movie: Mapped["MovieModel"] = relationship(back_populates="comments")

    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("movie_comments.id"), nullable=True)  # for replies
    parent: Mapped[Optional["MovieCommentModel"]] = relationship(
        back_populates="replies",
        remote_side="MovieCommentModel.id"
    )
    replies: Mapped[list["MovieCommentModel"]] = relationship(
        back_populates="parent",
        foreign_keys=[parent_id]
    )
    comment_likes: Mapped[list["CommentLikeModel"]] = relationship(back_populates="comment")


class MovieFavoriteModel(Base):
    __tablename__ = "movie_favorites"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    user: Mapped["UserModel"] = relationship(back_populates="favorites")

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"), primary_key=True)
    movie: Mapped["MovieModel"] = relationship(back_populates="favorites")


class MovieRatingModel(Base):
    __tablename__ = "movie_ratings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped["UserModel"] = relationship(back_populates="ratings")

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    movie: Mapped["MovieModel"] = relationship(back_populates="ratings")

    rating: Mapped[int] = mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "movie_id"),  # one vote per user per movie
        CheckConstraint("rating >= 1 AND rating <= 10", name="rating_range")
    )


class MovieModel(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    year: Mapped[int] = mapped_column(nullable=False)
    time: Mapped[int] = mapped_column(nullable=False)
    imdb: Mapped[float] = mapped_column(Float, nullable=False)
    votes: Mapped[int] = mapped_column(nullable=False)
    meta_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gross: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[float] = mapped_column(DECIMAL(10, 2), nullable=False)

    certification_id: Mapped[int] = mapped_column(ForeignKey("certifications.id"), nullable=False)
    certification: Mapped["CertificationModel"] = relationship(
        "CertificationModel",
        back_populates="movies"
    )

    genres: Mapped[list["GenreModel"]] = relationship(
        "GenreModel",
        secondary=MoviesGenresModel,
        back_populates="movies"
    )

    stars: Mapped[list["StarModel"]] = relationship(
        "StarModel",
        secondary=StarsMoviesModel,
        back_populates="movies"
    )

    directors: Mapped[list["DirectorModel"]] = relationship(
        "DirectorModel",
        secondary=DirectorsMoviesModel,
        back_populates="movies"
    )

    movie_likes: Mapped[list["MovieLikeModel"]] = relationship(
        back_populates="movie"
    )
    comments: Mapped[list["MovieCommentModel"]] = relationship(
        back_populates="movie"
    )
    favorites: Mapped[list["MovieFavoriteModel"]] = relationship(
        back_populates="movie"
    )
    ratings: Mapped[list["MovieRatingModel"]] = relationship(
        back_populates="movie"
    )

    __table_args__ = (
        UniqueConstraint("name", "year", "time", name="unique_movie_constraint"),
    )

    @classmethod
    def default_order_by(cls):
        return [cls.id.desc()]

    def __repr__(self):
        return f"<Movie(name='{self.name}', release_year='{self.year}', imdb score={self.imdb})>"
