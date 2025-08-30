from fastapi import APIRouter, Query, Depends
from models.message_model import (
    MessageRequest,
    MessageResponse,
)
from controllers.chat_controller import ChatController
from utils.db_connection import get_db


chat_router = APIRouter()


def get_chat_controller():
    """Dependency to get chat controller with database."""
    return ChatController()


@chat_router.post("/message", response_model=MessageResponse)
async def send_message(
    request: MessageRequest,
    chat_controller: ChatController = Depends(get_chat_controller)
):
    """
    Send a message and get a response from the agent.
    """
    return await chat_controller.process_message(request)


# @chat_router.get("/history")
# async def get_chat_history():
#     """
#     Get chat history.
#     """
#     return await chat_controller.get_chat_history()
