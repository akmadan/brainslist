from pymongo import MongoClient
from pymongo.errors import PyMongoError
import os
import logging

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # If python-dotenv is not installed, just pass
    pass

logger = logging.getLogger(__name__)

# MongoDB Configuration
MONGO_DB_URI = os.getenv("MONGO_DB_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "prod_db")

# Global MongoDB connection
mongo_client = None
mongo_db = None


def init_db_connection():
    """Initialize MongoDB connection."""
    global mongo_client, mongo_db

    try:
        # Create MongoDB client
        mongo_client = MongoClient(MONGO_DB_URI)
        mongo_db = mongo_client[MONGO_DB_NAME]

        # Test the connection
        mongo_client.admin.command("ping")

        logger.info(f"MongoDB connection established successfully to {MONGO_DB_NAME}")

        return mongo_db

    except PyMongoError as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        raise Exception("Database connection failed")
    except Exception as e:
        logger.error(f"Unexpected error during database initialization: {str(e)}")
        raise


def get_db():
    """Get MongoDB database instance."""
    global mongo_db
    if mongo_db is None:
        raise Exception("Database not initialized. Call init_db_connection() first.")
    return mongo_db


def get_mongo_client():
    """Get MongoDB client instance."""
    global mongo_client
    if mongo_client is None:
        raise Exception("Database not initialized. Call init_db_connection() first.")
    return mongo_client


def close_db_connection():
    """Close MongoDB connection."""
    global mongo_client

    if mongo_client is not None:
        try:
            mongo_client.close()
            logger.info("MongoDB connection closed successfully")
        except Exception as e:
            logger.error(f"Error closing MongoDB connection: {str(e)}")


def health_check():
    """Check if database connection is healthy."""
    try:
        if mongo_client is not None:
            mongo_client.admin.command("ping")
            return True
        return False
    except Exception:
        return False
