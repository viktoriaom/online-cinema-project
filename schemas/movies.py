from __future__ import annotations
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator

from schemas.examples.movies import (
    genre_schema_example,
    star_schema_example,
    director_schema_example,
    certification_schema_example,
    comment_schema_example,
    movie_item_schema_example,
    movie_list_response_schema_example,
    movie_create_schema_example,
    movie_detail_schema_example,
    movie_update_schema_example
)


class GenreSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                genre_schema_example
            ]
        }
    }


class GenreOneResponseSchema(BaseModel):
    name: str
    count: int

    model_config = {
        "from_attributes": True
    }


class StarSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                star_schema_example
            ]
        }
    }


class DirectorSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                director_schema_example
            ]
        }
    }


class CertificationSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                certification_schema_example
            ]
        }
    }


class CommentSchema(BaseModel):
    id: int
    user_id: int
    parent_id: Optional[int] = None
    created_at: datetime
    comment_likes: int = Field(alias="comment_likes_count")
    replies: List[CommentSchema]
    content: str

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [
                comment_schema_example
            ]
        }
    }

    @field_validator("comment_likes", mode="before")
    @classmethod
    def count_likes(cls, v):
        if hasattr(v, '__len__') and not isinstance(v, (str, int)):
            return len(v)
        return v


class CommentRequestSchema(BaseModel):
    parent_id: Optional[int] = None
    content: str

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                comment_schema_example
            ]
        }
    }


CommentSchema.model_rebuild()


class MovieBaseSchema(BaseModel):
    name: str = Field(..., max_length=255)
    year: int
    time: int
    imdb: float = Field(..., ge=0, le=10)
    certification: CertificationSchema

    stars: List[StarSchema]
    directors: List[DirectorSchema]

    votes: int = Field(..., ge=0)
    price: float = Field(..., ge=0)
    description: str

    model_config = {
        "from_attributes": True
    }


class MovieDetailSchema(MovieBaseSchema):
    id: int
    uuid: str
    meta_score: Optional[float] = None
    gross: Optional[float] = None
    genres: List[GenreSchema]
    likes: int = 0
    dislikes: int = 0
    rating: float = 0.0
    comments: List[CommentSchema] = []

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                movie_detail_schema_example
            ]
        }
    }


class MovieListItemSchema(MovieBaseSchema):
    id: int

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                movie_item_schema_example
            ]
        }
    }


class MovieListResponseSchema(BaseModel):
    movies: List[MovieListItemSchema]
    prev_page: Optional[str]
    next_page: Optional[str]
    total_pages: int
    total_items: int

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                movie_list_response_schema_example
            ]
        }
    }


class MovieCreateSchema(BaseModel):
    name: str
    year: int
    time: int
    imdb: float = Field(..., ge=0, le=10)
    certification: str
    votes: int = Field(..., ge=0)
    price: float = Field(..., ge=0)
    description: str
    meta_score: Optional[float] = None
    gross: Optional[float] = None
    genres: List[str]
    stars: List[str]
    directors: List[str]

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                movie_create_schema_example
            ]
        }
    }

    @field_validator("genres", "stars", "directors", mode="before")
    @classmethod
    def normalize_list_fields(cls, value: List[str]) -> List[str]:
        return [item.title() for item in value]


class MovieUpdateSchema(BaseModel):
    name: Optional[str] = None
    year: Optional[int] = None
    time: Optional[int] = None
    imdb: Optional[float] = Field(None, ge=0, le=10)
    certification: Optional[str] = None
    votes: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, ge=0)
    description: Optional[str] = None
    meta_score: Optional[float] = None
    gross: Optional[float] = None
    genres: Optional[List[str]] = None
    stars: Optional[List[str]] = None
    directors: Optional[List[str]] = None

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                movie_update_schema_example
            ]
        }
    }


class RatingRequestSchema(BaseModel):
    rating: int

    model_config = {
        "from_attributes": True
        }
