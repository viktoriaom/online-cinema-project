from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from config.dependencies import get_jwt_auth_manager
from exceptions.security import BaseSecurityError
from models import UserModel, UserGroupEnum
from security.interfaces import JWTAuthManagerInterface
from security.http import get_token
from session_sqlite import get_sqlite_db as get_db


async def get_current_user(
    token: str = Depends(get_token),
    jwt_manager: JWTAuthManagerInterface = Depends(get_jwt_auth_manager),
    db: AsyncSession = Depends(get_db)
) -> UserModel:
    try:
        payload = jwt_manager.decode_access_token(token)
        token_user_id = payload.get("user_id")
    except BaseSecurityError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

    stmt = select(UserModel).options(joinedload(UserModel.group)).where(UserModel.id == token_user_id)
    result = await db.execute(stmt)
    user = result.scalars().first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or not active."
        )

    return user


async def require_moderator(current_user: UserModel = Depends(get_current_user)):
    if current_user.group.name != UserGroupEnum.MODERATOR:
        raise HTTPException(status_code=403, detail="Access forbidden: moderators only")
    return current_user
