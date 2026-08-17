"""
Database initialization script
Creates all tables and initializes default data
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables first (explicit path so cwd / user env cannot win)
_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

import logging
from sqlalchemy.exc import IntegrityError
from app.database.connection import get_engine, init_session_factory
from app.database.mongo_connection import get_mongo_db
from app.models.base import Base, Platform, PlatformTypeEnum, User
from app.models.mongo_schemas import create_indexes

logger = logging.getLogger(__name__)


def init_postgres_db():
    """Initialize PostgreSQL database - create initial tables if absent and strictly verify ORM schema alignment."""
    try:
        engine = get_engine()
        
        # Create missing tables for fresh environments
        logger.info("Initializing PostgreSQL schema...")
        Base.metadata.create_all(bind=engine)

        # Strict Production Schema Verification (Fail Fast without DDL mutation)
        from sqlalchemy import inspect
        with engine.connect() as conn:
            inspector = inspect(conn)
            table_names = set(inspector.get_table_names())
            missing_tables = []
            missing_columns = []

            for mapper in Base.registry.mappers:
                table = mapper.mapped_table
                tname = table.name
                if tname not in table_names:
                    missing_tables.append(tname)
                    continue

                db_cols = {c['name'] for c in inspector.get_columns(tname)}
                for col in table.columns:
                    if col.name not in db_cols:
                        missing_columns.append(f"{tname}.{col.name}")

            if missing_tables or missing_columns:
                err_msg = f"Schema validation failed! Missing tables: {missing_tables}, Missing columns: {missing_columns}. Please run 'alembic upgrade head' to apply outstanding migrations."
                logger.error("❌ %s", err_msg)
                raise RuntimeError(err_msg)

            logger.info("✅ PostgreSQL schema verification passed (0 missing tables, 0 missing columns)")

        # Verify Alembic migration head alignment
        try:
            from alembic.script import ScriptDirectory
            from alembic.config import Config
            from sqlalchemy import text
            alembic_ini_path = Path(__file__).resolve().parent.parent.parent / "alembic.ini"
            if alembic_ini_path.exists():
                alembic_cfg = Config(str(alembic_ini_path))
                script = ScriptDirectory.from_config(alembic_cfg)
                head_revision = script.get_current_head()

                if head_revision:
                    with engine.connect() as conn:
                        try:
                            res = conn.execute(text("SELECT version_num FROM alembic_version")).fetchone()
                            db_version = res[0] if res else None
                            if db_version == head_revision:
                                logger.info("✅ Alembic migration version matched head: %s", db_version)
                            else:
                                logger.warning("⚠️ Alembic DB version (%s) differs from migration head (%s). Run 'alembic upgrade head'.", db_version, head_revision)
                        except Exception:
                            logger.info("ℹ️ Alembic version table not present. Running with ORM schema verification.")
        except Exception as alembic_err:
            logger.debug("Alembic check skipped: %s", alembic_err)

        # Initialize session factory
        init_session_factory()
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize PostgreSQL database: {e}")
        raise


def init_mongodb():
    """Initialize MongoDB - create indexes"""
    try:
        logger.info("Initializing MongoDB...")
        db = get_mongo_db()
        
        # Create indexes
        create_indexes(db)
        logger.info("✅ MongoDB initialized successfully")
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize MongoDB: {e}")
        raise


def seed_default_platforms():
    """Seed default social media platforms"""
    from app.database.connection import SessionLocal
    
    if SessionLocal is None:
        init_session_factory()
    
    db = SessionLocal()
    
    try:
        platforms_data = [
            {
                "name": "Instagram",
                "platform_type": PlatformTypeEnum.INSTAGRAM,
                "icon": "IG",
                "color": "#E1306C",
                "api_version": "v18.0",
            },
            {
                "name": "Facebook",
                "platform_type": PlatformTypeEnum.FACEBOOK,
                "icon": "FB",
                "color": "#1877F2",
                "api_version": "v18.0",
            },
            {
                "name": "Twitter",
                "platform_type": PlatformTypeEnum.TWITTER,
                "icon": "TW",
                "color": "#1DA1F2",
                "api_version": "v2",
            },
            {
                "name": "LinkedIn",
                "platform_type": PlatformTypeEnum.LINKEDIN,
                "icon": "LI",
                "color": "#0077B5",
                "api_version": "v2",
            },
            {
                "name": "YouTube",
                "platform_type": PlatformTypeEnum.YOUTUBE,
                "icon": "YT",
                "color": "#FF0000",
                "api_version": "v3",
            },
            {
                "name": "TikTok",
                "platform_type": PlatformTypeEnum.TIKTOK,
                "icon": "TK",
                "color": "#010101",
                "api_version": "v1",
            },
        ]
        
        for platform_data in platforms_data:
            # Check if platform already exists
            existing = db.query(Platform).filter(
                Platform.platform_type == platform_data["platform_type"]
            ).first()
            
            if not existing:
                platform = Platform(**platform_data)
                db.add(platform)
                logger.info(f"Adding platform: {platform_data['name']}")
        
        db.commit()
        logger.info("✅ Default platforms seeded successfully")
        
    except IntegrityError as e:
        db.rollback()
        logger.warning(f"Some platforms already exist: {e}")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Failed to seed platforms: {e}")
        raise
    finally:
        db.close()


def initialize_all_databases():
    """
    Initialize both PostgreSQL and MongoDB databases
    
    Usage:
        from app.database.init_db import initialize_all_databases
        initialize_all_databases()
    """
    logger.info("=" * 50)
    logger.info("Starting database initialization...")
    logger.info("=" * 50)
    
    # Initialize PostgreSQL
    init_postgres_db()
    
    # Seed default system lookup data
    seed_default_platforms()
    
    # Initialize MongoDB
    init_mongodb()
    
    logger.info("=" * 50)
    logger.info("✅ All databases initialized successfully!")
    logger.info("=" * 50)


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Initialize databases
    initialize_all_databases()
