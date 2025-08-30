from fastapi import APIRouter
from .chat_router import chat_router

router = APIRouter()

router.include_router(chat_router, prefix="/api/chat", tags=["chat"])
