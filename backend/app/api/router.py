from __future__ import annotations

from fastapi import APIRouter

api_router = APIRouter()

# 在此注册子路由，例如：
# from app.api.chat import router as chat_router
# api_router.include_router(chat_router, prefix="/chat", tags=["chat"])
