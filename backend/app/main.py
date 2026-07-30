from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import asyncio
import logging
import os
import warnings
from pathlib import Path

# Load environment variables first (explicit path so cwd / user env cannot win)
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

# Prefer working imageio-ffmpeg over broken Anaconda base ffmpeg (DLL entry-point errors)
try:
    from app.utils.ffmpeg_fix import ensure_ffmpeg_on_path

    ensure_ffmpeg_on_path()
except Exception as _ffmpeg_exc:  # noqa: BLE001
    logging.getLogger(__name__).warning("FFmpeg bootstrap skipped: %s", _ffmpeg_exc)

# Suppress known non-critical warnings
warnings.filterwarnings('ignore', message='.*transformers not available.*')
warnings.filterwarnings('ignore', message='.*easyocr not available.*')
warnings.filterwarnings('ignore', category=UserWarning, module='requests')
warnings.filterwarnings('ignore', message='.*Field.*model_kwargs.*conflict.*protected namespace.*')

from app.api.v1 import auth, users, posts, scheduler, media, analytics, social_accounts, notifications
from app.api.v1 import analytics_new
from app.database.connection import get_engine, close_db_connection, init_session_factory
from app.database.mongo_connection import get_mongo_db, close_mongo_connection
from app.database.init_db import init_postgres_db, init_mongodb, seed_default_platforms, seed_default_user

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Social Media Management Platform",
    description="AI-powered social media management with multi-platform publishing",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_scheduler_task = None


async def _scheduled_publisher_loop():
    """Periodically publish posts whose scheduled time has arrived."""
    from app.services.scheduler_service import process_due_schedules

    interval = int(os.getenv("SCHEDULER_INTERVAL_SECONDS", "30"))
    logger.info("Scheduled publisher loop started (every %ss)", interval)
    await asyncio.sleep(5)
    while True:
        db = None
        try:
            SessionLocal = init_session_factory()
            db = SessionLocal()
            result = await process_due_schedules(db, limit=10)
            if result.get("processed"):
                logger.info(
                    "Scheduler processed %s due post(s): %s",
                    result["processed"],
                    result.get("results"),
                )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("Scheduled publisher tick failed: %s", exc, exc_info=True)
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:  # noqa: BLE001
                    pass
        await asyncio.sleep(interval)


@app.on_event("startup")
async def startup_event():
    """Initialize databases on application startup"""
    global _scheduler_task
    logger.info("=" * 70)
    logger.info("Starting Social Media Management Platform...")
    logger.info("=" * 70)

    try:
        logger.info("Initializing PostgreSQL database...")
        init_postgres_db()
        logger.info("PostgreSQL initialized successfully")

        logger.info("Seeding default social media platforms...")
        seed_default_platforms()
        logger.info("Platforms seeded successfully")

        logger.info("Seeding default user...")
        seed_default_user()
        logger.info("Default user ready")

        try:
            logger.info("Initializing MongoDB...")
            init_mongodb()
            logger.info("MongoDB initialized successfully")
        except Exception as mongo_error:
            logger.warning("MongoDB unavailable at startup (continuing): %s", mongo_error)

        _scheduler_task = asyncio.create_task(_scheduled_publisher_loop())

        logger.info("=" * 70)
        logger.info("Application is ready to accept requests")
        logger.info("=" * 70)

    except Exception as e:
        logger.error("=" * 70)
        logger.error(f"Database initialization failed: {e}")
        logger.error("=" * 70)
        logger.error("Please check:")
        logger.error("  1. PostgreSQL is running and accessible")
        logger.error("  2. MongoDB is running and accessible")
        logger.error("  3. Database credentials in .env are correct")
        logger.error("  4. Database users have proper permissions")
        logger.error("=" * 70)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup database connections on shutdown"""
    global _scheduler_task
    logger.info("Shutting down application...")

    if _scheduler_task is not None:
        _scheduler_task.cancel()
        try:
            await _scheduler_task
        except asyncio.CancelledError:
            pass
        _scheduler_task = None

    try:
        close_db_connection()
        close_mongo_connection()
        logger.info("Database connections closed successfully")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")


app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(posts.router, prefix="/api/v1/posts", tags=["posts"])
app.include_router(scheduler.router, prefix="/api/v1/scheduler", tags=["scheduler"])
app.include_router(media.router, prefix="/api/v1/media", tags=["media"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(analytics_new.router, prefix="/api/v1/analytics-v2", tags=["analytics-v2"])
app.include_router(social_accounts.router, prefix="/api/v1/social-accounts", tags=["social_accounts"])
app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["notifications"])

uploads_dir = Path("uploads")
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")


@app.get("/")
def read_root():
    """Root endpoint with API information"""
    return {
        "message": "Social Media Management Platform API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    from sqlalchemy import text

    try:
        from app.database.connection import get_engine
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        postgres_status = "healthy"
    except Exception as e:
        logger.error(f"PostgreSQL health check failed: {e}")
        postgres_status = "unhealthy"

    try:
        db = get_mongo_db()
        db.command("ping")
        mongodb_status = "healthy"
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        mongodb_status = "unhealthy"

    return {
        "status": "ok" if postgres_status == "healthy" and mongodb_status == "healthy" else "degraded",
        "databases": {
            "postgresql": postgres_status,
            "mongodb": mongodb_status,
        },
    }
