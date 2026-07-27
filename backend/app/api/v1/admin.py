from typing import Annotated, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_active_admin
from app.models.user import User
from app.schemas.user import UserResponse
from app.services.admin_service import get_all_users

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """
    List all users (Admin only).
    """
    return await get_all_users(db)
