from fastapi import APIRouter

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.citizens import router as citizens_router
from app.api.records import router as records_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(citizens_router)
api_router.include_router(records_router)
api_router.include_router(admin_router)
