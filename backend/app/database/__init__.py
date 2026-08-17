"""
Database package initialization
"""
from .connection import get_engine, get_db, SessionLocal

try:
    from .mongo_connection import get_mongo_db, MONGO_URL, MONGO_DB
except ImportError:
    get_mongo_db = None
    MONGO_URL = None
    MONGO_DB = None

__all__ = [
    "get_engine",
    "get_db",
    "SessionLocal",
    "get_mongo_db",
    "MONGO_URL",
    "MONGO_DB",
]
