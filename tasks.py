from datetime import datetime, timezone
from celery import shared_task
from sqlalchemy import delete

from session_sqlite import AsyncSQLiteSessionLocal  # your file
from models.accounts import ActivationTokenModel


@shared_task(name="tasks.delete_expired_activation_tokens")
def delete_expired_activation_tokens():
    """
    Celery task that deletes expired activation tokens.
    Runs in a separate process, so we open our own async session.
    """
    import asyncio
    asyncio.run(_delete_expired_tokens_async())


async def _delete_expired_tokens_async():
    async with AsyncSQLiteSessionLocal() as session:
        now_utc = datetime.now(timezone.utc)

        stmt = delete(ActivationTokenModel).where(
            ActivationTokenModel.expires_at < now_utc
        )

        await session.execute(stmt)
        await session.commit()
