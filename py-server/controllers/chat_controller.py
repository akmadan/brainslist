from fastapi import HTTPException
from models.message_model import MessageRequest, MessageResponse
# from services.llm_service import LLMService 
from agent.agent import Agent
import logging
from repos.chat_repo import ChatRepo

logger = logging.getLogger(__name__)


class ChatController:
    def __init__(self):
        # self.llm_service = LLMService()
        self._chat_repo = None
        self._agent = None
    
    @property
    def chat_repo(self):
        """Lazy initialization of chat repository."""
        if self._chat_repo is None:
            self._chat_repo = ChatRepo()
        return self._chat_repo
    
    @property
    def agent(self):
        """Lazy initialization of agent."""
        if self._agent is None:
            self._agent = Agent()
        return self._agent

    async def process_message(self, request: MessageRequest) -> MessageResponse:
        """Process a chat message using the agent and return a response."""

        try:
            # Step 1: Save the user message to database
            await self.chat_repo.save_message(request.dict())
            logger.info(f"Saved user message: {request.message}")
            
            # Step 2: Call the agent to process the message
            agent_response = await self.agent.run(request.message)
            logger.info(f"Agent response: {agent_response}")
            
            # Step 3: Create response object
            response = MessageResponse(message=agent_response)
            
            # Step 4: Save the agent response to database
            await self.chat_repo.save_message(response.dict())
            logger.info("Saved agent response to database")
            
            # Step 5: Return the response
            return response

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            raise HTTPException(status_code=500, detail="Internal server error")

    # async def get_chat_history(self) -> list:
    #     """Get chat history for a user."""
    #     try:
    #         messages = await self.chat_repo.get_user_messages()
    #         return messages
            
    #     except HTTPException:
    #         raise
    #     except Exception as e:
    #         logger.error(f"Error retrieving chat history: {str(e)}")
    #         raise HTTPException(status_code=500, detail="Internal server error")
