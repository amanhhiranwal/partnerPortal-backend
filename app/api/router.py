from fastapi import APIRouter

from app.api.routes import admin, applications, auth, content, dashboard, health, hero, representatives

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(hero.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(representatives.router)
api_router.include_router(applications.router)
api_router.include_router(dashboard.router)
api_router.include_router(content.router)
