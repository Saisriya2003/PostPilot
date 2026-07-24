"""
PostgreSQL database connection management
"""
import os
import logging
from urllib.parse import quote_plus
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from typing import Generator

logger = logging.getLogger(__name__)

# Database configuration from environment variables - NO DEFAULTS
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_HOST = os.getenv("POSTGRES_HOST")
POSTGRES_PORT = os.getenv("POSTGRES_PORT")
POSTGRES_DB = os.getenv("POSTGRES_DB")
SQL_ECHO = os.getenv("SQL_ECHO")

# Validate database config
if not all([POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB]):
    raise ValueError(
        "❌ Missing required database environment variables! "
        "Please set POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB in .env"
    )

# Construct database URL (URL-encode credentials so characters like %/@ work)
DATABASE_URL = (
    f"postgresql://{quote_plus(POSTGRES_USER)}:{quote_plus(POSTGRES_PASSWORD)}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

# Create engine with connection pooling
engine = None
SessionLocal = None

def get_engine():
    """Get or create the database engine"""
    global engine
    if engine is None:
        try:
            engine = create_engine(
                DATABASE_URL,
                pool_pre_ping=True,  # Verify connections before using them
                pool_size=10,  # Number of permanent connections
                max_overflow=20,  # Maximum number of connections to create beyond pool_size
                pool_recycle=3600,  # Recycle connections after 1 hour
                echo=(SQL_ECHO and SQL_ECHO.lower() == "true"),  # Log SQL queries from .env
            )
            
            # Test connection
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
                
            logger.info(f"✅ PostgreSQL engine created successfully: {POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}")
            
        except Exception as e:
            logger.error(f"❌ Failed to create PostgreSQL engine: {e}")
            raise
    
    return engine

def init_session_factory():
    """Initialize SessionLocal factory"""
    global SessionLocal
    if SessionLocal is None:
        engine = get_engine()
        SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )
        logger.info("✅ SessionLocal factory initialized")
    return SessionLocal

def get_db() -> Generator[Session, None, None]:
    """
    Dependency for FastAPI routes to get database session
    
    Usage:
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    if SessionLocal is None:
        init_session_factory()
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def close_db_connection():
    """Close database connection (call on app shutdown)"""
    global engine
    if engine:
        engine.dispose()
        logger.info("✅ Database connections closed")
        engine = None
