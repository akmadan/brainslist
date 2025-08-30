from pymongo.errors import PyMongoError
from models.message_model import MessageRequest, MessageResponse
import logging
from utils.db_connection import get_db

logger = logging.getLogger(__name__)


class ChatRepo:
    def __init__(self):
        """Initialize repository with database connection."""
        try:
            self.db = get_db()
            self.messages_collection = self.db.messages

            logger.info("Chat repository initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize repository: {str(e)}")
            raise Exception("Repository initialization failed")

    async def save_message(
        self, data: dict
    ) -> str:
        """Save a message exchange (request and response) to MongoDB."""
        try:
            # Insert into database
            result = self.messages_collection.insert_one(data)
            message_id = str(result.inserted_id)

            logger.info(f"Message saved successfully with ID: {message_id}")
            return message_id

        except PyMongoError as e:
            logger.error(f"Failed to save message: {str(e)}")
            raise Exception("Failed to save message to database")
