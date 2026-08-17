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

import sys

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

# Detect if executing under Pytest
is_pytest = (
    "pytest" in sys.argv[0]
    or "PYTEST_CURRENT_TEST" in os.environ
    or any("pytest" in arg for arg in sys.argv)
    or os.getenv("POSTPILOT_TESTING") == "1"
)

if is_pytest:
    test_db_url = os.getenv("TEST_DATABASE_URL")
    if test_db_url:
        DATABASE_URL = test_db_url
        target_db_name = test_db_url.split("/")[-1].split("?")[0]
    else:
        test_db_name = os.getenv("POSTGRES_DB_TEST", f"{POSTGRES_DB}_test")
        target_db_name = test_db_name
        DATABASE_URL = (
            f"postgresql://{quote_plus(POSTGRES_USER)}:{quote_plus(POSTGRES_PASSWORD)}"
            f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{test_db_name}"
        )

    # MANDATORY TEST ENVIRONMENT SAFETY GUARD
    if target_db_name == POSTGRES_DB or target_db_name == "social_media_db":
        err_msg = (
            "\n============================================================\n"
            "ERROR: TEST DATABASE SAFETY VIOLATION\n"
            "Pytest is configured to use the development database (social_media_db).\n"
            "Tests have been aborted to prevent data corruption.\n"
            "============================================================\n"
        )
        logger.error(err_msg)
        raise RuntimeError(err_msg)
    else:
        logger.info(f"🧪 TEST DATABASE ACTIVE: postgresql://...@{POSTGRES_HOST}:{POSTGRES_PORT}/{target_db_name}")
else:
    # Construct standard development database URL
    DATABASE_URL = (
        f"postgresql://{quote_plus(POSTGRES_USER)}:{quote_plus(POSTGRES_PASSWORD)}"
        f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
    )

# Create engine with connection pooling
engine = None
_session_factory = None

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
    global _session_factory
    if _session_factory is None:
        engine = get_engine()
        _session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )
        logger.info("✅ SessionLocal factory initialized")
    return _session_factory

class _SessionLocalProxy:
    """Callable proxy for SessionLocal so calling SessionLocal() always resolves the active session factory."""
    def __call__(self, *args, **kwargs):
        factory = init_session_factory()
        return factory(*args, **kwargs)

    def __bool__(self):
        return True

    def configure(self, **kwargs):
        factory = init_session_factory()
        return factory.configure(**kwargs)

    def __repr__(self):
        if _session_factory is not None:
            return repr(_session_factory)
        return "<SessionLocalProxy (lazy-initialized sessionmaker)>"

SessionLocal = _SessionLocalProxy()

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
