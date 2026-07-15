import asyncio
from sqlalchemy import select

from config.dependencies import get_settings
from session_sqlite import AsyncSQLiteSessionLocal
from models.accounts import UserGroupEnum, UserGroupModel, UserModel
from tests.seeders.test_data_seeder import DataSeeder


async def seed():
    settings = get_settings()
    if settings.ENVIRONMENT != "development":
        return

    async with AsyncSQLiteSessionLocal() as session:
        # 1. Seed admin user
        result = await session.execute(
            select(UserModel).where(UserModel.email == "admin@cinema.com")
        )
        if not result.scalars().first():
            admin_group = await session.execute(
                select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.ADMIN)
            )
            admin_group = admin_group.scalars().first()
            admin = UserModel.create(
                email="admin@cinema.com",
                raw_password="Admin123!",
                group_id=admin_group.id
            )
            admin.is_active = True
            session.add(admin)
            await session.commit()
            print("✅ Admin user seeded")

        # 2. Seed moderator user
        result = await session.execute(
            select(UserModel).where(UserModel.email == "moderator@cinema.com")
        )
        if not result.scalars().first():
            moderator_group = await session.execute(
                select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.MODERATOR)
            )
            moderator_group = moderator_group.scalars().first()
            moderator = UserModel.create(
                email="moderator@cinema.com",
                raw_password="Moderator123!",
                group_id=moderator_group.id
            )
            moderator.is_active = True
            session.add(moderator)
            await session.commit()
            print("✅ Moderator user seeded")

        # 3. Seed regular user
        result = await session.execute(
            select(UserModel).where(UserModel.email == "user@cinema.com")
        )
        if not result.scalars().first():
            user_group = await session.execute(
                select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
            )
            user_group = user_group.scalars().first()
            user = UserModel.create(
                email="user@cinema.com",
                raw_password="User123!",
                group_id=user_group.id
            )
            user.is_active = True
            session.add(user)
            await session.commit()
            print("✅ Regular user seeded")

        # 4. Seed movies, genres, stars, directors, certifications
        from models import MovieModel
        existing_movies = await session.execute(select(MovieModel))
        if not existing_movies.scalars().first():
            seeder = DataSeeder(session)
            await seeder.seed()
            print("✅ Movies and related data seeded")


if __name__ == "__main__":
    asyncio.run(seed())
