"""
MongoDB connection management
"""
import os
import logging
from pymongo import MongoClient
from pymongo.database import Database
from typing import Optional

logger = logging.getLogger(__name__)

# MongoDB configuration from environment variables - NO DEFAULTS
MONGO_USER = os.getenv("MONGO_USER")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD")
MONGO_HOST = os.getenv("MONGO_HOST")
MONGO_PORT = os.getenv("MONGO_PORT")
MONGO_DB = os.getenv("MONGO_DB")

# Validate MongoDB config
if not all([MONGO_HOST, MONGO_PORT, MONGO_DB]):
    raise ValueError(
        "❌ Missing required MongoDB environment variables! "
        "Please set MONGO_HOST, MONGO_PORT, MONGO_DB in .env"
    )

# Construct MongoDB URL
if MONGO_USER and MONGO_PASSWORD:
    MONGO_URL = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/{MONGO_DB}?authSource=admin"
else:
    MONGO_URL = f"mongodb://{MONGO_HOST}:{MONGO_PORT}"

# Global MongoDB client and database
mongo_client: Optional[MongoClient] = None
mongo_db: Optional[Database] = None

def get_mongo_client() -> MongoClient:
    """Get or create MongoDB client"""
    global mongo_client
    if mongo_client is None:
        try:
            mongo_client = MongoClient(
                MONGO_URL,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
                maxPoolSize=50,
                minPoolSize=10,
            )
            
            # Test connection
            mongo_client.admin.command('ping')
            logger.info(f"✅ MongoDB client connected: {MONGO_HOST}:{MONGO_PORT}")
            
        except Exception as e:
            logger.error(f"❌ Failed to connect to MongoDB: {e}")
            raise
    
    return mongo_client

def get_mongo_db() -> Database:
    """
    Get MongoDB database instance
    
    Usage:
        db = get_mongo_db()
        collection = db["video_analytics"]
        collection.insert_one({"key": "value"})
    """
    global mongo_db
    if mongo_db is None:
        client = get_mongo_client()
        mongo_db = client[MONGO_DB]
        logger.info(f"✅ MongoDB database initialized: {MONGO_DB}")
    
    return mongo_db

def close_mongo_connection():
    """Close MongoDB connection (call on app shutdown)"""
    global mongo_client, mongo_db
    if mongo_client:
        mongo_client.close()
        logger.info("✅ MongoDB connection closed")
        mongo_client = None
        mongo_db = None
