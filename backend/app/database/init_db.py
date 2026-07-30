"""
Database initialization script
Creates all tables and initializes default data
"""
import logging
from sqlalchemy.exc import IntegrityError
from app.database.connection import get_engine, init_session_factory
from app.database.mongo_connection import get_mongo_db
from app.models.base import Base, Platform, PlatformTypeEnum, User
from app.models.mongo_schemas import create_indexes

logger = logging.getLogger(__name__)


def init_postgres_db():
    """Initialize PostgreSQL database - create all tables"""
    try:
        engine = get_engine()
        
        # Create all tables
        logger.info("Creating PostgreSQL tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("✅ PostgreSQL tables created successfully")
        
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


def seed_default_user():
    """Seed a default user for development/testing."""
    from app.database.connection import SessionLocal
    from app.core.security import hash_password, is_bcrypt_hash

    if SessionLocal is None:
        init_session_factory()
    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(User.email == "admin@example.com").first()
        if not existing_user:
            user = User(
                email="admin@example.com",
                hashed_password=hash_password("Admin123!"),
                name="Admin User",
                job_title="Administrator",
                language="English (US)",
                is_active=True,
                is_superuser=True,
                email_verified=True,
            )
            db.add(user)
            db.commit()
            logger.info("✅ Default user created: admin@example.com / Admin123!")
        else:
            # Ensure demo password is bcrypt-hashed for login
            if not is_bcrypt_hash(existing_user.hashed_password):
                existing_user.hashed_password = hash_password("Admin123!")
                db.commit()
                logger.info("✅ Default user password upgraded to bcrypt")
            else:
                logger.info("✅ Default user already exists")
    except IntegrityError as e:
        db.rollback()
        logger.warning(f"Default user already exists or failed to create: {e}")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Failed to seed default user: {e}")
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
    
    # Seed default data
    seed_default_platforms()
    seed_default_user()
    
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
