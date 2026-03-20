from models import (
    GenreModel,
    StarModel,
    DirectorModel,
    CertificationModel,
    MovieModel,
)
import random


class DataSeeder:
    def __init__(self, db_session):
        self.db = db_session

    async def seed(self):
        # --- Create genres ---
        genres = [
            GenreModel(name="Action"),
            GenreModel(name="Drama"),
            GenreModel(name="Comedy"),
            GenreModel(name="Sci-Fi"),
            GenreModel(name="Adventure"),
        ]

        # --- Create stars ---
        stars = [
            StarModel(name="John Actor"),
            StarModel(name="Jane Actress"),
            StarModel(name="Bob Star"),
            StarModel(name="Alice Talent"),
        ]

        # --- Create directors ---
        directors = [
            DirectorModel(name="James Director"),
            DirectorModel(name="Anna Director"),
            DirectorModel(name="Chris Filmmaker"),
        ]

        # --- Create certifications ---
        certifications = [
            CertificationModel(name="PG-13"),
            CertificationModel(name="R"),
            CertificationModel(name="NC-17"),
        ]

        # Add base models to session
        self.db.add_all(genres + stars + directors + certifications)
        await self.db.commit()

        # Refresh to get IDs
        for obj in genres + stars + directors + certifications:
            await self.db.refresh(obj)

        # --- Create 15 movies ---
        movies = []
        for i in range(1, 16):
            movie = MovieModel(
                name=f"Test Movie {i}",
                year=2000 + i,
                time=90 + i,
                imdb=5.0 + (i % 5),
                votes=100 * i,
                description=f"Description for movie {i}",
                price=9.99 + i,
                certification=random.choice(certifications),
            )

            # Assign random genres, stars, directors
            movie.genres.extend(random.sample(genres, k=2))
            movie.stars.extend(random.sample(stars, k=2))
            movie.directors.extend(random.sample(directors, k=1))

            movies.append(movie)

        self.db.add_all(movies)
        await self.db.commit()

        # Refresh movies
        for movie in movies:
            await self.db.refresh(movie)

        return {
            "genres": genres,
            "stars": stars,
            "directors": directors,
            "certifications": certifications,
            "movies": movies,
        }
