from fastapi import APIRouter
from app.api import auth, users, faces, history, admin

# Master router — mounted in main.py with prefix "/v1"
api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(faces.router)
api_router.include_router(history.router)
api_router.include_router(admin.router)

__all__ = ["api_router"]