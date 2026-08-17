# Database Setup - Automatic on Startup! 🚀

**Good news!** You don't need to run any manual scripts. The application automatically creates all database tables and indexes when you start it with `uvicorn`.

## Quick Start

1. **Install PostgreSQL and MongoDB**
2. **Create the PostgreSQL database**
3. **Configure `.env` file**
4. **Start the application** - Everything else is automatic!

## Detailed Instructions

See [STARTUP_GUIDE.md](../STARTUP_GUIDE.md) for complete setup instructions.

## What Happens Automatically

When you run `uvicorn app.main:app --reload`, the application:

1. ✅ **Connects to PostgreSQL** and creates 18 tables if they don't exist
2. ✅ **Seeds default platforms** (Instagram, Facebook, Twitter, LinkedIn, YouTube, TikTok)
3. ✅ **Connects to MongoDB** and creates indexes for 8 collections
4. ✅ **Starts the FastAPI server**

## Minimum Setup Required

### 1. Create PostgreSQL Database

```bash
sudo -u postgres psql
CREATE DATABASE social_media_db;
CREATE USER socialmedia WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE social_media_db TO socialmedia;
\q
```

### 2. Configure Environment

```bash
cd backend
cp .env.example .env
# Edit .env with your database credentials
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Application

```bash
uvicorn app.main:app --reload
```

That's it! The application handles the rest automatically.

## Database Configuration

### PostgreSQL Setup

1. **Install PostgreSQL** (if not installed):
   ```bash
   # Ubuntu/Debian
   sudo apt-get install postgresql postgresql-contrib
   
   # macOS
   brew install postgresql
   
   # Windows - Download from postgresql.org
   ```

2. **Create Database**:
   ```bash
   # Login to PostgreSQL
   sudo -u postgres psql
   
   # Create database
   CREATE DATABASE social_media_db;
   
   # Create user (optional)
   CREATE USER socialmedia WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE social_media_db TO socialmedia;
   ```

3. **Update .env file**:
   ```env
   POSTGRES_USER=socialmedia
   POSTGRES_PASSWORD=your_password
   POSTGRES_HOST=localhost
   POSTGRES_PORT=5432
   POSTGRES_DB=social_media_db
   ```

### MongoDB Setup

1. **Install MongoDB** (if not installed):
   ```bash
   # Ubuntu/Debian
   sudo apt-get install mongodb
   
   # macOS
   brew install mongodb-community
   
   # Windows - Download from mongodb.com
   ```

2. **Start MongoDB**:
   ```bash
   # Linux/macOS
   sudo systemctl start mongodb
   
   # Or
   mongod --dbpath /path/to/data
   ```

3. **Update .env file**:
   ```env
   MONGO_HOST=localhost
   MONGO_PORT=27017
   MONGO_DB=social_media_mongo
   ```

## Docker Setup (Alternative)

If you prefer using Docker:

```bash
# PostgreSQL
docker run --name postgres_social \
  -e POSTGRES_USER=socialmedia \
  -e POSTGRES_PASSWORD=your_password \
  -e POSTGRES_DB=social_media_db \
  -p 5432:5432 \
  -d postgres:15

# MongoDB
docker run --name mongo_social \
  -p 27017:27017 \
  -d mongo:7
```

## Database Schema

### PostgreSQL Tables

The schema includes the following tables:

#### Core Tables
- **users** - User accounts and authentication
- **organizations** - Organizations/workspaces
- **team_members** - Team collaboration with roles

#### Social Media
- **platforms** - Social media platforms (Instagram, Facebook, etc.)
- **social_accounts** - Connected social media accounts
- **posts** - Social media posts
- **post_platforms** - Many-to-many relationship between posts and platforms
- **media** - Media files (images, videos)

#### Scheduling & Queue
- **schedules** - Post scheduling information
- **queue_items** - Publishing queue for background workers

#### Analytics
- **analytics** - Post and account analytics
- **comments** - Comments from social platforms

#### Organization
- **tags** - Tags/hashtags for organizing posts
- **post_tags** - Many-to-many relationship between posts and tags
- **notifications** - User notifications
- **audit_logs** - Audit trail for user actions

### MongoDB Collections

MongoDB stores unstructured/large data:

- **video_analysis_results** - AI video analysis results
- **caption_generation_history** - Caption generation history
- **post_performance_snapshots** - Time-series performance data
- **audience_insights** - Audience demographics and insights
- **content_calendar_events** - Calendar events and planning
- **ai_model_usage** - AI model usage tracking
- **error_logs** - Detailed error logging
- **activity_logs** - User and system activity logs

## Verification

After running the setup, verify the installation:

### PostgreSQL
```bash
# Connect to database
psql -U socialmedia -d social_media_db

# List tables
\dt

# Check platforms table
SELECT * FROM platforms;
```

### MongoDB
```bash
# Connect to MongoDB
mongo

# Use database
use social_media_mongo

# List collections
show collections

# Check indexes
db.video_analysis_results.getIndexes()
```

## Troubleshooting

### PostgreSQL Connection Issues
- Verify PostgreSQL is running: `sudo systemctl status postgresql`
- Check connection: `psql -U postgres -h localhost`
- Review logs: `/var/log/postgresql/`

### MongoDB Connection Issues
- Verify MongoDB is running: `sudo systemctl status mongodb`
- Check connection: `mongo --host localhost --port 27017`
- Review logs: `/var/log/mongodb/mongod.log`

### Permission Issues
- Ensure database user has proper permissions
- Check firewall settings
- Verify network connectivity

## Migration (Future)

For database migrations, we'll use Alembic:

```bash
# Install Alembic
pip install alembic

# Initialize Alembic
alembic init alembic

# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head
```

## Backup & Restore

### PostgreSQL Backup
```bash
# Backup
pg_dump -U socialmedia social_media_db > backup.sql

# Restore
psql -U socialmedia social_media_db < backup.sql
```

### MongoDB Backup
```bash
# Backup
mongodump --db social_media_mongo --out ./backup

# Restore
mongorestore --db social_media_mongo ./backup/social_media_mongo
```

## Support

For issues or questions, check:
1. Application logs: `logs/app.log`
2. PostgreSQL logs: `/var/log/postgresql/`
3. MongoDB logs: `/var/log/mongodb/mongod.log`
