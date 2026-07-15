genre_schema_example = {
    "id": 1,
    "name": "Comedy"
}

star_schema_example = {
    "id": 1,
    "name": "Jimmy Fallon"
}

director_schema_example = {
    "id": 1,
    "name": "Christopher Nolan"
}

certification_schema_example = {
    "id": 1,
    "name": "PG-13"
}

comment_schema_example = {
    "id": 1,
    "user_id": 2,
    "parent_id": 3,
    "created_at": "2020-12-23T10:00:00",
    "likes": 10,
    "replies": [],
    "content": "i liked the movie"
}

movie_item_schema_example = {
    "id": 9933,
    "name": "The Swan Princess: A Royal Wedding",
    "year": 2020,
    "time": 123,
    "imdb": 4.5,
    "certification": certification_schema_example,
    "votes": 37,
    "price": 1000000.00,
    "description": "Princess Odette and Prince Derek are going to a wedding at Princess Mei Li and her beloved Chen. "
                   "But evil forces are at stake and the wedding plans are tarnished and "
                   "true love has difficult conditions.",
}

movie_list_response_schema_example = {
    "movies": [
        movie_item_schema_example
    ],
    "prev_page": "/movies/?page=1&per_page=1",
    "next_page": "/movies/?page=3&per_page=1",
    "total_pages": 9933,
    "total_items": 9933
}

movie_create_schema_example = {
    "name": "New Movie",
    "year": 2025,
    "time": 123,
    "imdb": 5.5,
    "votes": 37,
    "meta_score": 57,
    "gross": 5000000.00,
    "description": "An amazing movie.",
    "price": 1000000.00,
    "certification": "PG-13",
    "genres": ["Action", "Adventure"],
    "stars": ["John Doe", "Jane Doe"],
    "directors": ["Christopher Nolan", "Steven Spielberg"]
}


movie_detail_schema_example = {
    **movie_item_schema_example,
    "uuid": "550e8400-e29b-41d4-a716-446655440000",
    "meta_score": 57,
    "gross": 5000000.00,
    "genres": [genre_schema_example],
    "stars": [star_schema_example],
    "directors": [director_schema_example],
    "likes": 10,
    "dislikes": 20,
    "rating": 7.5,
    "comments": [comment_schema_example]
}

movie_update_schema_example = {
    "name": "New Movie",
    "year": 2025,
    "time": 123,
    "imdb": 5.5,
    "votes": 37,
    "meta_score": 57,
    "gross": 5000000.00,
    "description": "An amazing movie.",
    "price": 1000000.00,
    "genres": ["Action", "Adventure"],
    "stars": ["John Doe", "Jane Doe"],
    "directors": ["Christopher Nolan", "Steven Spielberg"]
}
