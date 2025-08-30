import os
import logging
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import numpy as np
from openai import OpenAI
from utils.db_connection import get_db

logger = logging.getLogger(__name__)

class Tools:
    def __init__(self):
        """Initialize Tools with OpenAI client for embeddings."""
        try:
            # Initialize OpenAI client for embeddings
            self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            self.embedding_model = "text-embedding-3-small"  # 1536 dimensions
            self.db = get_db()
            self.resources_collection = self.db.resources
            
            logger.info("Tools initialized successfully with OpenAI client")
            
        except Exception as e:
            logger.error(f"Failed to initialize Tools: {str(e)}")
            raise Exception("Tools initialization failed")
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate vector embedding for given text using OpenAI.
        
        Args:
            text (str): Text to generate embedding for
            
        Returns:
            List[float]: Vector embedding
        """
        try:
            # Generate embedding using OpenAI
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            
            embedding = response.data[0].embedding
            logger.info(f"Generated embedding with {len(embedding)} dimensions")
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}")
            raise Exception("Embedding generation failed")
    
    def _convert_to_bindata(self, embedding: List[float]):
        """
        Convert float32 embedding to array format for MongoDB Atlas Vector Search.
        
        Args:
            embedding (List[float]): Float embedding vector
            
        Returns:
            List[float]: Array representation of the embedding
        """
        try:
            # For MongoDB Atlas Vector Search, store as regular array
            # The vector search index will handle the conversion internally
            embedding_array = list(embedding)
            
            logger.info(f"Converted embedding to array format: {len(embedding_array)} dimensions")
            return embedding_array
            
        except Exception as e:
            logger.error(f"Failed to convert embedding to array: {str(e)}")
            raise Exception("Array conversion failed")
    
    async def save_new_resource_in_vector_db(self, data: str, metadata: dict) -> bool:
        """
        Save a new resource with its embedding to MongoDB.
        
        Args:
            data (str): The text content to embed and store
            metadata (dict): Additional metadata for the resource
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Generate embedding for the data
            embedding = self._generate_embedding(data)
            
            # Convert to array format for MongoDB Atlas Vector Search
            embedding_array = self._convert_to_bindata(embedding)
            
            # Create document with embedding and metadata
            resource_doc = {
                "content": data,
                "embedding": embedding_array,  # Array embedding for vector search
                "embedding_dimensions": len(embedding),
                "embedding_model": self.embedding_model,
                "metadata": metadata,
                "created_at": self._get_current_timestamp(),
                "updated_at": self._get_current_timestamp()
            }
            
            # Insert into MongoDB
            result = self.resources_collection.insert_one(resource_doc)
            
            logger.info(f"Resource saved successfully with ID: {result.inserted_id}")
            return True
            
        except PyMongoError as e:
            logger.error(f"MongoDB error saving resource: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error saving resource: {str(e)}")
            return False
    
    async def get_matching_resources_from_vector_db(self, query: str, filter_by_metadata: dict | None = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Find matching resources based on semantic similarity to the query.
        
        Args:
            query (str): User query to find similar resources
            filter_by_metadata (dict | None): Optional metadata filters
            limit (int): Maximum number of results to return
            
        Returns:
            List[Dict[str, Any]]: List of matching resources with scores
        """
        try:
            # Generate embedding for the query
            query_embedding = self._generate_embedding(query)
            
            # Convert to array format for query
            query_embedding_array = self._convert_to_bindata(query_embedding)
            
            # Build the vector search pipeline
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": "vector_index",  # Your vector search index name
                        "queryVector": query_embedding_array,
                        "path": "embedding",
                        "numCandidates": limit * 10,  # Get more candidates for better results
                        "limit": limit,
                        "filter": filter_by_metadata if filter_by_metadata else {}
                    }
                },
                {
                    "$addFields": {
                        "score": {"$meta": "vectorSearchScore"}
                    }
                },
                {
                    "$project": {
                        "_id": 1,
                        "content": 1,
                        "metadata": 1,
                        "score": 1,
                        "created_at": 1
                    }
                },
                {
                    "$sort": {"score": -1}  # Sort by similarity score (descending)
                }
            ]
            
            # Execute the vector search
            results = list(self.resources_collection.aggregate(pipeline))
            
            # Convert ObjectId to string for JSON serialization
            for result in results:
                result["_id"] = str(result["_id"])
            
            logger.info(f"Found {len(results)} matching resources for query: '{query}'")
            return results
            
        except PyMongoError as e:
            logger.error(f"MongoDB error in vector search: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Error in vector search: {str(e)}")
            return []
    
    def _get_current_timestamp(self):
        """Get current timestamp for document creation/updates."""
        from datetime import datetime
        return datetime.utcnow()
    
    async def create_vector_index(self) -> bool:
        """
        Create a vector search index on the resources collection.
        This should be called once during setup.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Define the vector search index
            index_definition = {
                "mappings": {
                    "dynamic": True,
                    "fields": {
                        "embedding": {
                            "dimensions": 1536,  # OpenAI text-embedding-3-small dimensions
                            "similarity": "cosine",
                            "type": "knnVector"
                        }
                    }
                }
            }
            
            # Create the index (this would typically be done via Atlas UI or CLI)
            # For now, we'll just log the definition
            logger.info("Vector index definition:")
            logger.info(index_definition)
            
            # Note: In production, you would create this index via:
            # 1. Atlas UI: Search tab -> Create Search Index
            # 2. Atlas CLI: atlas search index create
            # 3. Or programmatically via Atlas Admin API
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating vector index: {str(e)}")
            return False
    
    async def get_resource_by_id(self, resource_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific resource by its ID.
        
        Args:
            resource_id (str): The resource ID
            
        Returns:
            Optional[Dict[str, Any]]: The resource document or None
        """
        try:
            from bson import ObjectId
            
            resource = self.resources_collection.find_one({"_id": ObjectId(resource_id)})
            
            if resource:
                resource["_id"] = str(resource["_id"])
                return resource
            else:
                logger.warning(f"Resource {resource_id} not found")
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving resource {resource_id}: {str(e)}")
            return None
    
    async def delete_resource(self, resource_id: str) -> bool:
        """
        Delete a resource by its ID.
        
        Args:
            resource_id (str): The resource ID to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from bson import ObjectId
            
            result = self.resources_collection.delete_one({"_id": ObjectId(resource_id)})
            
            if result.deleted_count > 0:
                logger.info(f"Resource {resource_id} deleted successfully")
                return True
            else:
                logger.warning(f"Resource {resource_id} not found for deletion")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting resource {resource_id}: {str(e)}")
            return False
        