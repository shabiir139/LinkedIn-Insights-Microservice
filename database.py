"""
Database connection and initialization module
Handles MongoDB connection and collection setup
"""
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING
from config import settings
import logging

logger = logging.getLogger(__name__)


class Database:
    """MongoDB database manager with async support"""
    
    client: AsyncIOMotorClient = None
    db = None
    
    @classmethod
    async def connect_db(cls):
        """Establish connection to MongoDB"""
        try:
            cls.client = AsyncIOMotorClient(settings.mongo_uri)
            cls.db = cls.client[settings.mongo_db_name]
            
            # Create indexes for better query performance
            await cls._create_indexes()
            
            logger.info("Successfully connected to MongoDB")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    @classmethod
    async def close_db(cls):
        """Close MongoDB connection"""
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")
    
    @classmethod
    async def _create_indexes(cls):
        """Create database indexes for optimized queries"""
        try:
            # Pages collection indexes
            await cls.db.pages.create_index([("page_id", ASCENDING)], unique=True)
            await cls.db.pages.create_index([("name", ASCENDING)])
            await cls.db.pages.create_index([("follower_count", DESCENDING)])
            await cls.db.pages.create_index([("industry", ASCENDING)])
            
            # Posts collection indexes
            await cls.db.posts.create_index([("page_id", ASCENDING)])
            await cls.db.posts.create_index([("created_at", DESCENDING)])
            
            # People collection indexes
            await cls.db.people.create_index([("page_id", ASCENDING)])
            await cls.db.people.create_index([("name", ASCENDING)])
            
            # Comments collection indexes
            await cls.db.comments.create_index([("post_id", ASCENDING)])
            
            logger.info("Database indexes created successfully")
        except Exception as e:
            logger.warning(f"Error creating indexes: {e}")
    
    @classmethod
    def get_db(cls):
        """Get database instance"""
        return cls.db


# Dependency for FastAPI
async def get_database():
    """FastAPI dependency to get database instance"""
    return Database.get_db()
