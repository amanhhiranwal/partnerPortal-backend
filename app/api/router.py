from fastapi import APIRouter

from app.api.routes import applications, auth, dashboard, health, representatives

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(representatives.router)
api_router.include_router(applications.router)
api_router.include_router(dashboard.router)
