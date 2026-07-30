from fastapi import APIRouter, Depends
from app.api.deps import get_current_user

from app.api.v1.health import router as health_router
from app.api.v1.workspaces import router as workspaces_router
from app.api.v1.documents import router as documents_router
from app.api.v1.chat import router as chat_router
from app.api.v1.search import router as search_router
from app.api.v1.auth import router as auth_router
from app.api.v1.admin import router as admin_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(workspaces_router, dependencies=[Depends(get_current_user)])
api_router.include_router(documents_router, dependencies=[Depends(get_current_user)])
api_router.include_router(chat_router, dependencies=[Depends(get_current_user)])
api_router.include_router(search_router, dependencies=[Depends(get_current_user)])
