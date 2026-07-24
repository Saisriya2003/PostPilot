# Social Media Management Platform - Complete Documentation

## Table of Contents
1. [Project Overview](#1-project-overview)
2. [Technology Stack](#2-technology-stack)
3. [Complete Folder Structure](#3-complete-folder-structure)
4. [End-to-End Application Flow](#4-end-to-end-application-flow)
5. [Frontend Architecture](#5-frontend-architecture)
6. [Backend Architecture](#6-backend-architecture)
7. [Authentication & Authorization](#7-authentication--authorization)
8. [Database Design](#8-database-design)
9. [API Documentation](#9-api-documentation)
10. [AI Workflow](#10-ai-workflow)
11. [Complete Data Flow](#11-complete-data-flow)
12. [External Integrations](#12-external-integrations)
13. [Security](#13-security)
14. [Error Handling](#14-error-handling)
15. [Performance Optimizations](#15-performance-optimizations)
16. [Deployment](#16-deployment)
17. [Mermaid Diagrams](#17-mermaid-diagrams)
18. [Complete Request Lifecycle](#18-complete-request-lifecycle)
19. [Dependencies](#19-dependencies)
20. [Developer Guide](#20-developer-guide)

---

# 1. Project Overview

## Purpose
An AI-powered social media management platform that enables users to create, schedule, and publish content across multiple social media platforms (YouTube, Instagram, Facebook, Twitter, LinkedIn, TikTok) from a single unified interface.

## Business Problem It Solves
- **Time-consuming content creation**: Manual caption writing for each platform
- **Multi-platform management complexity**: Managing multiple social media accounts
- **Inconsistent posting schedules**: Missing optimal posting times
- **Video content optimization**: Difficulty extracting insights from video content
- **Engagement tracking**: Scattered analytics across platforms
- **Content repurposing**: Creating platform-specific variations manually

## Target Users
- Social media managers handling multiple client accounts
- Content creators and influencers
- Marketing teams in organizations
- Small businesses managing their social presence
- Agencies managing multiple brand accounts

## Key Features
1. **AI-Powered Video Analysis**: Automatic transcription, object detection, OCR
2. **Intelligent Caption Generation**: Platform-specific captions using Google Gemini AI
3. **Multi-Platform Publishing**: Post to 6+ platforms simultaneously
4. **Smart Scheduling**: Queue and schedule posts with timezone support
5. **Analytics Dashboard**: Unified metrics across all platforms
6. **Team Collaboration**: Organizations with role-based access
7. **OAuth Integration**: Secure platform authentication

---

# 2. Technology Stack

## Frontend Technologies

### Core Framework
- **React 18.3.1**: Component-based UI library
  - *Why*: Industry standard, large ecosystem, excellent performance
  - *Use*: Building interactive user interfaces with state management

- **Vite 6.3.5**: Build tool and dev server
  - *Why*: Lightning-fast HMR, optimized builds, better DX than CRA
  - *Use*: Development server, production builds, module bundling

- **TypeScript**: Type-safe JavaScript
  - *Why*: Catch errors at compile time, better IDE support
  - *Use*: Entire frontend codebase

### Routing & Navigation
- **React Router 7.13.0**: Client-side routing
  - *Why*: Declarative routing, nested routes, code splitting
  - *Use*: Multi-page navigation, protected routes

### UI Components & Styling
- **Tailwind CSS 4.1.12**: Utility-first CSS framework
  - *Why*: Rapid UI development, small bundle size, consistent design
  - *Use*: All component styling

- **Radix UI**: Unstyled, accessible component primitives
  - Components: Dialog, Dropdown, Popover, Select, Tabs, etc.
  - *Why*: Accessibility built-in, full keyboard navigation
  - *Use*: Complex interactive components

- **Lucide React 0.487.0**: Icon library
  - *Why*: Modern, consistent icons, tree-shakeable
  - *Use*: UI icons throughout application

### Form Management
- **React Hook Form 7.55.0**: Form validation and state
  - *Why*: Performant, minimal re-renders, intuitive API
  - *Use*: All forms (login, post creation, settings)

### Additional Libraries
- **Motion 12.23.24**: Animation library
  - *Why*: Smooth animations, gesture support
  - *Use*: Page transitions, UI micro-interactions

- **date-fns 3.6.0**: Date manipulation
  - *Why*: Lightweight, tree-shakeable, immutable
  - *Use*: Date formatting, timezone handling

- **Recharts 2.15.2**: Charting library
  - *Why*: React-native, composable, responsive
  - *Use*: Analytics dashboard visualizations

## Backend Technologies

### Core Framework
- **FastAPI 0.104.1**: Modern Python web framework
  - *Why*: Fast, automatic API docs, async support, type validation
  - *Use*: REST API endpoints, request handling

- **Uvicorn 0.24.0**: ASGI server
  - *Why*: High performance, supports async, WebSocket ready
  - *Use*: Running FastAPI application

### Database Layer
- **SQLAlchemy 2.0.23**: ORM for relational data
  - *Why*: Pythonic, supports migrations, connection pooling
  - *Use*: PostgreSQL models, queries, relationships

- **Psycopg2 2.9.9**: PostgreSQL adapter
  - *Why*: Reliable, performant, industry standard
  - *Use*: PostgreSQL database driver

- **PyMongo 4.6.0**: MongoDB driver
  - *Why*: Official driver, async support
  - *Use*: Storing unstructured analytics and logs

### Authentication & Security
- **Python-Jose 3.3.0**: JWT implementation
  - *Why*: Full JWT support, cryptographic operations
  - *Use*: Token generation, validation

- **Passlib 1.7.4**: Password hashing
  - *Why*: Multiple hashing algorithms, bcrypt support
  - *Use*: Password encryption, verification

### Video Processing & AI
- **OpenCV 4.8.1.78**: Computer vision
  - *Why*: Industry standard, extensive features
  - *Use*: Frame extraction, video manipulation

- **MoviePy 1.0.3**: Video editing
  - *Why*: Pythonic API, audio extraction
  - *Use*: Video duration, audio separation

- **OpenAI Whisper 20231117**: Speech-to-text
  - *Why*: State-of-the-art transcription, multi-language
  - *Use*: Video audio transcription

- **PyTorch 2.1.1**: Deep learning framework
  - *Why*: Required by Whisper, GPU acceleration
  - *Use*: Running AI models (Whisper, Transformers)

- **Transformers 4.36.0**: HuggingFace models
  - *Why*: Pre-trained models, easy integration
  - *Use*: BLIP2 vision model (image captioning)

- **EasyOCR 1.7.1**: Text detection in images
  - *Why*: Accurate, supports 80+ languages
  - *Use*: Extracting on-screen text from video frames

- **Google Generative AI 0.3.2**: Gemini API client
  - *Why*: State-of-the-art LLM, multi-modal support
  - *Use*: Caption generation, content suggestions

### Social Media APIs
- **Google API Client 2.108.0**: YouTube integration
  - *Why*: Official SDK, comprehensive
  - *Use*: YouTube video upload, OAuth

- **Google Auth Libraries**: OAuth 2.0 flow
  - `google-auth`, `google-auth-oauthlib`, `google-auth-httplib2`
  - *Use*: Social platform authentication

### Background Tasks
- **Celery 5.3.4**: Distributed task queue
  - *Why*: Reliable, scalable, monitoring tools
  - *Use*: Scheduled posts, async video processing

- **Redis 5.0.1**: Message broker & cache
  - *Why*: In-memory, pub/sub support, persistence
  - *Use*: Celery broker, caching, rate limiting

### HTTP & API
- **Requests 2.31.0**: HTTP library
  - *Why*: Simple, reliable
  - *Use*: External API calls

- **HTTPX 0.25.2**: Async HTTP client
  - *Why*: Async support, HTTP/2
  - *Use*: Async API requests

- **Pydantic 2.5.2**: Data validation
  - *Why*: FastAPI integration, type validation
  - *Use*: Request/response schemas

## Databases

### PostgreSQL
- **Purpose**: Primary relational database
- **Why Chosen**: ACID compliance, complex queries, relationships
- **What's Stored**:
  - User accounts and authentication
  - Posts and scheduling data
  - Social media accounts (OAuth tokens)
  - Analytics metrics
  - Organizations and team members

### MongoDB
- **Purpose**: Unstructured data storage
- **Why Chosen**: Flexible schema, handles JSON well
- **What's Stored**:
  - Video analysis results
  - AI model outputs
  - Detailed analytics logs
  - Platform-specific metadata

## Infrastructure & DevOps

### Development Tools
- **Python-dotenv**: Environment configuration
- **Python-dateutil & pytz**: Timezone handling

### Not Yet Implemented (Planned)
- Docker containerization
- CI/CD pipelines
- Cloud deployment (AWS/GCP)
- CDN for media files

---

# 3. Complete Folder Structure

## Backend Structure (`/backend`)

```
backend/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py              # Authentication endpoints (login, register, JWT)
│   │   │   ├── users.py             # User management endpoints
│   │   │   ├── posts.py             # Post CRUD operations
│   │   │   ├── scheduler.py         # Post scheduling endpoints
│   │   │   ├── media.py             # File upload and media management
│   │   │   ├── analytics.py         # Analytics and metrics endpoints
│   │   │   └── social_accounts.py   # Social platform OAuth & account management
│   │   └── __init__.py
│   ├── database/
│   │   ├── connection.py            # PostgreSQL connection and session management
│   │   ├── mongo_connection.py      # MongoDB connection
│   │   └── init_db.py               # Database initialization and seeding
│   ├── integrations/
│   │   ├── common/
│   │   │   ├── oauth.py             # Shared OAuth utilities
│   │   │   ├── rate_limiter.py      # API rate limiting logic
│   │   │   ├── token_manager.py     # Token refresh and validation
│   │   │   └── exceptions.py        # Integration-specific exceptions
│   │   ├── instagram/               # Instagram Graph API integration
│   │   ├── facebook/                # Facebook Graph API integration
│   │   ├── youtube/                 # YouTube Data API integration
│   │   ├── twitter/                 # Twitter API v2 integration
│   │   ├── linkedin/                # LinkedIn API integration
│   │   └── tiktok/                  # TikTok API integration
│   ├── models/
│   │   ├── base.py                  # SQLAlchemy models (17 tables)
│   │   ├── schemas.py               # Pydantic schemas for validation
│   │   └── __init__.py
│   ├── services/
│   │   ├── auth_service.py          # Authentication business logic
│   │   ├── post_service.py          # Post creation and publishing logic
│   │   ├── scheduler_service.py     # Celery task scheduling
│   │   ├── analytics_service.py     # Analytics aggregation
│   │   ├── video/
│   │   │   ├── pipeline.py          # Video analysis orchestration
│   │   │   ├── transcription.py     # Whisper audio transcription
│   │   │   ├── vision_analysis.py   # BLIP2 image/frame captioning
│   │   │   ├── ocr_service.py       # EasyOCR text detection
│   │   │   └── scene_detector.py    # Scene change detection
│   │   └── ai/
│   │       ├── gemini_service.py    # Gemini API for caption generation
│   │       └── prompt_templates.py  # AI prompt engineering
│   ├── utils/
│   │   ├── security.py              # Password hashing, JWT utilities
│   │   ├── validators.py            # Input validation helpers
│   │   ├── file_handler.py          # File upload/storage utilities
│   │   └── helpers.py               # General utility functions
│   ├── middleware/
│   │   ├── auth_middleware.py       # JWT verification middleware
│   │   └── error_handler.py         # Global error handling
│   ├── main.py                      # FastAPI application entry point
│   └── __init__.py
├── uploads/                         # Local file storage directory
├── tests/                           # Test files (not implemented)
├── .env                             # Environment variables (secrets)
├── .env.example                     # Example environment configuration
├── requirements.txt                 # Python dependencies
└── README.md                        # Backend-specific documentation
```

## Frontend Structure (`/frontend`)

```
frontend/
├── src/
│   ├── assets/                      # Static assets (images, icons, fonts)
│   ├── components/
│   │   ├── ui/                      # Reusable UI components (Radix-based)
│   │   │   ├── Button.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Dialog.tsx
│   │   │   ├── Select.tsx
│   │   │   ├── Tabs.tsx
│   │   │   └── ...
│   │   ├── layout/
│   │   │   ├── Header.tsx           # Top navigation bar
│   │   │   ├── Sidebar.tsx          # Left sidebar navigation
│   │   │   ├── Footer.tsx           # Footer component
│   │   │   └── Layout.tsx           # Main layout wrapper
│   │   └── shared/
│   │       ├── LoadingSpinner.tsx   # Loading states
│   │       ├── ErrorBoundary.tsx    # Error handling component
│   │       └── ProtectedRoute.tsx   # Auth-protected routes
│   ├── features/
│   │   ├── auth/
│   │   │   ├── pages/
│   │   │   │   ├── LoginPage.tsx    # Login form
│   │   │   │   └── RegisterPage.tsx # Registration form
│   │   │   ├── components/
│   │   │   │   └── AuthForm.tsx
│   │   │   └── hooks/
│   │   │       └── useAuth.ts       # Authentication logic
│   │   ├── posts/
│   │   │   ├── pages/
│   │   │   │   ├── PostsListPage.tsx     # All posts dashboard
│   │   │   │   ├── CreatePostPage.tsx    # Multi-step post creation
│   │   │   │   ├── CustomizePage.tsx     # Caption customization
│   │   │   │   └── PublishPage.tsx       # Platform selection & publish
│   │   │   ├── components/
│   │   │   │   ├── VideoUpload.tsx       # Drag & drop video upload
│   │   │   │   ├── CaptionEditor.tsx     # Text editor with hashtags
│   │   │   │   ├── PlatformSelector.tsx  # Multi-platform checkboxes
│   │   │   │   └── PostCard.tsx          # Individual post display
│   │   │   └── hooks/
│   │   │       └── usePosts.ts           # Posts CRUD operations
│   │   ├── analytics/
│   │   │   ├── pages/
│   │   │   │   └── AnalyticsDashboard.tsx # Charts and metrics
│   │   │   └── components/
│   │   │       ├── EngagementChart.tsx    # Recharts visualizations
│   │   │       └── MetricsCard.tsx        # KPI cards
│   │   ├── accounts/
│   │   │   ├── pages/
│   │   │   │   └── SocialAccountsPage.tsx # Connect platforms
│   │   │   └── components/
│   │   │       └── PlatformCard.tsx       # OAuth connection buttons
│   │   └── scheduler/
│   │       ├── pages/
│   │       │   └── SchedulerPage.tsx      # Calendar view
│   │       └── components/
│   │           └── CalendarView.tsx       # Scheduling interface
│   ├── lib/
│   │   ├── api.ts                   # Axios instance configuration
│   │   ├── utils.ts                 # Utility functions
│   │   └── constants.ts             # App constants
│   ├── hooks/
│   │   ├── useApi.ts                # API request hook
│   │   └── useToast.ts              # Toast notification hook
│   ├── types/
│   │   ├── api.ts                   # API response types
│   │   ├── models.ts                # Domain model types
│   │   └── index.ts
│   ├── App.tsx                      # Root component
│   ├── main.tsx                     # React entry point
│   └── index.css                    # Global styles (Tailwind)
├── public/                          # Static public files
├── index.html                       # HTML template
├── package.json                     # Node dependencies
├── vite.config.ts                   # Vite configuration
├── tailwind.config.js               # Tailwind CSS configuration
├── tsconfig.json                    # TypeScript configuration
└── README.md                        # Frontend-specific documentation
```

## Key Directory Responsibilities

### Backend
- **`app/api/v1/`**: RESTful API endpoints, one file per resource
- **`app/services/`**: Business logic layer, isolated from HTTP concerns
- **`app/models/`**: Database schemas and validation models
- **`app/integrations/`**: Third-party API wrappers (social platforms)
- **`app/database/`**: Database connection and initialization
- **`app/utils/`**: Shared helper functions
- **`uploads/`**: Temporary storage for uploaded videos

### Frontend
- **`src/features/`**: Feature-based organization (auth, posts, analytics)
- **`src/components/ui/`**: Reusable presentational components
- **`src/components/layout/`**: App-wide layout components
- **`src/hooks/`**: Custom React hooks for shared logic
- **`src/lib/`**: Core utilities and configurations
- **`src/types/`**: TypeScript type definitions

---

# 4. End-to-End Application Flow

## Complete User Journey

### 1. Authentication Flow
1. User opens application → Redirected to `/login`
2. User enters email and password
3. Frontend sends `POST /api/v1/auth/login`
4. Backend validates credentials, generates JWT token
5. Frontend stores token in localStorage
6. User redirected to `/dashboard`

### 2. Account Connection Flow
1. User navigates to "Connect Accounts" page
2. Clicks "Connect Instagram" button
3. Frontend redirects to Instagram OAuth URL
4. User authorizes app on Instagram
5. Instagram redirects back with auth code
6. Backend exchanges code for access token
7. Token stored in `social_accounts` table
8. Account appears as "Connected" in UI

### 3. Video Upload & Analysis Flow (Core Feature)
1. User clicks "Create Post" → Navigates to `/posts/create`
2. User drags video file onto upload area
3. Frontend uploads video via `POST /api/v1/media/upload`
4. Backend saves video to `uploads/` directory
5. Backend triggers video analysis pipeline:
   - **Step 1**: Extract audio using MoviePy
   - **Step 2**: Transcribe audio with Whisper model
   - **Step 3**: Extract key frames (1 per second) with OpenCV
   - **Step 4**: Run BLIP2 on frames to detect objects/scenes
   - **Step 5**: Run EasyOCR on frames to extract on-screen text
   - **Step 6**: Store analysis in MongoDB
6. Frontend receives `media_id` and analysis results
7. User clicks "Continue" → Navigates to `/posts/customize`

### 4. Caption Generation Flow (AI-Powered)
1. Customize page loads video analysis data
2. User selects target platforms (Instagram, YouTube, etc.)
3. Frontend sends `POST /api/v1/posts/generate-captions` with:
   - Transcript text
   - Detected objects/scenes
   - OCR text
   - Selected platforms
4. Backend constructs Gemini prompt:
   ```
   Create engaging captions for [platforms]
   Video content: [transcript + objects + text]
   Include: 3 captions per platform, relevant hashtags, emojis
   ```
5. Gemini API generates platform-specific captions
6. Backend returns structured JSON:
   ```json
   {
     "instagram": {"caption": "...", "hashtags": ["#tech", "#ai"]},
     "youtube": {"title": "...", "description": "..."}
   }
   ```
7. Frontend displays generated captions in editable text fields
8. User customizes captions, adds personal touch
9. User clicks "Next" → Navigates to `/posts/publish`

### 5. Post Publishing Flow
1. Publish page displays platform-specific previews
2. User reviews caption for each platform
3. User chooses:
   - **Option A**: Publish immediately
   - **Option B**: Schedule for specific date/time
4. User clicks "Publish" button
5. Frontend sends `POST /api/v1/posts` with:
   - Media IDs
   - Captions per platform
   - Selected platforms
   - Schedule time (if applicable)
6. Backend creates `Post` record in PostgreSQL
7. Backend creates `PostPlatform` records for each platform
8. **If immediate**:
   - Backend publishes to each platform's API
   - Updates `status` to "published"
9. **If scheduled**:
   - Backend creates `Schedule` record
   - Celery task queued for future execution
10. User redirected to `/posts` with success message

### 6. Scheduled Post Execution (Background)
1. Celery worker checks `schedules` table every minute
2. Finds posts where `scheduled_at` <= now and `is_sent = false`
3. For each post:
   - Loads post data and media
   - Calls platform-specific publishing service
   - Updates `is_sent = true` and `sent_at`
   - Updates `PostPlatform` status to "published"
   - Sends notification to user
4. On failure:
   - Increments `retry_count`
   - Reschedules if retries < `max_retries`
   - Marks as "failed" if max retries exceeded

### 7. Analytics Sync Flow
1. Celery task runs daily at 2 AM
2. For each connected social account:
   - Fetches latest metrics from platform API
   - Stores in `analytics` table
   - Updates aggregated metrics in `posts` table
3. User views analytics dashboard → Sees updated charts

---

# 5. Frontend Architecture

## Routing Structure

```typescript
// Main routes defined in App.tsx
<Routes>
  <Route path="/login" element={<LoginPage />} />
  <Route path="/register" element={<RegisterPage />} />
  
  {/* Protected routes require authentication */}
  <Route element={<ProtectedRoute />}>
    <Route path="/" element={<Layout />}>
      <Route index element={<Navigate to="/dashboard" />} />
      <Route path="dashboard" element={<DashboardPage />} />
      <Route path="posts" element={<PostsListPage />} />
      <Route path="posts/create" element={<CreatePostPage />} />
      <Route path="posts/customize" element={<CustomizePage />} />
      <Route path="posts/publish" element={<PublishPage />} />
      <Route path="scheduler" element={<SchedulerPage />} />
      <Route path="analytics" element={<AnalyticsDashboard />} />
      <Route path="accounts" element={<SocialAccountsPage />} />
      <Route path="settings" element={<SettingsPage />} />
    </Route>
  </Route>
</Routes>
```

## State Management

No external state management library used. State handled via:
- **React useState**: Component-level state
- **React Context**: Authentication context (user, token)
- **React Router**: Navigation state (location, params)
- **Local Storage**: Persisting JWT token

### Authentication Context Pattern

```typescript
// Simplified authentication context
const AuthContext = React.createContext({
  user: null,
  token: null,
  login: (email, password) => {},
  logout: () => {},
  isAuthenticated: false
});

// Used in components
const { user, login, logout } = useAuth();
```

## API Communication

Centralized API client using Axios:

```typescript
// lib/api.ts
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Interceptor adds JWT to all requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});
```

## Form Validation

Using React Hook Form with built-in validation:

```typescript
// Example: Login form validation
const { register, handleSubmit, formState: { errors } } = useForm({
  defaultValues: {
    email: '',
    password: ''
  }
});

<input
  {...register('email', {
    required: 'Email is required',
    pattern: {
      value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
      message: 'Invalid email address'
    }
  })}
/>
{errors.email && <span>{errors.email.message}</span>}
```

## Component Architecture

### Page Components
- Entry points for routes
- Handle data fetching
- Manage page-level state
- Example: `CreatePostPage.tsx`

### Feature Components
- Encapsulate specific functionality
- Reusable within feature domain
- Example: `VideoUpload.tsx`, `CaptionEditor.tsx`

### UI Components (`components/ui/`)
- Pure presentational components
- Highly reusable
- Based on Radix UI primitives
- Example: `Button.tsx`, `Dialog.tsx`

### Layout Components
- Structure the application shell
- Example: `Header.tsx`, `Sidebar.tsx`, `Layout.tsx`

---

# 6. Backend Architecture

## Entry Point: `main.py`

FastAPI application with lifecycle management:

```python
app = FastAPI(
    title="Social Media Management Platform",
    description="AI-powered social media management",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Startup: Initialize databases
@app.on_event("startup")
async def startup_event():
    init_postgres_db()      # Create tables if not exist
    seed_default_platforms() # Insert platform records
    init_mongodb()          # Connect to MongoDB

# Shutdown: Close connections
@app.on_event("shutdown")
async def shutdown_event():
    close_db_connection()
    close_mongo_connection()
```

## API Structure

### Router Organization
7 versioned routers under `/api/v1/`:

1. **`auth.py`**: Authentication endpoints
   - `POST /api/v1/auth/register`
   - `POST /api/v1/auth/login`
   - `POST /api/v1/auth/refresh`
   - `POST /api/v1/auth/logout`

2. **`users.py`**: User management
   - `GET /api/v1/users/me`
   - `PUT /api/v1/users/me`
   - `DELETE /api/v1/users/me`

3. **`posts.py`**: Post CRUD operations
   - `GET /api/v1/posts` - List posts with filters
   - `POST /api/v1/posts` - Create post
   - `POST /api/v1/posts/upload` - Upload video & analyze
   - `POST /api/v1/posts/caption-suggestions` - Generate captions
   - `POST /api/v1/posts/{id}/publish` - Publish post
   - `POST /api/v1/posts/{id}/schedule` - Schedule post
   - `GET /api/v1/posts/{id}/status` - Get publication status

4. **`scheduler.py`**: Scheduling operations
   - `GET /api/v1/scheduler/scheduled` - Get scheduled posts
   - `PUT /api/v1/scheduler/{id}` - Update schedule
   - `DELETE /api/v1/scheduler/{id}` - Cancel schedule

5. **`media.py`**: File uploads
   - `POST /api/v1/media/upload` - Upload file
   - `GET /api/v1/media/{id}` - Get media details
   - `DELETE /api/v1/media/{id}` - Delete media

6. **`analytics.py`**: Metrics and reporting
   - `GET /api/v1/analytics/overview` - Dashboard metrics
   - `GET /api/v1/analytics/posts/{id}` - Post-specific analytics
   - `GET /api/v1/analytics/accounts/{id}` - Account performance

7. **`social_accounts.py`**: Platform connections
   - `GET /api/v1/social-accounts` - List connected accounts
   - `POST /api/v1/social-accounts/connect` - Initiate OAuth
   - `GET /api/v1/social-accounts/callback` - OAuth callback
   - `DELETE /api/v1/social-accounts/{id}` - Disconnect account

## Services Layer (Business Logic)

### Video Analysis Pipeline (`services/video/pipeline.py`)

Orchestrates multi-step video processing:

```python
async def analyze_video_file(upload_file, tone, mode, existing_caption):
    """
    8-step video analysis pipeline:
    
    1. Save uploaded video to temp directory
    2. Get video duration (MoviePy)
    3. Extract frames at 1 FPS (OpenCV)
    4. Select 3-5 key frames (histogram-based selection)
    5. Extract audio track (MoviePy)
    6. Transcribe audio (Whisper small model)
    7. Analyze frames (BLIP2 for objects, EasyOCR for text)
    8. Generate captions (Gemini API)
    
    Returns:
        {
            "caption": "AI-generated caption",
            "hashtags": ["#ai", "#tech"],
            "title": "Video title",
            "cta": "Call to action",
            "emojiSuggestions": ["🔥", "💡"],
            "analysis": {
                "transcript": "...",
                "objects_detected": [...],
                "text_detected": [...],
                "duration": 45.2
            }
        }
    """
```

**Pipeline Components:**

- **`frame_extractor.py`**: Extracts frames using OpenCV
- **`frame_selector.py`**: Selects diverse key frames using histogram analysis
- **`transcript_service.py`**: Whisper audio transcription with speaker diarization
- **`vision_analysis.py`**: BLIP2 image captioning
- **`ocr_service.py`**: EasyOCR text detection
- **`caption_service.py`**: Gemini caption generation
- **`aggregator.py`**: Combines all insights

### Publishing Service (`services/publishing_service.py`)

Handles multi-platform publishing:

```python
class PublishingService:
    def __init__(self, db_session):
        self.db = db_session
        self.integrations = {
            'youtube': YouTubeIntegration(),
            'instagram': InstagramIntegration(),
            'facebook': FacebookIntegration(),
            'twitter': TwitterIntegration(),
            'linkedin': LinkedInIntegration(),
            'tiktok': TikTokIntegration()
        }
    
    async def publish_post(self, post_id, platform_ids=None):
        """
        Publishes post to specified platforms
        
        For each platform:
        1. Get platform-specific credentials from social_accounts
        2. Format content (caption, media) per platform requirements
        3. Call platform API
        4. Update PostPlatform status
        5. Store external_post_id and external_url
        """
```

### Authentication Service (`services/auth_service.py`)

JWT-based authentication:

```python
def create_access_token(user_id: int) -> str:
    """Generate JWT token valid for 7 days"""
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password using bcrypt"""
    return pwd_context.verify(plain_password, hashed_password)
```

## Middleware

### Authentication Middleware
JWT verification for protected endpoints:

```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Extracts user from JWT token
    Used as dependency in protected routes
    """
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(401, "Invalid authentication")
    return user
```

## Database Connection Management

### PostgreSQL (`database/connection.py`)

SQLAlchemy engine with connection pooling:

```python
DATABASE_URL = f"postgresql://{user}:{password}@{host}:{port}/{database}"

engine = create_engine(
    DATABASE_URL,
    pool_size=10,          # Connection pool size
    max_overflow=20,       # Max connections beyond pool_size
    pool_pre_ping=True,    # Verify connections before use
    echo=False             # Disable SQL logging
)

SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    """FastAPI dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### MongoDB (`database/mongo_connection.py`)

Stores unstructured data:

```python
MONGODB_URL = f"mongodb://{username}:{password}@{host}:{port}/"

client = MongoClient(MONGODB_URL)
db = client["social_media_db"]

# Collections:
# - video_analysis: Video processing results
# - ai_logs: AI model responses
# - analytics_raw: Raw platform API responses
```

---

# 7. Authentication & Authorization

## Authentication Flow

### Registration Process

1. User submits email and password to `POST /api/v1/auth/register`
2. Backend validates:
   - Email format and uniqueness
   - Password strength (min 8 characters)
3. Password hashed using bcrypt:
   ```python
   hashed_password = pwd_context.hash(password)
   ```
4. User record created in `users` table
5. JWT token generated and returned
6. Frontend stores token in localStorage
7. User automatically logged in

### Login Process

1. User submits credentials to `POST /api/v1/auth/login`
2. Backend validates:
   - Email exists
   - Password matches using `verify_password()`
3. JWT token generated with user ID in payload
4. Token returned to frontend
5. Frontend stores token and redirects to dashboard

### JWT Token Structure

```json
{
  "sub": "123",  // User ID
  "exp": 1735689600,  // Expiration timestamp (7 days)
  "iat": 1735084800   // Issued at timestamp
}
```

### Protected Route Authorization

**Frontend:**
```typescript
const ProtectedRoute = () => {
  const { isAuthenticated } = useAuth();
  
  if (!isAuthenticated) {
    return <Navigate to="/login" />;
  }
  
  return <Outlet />;  // Render child routes
};
```

**Backend:**
```python
@router.get("/posts")
def list_posts(
    current_user: User = Depends(get_current_user),  # JWT validation
    db: Session = Depends(get_db)
):
    # Only authenticated users can access
    posts = db.query(Post).filter(Post.user_id == current_user.id).all()
    return posts
```

## Authorization Levels

### User Roles (Enum)
- **ADMIN**: Full system access, manage all organizations
- **MANAGER**: Manage organization, invite users, all posts
- **EDITOR**: Create, edit, publish posts
- **VIEWER**: View-only access to posts and analytics

### Organization-Based Access

Users can belong to multiple organizations with different roles:

```sql
-- TeamMember table
user_id = 1
organization_id = 5
role = 'editor'  -- This user is an editor in org 5

user_id = 1
organization_id = 7
role = 'admin'   -- Same user is admin in org 7
```

### Permission Checks

```python
def require_role(required_role: UserRoleEnum):
    """Decorator to enforce role-based access"""
    def decorator(func):
        async def wrapper(
            current_user: User = Depends(get_current_user),
            org_id: int = None,
            *args, **kwargs
        ):
            # Get user's role in this organization
            membership = db.query(TeamMember).filter(
                TeamMember.user_id == current_user.id,
                TeamMember.organization_id == org_id
            ).first()
            
            if not membership or membership.role != required_role:
                raise HTTPException(403, "Insufficient permissions")
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

## Token Refresh Strategy

- Access tokens expire after 7 days
- Refresh endpoint: `POST /api/v1/auth/refresh`
- Frontend checks token expiration before requests
- Auto-logout on expired token

## Social Platform OAuth

Separate from user authentication. Manages platform-specific tokens:

1. User clicks "Connect Instagram"
2. Backend generates OAuth URL with state parameter
3. User redirected to Instagram authorization page
4. Instagram redirects back with auth code
5. Backend exchanges code for access_token and refresh_token
6. Tokens stored in `social_accounts` table
7. `token_expires_at` tracked for auto-refresh

---

# 8. Database Design

## PostgreSQL Schema (17 Tables)

### Core Entities

#### `users` Table
Primary user accounts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| email | VARCHAR(255) | UNIQUE, NOT NULL | User email |
| hashed_password | VARCHAR(255) | NOT NULL | Bcrypt hash |
| name | VARCHAR(255) | NULL | Display name |
| avatar_url | VARCHAR(500) | NULL | Profile picture |
| is_active | BOOLEAN | DEFAULT true | Account status |
| is_superuser | BOOLEAN | DEFAULT false | Admin flag |
| email_verified | BOOLEAN | DEFAULT false | Email confirmation |
| two_factor_enabled | BOOLEAN | DEFAULT false | 2FA status |
| last_login | DATETIME | NULL | Last login time |
| created_at | DATETIME | DEFAULT NOW | Account creation |
| updated_at | DATETIME | AUTO UPDATE | Last modification |

**Relationships:**
- 1:N with `posts`, `social_accounts`, `media`, `notifications`
- N:M with `organizations` through `team_members`

---

#### `organizations` Table
Workspaces for team collaboration.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| name | VARCHAR(255) | NOT NULL | Organization name |
| slug | VARCHAR(255) | UNIQUE, NOT NULL | URL-friendly identifier |
| description | TEXT | NULL | Organization bio |
| logo_url | VARCHAR(500) | NULL | Logo image |
| plan | VARCHAR(50) | DEFAULT 'free' | Subscription tier |
| is_active | BOOLEAN | DEFAULT true | Active status |
| created_at | DATETIME | DEFAULT NOW | Creation time |
| updated_at | DATETIME | AUTO UPDATE | Last modification |

**Plans:** `free`, `pro`, `enterprise`

---

#### `team_members` Table
Many-to-many relationship with roles between `users` and `organizations`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| user_id | INTEGER | FK(users.id) | User reference |
| organization_id | INTEGER | FK(organizations.id) | Organization reference |
| role | ENUM | NOT NULL | User role in org |
| status | VARCHAR(50) | DEFAULT 'active' | Membership status |
| invited_by | INTEGER | FK(users.id), NULL | Inviter reference |
| joined_at | DATETIME | DEFAULT NOW | Join timestamp |

**Unique Constraint:** `(user_id, organization_id)` - user can't join org twice

---

#### `platforms` Table
Social media platform definitions (seeded at startup).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| name | VARCHAR(100) | UNIQUE, NOT NULL | Platform name |
| platform_type | ENUM | UNIQUE, NOT NULL | Platform identifier |
| icon | VARCHAR(50) | NULL | Icon class |
| color | VARCHAR(20) | NULL | Brand color |
| is_active | BOOLEAN | DEFAULT true | Enabled status |
| api_version | VARCHAR(50) | NULL | API version in use |

**Platform Types (Enum):**
- `instagram`, `facebook`, `twitter`, `linkedin`, `youtube`, `tiktok`

**Default Records:**
```sql
INSERT INTO platforms (name, platform_type, icon, color, is_active) VALUES
('Instagram', 'instagram', 'instagram', '#E4405F', true),
('Facebook', 'facebook', 'facebook', '#1877F2', true),
('Twitter', 'twitter', 'twitter', '#1DA1F2', true),
('LinkedIn', 'linkedin', 'linkedin', '#0A66C2', true),
('YouTube', 'youtube', 'youtube', '#FF0000', true),
('TikTok', 'tiktok', 'tiktok', '#000000', true);
```

---

#### `social_accounts` Table
Connected social media accounts with OAuth tokens.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| user_id | INTEGER | FK(users.id) | Owner user |
| organization_id | INTEGER | FK(organizations.id), NULL | Organization ownership |
| platform_id | INTEGER | FK(platforms.id) | Platform reference |
| account_id | VARCHAR(255) | NOT NULL | Platform's account ID |
| username | VARCHAR(255) | NOT NULL | Display username |
| display_name | VARCHAR(255) | NULL | Full name |
| avatar_url | VARCHAR(500) | NULL | Profile picture |
| followers_count | INTEGER | DEFAULT 0 | Follower count |
| access_token | TEXT | NOT NULL | OAuth access token |
| refresh_token | TEXT | NULL | OAuth refresh token |
| token_expires_at | DATETIME | NULL | Token expiration |
| is_active | BOOLEAN | DEFAULT true | Active flag |
| is_connected | BOOLEAN | DEFAULT true | Connection status |
| last_synced | DATETIME | NULL | Last data sync |
| account_metadata | JSON | NULL | Platform-specific data |

**Unique Constraint:** `(platform_id, account_id)` - one account per platform

---

#### `posts` Table
Social media posts (drafts, scheduled, published).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| user_id | INTEGER | FK(users.id) | Creator user |
| organization_id | INTEGER | FK(organizations.id), NULL | Organization ownership |
| title | VARCHAR(500) | NULL | Post title |
| caption | TEXT | NOT NULL | Post caption/description |
| content | TEXT | NULL | Additional content |
| status | ENUM | DEFAULT 'draft' | Post status |
| published_at | DATETIME | NULL | Publication timestamp |
| scheduled_for | DATETIME | NULL | Scheduled time |
| total_views | INTEGER | DEFAULT 0 | Aggregated views |
| total_likes | INTEGER | DEFAULT 0 | Aggregated likes |
| total_comments | INTEGER | DEFAULT 0 | Aggregated comments |
| total_shares | INTEGER | DEFAULT 0 | Aggregated shares |
| engagement_rate | FLOAT | DEFAULT 0.0 | Calculated metric |
| post_metadata | JSON | NULL | Video analysis, AI data |

**Status Enum:** `draft`, `scheduled`, `published`, `failed`, `archived`

**Indexes:**
- `status` (filtered queries)
- `scheduled_for` (scheduler lookups)
- `created_at` (ordering)

---

#### `post_platforms` Table
Many-to-many: posts published to specific platforms.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| post_id | INTEGER | FK(posts.id) | Post reference |
| platform_id | INTEGER | FK(platforms.id) | Platform reference |
| social_account_id | INTEGER | FK(social_accounts.id) | Account used |
| external_post_id | VARCHAR(255) | NULL | Platform's post ID |
| external_url | VARCHAR(500) | NULL | Post URL |
| status | ENUM | DEFAULT 'scheduled' | Publication status |
| published_at | DATETIME | NULL | Publication time |
| views | INTEGER | DEFAULT 0 | Platform-specific views |
| likes | INTEGER | DEFAULT 0 | Platform-specific likes |
| comments | INTEGER | DEFAULT 0 | Platform-specific comments |
| shares | INTEGER | DEFAULT 0 | Platform-specific shares |
| error_message | TEXT | NULL | Failure reason |
| retry_count | INTEGER | DEFAULT 0 | Retry attempts |

**Purpose:** Tracks per-platform publication status and metrics.

---

#### `media` Table
Uploaded files (images, videos, documents).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| user_id | INTEGER | FK(users.id) | Uploader |
| post_id | INTEGER | FK(posts.id), NULL | Associated post |
| filename | VARCHAR(500) | NOT NULL | Stored filename |
| original_filename | VARCHAR(500) | NOT NULL | Original name |
| file_path | VARCHAR(1000) | NOT NULL | Path or URL |
| file_url | VARCHAR(1000) | NULL | Public URL |
| media_type | ENUM | NOT NULL | File type |
| mime_type | VARCHAR(100) | NOT NULL | MIME type |
| file_size | INTEGER | NOT NULL | Size in bytes |
| width | INTEGER | NULL | Image/video width |
| height | INTEGER | NULL | Image/video height |
| duration | FLOAT | NULL | Video duration (seconds) |
| thumbnail_url | VARCHAR(1000) | NULL | Preview image |
| storage_provider | VARCHAR(50) | DEFAULT 'local' | Storage location |
| storage_key | VARCHAR(500) | NULL | Cloud storage key |
| media_metadata | JSON | NULL | EXIF, video analysis |

**Media Type Enum:** `image`, `video`, `gif`, `document`

---

#### `schedules` Table
Post scheduling information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| post_id | INTEGER | FK(posts.id) | Post to publish |
| scheduled_at | DATETIME | NOT NULL | Execution time |
| timezone | VARCHAR(50) | DEFAULT 'UTC' | User timezone |
| is_sent | BOOLEAN | DEFAULT false | Execution flag |
| sent_at | DATETIME | NULL | Actual publish time |
| retry_count | INTEGER | DEFAULT 0 | Retry attempts |
| max_retries | INTEGER | DEFAULT 3 | Retry limit |
| last_retry_at | DATETIME | NULL | Last retry time |
| error_message | TEXT | NULL | Failure reason |

**Celery Integration:** Worker queries `WHERE scheduled_at <= NOW() AND is_sent = false`

---

#### `analytics` Table
Performance metrics (post-level and account-level).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment |
| post_id | INTEGER | FK(posts.id), NULL | Post reference |
| social_account_id | INTEGER | FK(social_accounts.id) | Account reference |
| date | DATETIME | NOT NULL | Metric date |
| period | VARCHAR(20) | DEFAULT 'daily' | Aggregation period |
| impressions | INTEGER | DEFAULT 0 | Total impressions |
| reach | INTEGER | DEFAULT 0 | Unique reach |
| views | INTEGER | DEFAULT 0 | Video views |
| likes | INTEGER | DEFAULT 0 | Likes count |
| comments | INTEGER | DEFAULT 0 | Comments count |
| shares | INTEGER | DEFAULT 0 | Shares count |
| saves | INTEGER | DEFAULT 0 | Saves count |
| clicks | INTEGER | DEFAULT 0 | Link clicks |
| engagement_rate | FLOAT | DEFAULT 0.0 | Calculated % |
| click_through_rate | FLOAT | DEFAULT 0.0 | CTR % |
| followers_gained | INTEGER | DEFAULT 0 | New followers |
| followers_lost | INTEGER | DEFAULT 0 | Unfollows |
| total_followers | INTEGER | DEFAULT 0 | Total count |
| analytics_metadata | JSON | NULL | Additional data |

**Indexes:**
- `(social_account_id, date)` - account timeline queries
- `(post_id, date)` - post performance queries

---

### Supporting Tables

#### `tags` Table
Hashtags and categories.

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PRIMARY KEY |
| name | VARCHAR(100) | UNIQUE, NOT NULL |
| color | VARCHAR(20) | NULL |
| description | TEXT | NULL |
| usage_count | INTEGER | DEFAULT 0 |

**Many-to-many** with `posts` through `post_tags` junction table.

---

#### `notifications` Table
User notifications.

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PRIMARY KEY |
| user_id | INTEGER | FK(users.id) |
| notification_type | ENUM | NOT NULL |
| title | VARCHAR(255) | NOT NULL |
| message | TEXT | NOT NULL |
| is_read | BOOLEAN | DEFAULT false |
| read_at | DATETIME | NULL |
| action_url | VARCHAR(500) | NULL |
| related_entity_type | VARCHAR(50) | NULL |
| related_entity_id | INTEGER | NULL |

**Types:** `post_published`, `post_failed`, `post_scheduled`, `comment_received`, `account_connected`, `team_invite`

---

#### `queue_items` Table
Publishing queue for background workers.

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PRIMARY KEY |
| post_id | INTEGER | FK(posts.id) |
| platform_id | INTEGER | FK(platforms.id) |
| status | ENUM | DEFAULT 'pending' |
| priority | INTEGER | DEFAULT 0 |
| worker_id | VARCHAR(255) | NULL |
| locked_at | DATETIME | NULL |
| scheduled_at | DATETIME | NOT NULL |
| started_at | DATETIME | NULL |
| completed_at | DATETIME | NULL |
| retry_count | INTEGER | DEFAULT 0 |
| max_retries | INTEGER | DEFAULT 3 |
| error_message | TEXT | NULL |

**Status Enum:** `pending`, `processing`, `completed`, `failed`, `retrying`

---

#### `comments` Table
Synced comments from social platforms.

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PRIMARY KEY |
| post_id | INTEGER | FK(posts.id) |
| external_comment_id | VARCHAR(255) | NULL |
| author_name | VARCHAR(255) | NOT NULL |
| author_username | VARCHAR(255) | NULL |
| content | TEXT | NOT NULL |
| likes_count | INTEGER | DEFAULT 0 |
| is_reply | BOOLEAN | DEFAULT false |
| parent_comment_id | INTEGER | FK(comments.id), NULL |
| is_hidden | BOOLEAN | DEFAULT false |
| is_spam | BOOLEAN | DEFAULT false |
| commented_at | DATETIME | NOT NULL |

---

#### `audit_logs` Table
Action history for compliance.

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PRIMARY KEY |
| user_id | INTEGER | FK(users.id), NULL |
| action | VARCHAR(100) | NOT NULL |
| entity_type | VARCHAR(50) | NOT NULL |
| entity_id | INTEGER | NULL |
| ip_address | VARCHAR(50) | NULL |
| user_agent | VARCHAR(500) | NULL |
| old_values | JSON | NULL |
| new_values | JSON | NULL |
| additional_metadata | JSON | NULL |
| created_at | DATETIME | DEFAULT NOW |

---

## MongoDB Schema

### Collection: `video_analysis`

Stores comprehensive video processing results.

```json
{
  "_id": ObjectId("..."),
  "media_id": 123,
  "post_id": 456,
  "filename": "example.mp4",
  "duration_seconds": 45.2,
  "transcript": {
    "full_text": "Transcribed audio content...",
    "language": "en",
    "speaker_segments": [
      {
        "speaker": "SPEAKER_01",
        "text": "Hello everyone...",
        "start": 0.0,
        "end": 3.5
      }
    ]
  },
  "visual_analysis": {
    "frames_extracted": 12,
    "frames_analyzed": 3,
    "objects_detected": ["person", "laptop", "office"],
    "scenes": [
      {
        "timestamp": 5.0,
        "description": "Person working on laptop in modern office",
        "confidence": 0.92
      }
    ],
    "text_detected": ["WELCOME", "2024"],
    "ocr_results": [
      {
        "text": "WELCOME",
        "confidence": 0.95,
        "bbox": [100, 200, 300, 250],
        "frame_index": 2
      }
    ]
  },
  "ai_generated": {
    "caption": "Exciting tech update!...",
    "hashtags": ["#tech", "#ai", "#innovation"],
    "title": "AI-Powered Productivity Tools",
    "cta": "Learn more in the link below",
    "emoji_suggestions": ["🚀", "💡", "🔥"]
  },
  "processing_metadata": {
    "whisper_model": "small",
    "blip2_model": "Salesforce/blip2-opt-2.7b",
    "gemini_model": "gemini-2.5-flash",
    "processing_time_seconds": 12.4,
    "gpu_used": true
  },
  "created_at": ISODate("2024-01-15T10:30:00Z")
}
```

### Collection: `ai_logs`

Logs all AI API calls for debugging and cost tracking.

```json
{
  "_id": ObjectId("..."),
  "service": "gemini",
  "model": "gemini-2.5-flash",
  "prompt": "Generate captions for video about...",
  "response": {...},
  "tokens_used": {
    "input": 150,
    "output": 80
  },
  "cost_usd": 0.0015,
  "latency_ms": 850,
  "user_id": 123,
  "timestamp": ISODate("2024-01-15T10:30:00Z")
}
```

---

## Database Relationships Diagram (Text)

```
users (1) ───────── (N) posts
users (1) ───────── (N) social_accounts
users (1) ───────── (N) media
users (N) ───<>──── (N) organizations  [through team_members]

organizations (1) ── (N) posts
organizations (1) ── (N) social_accounts

posts (1) ────────── (N) post_platforms
posts (1) ────────── (N) media
posts (1) ────────── (N) schedules
posts (1) ────────── (N) analytics
posts (N) ───<>───── (N) tags  [through post_tags]

platforms (1) ────── (N) social_accounts
platforms (1) ────── (N) post_platforms

social_accounts (1) ─ (N) post_platforms
social_accounts (1) ─ (N) analytics
```

---

# 9. API Documentation

Base URL: `http://localhost:8000/api/v1`

## Authentication Endpoints

### POST `/auth/signup`
Create a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123",
  "name": "John Doe"
}
```

**Response (200):**
```json
{
  "status": "ok",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "John Doe"
  }
}
```

**Processing Steps:**
1. Validate email format and uniqueness
2. Hash password using bcrypt
3. Create user record in database
4. Generate JWT token
5. Return user data and token

**Errors:**
- 400: Email already registered
- 400: Invalid email format
- 400: Password too weak

---

### POST `/auth/login`
Authenticate user and get access token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "John Doe"
  }
}
```

**Processing Steps:**
1. Look up user by email
2. Verify password hash
3. Update `last_login` timestamp
4. Generate JWT with 7-day expiration
5. Return token and user data

**Errors:**
- 401: Invalid credentials
- 403: Account inactive

---

## Post Management Endpoints

### GET `/posts`
List posts with filtering and pagination.

**Query Parameters:**
- `status` (optional): Filter by status (`draft`, `scheduled`, `published`)
- `start_date` (optional): Filter scheduled_for >= date (ISO format)
- `end_date` (optional): Filter scheduled_for <= date (ISO format)
- `user_id` (optional): Filter by user
- `skip` (optional): Pagination offset (default: 0)
- `limit` (optional): Results per page (default: 100, max: 100)

**Example Request:**
```
GET /posts?status=published&user_id=1&skip=0&limit=10
```

**Response (200):**
```json
[
  {
    "id": 1,
    "title": "My First Post",
    "caption": "Excited to share this!",
    "status": "published",
    "user_id": 1,
    "scheduled_for": "2024-01-15T10:00:00Z",
    "created_at": "2024-01-10T08:30:00Z",
    "post_metadata": {
      "hashtags": ["#tech", "#ai"],
      "ai_generated": true
    }
  }
]
```

**Processing Steps:**
1. Parse and validate query parameters
2. Build SQL query with filters
3. Order by `scheduled_for` DESC (nulls last)
4. Apply pagination (offset, limit)
5. Format timestamps as ISO strings

**Errors:**
- 400: Invalid status value
- 400: Invalid date format

---

### POST `/posts`
Create a new post (draft).

**Request Body:**
```json
{
  "user_id": 1,
  "title": "My Video Post",
  "caption": "Check out this amazing content!",
  "content": "Additional description here...",
  "video_file_path": "/uploads/video_abc123.mp4",
  "hashtags": ["#tech", "#innovation"],
  "post_metadata": {
    "ai_generated": true,
    "transcript": "Video transcript..."
  }
}
```

**Response (200):**
```json
{
  "id": 15,
  "title": "My Video Post",
  "caption": "Check out this amazing content!",
  "status": "draft",
  "user_id": 1,
  "scheduled_for": null,
  "created_at": "2024-01-15T12:00:00Z",
  "post_metadata": {
    "hashtags": ["#tech", "#innovation"],
    "ai_generated": true
  }
}
```

**Processing Steps:**
1. Validate user_id exists
2. Create `Post` record with status=`draft`
3. If `video_file_path` provided:
   - Check file exists
   - Create `Media` record linked to post
4. Store hashtags in `post_metadata`
5. Commit transaction
6. Return created post

**Errors:**
- 400: Missing required fields
- 404: User not found
- 500: Database error

---

### POST `/posts/upload`
Upload video and trigger AI analysis.

**Request (multipart/form-data):**
- `file`: Video file (required)
- `tone`: Caption tone (optional, default: "Professional")
  - Options: Professional, Casual, Humorous, Inspirational
- `mode`: Generation mode (optional, default: "generate")
  - Options: generate, rewrite
- `existing_caption`: Existing caption for rewrite mode (optional)

**Response (200):**
```json
{
  "caption": "Discover the future of AI-powered productivity tools! 🚀 This video showcases...",
  "hashtags": ["#AI", "#Tech", "#Productivity", "#Innovation"],
  "title": "AI-Powered Productivity Revolution",
  "cta": "Click the link to learn more!",
  "emojiSuggestions": ["🚀", "💡", "🔥", "✨"],
  "analysis": {
    "fileName": "demo_video.mp4",
    "durationSeconds": 45.2,
    "framesExtracted": 12,
    "framesSelected": 3,
    "transcript": "Hello everyone, today I want to talk about...",
    "objects_detected": ["person", "laptop", "office", "screen"],
    "text_detected": ["WELCOME", "2024", "AI TOOLS"],
    "scenes": [
      {
        "timestamp": 5.0,
        "description": "Person presenting in modern office",
        "confidence": 0.92
      }
    ]
  },
  "transcription": {
    "full_text": "Hello everyone, today I want to...",
    "language": "en",
    "duration": 45.2,
    "speaker_segments": [
      {
        "speaker": "SPEAKER_01",
        "text": "Hello everyone, today I want to...",
        "start": 0.0,
        "end": 3.5
      }
    ],
    "formatted_transcript": "SPEAKER_01 (00:00-00:03): Hello everyone...",
    "summary": {
      "total_speakers": 2,
      "total_segments": 8,
      "total_duration": 45.2
    }
  }
}
```

**Processing Steps (Video Analysis Pipeline):**

1. **File Upload**
   - Save video to temp directory
   - Extract duration using MoviePy

2. **Frame Extraction**
   - Extract frames at 1 FPS using OpenCV
   - Select 3-5 key frames using histogram analysis
   - Calculate frame diversity score

3. **Audio Transcription**
   - Extract audio track with MoviePy
   - Transcribe using OpenAI Whisper (small model)
   - Perform speaker diarization (if enabled)
   - Generate formatted transcript with timestamps

4. **Visual Analysis**
   - Run BLIP2 image captioning on key frames
   - Detect objects and scenes
   - Extract confidence scores

5. **Text Detection**
   - Run EasyOCR on frames
   - Extract on-screen text
   - Store bounding box coordinates

6. **AI Caption Generation**
   - Aggregate all insights (transcript + objects + text)
   - Construct Gemini prompt with context
   - Generate platform-specific caption
   - Extract hashtags using regex
   - Generate CTA suggestion

7. **Data Storage**
   - Store complete analysis in MongoDB (`video_analysis` collection)
   - Link to media record in PostgreSQL
   - Cleanup temp files

**Errors:**
- 400: No file uploaded
- 400: Invalid file format (only video supported)
- 413: File too large (max 500MB)
- 500: Video processing failed

---

### POST `/posts/caption-suggestions`
Generate caption suggestions without video upload.

**Request Body:**
```json
{
  "media_type": "video",
  "tone": "Professional",
  "mode": "generate",
  "existing_caption": null
}
```

**Response (200):**
```json
{
  "caption": "Elevate your brand with cutting-edge social media strategies...",
  "hashtags": ["#Marketing", "#SocialMedia", "#Business"],
  "cta": "Get started today!"
}
```

**Processing Steps:**
1. Validate tone and mode
2. Generate generic prompt for Gemini
3. Call Gemini API
4. Parse response for caption, hashtags, CTA
5. Return structured data

---

### POST `/posts/{post_id}/schedule`
Schedule a draft post for publishing.

**Path Parameter:**
- `post_id`: Post ID to schedule

**Request Body:**
```json
{
  "scheduled_for": "2024-01-20T10:00:00Z",
  "timezone": "America/New_York",
  "platform_ids": [1, 2, 5]
}
```

**Response (200):**
```json
{
  "id": 15,
  "title": "My Video Post",
  "caption": "Check out this content!",
  "status": "scheduled",
  "user_id": 1,
  "scheduled_for": "2024-01-20T10:00:00Z",
  "created_at": "2024-01-15T12:00:00Z",
  "post_metadata": {...}
}
```

**Processing Steps:**
1. Validate post exists and status is `draft`
2. Parse `scheduled_for` as datetime
3. Validate datetime is in future
4. Update post status to `scheduled`
5. Create `Schedule` record
6. For each platform_id:
   - Find user's connected `SocialAccount`
   - Create `PostPlatform` record with status=`scheduled`
7. Commit transaction
8. Return updated post

**Errors:**
- 404: Post not found
- 400: Post already scheduled/published
- 400: Scheduled time in the past
- 400: No connected account for platform

---

### POST `/posts/{post_id}/publish`
Publish post immediately to selected platforms.

**Path Parameter:**
- `post_id`: Post ID to publish

**Query Parameters:**
- `platform_ids` (optional): List of platform IDs (if None, publishes to all connected)

**Example Request:**
```
POST /posts/15/publish?platform_ids=1&platform_ids=2&platform_ids=5
```

**Response (200):**
```json
{
  "post_id": 15,
  "status": "published",
  "results": [
    {
      "platform": "instagram",
      "success": true,
      "external_post_id": "18123456789",
      "external_url": "https://www.instagram.com/p/ABC123/",
      "published_at": "2024-01-15T14:30:00Z"
    },
    {
      "platform": "facebook",
      "success": true,
      "external_post_id": "123456789_987654321",
      "external_url": "https://www.facebook.com/posts/123456",
      "published_at": "2024-01-15T14:30:05Z"
    },
    {
      "platform": "youtube",
      "success": false,
      "error": "Token expired, re-authentication required",
      "retry_count": 1
    }
  ],
  "successful_platforms": 2,
  "failed_platforms": 1
}
```

**Processing Steps (Per Platform):**

1. **Preparation**
   - Load post, media, and social account
   - Validate account is connected and active
   - Check token expiration

2. **Token Refresh** (if needed)
   - Check `token_expires_at`
   - If expired, call platform's refresh token endpoint
   - Update `access_token` and `token_expires_at`

3. **Platform-Specific Publishing**

   **Instagram:**
   - Create media container
   - Upload video to Instagram servers
   - Publish container with caption
   - Extract post ID and URL

   **YouTube:**
   - Prepare video metadata (title, description, tags)
   - Upload video using resumable upload
   - Set privacy status (public/unlisted)
   - Extract video ID and URL

   **Facebook:**
   - Upload video to page
   - Attach caption and hashtags
   - Extract post ID and URL

   **Twitter:**
   - Upload media using chunked upload
   - Create tweet with media attachment
   - Extract tweet ID and URL

   **LinkedIn:**
   - Register upload session
   - Upload video in chunks
   - Create share with media URN
   - Extract share ID and URL

   **TikTok:**
   - Initialize upload session
   - Upload video chunks
   - Publish with caption
   - Extract video ID and URL

4. **Database Updates**
   - Update `PostPlatform.status` to `published`
   - Store `external_post_id` and `external_url`
   - Set `published_at` timestamp
   - On failure: store `error_message`, increment `retry_count`
   - Update `Post.published_at` (first successful publish)
   - Update `Post.status` to `published` (if any platform succeeds)

5. **Notifications**
   - Create notification for user
   - Type: `post_published` or `post_failed`

**Errors:**
- 404: Post not found
- 400: No connected accounts
- 500: Publishing failed for all platforms

---

### GET `/posts/{post_id}/status`
Get post publication status across platforms.

**Path Parameter:**
- `post_id`: Post ID

**Response (200):**
```json
{
  "post_id": 15,
  "title": "My Video Post",
  "caption": "Check out this content!",
  "overall_status": "published",
  "published_at": "2024-01-15T14:30:00Z",
  "platforms": [
    {
      "platform": "instagram",
      "platform_id": 1,
      "status": "published",
      "published_at": "2024-01-15T14:30:00Z",
      "external_url": "https://www.instagram.com/p/ABC123/",
      "error_message": null,
      "retry_count": 0
    },
    {
      "platform": "youtube",
      "platform_id": 5,
      "status": "failed",
      "published_at": null,
      "external_url": null,
      "error_message": "Token expired",
      "retry_count": 3
    }
  ]
}
```

---

## Social Accounts Endpoints

### GET `/social-accounts`
List connected social media accounts.

**Query Parameters:**
- `user_id` (optional): Filter by user
- `platform_id` (optional): Filter by platform
- `is_active` (optional): Filter by active status

**Response (200):**
```json
[
  {
    "id": 1,
    "platform": "instagram",
    "username": "myaccount",
    "display_name": "My Account",
    "avatar_url": "https://...",
    "followers_count": 15420,
    "is_connected": true,
    "is_active": true,
    "last_synced": "2024-01-15T12:00:00Z"
  }
]
```

---

### POST `/social-accounts/connect`
Initiate OAuth flow for connecting platform.

**Request Body:**
```json
{
  "platform_type": "instagram",
  "redirect_uri": "http://localhost:3000/accounts/callback"
}
```

**Response (200):**
```json
{
  "authorization_url": "https://api.instagram.com/oauth/authorize?client_id=...&redirect_uri=...&state=...",
  "state": "random_state_token"
}
```

**Processing Steps:**
1. Validate platform_type
2. Load OAuth credentials from environment
3. Generate random state token for CSRF protection
4. Construct authorization URL with scopes
5. Return URL for frontend redirect

---

### GET `/social-accounts/callback`
OAuth callback handler (platform redirects here).

**Query Parameters:**
- `code`: Authorization code from platform
- `state`: CSRF protection token

**Processing Steps:**
1. Validate state token
2. Exchange auth code for access token
3. Fetch user profile from platform API
4. Create or update `SocialAccount` record
5. Store tokens securely
6. Redirect to frontend success page

---

## Analytics Endpoints

### GET `/analytics/overview`
Dashboard overview metrics.

**Query Parameters:**
- `user_id`: User ID (required)
- `start_date`: Start date (optional, default: 30 days ago)
- `end_date`: End date (optional, default: today)

**Response (200):**
```json
{
  "total_posts": 45,
  "published_posts": 38,
  "scheduled_posts": 7,
  "total_engagement": 12450,
  "total_views": 45200,
  "total_likes": 8320,
  "total_comments": 1230,
  "total_shares": 2900,
  "average_engagement_rate": 4.2,
  "follower_growth": {
    "gained": 350,
    "lost": 45,
    "net": 305
  },
  "top_performing_post": {
    "id": 12,
    "title": "Amazing Tech Demo",
    "engagement_rate": 8.5
  },
  "platform_breakdown": [
    {
      "platform": "instagram",
      "posts": 15,
      "total_likes": 3200,
      "engagement_rate": 5.2
    }
  ]
}
```

---

### GET `/analytics/posts/{post_id}`
Detailed analytics for specific post.

**Response (200):**
```json
{
  "post_id": 12,
  "title": "Amazing Tech Demo",
  "overall_metrics": {
    "total_views": 5200,
    "total_likes": 420,
    "total_comments": 85,
    "total_shares": 120,
    "engagement_rate": 8.5
  },
  "platform_metrics": [
    {
      "platform": "instagram",
      "views": 2500,
      "likes": 250,
      "comments": 45,
      "shares": 60,
      "engagement_rate": 9.2
    }
  ],
  "time_series": [
    {
      "date": "2024-01-15",
      "views": 1200,
      "likes": 95
    }
  ]
}
```

---

## Scheduler Endpoints

### POST `/scheduler/schedule`
Create scheduled post (alternative endpoint).

**Request Body:**
```json
{
  "post_id": 15,
  "scheduled_at": "2024-01-20T10:00:00Z"
}
```

**Response (200):**
```json
{
  "status": "scheduled",
  "post_id": 15,
  "scheduled_at": "2024-01-20T10:00:00Z"
}
```

---

### GET `/scheduler/scheduled`
List all scheduled posts.

**Query Parameters:**
- `start_date` (optional): Filter by date range
- `end_date` (optional): Filter by date range

**Response (200):**
```json
[
  {
    "id": 1,
    "post_id": 15,
    "scheduled_at": "2024-01-20T10:00:00Z",
    "timezone": "UTC",
    "is_sent": false,
    "platforms": ["instagram", "facebook"]
  }
]
```

---

## Media Endpoints

### POST `/media/upload`
Upload media file (alternative to `/posts/upload`).

**Request (multipart/form-data):**
- `file`: File to upload
- `user_id`: User ID
- `post_id` (optional): Associated post ID

**Response (200):**
```json
{
  "id": 25,
  "filename": "video_abc123.mp4",
  "file_url": "http://localhost:8000/uploads/video_abc123.mp4",
  "media_type": "video",
  "file_size": 15728640,
  "duration": 45.2
}
```

---

### DELETE `/media/{media_id}`
Delete uploaded media file.

**Response (200):**
```json
{
  "status": "deleted",
  "media_id": 25
}
```

---

# 10. AI Workflow

## Overview

The platform uses multiple AI models to analyze videos and generate captions:

1. **OpenAI Whisper** (small model): Audio transcription with speaker diarization
2. **Salesforce BLIP2** (opt-2.7b): Image/frame captioning and scene description
3. **EasyOCR**: On-screen text detection (80+ languages)
4. **Google Gemini** (2.5-flash): Caption generation and content suggestions

---

## Video Analysis Pipeline (8 Steps)

### Step 1: Video Upload & Validation

**Input**: Uploaded video file (max 500MB)

**Processing**:
```python
# Save to temporary directory
temp_path = f"/tmp/social_media_analysis/{job_id}/{filename}"
save_upload_to_temp(upload_file, temp_path)

# Extract duration using MoviePy
video = VideoFileClip(temp_path)
duration = video.duration  # In seconds
video.close()
```

**Output**: File path, duration metadata

---

### Step 2: Frame Extraction

**Goal**: Extract representative frames for visual analysis.

**Processing**:
```python
# Calculate frame extraction rate based on duration
fps = 1.0  # 1 frame per second
max_frames = min(12, max(3, int(duration // 10)))

# Extract frames using OpenCV
cap = cv2.VideoCapture(video_path)
frame_count = 0
extracted_frames = []

while frame_count < max_frames:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Save frame as image
    frame_path = f"{frame_dir}/frame_{frame_count:04d}.jpg"
    cv2.imwrite(frame_path, frame)
    extracted_frames.append(frame_path)
    
    frame_count += 1
```

**Output**: 3-12 frames saved as JPEG files

---

### Step 3: Key Frame Selection

**Goal**: Select most diverse/representative frames using histogram analysis.

**Algorithm**:
```python
def select_key_frames(all_frames, max_frames=3):
    """
    Selects diverse frames using color histogram comparison
    Ensures selected frames are visually different from each other
    """
    if len(all_frames) <= max_frames:
        return all_frames
    
    # Compute histograms for all frames
    histograms = []
    for frame_path in all_frames:
        img = cv2.imread(frame_path)
        # Calculate histogram in HSV color space
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        histograms.append(hist)
    
    # Select first frame
    selected_indices = [0]
    
    # Iteratively select most different frames
    while len(selected_indices) < max_frames:
        max_diff = -1
        best_idx = None
        
        for i in range(len(all_frames)):
            if i in selected_indices:
                continue
            
            # Calculate minimum difference to selected frames
            min_sim = min([
                cv2.compareHist(histograms[i], histograms[j], cv2.HISTCMP_CORREL)
                for j in selected_indices
            ])
            
            # Pick frame with maximum diversity
            if (1 - min_sim) > max_diff:
                max_diff = 1 - min_sim
                best_idx = i
        
        if best_idx is not None:
            selected_indices.append(best_idx)
    
    return [all_frames[i] for i in selected_indices]
```

**Output**: 3-5 most visually diverse frames

---

### Step 4: Audio Transcription (Whisper)

**Model**: OpenAI Whisper Small (244M parameters)

**Why Whisper Small?**
- Balances accuracy and speed
- ~32x faster than Whisper Large
- Sufficient for social media captions (not medical/legal transcription)
- Can run on CPU (GPU preferred)

**Processing**:
```python
import whisper

# Load model (cached after first use)
model = whisper.load_model("small")

# Extract audio from video
from moviepy.editor import VideoFileClip
video = VideoFileClip(video_path)
audio_path = "/tmp/audio.wav"
video.audio.write_audiofile(audio_path)

# Transcribe with language detection
result = model.transcribe(
    audio_path,
    language="en",  # Or auto-detect with language=None
    task="transcribe",
    fp16=False,  # Use fp16=True if GPU available
    verbose=False
)

# Extract segments with timestamps
transcript_text = result["text"]
segments = result["segments"]  # Each with start, end, text
```

**Speaker Diarization** (Optional):
```python
# Uses PyAnnote audio for speaker separation
from pyannote.audio import Pipeline

pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization")
diarization = pipeline(audio_path)

# Match Whisper segments to speaker labels
for segment in segments:
    # Find speaker at this timestamp
    speaker = find_speaker_at_time(diarization, segment["start"])
    segment["speaker"] = speaker
```

**Output**:
```json
{
  "full_text": "Hello everyone, today I want to talk about AI...",
  "language": "en",
  "duration": 45.2,
  "speaker_segments": [
    {
      "speaker": "SPEAKER_01",
      "text": "Hello everyone, today I want to talk about AI",
      "start": 0.0,
      "end": 3.5
    },
    {
      "speaker": "SPEAKER_02",
      "text": "That sounds interesting!",
      "start": 3.6,
      "end": 5.0
    }
  ],
  "formatted_transcript": "SPEAKER_01 (00:00-00:03): Hello everyone...",
  "summary": {
    "total_speakers": 2,
    "total_segments": 8,
    "total_duration": 45.2
  }
}
```

---

### Step 5: Visual Analysis (BLIP2)

**Model**: Salesforce/blip2-opt-2.7b (HuggingFace Transformers)

**Why BLIP2?**
- State-of-the-art vision-language model
- Generates natural language descriptions
- Better than CLIP (CLIP only classifies, doesn't describe)
- Smaller than GPT-4V but faster

**Processing**:
```python
from transformers import Blip2Processor, Blip2ForConditionalGeneration
from PIL import Image

# Load model (GPU recommended, falls back to CPU)
processor = Blip2Processor.from_pretrained("Salesforce/blip2-opt-2.7b")
model = Blip2ForConditionalGeneration.from_pretrained("Salesforce/blip2-opt-2.7b")

# Analyze each key frame
frame_descriptions = []

for frame_path in selected_frames:
    # Load image
    image = Image.open(frame_path).convert("RGB")
    
    # Generate description
    inputs = processor(images=image, return_tensors="pt")
    outputs = model.generate(**inputs, max_length=50)
    description = processor.decode(outputs[0], skip_special_tokens=True)
    
    frame_descriptions.append({
        "frame_index": idx,
        "timestamp": idx * frame_interval,
        "description": description,
        "confidence": 0.85  # BLIP2 doesn't return confidence, estimated
    })
```

**Fallback** (if BLIP2 unavailable):
- Generic descriptions: "Video frame extracted from uploaded media"
- Uses timestamp and frame index only

**Output**:
```json
{
  "descriptions": [
    {
      "frame_index": 0,
      "timestamp": 0.0,
      "description": "A person working on a laptop in a modern office with large windows",
      "confidence": 0.92
    },
    {
      "frame_index": 15,
      "timestamp": 15.0,
      "description": "Close-up of hands typing on a keyboard",
      "confidence": 0.88
    }
  ],
  "tagged_objects": ["person", "laptop", "office", "keyboard", "window"]
}
```

---

### Step 6: Text Detection (EasyOCR)

**Model**: EasyOCR (80+ languages)

**Why EasyOCR?**
- Supports 80+ languages out of the box
- More accurate than Tesseract for social media content
- Handles rotated/stylized text
- Returns bounding boxes and confidence scores

**Processing**:
```python
import easyocr

# Initialize reader (supports multiple languages)
reader = easyocr.Reader(['en'], gpu=True)  # Add 'es', 'fr', etc. as needed

# Detect text in each frame
all_detected_text = []

for frame_path in selected_frames:
    # Detect text
    results = reader.readtext(frame_path)
    
    for (bbox, text, confidence) in results:
        if confidence > 0.5:  # Filter low-confidence detections
            all_detected_text.append({
                "text": text,
                "confidence": confidence,
                "bbox": bbox,  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                "frame_path": frame_path
            })

# Deduplicate text appearing in multiple frames
unique_text = list(set([item["text"] for item in all_detected_text]))
```

**Output**:
```json
{
  "on_screen_text": ["WELCOME", "AI Tools 2024", "Subscribe Now"],
  "ocr_results": [
    {
      "text": "WELCOME",
      "confidence": 0.95,
      "bbox": [[100, 200], [300, 200], [300, 250], [100, 250]],
      "frame_index": 0
    }
  ]
}
```

---

### Step 7: Caption Generation (Gemini)

**Model**: Google Gemini 2.5 Flash

**Why Gemini 2.5 Flash?**
- Latest multimodal LLM from Google (December 2024)
- Faster than GPT-4 for text generation
- Better at following structured output formats
- Supports "thinking tokens" for reasoning
- Cost-effective: $0.075 per 1M input tokens

**Prompt Engineering**:

The prompt aggregates all video insights:

```python
def build_gemini_prompt(insights, tone="Professional", platform="instagram"):
    # Extract insights
    transcript = insights.get("transcript", "")
    descriptions = insights.get("descriptions", [])
    on_screen_text = insights.get("on_screen_text", [])
    objects = insights.get("tagged_objects", [])
    
    # Construct comprehensive prompt
    prompt = f"""Write 3 viral captions for {platform}.

Video: {transcript[:500]}  # Truncated to reduce tokens
Text: {', '.join(on_screen_text[:10])}

Return JSON:
{{
  "variations": [
    {{"type": "curiosity_hook", "caption": "hook text", "why_it_works": "reason"}},
    {{"type": "relatable_pov", "caption": "pov text", "why_it_works": "reason"}},
    {{"type": "value_saveable", "caption": "tips text", "why_it_works": "reason"}}
  ],
  "title": "short title",
  "cta": "call to action",
  "hashtags": ["#tag1", "#tag2", "#tag3"],
  "emojiSuggestions": ["😊", "🎯"],
  "primary_keywords": ["keyword1", "keyword2"]
}}

Tone: {tone}. JSON only."""
    
    return prompt
```

**API Request**:
```python
import requests

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

def call_gemini(prompt):
    headers = {
        "Content-Type": "application/json"
    }
    
    params = {
        "key": GEMINI_API_KEY  # From .env
    }
    
    payload = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }],
        "generationConfig": {
            "temperature": 0.85,  # Balance creativity and coherence
            "maxOutputTokens": 8192,  # Accommodate thinking tokens (~2000) + response (~1500)
            "topP": 0.95,
            "topK": 40
        }
    }
    
    response = requests.post(
        GEMINI_API_URL,
        headers=headers,
        params=params,
        json=payload,
        timeout=30
    )
    
    if response.status_code == 200:
        result = response.json()
        # Extract text from response
        text = result["candidates"][0]["content"]["parts"][0]["text"]
        return text
    else:
        logger.error(f"Gemini API failed: {response.status_code}")
        return None
```

**Response Processing**:
```python
import json

def parse_gemini_response(response_text):
    # Clean markdown code blocks if present
    if response_text.startswith("```json"):
        response_text = response_text.replace("```json", "").replace("```", "").strip()
    
    # Parse JSON
    data = json.loads(response_text)
    
    # Extract caption variations
    variations = data.get("variations", [])
    primary_caption = variations[0]["caption"] if variations else data.get("caption", "")
    
    return {
        "caption": primary_caption,
        "caption_variations": variations,
        "title": data.get("title", ""),
        "cta": data.get("cta", ""),
        "hashtags": data.get("hashtags", []),
        "emojiSuggestions": data.get("emojiSuggestions", []),
        "primary_keywords": data.get("primary_keywords", [])
    }
```

**Output**:
```json
{
  "caption": "Ever wondered how AI transforms everyday tasks? 🤖",
  "caption_variations": [
    {
      "type": "curiosity_hook",
      "caption": "Ever wondered how AI transforms everyday tasks? 🤖",
      "why_it_works": "Opens with question, creates curiosity gap"
    },
    {
      "type": "relatable_pov",
      "caption": "POV: You just discovered AI tools that actually save time",
      "why_it_works": "POV format is trending, relatable scenario"
    },
    {
      "type": "value_saveable",
      "caption": "3 AI tools that will 10x your productivity:\n1. ...\n2. ...\n3. ...",
      "why_it_works": "Numbered list, provides value, saveable content"
    }
  ],
  "title": "AI-Powered Productivity Revolution",
  "cta": "Click the link to try these tools!",
  "hashtags": ["#AI", "#Productivity", "#Tech", "#Innovation"],
  "emojiSuggestions": ["🚀", "💡", "🤖", "✨"],
  "primary_keywords": ["AI", "productivity", "automation"]
}
```

---

### Step 8: Hashtag Optimization

**Platform-Specific Limits**:
- Instagram: 30 hashtags max (optimal: 5-10)
- YouTube: 15 hashtags max
- LinkedIn: 10 hashtags max
- Twitter: 3 hashtags max (280 char limit)
- TikTok: 5 hashtags max
- Facebook: 20 hashtags max

**Trending Hashtag Integration**:
```python
def get_platform_trending_hashtags(platform, insights):
    # Extract keywords from content
    transcript = insights.get("transcript", "").lower()
    keywords = re.findall(r'\b[a-z]{4,}\b', transcript)
    
    # Platform-specific trending seeds
    seeds = {
        "instagram": ["reels", "explorepage", "viral"],
        "youtube": ["youtube", "youtubeshorts", "trending"],
        "linkedin": ["business", "professional", "career"],
        "tiktok": ["fyp", "foryou", "viral"],
        "twitter": ["breaking", "trending", "news"]
    }
    
    # Combine AI-generated + trending + content-based
    platform_seeds = seeds.get(platform, ["trending"])
    
    # Generate hashtags
    hashtags = []
    for word in keywords[:10] + platform_seeds:
        normalized = word.strip().lower().replace(" ", "")
        if len(normalized) > 2:
            hashtags.append(f"#{normalized}")
    
    return hashtags[:_platform_hashtag_limit(platform)]
```

---

## Fallback Strategies

### When Gemini API Fails

**Local Caption Generation**:
```python
def local_caption_fallback(insights, tone):
    """
    Generate captions from video content WITHOUT Gemini
    Uses only transcript, frame descriptions, OCR text
    """
    transcript = insights.get("transcript", "")
    screen_text = insights.get("on_screen_text", [])
    descriptions = insights.get("descriptions", [])
    
    # Build caption from transcript (most informative)
    if transcript and len(transcript) > 20:
        sentences = transcript.split(".")[:]
        caption = sentences[0].strip() + "."
    elif screen_text:
        caption = screen_text[0]
    elif descriptions:
        caption = descriptions[0].get("description", "")
    else:
        caption = "Watch this video."
    
    # Generate hashtags from content
    keywords = re.findall(r'\b[a-z]{4,}\b', transcript.lower())
    hashtags = [f"#{word}" for word in keywords[:5]]
    
    return {
        "caption": caption,
        "hashtags": hashtags,
        "title": "Video Content",
        "cta": "See more in the full video."
    }
```

### When BLIP2 Unavailable

Falls back to generic frame descriptions:
```python
"description": f"Video frame extracted at {timestamp}s"
```

### When Whisper Unavailable

Skips transcription, uses only visual analysis.

---

## GPU Acceleration

**Models That Benefit From GPU**:
1. **Whisper**: 10-32x faster on GPU
2. **BLIP2**: 5-10x faster on GPU
3. **EasyOCR**: 2-3x faster on GPU

**GPU Detection**:
```python
import torch

if torch.cuda.is_available():
    device = "cuda"
    logger.info(f"✅ GPU detected: {torch.cuda.get_device_name(0)}")
else:
    device = "cpu"
    logger.warning("⚠️  No GPU detected, using CPU (slower)")

# Load models on GPU
model = Blip2ForConditionalGeneration.from_pretrained("...", device_map=device)
```

---

## Cost Analysis

**Per Video Processing**:
- Gemini API: ~$0.001 (1K input tokens + 500 output tokens)
- Storage: $0.0001 (temp files, cleaned up after)
- Compute (CPU): ~$0.01 per video (AWS t3.large)
- Compute (GPU): ~$0.05 per video (AWS g4dn.xlarge)

**Monthly Cost (1000 videos)**:
- Gemini: $1
- Storage: $0.10
- Compute: $10-50 (depending on GPU usage)

**Total**: ~$11-51 per 1000 videos processed

---

## Error Handling

**Gemini API Failures**:
- Token expired → Fallback to local generation
- Rate limit → Retry with exponential backoff
- Invalid response → Parse fallback

**Model Loading Failures**:
- BLIP2 OOM → Reduce batch size or skip frame
- Whisper timeout → Skip transcription
- EasyOCR crash → Continue without OCR

All errors logged to MongoDB `ai_logs` collection for debugging.

---

# 11. Complete Data Flow

## User → Frontend → Backend → Database → AI → Response

### Flow 1: Video Upload & Caption Generation

```
User Action: Upload video.mp4
    ↓
Frontend: CreatePostPage.tsx
    ↓ POST /api/v1/posts/upload (multipart/form-data)
    ↓
Backend: posts.py → analyze_video_file()
    ↓
Services: video/pipeline.py
    ├─→ Save video to /tmp/job_id/video.mp4
    ├─→ Extract frames (OpenCV)
    │   └─→ Save frames to /tmp/job_id/frames/
    ├─→ Select key frames (histogram analysis)
    ├─→ Extract audio (MoviePy)
    │   └─→ Save audio to /tmp/job_id/audio.wav
    ├─→ Transcribe audio (Whisper)
    │   └─→ Returns {text, segments, language}
    ├─→ Analyze frames (BLIP2)
    │   └─→ Returns {descriptions, objects}
    ├─→ Detect text (EasyOCR)
    │   └─→ Returns {on_screen_text, ocr_results}
    ├─→ Aggregate insights (aggregator.py)
    │   └─→ Combine all data into insights dict
    └─→ Generate captions (Gemini API)
        └─→ Returns {caption, hashtags, title, cta}
    ↓
MongoDB: video_analysis collection
    └─→ Store complete analysis results
    ↓
MongoDB: ai_logs collection
    └─→ Store Gemini API call metadata
    ↓
Backend Response: JSON with caption + analysis
    ↓
Frontend: CustomizePage.tsx
    ↓
User sees: Generated caption with hashtags
```

---

### Flow 2: Post Publishing to Multiple Platforms

```
User Action: Click "Publish Now"
    ↓
Frontend: PublishPage.tsx
    ↓ POST /api/v1/posts/{post_id}/publish?platform_ids=1,2,5
    ↓
Backend: posts.py → publish_post()
    ↓
PostgreSQL: Load post, media, social_accounts
    ├─→ SELECT * FROM posts WHERE id = post_id
    ├─→ SELECT * FROM media WHERE post_id = post_id
    └─→ SELECT * FROM social_accounts WHERE platform_id IN (1,2,5)
    ↓
Services: publishing_service.py
    ↓
For each platform in parallel:
    ├─→ Platform 1 (Instagram):
    │   ├─→ Check token expiration
    │   ├─→ Refresh token if needed (Instagram Graph API)
    │   ├─→ Upload video (chunked upload)
    │   ├─→ Create media container
    │   ├─→ Publish with caption
    │   └─→ Extract external_post_id, external_url
    │
    ├─→ Platform 2 (Facebook):
    │   ├─→ Check token expiration
    │   ├─→ Upload video to page (Graph API)
    │   ├─→ Attach caption + hashtags
    │   └─→ Extract post_id, url
    │
    └─→ Platform 5 (YouTube):
        ├─→ Check token expiration
        ├─→ Prepare video metadata
        ├─→ Resumable upload (chunks)
        ├─→ Set privacy status
        └─→ Extract video_id, url
    ↓
PostgreSQL: Update post_platforms table
    ├─→ UPDATE post_platforms SET 
    │   status = 'published',
    │   external_post_id = '...',
    │   external_url = '...',
    │   published_at = NOW()
    │   WHERE post_id = ? AND platform_id = ?
    │
    └─→ UPDATE posts SET
        status = 'published',
        published_at = NOW()
        WHERE id = post_id
    ↓
PostgreSQL: Create notification
    └─→ INSERT INTO notifications (user_id, type, title, message)
    ↓
Backend Response: Publication results per platform
    ↓
Frontend: Show success/failure for each platform
    ↓
User sees: "Published to Instagram, Facebook. Failed on YouTube."
```

---

### Flow 3: Scheduled Post Execution (Background)

```
Celery Beat (Scheduler): Runs every minute
    ↓
Check schedules table:
    SELECT * FROM schedules
    WHERE scheduled_at <= NOW()
      AND is_sent = false
    ↓
For each scheduled post:
    ↓
Celery Worker: Execute publish task
    ↓
Load post data from PostgreSQL
    ├─→ SELECT * FROM posts WHERE id = post_id
    ├─→ SELECT * FROM post_platforms WHERE post_id = post_id
    └─→ SELECT * FROM media WHERE post_id = post_id
    ↓
For each platform in post_platforms:
    ├─→ Load social_account credentials
    ├─→ Call platform API (Instagram, YouTube, etc.)
    ├─→ Update post_platforms status
    └─→ On failure: Increment retry_count
    ↓
Update schedules table:
    UPDATE schedules SET
        is_sent = true,
        sent_at = NOW()
    WHERE id = schedule_id
    ↓
Create notification:
    INSERT INTO notifications (
        user_id,
        type = 'post_published',
        title = 'Post Published',
        message = 'Your scheduled post went live!'
    )
    ↓
User receives notification in dashboard
```

---

### Flow 4: OAuth Account Connection

```
User Action: Click "Connect Instagram"
    ↓
Frontend: SocialAccountsPage.tsx
    ↓ POST /api/v1/social-accounts/connect
    ↓ Body: {platform_type: "instagram", redirect_uri: "..."}
    ↓
Backend: social_accounts.py → initiate_oauth()
    ├─→ Load OAuth credentials from .env
    │   INSTAGRAM_CLIENT_ID
    │   INSTAGRAM_CLIENT_SECRET
    ├─→ Generate random state token (CSRF protection)
    └─→ Construct authorization URL:
        https://api.instagram.com/oauth/authorize?
        client_id=...&
        redirect_uri=http://localhost:3000/accounts/callback&
        scope=user_profile,user_media,publish_content&
        response_type=code&
        state=random_token_123
    ↓
Backend Response: {authorization_url, state}
    ↓
Frontend: Redirect user to authorization_url
    ↓
User: Authorizes app on Instagram
    ↓
Instagram: Redirects to redirect_uri with code
    http://localhost:3000/accounts/callback?code=ABC123&state=random_token_123
    ↓
Frontend: Extract code and state from URL
    ↓ GET /api/v1/social-accounts/callback?code=ABC123&state=random_token_123
    ↓
Backend: social_accounts.py → oauth_callback()
    ├─→ Validate state token (matches stored state)
    ├─→ Exchange code for access_token:
    │   POST https://api.instagram.com/oauth/access_token
    │   Body: {
    │     client_id, client_secret,
    │     grant_type: 'authorization_code',
    │     redirect_uri, code
    │   }
    │   Response: {
    │     access_token: "...",
    │     user_id: "12345",
    │     expires_in: 5184000  // 60 days
    │   }
    ├─→ Fetch user profile:
    │   GET https://graph.instagram.com/me?fields=id,username,name,account_type
    │   Headers: Authorization: Bearer {access_token}
    │   Response: {
    │     id: "12345",
    │     username: "myaccount",
    │     name: "My Account"
    │   }
    └─→ Store in database:
        INSERT INTO social_accounts (
            user_id, platform_id, account_id, username,
            access_token, token_expires_at, is_connected
        ) VALUES (?, ?, ?, ?, ?, NOW() + INTERVAL '60 days', true)
    ↓
Backend Response: {status: "connected", account: {...}}
    ↓
Frontend: Show "Instagram Connected" with avatar
    ↓
User sees: Account appears in connected accounts list
```

---

### Flow 5: Analytics Sync (Daily Background Job)

```
Celery Beat: Runs daily at 2:00 AM
    ↓
Load all active social accounts:
    SELECT * FROM social_accounts
    WHERE is_active = true AND is_connected = true
    ↓
For each social_account:
    ├─→ Determine platform type (instagram, youtube, etc.)
    ├─→ Check token expiration
    ├─→ Refresh token if needed
    ├─→ Call platform insights API:
    │   
    │   Instagram Insights:
    │   GET /me/insights?metric=impressions,reach,profile_views
    │   &period=day&since={yesterday}&until={today}
    │   
    │   YouTube Analytics:
    │   GET /youtube/analytics/v1/reports?
    │   ids=channel=={channel_id}&
    │   metrics=views,likes,comments,shares&
    │   dimensions=day&
    │   start-date={yesterday}&end-date={today}
    │   
    │   Response (Instagram):
    │   {
    │     "data": [
    │       {
    │         "name": "impressions",
    │         "period": "day",
    │         "values": [{"value": 1520, "end_time": "..."}]
    │       }
    │     ]
    │   }
    │
    └─→ Store in analytics table:
        INSERT INTO analytics (
            social_account_id, date, period,
            impressions, reach, views, likes, comments, shares
        ) VALUES (?, NOW()::date, 'daily', ?, ?, ?, ?, ?, ?)
        ON CONFLICT (social_account_id, date)
        DO UPDATE SET
            impressions = EXCLUDED.impressions,
            reach = EXCLUDED.reach,
            ...
    ↓
For each published post in last 7 days:
    ├─→ Fetch post-specific metrics from platform
    │   
    │   Instagram Post Insights:
    │   GET /{media_id}/insights?metric=impressions,reach,engagement
    │   
    └─→ Update posts table:
        UPDATE posts SET
            total_views = total_views + new_views,
            total_likes = total_likes + new_likes,
            engagement_rate = (likes + comments + shares) / impressions * 100
        WHERE id = post_id
    ↓
MongoDB: Store raw API responses
    └─→ Collection: analytics_raw
        Document: {
            platform: "instagram",
            account_id: "12345",
            date: "2024-01-15",
            raw_response: {...}
        }
    ↓
Log completion:
    logger.info("Analytics sync complete for 15 accounts")
```

---

## Data Storage Summary

| Data Type | Storage | Format | Retention |
|-----------|---------|--------|-----------|
| User accounts | PostgreSQL | Relational | Permanent |
| Posts & schedules | PostgreSQL | Relational | Permanent |
| Social accounts & tokens | PostgreSQL | Relational (encrypted) | Until disconnect |
| Uploaded media | Local filesystem | Binary files | Permanent* |
| Video analysis results | MongoDB | JSON documents | Permanent |
| AI API logs | MongoDB | JSON documents | 90 days |
| Analytics metrics | PostgreSQL + MongoDB | Relational + JSON | 1 year |
| Temporary files | /tmp | Binary files | Deleted after processing |

\* In production, media should be moved to cloud storage (S3, Cloudinary)

---

# 12. External Integrations

## Social Media Platform APIs

### Instagram (Meta Graph API)

**Base URL**: `https://graph.instagram.com/v18.0/`

**Scopes Required**:
- `instagram_basic`
- `instagram_content_publish`
- `pages_read_engagement`

**Key Endpoints**:
- `POST /me/media` - Create media container
- `POST /me/media_publish` - Publish media
- `GET /me/media/{media-id}` - Get media details
- `GET /me/media/{media-id}/insights` - Get metrics

**Rate Limits**:
- 200 calls per hour per user
- Burst limit: 50 calls per second

**Token Expiration**: 60 days (must refresh)

---

### Facebook (Graph API)

**Base URL**: `https://graph.facebook.com/v18.0/`

**Scopes Required**:
- `pages_manage_posts`
- `pages_read_engagement`

**Key Endpoints**:
- `POST /{page-id}/videos` - Upload video
- `POST /{page-id}/feed` - Create text post
- `GET /{post-id}` - Get post details
- `GET /{post-id}/insights` - Get metrics

**Rate Limits**:
- 200 calls per hour per user
- 4800 calls per day per app

---

### YouTube (Data API v3)

**Base URL**: `https://www.googleapis.com/youtube/v3/`

**Scopes Required**:
- `https://www.googleapis.com/auth/youtube.upload`
- `https://www.googleapis.com/auth/youtube.readonly`

**Key Endpoints**:
- `POST /videos?part=snippet,status` - Upload video
- `GET /videos?part=statistics` - Get video stats
- `GET /channels?part=statistics` - Get channel stats

**Upload Flow**:
1. Initiate resumable upload session
2. Upload video in chunks (256KB each)
3. Set metadata (title, description, tags)
4. Set privacy status

**Rate Limits**:
- 10,000 quota units per day
- Upload video: 1,600 units

---

### Twitter (API v2)

**Base URL**: `https://api.twitter.com/2/`

**Authentication**: OAuth 2.0 with PKCE

**Key Endpoints**:
- `POST /tweets` - Create tweet
- `POST /media/upload` - Upload media (v1.1 endpoint)
- `GET /tweets/{id}` - Get tweet details
- `GET /tweets/{id}/metrics` - Get engagement

**Rate Limits**:
- 300 tweets per 3 hours (user context)
- 1,500 tweets per day

---

### LinkedIn (API)

**Base URL**: `https://api.linkedin.com/v2/`

**Scopes Required**:
- `w_member_social`
- `r_basicprofile`

**Key Endpoints**:
- `POST /ugcPosts` - Create post
- `POST /assets?action=registerUpload` - Register video upload
- `PUT {upload-url}` - Upload video binary
- `GET /socialActions/{share-urn}/likes` - Get likes

**Rate Limits**:
- 500 calls per day per user
- 100,000 calls per day per app

---

### TikTok (Content Posting API)

**Base URL**: `https://open.tiktokapis.com/v2/`

**Scopes Required**:
- `video.upload`
- `video.publish`

**Key Endpoints**:
- `POST /post/publish/video/init/` - Initialize upload
- `POST /post/publish/video/upload/` - Upload video chunks
- `POST /post/publish/submit/` - Publish video

**Rate Limits**:
- 1 post per 24 hours (organic posts)
- Higher limits for verified creators

---

## AI Service Integrations

### Google Gemini API

**Endpoint**: `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent`

**Authentication**: API key (query parameter)

**Cost**:
- Input: $0.075 per 1M tokens
- Output: $0.30 per 1M tokens

**Limits**:
- 1,500 requests per day (free tier)
- 60 requests per minute
- Max tokens: 8,192 per request

---

### OpenAI Whisper (Local)

**Model**: Loaded locally via `whisper` Python package

**No API calls** - runs on server GPU/CPU

**Model Sizes**:
- tiny: 39M params, 1GB RAM
- small: 244M params, 2GB RAM (used)
- medium: 769M params, 5GB RAM
- large: 1550M params, 10GB RAM

---

### HuggingFace Transformers (Local)

**Models Used**:
- BLIP2: `Salesforce/blip2-opt-2.7b`
- No API calls - runs locally

**Resource Requirements**:
- BLIP2: 6GB GPU VRAM (or 12GB RAM CPU fallback)

---

### EasyOCR (Local)

**Model**: Loaded locally

**No API calls** - runs on server

**Resource**: ~500MB model download (one-time)

---

## Database Integrations

### PostgreSQL

**Connection String**:
```
postgresql://username:password@localhost:5432/social_media_db
```

**Connection Pooling**:
- Pool size: 10 connections
- Max overflow: 20 connections
- Pre-ping enabled (auto-reconnect)

---

### MongoDB

**Connection String**:
```
mongodb://username:password@localhost:27017/
```

**Database**: `social_media_db`

**Collections**:
- `video_analysis`
- `ai_logs`
- `analytics_raw`

---

## Background Job Integration

### Celery

**Broker**: Redis (`redis://localhost:6379/0`)

**Result Backend**: Redis (`redis://localhost:6379/0`)

**Tasks**:
- `publish_scheduled_posts` - Runs every minute
- `sync_analytics` - Runs daily at 2 AM
- `cleanup_old_files` - Runs weekly
- `refresh_expired_tokens` - Runs hourly

**Worker Command**:
```bash
celery -A app.tasks worker --loglevel=info
```

**Beat Scheduler**:
```bash
celery -A app.tasks beat --loglevel=info
```

---

## Cloud Storage (Planned)

### AWS S3

**Purpose**: Store uploaded media files

**Buckets**:
- `social-media-uploads` - User uploads
- `social-media-thumbnails` - Generated thumbnails

**Upload Flow**:
1. Generate pre-signed URL
2. Frontend uploads directly to S3
3. Backend receives S3 key
4. Store S3 key in `media` table

---

### Cloudinary (Alternative)

**Purpose**: Image/video optimization and CDN

**Features**:
- Automatic format conversion (WebP, AVIF)
- Thumbnail generation
- Video transcoding
- Global CDN

---

# 13. Security

## Authentication Security

### Password Hashing

**Algorithm**: Bcrypt with salt

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hash password on registration
hashed_password = pwd_context.hash(plain_password)

# Verify on login
is_valid = pwd_context.verify(plain_password, hashed_password)
```

**Why Bcrypt?**
- Adaptive algorithm (increases difficulty over time)
- Built-in salt (prevents rainbow table attacks)
- Slow by design (prevents brute force)
- Industry standard

---

### JWT Token Security

**Token Structure**:
```json
{
  "sub": "user_id",
  "exp": 1735689600,
  "iat": 1735084800
}
```

**Signing Algorithm**: HS256 (HMAC SHA-256)

**Secret Key**: 256-bit random key stored in `.env`

```python
SECRET_KEY = os.getenv("JWT_SECRET_KEY")  # Must be random and strong

def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(days=7),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```

**Token Storage**:
- Frontend: `localStorage.setItem('token', token)`
- Transmitted via: `Authorization: Bearer {token}` header
- Never logged or exposed in URLs

**Token Expiration**:
- Access tokens: 7 days
- Refresh tokens: Not yet implemented (planned)

**Protection Against**:
- Token theft: Short expiration window
- XSS attacks: No cookies (localStorage instead)
- CSRF: Not applicable (no cookies)

---

## API Security

### CORS Configuration

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend origin
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Length", "X-Request-ID"]
)
```

**Production Configuration**:
```python
allow_origins=[
    "https://yourdomain.com",
    "https://www.yourdomain.com"
]
```

---

### Rate Limiting

**Implementation**: Redis-based token bucket

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")  # 5 login attempts per minute
def login(request: Request):
    pass

@app.post("/api/v1/posts/upload")
@limiter.limit("10/hour")  # 10 uploads per hour
def upload_video(request: Request):
    pass
```

**Rate Limit Tiers**:
- Login: 5 per minute
- Video upload: 10 per hour
- Post creation: 50 per hour
- API reads: 1000 per hour

**Protection Against**:
- Brute force login attacks
- API abuse
- DDoS attacks (basic protection)

---

### Input Validation

**Backend Validation (Pydantic)**:

```python
from pydantic import BaseModel, validator, EmailStr

class UserCreate(BaseModel):
    email: EmailStr  # Auto-validates email format
    password: str
    name: str | None = None
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain digit')
        return v
```

**Frontend Validation (React Hook Form)**:

```typescript
const { register, formState: { errors } } = useForm();

<input
  {...register('email', {
    required: 'Email required',
    pattern: {
      value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
      message: 'Invalid email'
    }
  })}
/>
```

**Protection Against**:
- SQL injection (ORM prevents)
- XSS (input sanitization)
- Invalid data types
- Buffer overflow attacks

---

### SQL Injection Prevention

**Using SQLAlchemy ORM** (parameterized queries):

```python
# SAFE - parameterized
user = db.query(User).filter(User.email == email).first()

# UNSAFE - string interpolation (NEVER DO THIS)
# query = f"SELECT * FROM users WHERE email = '{email}'"
```

All database queries use SQLAlchemy's ORM or prepared statements, preventing SQL injection.

---

### OAuth Token Security

**Storage**:
- Access tokens: PostgreSQL `social_accounts` table (encrypted column)
- Refresh tokens: Same table, separate column

**Encryption**:
```python
from cryptography.fernet import Fernet

# Generate key (store in .env)
ENCRYPTION_KEY = Fernet.generate_key()
cipher = Fernet(ENCRYPTION_KEY)

# Encrypt before storing
encrypted_token = cipher.encrypt(access_token.encode())

# Decrypt when using
decrypted_token = cipher.decrypt(encrypted_token).decode()
```

**Token Refresh**:
- Automatic refresh when `token_expires_at` < now + 1 day
- Happens before API calls to platforms
- Updated in database immediately

---

## File Upload Security

### File Type Validation

```python
ALLOWED_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv'}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB

def validate_upload(file: UploadFile):
    # Check extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Invalid file type")
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    size = file.file.tell()
    file.file.seek(0)  # Reset
    
    if size > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large")
    
    # Check MIME type (double-check)
    if not file.content_type.startswith('video/'):
        raise HTTPException(400, "Not a video file")
```

---

### File Storage Isolation

```python
import uuid

def save_upload(file: UploadFile, user_id: int):
    # Generate unique filename
    unique_id = uuid.uuid4().hex
    ext = os.path.splitext(file.filename)[1]
    filename = f"{user_id}_{unique_id}{ext}"
    
    # Store in user-specific directory
    user_dir = f"/uploads/user_{user_id}"
    os.makedirs(user_dir, exist_ok=True)
    
    file_path = os.path.join(user_dir, filename)
    
    # Save with restricted permissions
    with open(file_path, 'wb') as f:
        shutil.copyfileobj(file.file, f)
    
    # Set permissions: owner read/write only
    os.chmod(file_path, 0o600)
    
    return file_path
```

---

### Temporary File Cleanup

```python
import shutil
from pathlib import Path

def cleanup_temp_files(job_id: str):
    """
    Clean up temporary files after processing
    Called in finally block to ensure cleanup even on errors
    """
    temp_dir = Path(f"/tmp/video_analysis/{job_id}")
    
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
```

---

## Environment Variables

**Sensitive Data in `.env`**:

```bash
# Database credentials
DATABASE_URL=postgresql://user:password@localhost/db
MONGODB_URI=mongodb://user:password@localhost:27017

# JWT secret (256-bit random)
JWT_SECRET_KEY=your-super-secret-key-here-use-openssl-rand-base64-32

# API keys
GEMINI_API_KEY=AIza...
INSTAGRAM_CLIENT_SECRET=abc123...
FACEBOOK_APP_SECRET=xyz789...

# Encryption key for tokens
TOKEN_ENCRYPTION_KEY=fernet-key-here
```

**`.env` File Security**:
- Added to `.gitignore` (never committed)
- Restricted file permissions: `chmod 600 .env`
- Different values for dev/staging/production
- Rotated regularly (every 90 days)

---

## HTTPS/TLS

**Production Requirements**:
- All API communication over HTTPS
- TLS 1.2 or higher
- SSL certificate from Let's Encrypt (free) or commercial CA

**FastAPI Configuration**:
```python
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=443,
        ssl_keyfile="/path/to/privkey.pem",
        ssl_certfile="/path/to/fullchain.pem"
    )
```

---

## API Key Management

**Platform API Keys Storage**:

```python
# .env file
INSTAGRAM_CLIENT_ID=...
INSTAGRAM_CLIENT_SECRET=...
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
TWITTER_API_KEY=...
TWITTER_API_SECRET=...
```

**Accessing Keys**:
```python
import os
from dotenv import load_dotenv

load_dotenv()

INSTAGRAM_CLIENT_ID = os.getenv("INSTAGRAM_CLIENT_ID")

# Validate key is present
if not INSTAGRAM_CLIENT_ID:
    raise ValueError("INSTAGRAM_CLIENT_ID not set in .env")
```

**Key Rotation**:
- Platform keys rotated every 6 months
- Old keys kept for 30-day grace period
- Automated alerts when keys expire

---

## Audit Logging

**All sensitive actions logged**:

```python
def log_audit(
    user_id: int,
    action: str,
    entity_type: str,
    entity_id: int,
    ip_address: str,
    user_agent: str,
    old_values: dict = None,
    new_values: dict = None
):
    audit_log = AuditLog(
        user_id=user_id,
        action=action,  # e.g., "delete_post", "update_user"
        entity_type=entity_type,  # e.g., "post", "user"
        entity_id=entity_id,
        ip_address=ip_address,
        user_agent=user_agent,
        old_values=old_values,
        new_values=new_values,
        created_at=datetime.utcnow()
    )
    db.add(audit_log)
    db.commit()
```

**Logged Actions**:
- User login/logout
- Post creation/deletion
- Account connections/disconnections
- Role changes
- Failed authentication attempts
- API key usage

---

## Security Headers

```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

# Force HTTPS in production
if ENV == "production":
    app.add_middleware(HTTPSRedirectMiddleware)

# Restrict host headers
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["yourdomain.com", "*.yourdomain.com"]
)

# Custom security headers
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

---

## Vulnerabilities Addressed

| Vulnerability | Mitigation |
|---------------|------------|
| SQL Injection | SQLAlchemy ORM with parameterized queries |
| XSS | Input sanitization, Content-Security-Policy |
| CSRF | JWT (no cookies), CORS restrictions |
| Brute Force | Rate limiting, account lockout |
| Token Theft | Short expiration, HTTPS only |
| Insecure Storage | Encrypted tokens, secure file permissions |
| API Abuse | Rate limiting, API key validation |
| DDoS | Rate limiting, CDN (Cloudflare in production) |
| File Upload | Type validation, size limits, virus scanning (planned) |
| Privilege Escalation | Role-based access control, permission checks |

---

# 14. Error Handling

## Frontend Error Handling

### API Error Interceptor

```typescript
// lib/api.ts
import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      // Server responded with error
      const status = error.response.status;
      const message = error.response.data?.detail || 'An error occurred';
      
      switch (status) {
        case 401:
          // Unauthorized - clear token and redirect to login
          localStorage.removeItem('token');
          window.location.href = '/login';
          break;
        case 403:
          // Forbidden
          toast.error('You do not have permission to perform this action');
          break;
        case 404:
          toast.error('Resource not found');
          break;
        case 429:
          toast.error('Too many requests. Please wait and try again.');
          break;
        case 500:
          toast.error('Server error. Please try again later.');
          break;
        default:
          toast.error(message);
      }
    } else if (error.request) {
      // Request made but no response
      toast.error('Network error. Please check your connection.');
    } else {
      // Something else went wrong
      toast.error('An unexpected error occurred');
    }
    
    return Promise.reject(error);
  }
);
```

---

### Component-Level Error Boundaries

```typescript
// components/shared/ErrorBoundary.tsx
import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Error caught by boundary:', error, errorInfo);
    
    // Log to monitoring service (e.g., Sentry)
    // logErrorToService(error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="error-container">
          <h2>Something went wrong</h2>
          <p>{this.state.error?.message}</p>
          <button onClick={() => window.location.reload()}>
            Reload Page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

// Usage
<ErrorBoundary>
  <CreatePostPage />
</ErrorBoundary>
```

---

### Form Validation Errors

```typescript
// React Hook Form error display
const { register, formState: { errors } } = useForm();

<input
  {...register('email', {
    required: 'Email is required',
    pattern: {
      value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
      message: 'Invalid email address'
    }
  })}
  className={errors.email ? 'border-red-500' : ''}
/>
{errors.email && (
  <span className="text-red-500 text-sm">
    {errors.email.message}
  </span>
)}
```

---

## Backend Error Handling

### Global Exception Handler

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
import logging

logger = logging.getLogger(__name__)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors"""
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error",
            "errors": exc.errors()
        }
    )

@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    """Handle database integrity errors (unique constraints, foreign keys)"""
    logger.error(f"Database integrity error: {exc}")
    
    error_message = "Database constraint violation"
    
    # Parse constraint name from error
    if "unique" in str(exc).lower():
        error_message = "A record with this value already exists"
    elif "foreign key" in str(exc).lower():
        error_message = "Referenced record does not exist"
    
    return JSONResponse(
        status_code=409,
        content={"detail": error_message}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all for unexpected errors"""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred",
            "type": type(exc).__name__
        }
    )
```

---

### Custom Exceptions

```python
# app/utils/exceptions.py

class AppException(Exception):
    """Base exception for application"""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class PostNotFoundException(AppException):
    def __init__(self, post_id: int):
        super().__init__(
            message=f"Post with ID {post_id} not found",
            status_code=404
        )

class PlatformConnectionError(AppException):
    def __init__(self, platform: str, reason: str):
        super().__init__(
            message=f"Failed to connect to {platform}: {reason}",
            status_code=503
        )

class TokenExpiredException(AppException):
    def __init__(self, platform: str):
        super().__init__(
            message=f"{platform} authentication expired. Please reconnect your account.",
            status_code=401
        )

# Usage in endpoints
@router.post("/{post_id}/publish")
async def publish_post(post_id: int):
    post = db.query(Post).filter(Post.id == post_id).first()
    
    if not post:
        raise PostNotFoundException(post_id)
    
    # ... publishing logic
```

---

### Video Processing Errors

```python
async def analyze_video_file(upload_file: UploadFile):
    job_id = uuid.uuid4().hex
    temp_root = Path(f"/tmp/video_analysis/{job_id}")
    
    try:
        # Step 1: Save video
        video_path = save_upload_to_temp(upload_file, temp_root)
        
        # Step 2: Extract frames
        try:
            frames = extract_frames(video_path)
        except cv2.error as e:
            logger.error(f"OpenCV error: {e}")
            raise HTTPException(400, "Invalid video format or corrupted file")
        
        # Step 3: Transcribe audio
        try:
            transcript = transcribe_audio(video_path)
        except Exception as e:
            logger.warning(f"Transcription failed: {e}")
            transcript = ""  # Continue without transcript
        
        # Step 4: Analyze frames
        try:
            descriptions = analyze_frames_with_blip2(frames)
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.error("GPU OOM, falling back to CPU")
                descriptions = analyze_frames_with_blip2(frames, device="cpu")
            else:
                # Use fallback descriptions
                descriptions = [
                    {"description": f"Frame {i}", "confidence": 0.0}
                    for i in range(len(frames))
                ]
        
        # Step 5: Generate captions
        try:
            captions = generate_caption_with_gemini(transcript, descriptions)
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            captions = generate_caption_local(transcript, descriptions)
        
        return {
            "caption": captions["caption"],
            "analysis": {
                "transcript": transcript,
                "descriptions": descriptions
            }
        }
        
    except Exception as e:
        logger.exception(f"Video analysis failed: {e}")
        raise HTTPException(500, f"Video processing failed: {str(e)}")
    
    finally:
        # Always cleanup temp files
        cleanup_temp_files(job_id)
```

---

### Platform API Errors

```python
def publish_to_instagram(post, media, access_token):
    try:
        # Upload media
        response = requests.post(
            f"https://graph.instagram.com/me/media",
            params={"access_token": access_token},
            json={
                "video_url": media.file_url,
                "caption": post.caption
            },
            timeout=30
        )
        
        response.raise_for_status()
        
    except requests.exceptions.Timeout:
        raise PlatformConnectionError("Instagram", "Request timed out")
    
    except requests.exceptions.ConnectionError:
        raise PlatformConnectionError("Instagram", "Network error")
    
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code
        error_data = e.response.json()
        
        if status_code == 401:
            raise TokenExpiredException("Instagram")
        elif status_code == 429:
            raise PlatformConnectionError("Instagram", "Rate limit exceeded")
        elif status_code == 400:
            error_message = error_data.get("error", {}).get("message", "Invalid request")
            raise PlatformConnectionError("Instagram", error_message)
        else:
            raise PlatformConnectionError("Instagram", f"HTTP {status_code}")
```

---

### Database Error Handling

```python
from sqlalchemy.exc import OperationalError, IntegrityError

def create_post(post_data: PostIn, db: Session):
    try:
        post = Post(**post_data.dict())
        db.add(post)
        db.commit()
        db.refresh(post)
        return post
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Integrity error: {e}")
        
        if "unique" in str(e).lower():
            raise HTTPException(409, "Post with this title already exists")
        else:
            raise HTTPException(400, "Database constraint violation")
    
    except OperationalError as e:
        db.rollback()
        logger.error(f"Database operational error: {e}")
        raise HTTPException(503, "Database is temporarily unavailable")
    
    except Exception as e:
        db.rollback()
        logger.exception(f"Unexpected database error: {e}")
        raise HTTPException(500, "Failed to create post")
```

---

### Error Response Format

**Standard Error Response**:

```json
{
  "detail": "Error message here",
  "type": "ValueError",
  "field": "email",  // For validation errors
  "code": "UNIQUE_CONSTRAINT_VIOLATION"  // For specific error types
}
```

**Validation Error Response**:

```json
{
  "detail": "Validation error",
  "errors": [
    {
      "loc": ["body", "email"],
      "msg": "field required",
      "type": "value_error.missing"
    },
    {
      "loc": ["body", "password"],
      "msg": "ensure this value has at least 8 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

---

### Logging Configuration

```python
import logging
from logging.handlers import RotatingFileHandler

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        # Console handler
        logging.StreamHandler(),
        # File handler (rotates at 10MB, keeps 5 backups)
        RotatingFileHandler(
            "logs/app.log",
            maxBytes=10*1024*1024,
            backupCount=5
        )
    ]
)

# Set specific logger levels
logging.getLogger("uvicorn").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

# Application logger
logger = logging.getLogger(__name__)

# Usage
logger.info("Processing video upload")
logger.warning("Gemini API slow response: 5.2s")
logger.error("Failed to publish to Instagram", exc_info=True)
```

---

## Error Monitoring (Planned)

**Sentry Integration**:

```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

if ENV == "production":
    sentry_sdk.init(
        dsn=os.getenv("SENTRY_DSN"),
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
        profiles_sample_rate=0.1,
        environment="production"
    )
```

---

# 15. Performance Optimizations

## Backend Optimizations

### Database Query Optimization

**Connection Pooling**:
```python
engine = create_engine(
    DATABASE_URL,
    pool_size=10,        # Maintain 10 persistent connections
    max_overflow=20,     # Allow 20 additional connections when needed
    pool_pre_ping=True,  # Verify connections before use
    pool_recycle=3600    # Recycle connections every hour
)
```

**Lazy Loading vs Eager Loading**:
```python
# Avoid N+1 queries with eager loading
posts = db.query(Post).options(
    joinedload(Post.user),          # Load user in same query
    joinedload(Post.post_platforms),  # Load platforms
    joinedload(Post.media)            # Load media
).all()

# Instead of:
# posts = db.query(Post).all()  # 1 query
# for post in posts:
#     user = post.user          # N queries (N+1 problem)
```

**Indexes**:
```python
# Indexes defined in models/base.py
class Post(Base):
    __table_args__ = (
        Index('idx_post_status', 'status'),               # Filter by status
        Index('idx_post_scheduled', 'scheduled_for'),     # Scheduler queries
        Index('idx_post_user_created', 'user_id', 'created_at'),  # User posts sorted
    )
```

**Query Caching** (planned):
```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_user_by_email(email: str):
    return db.query(User).filter(User.email == email).first()
```

---

### API Response Caching

**Redis Caching**:
```python
import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, db=1)

def get_analytics_cached(account_id: int, date: str):
    cache_key = f"analytics:{account_id}:{date}"
    
    # Check cache
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # Query database
    analytics = db.query(Analytics).filter(
        Analytics.social_account_id == account_id,
        Analytics.date == date
    ).first()
    
    # Store in cache (expire after 1 hour)
    if analytics:
        redis_client.setex(
            cache_key,
            3600,  # TTL: 1 hour
            json.dumps(analytics_to_dict(analytics))
        )
    
    return analytics
```

---

### Async Processing

**Background Tasks with Celery**:
```python
from celery import Celery

celery_app = Celery('tasks', broker='redis://localhost:6379/0')

@celery_app.task
def process_video_async(video_path: str, post_id: int):
    """
    Process video in background
    Frees up web worker immediately
    """
    result = analyze_video_file(video_path)
    
    # Update post with results
    db = SessionLocal()
    post = db.query(Post).filter(Post.id == post_id).first()
    post.post_metadata = result["analysis"]
    db.commit()
    db.close()

# In API endpoint
@router.post("/posts/upload-async")
async def upload_video_async(file: UploadFile):
    # Save file
    video_path = save_upload(file)
    
    # Create post
    post = Post(user_id=current_user.id, status="processing")
    db.add(post)
    db.commit()
    
    # Queue background task
    process_video_async.delay(video_path, post.id)
    
    return {"status": "processing", "post_id": post.id}
```

---

### Video Processing Optimization

**Frame Extraction Strategy**:
```python
# Instead of extracting all frames
# Extract 1 frame per second (adaptive based on duration)

def calculate_frame_extraction_rate(duration: float):
    if duration < 30:
        return 1.0  # 1 FPS (extract all seconds)
    elif duration < 120:
        return 0.5  # 0.5 FPS (every 2 seconds)
    else:
        return 0.25  # 0.25 FPS (every 4 seconds)

# Reduce frames to analyze with BLIP2
max_frames = min(5, len(all_frames))
```

**GPU Batching for BLIP2**:
```python
def analyze_frames_batch(frame_paths: List[str], batch_size=4):
    """
    Process multiple frames in single GPU call
    4x faster than individual frames
    """
    results = []
    
    for i in range(0, len(frame_paths), batch_size):
        batch = frame_paths[i:i+batch_size]
        images = [Image.open(p) for p in batch]
        
        # Batch processing
        inputs = processor(images=images, return_tensors="pt").to(device)
        outputs = model.generate(**inputs, max_length=50)
        
        for j, output in enumerate(outputs):
            description = processor.decode(output, skip_special_tokens=True)
            results.append({
                "frame_index": i + j,
                "description": description
            })
    
    return results
```

**Whisper Model Choice**:
- Small model: 244M params, ~10GB RAM, 5-10s processing
- Medium model: 769M params, ~20GB RAM, 15-30s processing
- **Chosen**: Small (sufficient accuracy, 3x faster)

---

### Pagination

**Offset-Based Pagination**:
```python
@router.get("/posts")
def list_posts(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    total = db.query(Post).count()
    posts = db.query(Post).offset(skip).limit(limit).all()
    
    return {
        "items": posts,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total
    }
```

**Cursor-Based Pagination** (planned, better for real-time feeds):
```python
@router.get("/posts/feed")
def get_feed(cursor: Optional[int] = None, limit: int = 20):
    query = db.query(Post).order_by(Post.created_at.desc())
    
    if cursor:
        # Get posts created before cursor
        query = query.filter(Post.id < cursor)
    
    posts = query.limit(limit + 1).all()
    
    has_more = len(posts) > limit
    if has_more:
        posts = posts[:limit]
        next_cursor = posts[-1].id
    else:
        next_cursor = None
    
    return {
        "items": posts,
        "next_cursor": next_cursor,
        "has_more": has_more
    }
```

---

## Frontend Optimizations

### Code Splitting

**React Router Lazy Loading**:
```typescript
import { lazy, Suspense } from 'react';

// Lazy load page components
const CreatePostPage = lazy(() => import('./features/posts/pages/CreatePostPage'));
const AnalyticsDashboard = lazy(() => import('./features/analytics/pages/AnalyticsDashboard'));

// In routes
<Route
  path="/posts/create"
  element={
    <Suspense fallback={<LoadingSpinner />}>
      <CreatePostPage />
    </Suspense>
  }
/>
```

**Vite Code Splitting**:
```typescript
// vite.config.ts
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'ui-vendor': ['@radix-ui/react-dialog', '@radix-ui/react-dropdown-menu'],
          'chart-vendor': ['recharts']
        }
      }
    }
  }
});
```

---

### Image/Video Optimization

**Progressive Upload**:
```typescript
const uploadVideo = async (file: File) => {
  const chunkSize = 1024 * 1024; // 1MB chunks
  const chunks = Math.ceil(file.size / chunkSize);
  
  for (let i = 0; i < chunks; i++) {
    const start = i * chunkSize;
    const end = Math.min(start + chunkSize, file.size);
    const chunk = file.slice(start, end);
    
    await api.post('/media/upload-chunk', chunk, {
      headers: {
        'Content-Range': `bytes ${start}-${end-1}/${file.size}`
      },
      onUploadProgress: (e) => {
        const progress = ((i * chunkSize + e.loaded) / file.size) * 100;
        setUploadProgress(progress);
      }
    });
  }
};
```

**Lazy Image Loading**:
```tsx
<img
  src={thumbnail}
  loading="lazy"  // Native lazy loading
  alt="Post preview"
/>
```

---

### React Performance

**Memoization**:
```typescript
import { memo, useMemo, useCallback } from 'react';

// Memoize expensive component
const PostCard = memo(({ post }: { post: Post }) => {
  // Component only re-renders if post changes
  return <div>{post.title}</div>;
});

// Memoize expensive computation
const ExpensiveComponent = ({ data }: { data: any[] }) => {
  const processedData = useMemo(() => {
    return data.map(item => expensiveTransform(item));
  }, [data]);  // Only recalculate when data changes
  
  return <div>{processedData}</div>;
};

// Memoize callback
const Parent = () => {
  const handleClick = useCallback(() => {
    console.log('Clicked');
  }, []);  // Function reference stays same across renders
  
  return <Child onClick={handleClick} />;
};
```

**Virtual Scrolling** (planned for long lists):
```typescript
import { useVirtualizer } from '@tanstack/react-virtual';

const PostsList = ({ posts }: { posts: Post[] }) => {
  const parentRef = useRef<HTMLDivElement>(null);
  
  const virtualizer = useVirtualizer({
    count: posts.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 200,  // Estimated height of each item
  });
  
  return (
    <div ref={parentRef} style={{ height: '600px', overflow: 'auto' }}>
      <div style={{ height: `${virtualizer.getTotalSize()}px` }}>
        {virtualizer.getVirtualItems().map((virtualRow) => (
          <div
            key={virtualRow.index}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: `${virtualRow.size}px`,
              transform: `translateY(${virtualRow.start}px)`
            }}
          >
            <PostCard post={posts[virtualRow.index]} />
          </div>
        ))}
      </div>
    </div>
  );
};
```

---

### Bundle Size Optimization

**Current Bundle Sizes**:
- Main bundle: ~250KB (gzipped)
- React vendor: ~120KB
- UI vendor: ~80KB
- Chart vendor: ~60KB

**Optimizations Applied**:
1. Tree-shaking (Vite automatic)
2. Minification (Terser)
3. Code splitting by route
4. Dynamic imports for heavy components

**Target**: <200KB main bundle (gzipped)

---

## Database Performance

### Query Analysis

**Using EXPLAIN**:
```python
from sqlalchemy import text

# Analyze query performance
query = db.query(Post).filter(Post.status == 'published')
explain = db.execute(text(f"EXPLAIN ANALYZE {query}"))
print(explain.fetchall())
```

**Slow Query Logging**:
```python
# In PostgreSQL postgresql.conf
log_min_duration_statement = 1000  # Log queries > 1 second
```

---

### MongoDB Performance

**Indexes**:
```python
# Create indexes on frequently queried fields
db.video_analysis.create_index([("media_id", 1)])
db.video_analysis.create_index([("created_at", -1)])
db.ai_logs.create_index([("timestamp", -1)])
```

**Aggregation Pipeline**:
```python
# Efficient aggregation vs multiple queries
pipeline = [
    {"$match": {"user_id": user_id}},
    {"$group": {
        "_id": "$platform",
        "total_videos": {"$sum": 1},
        "avg_duration": {"$avg": "$duration_seconds"}
    }},
    {"$sort": {"total_videos": -1}}
]

results = db.video_analysis.aggregate(pipeline)
```

---

## Network Optimization

### HTTP/2

**Uvicorn Configuration**:
```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8000,
    http="h2"  # Enable HTTP/2
)
```

**Benefits**:
- Multiplexing (parallel requests over single connection)
- Header compression
- Server push (planned)

---

### CDN (Planned)

**Cloudflare Integration**:
- Static assets served from CDN
- Edge caching for API responses
- DDoS protection
- Automatic image optimization

---

## Monitoring & Metrics

### Performance Metrics to Track

```python
import time
from functools import wraps

def measure_time(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.time()
        result = await func(*args, **kwargs)
        duration = time.time() - start
        
        logger.info(f"{func.__name__} took {duration:.2f}s")
        
        # Send to monitoring service
        # metrics.timing(f'function.{func.__name__}', duration)
        
        return result
    return wrapper

@measure_time
async def analyze_video_file(file: UploadFile):
    # ... processing logic
    pass
```

**Key Metrics**:
- API response times (P50, P95, P99)
- Video processing duration
- Database query times
- Cache hit rates
- Error rates by endpoint
- Background job queue length

---

# 16. Deployment

## Development Environment

### Prerequisites

**System Requirements**:
- Python 3.10 or higher
- Node.js 18 or higher
- PostgreSQL 14 or higher
- MongoDB 6.0 or higher
- Redis 7.0 or higher (for Celery)
- Git

**Optional (for AI features)**:
- CUDA-capable GPU (NVIDIA)
- CUDA Toolkit 11.8+
- 8GB+ GPU VRAM

---

### Backend Setup

1. **Clone Repository**:
```bash
git clone https://github.com/yourusername/social-media-platform.git
cd social-media-platform/backend
```

2. **Create Virtual Environment**:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install Dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure Environment Variables**:
```bash
cp .env.example .env
# Edit .env with your credentials
```

Required variables:
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/social_media_db
MONGODB_URI=mongodb://localhost:27017/

# JWT
JWT_SECRET_KEY=your-secret-key-here

# Gemini AI
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash

# Social Platforms (OAuth)
INSTAGRAM_CLIENT_ID=...
INSTAGRAM_CLIENT_SECRET=...
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...
# ... etc for other platforms
```

5. **Initialize Database**:
```bash
# PostgreSQL
createdb social_media_db

# Run migrations (auto-created on startup)
python -m app.main  # Tables created automatically
```

6. **Start Server**:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

7. **Start Celery Worker** (separate terminal):
```bash
celery -A app.tasks worker --loglevel=info
```

8. **Start Celery Beat** (separate terminal):
```bash
celery -A app.tasks beat --loglevel=info
```

---

### Frontend Setup

1. **Navigate to Frontend Directory**:
```bash
cd ../frontend
```

2. **Install Dependencies**:
```bash
npm install
```

3. **Configure Environment**:
```bash
cp .env.example .env.local
```

Required variables:
```bash
VITE_API_URL=http://localhost:8000
```

4. **Start Development Server**:
```bash
npm run dev
```

Frontend runs on `http://localhost:3000`

---

## Production Deployment

### Docker Deployment (Recommended)

**Dockerfile (Backend)**:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app/ ./app/
COPY .env .env

# Expose port
EXPOSE 8000

# Run uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Dockerfile (Frontend)**:
```dockerfile
FROM node:18-alpine AS build

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json ./
RUN npm ci

# Build app
COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

**Docker Compose**:
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_DB: social_media_db
      POSTGRES_USER: dbuser
      POSTGRES_PASSWORD: dbpassword
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  mongodb:
    image: mongo:6.0
    volumes:
      - mongo_data:/data/db
    ports:
      - "27017:27017"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - mongodb
      - redis
    environment:
      DATABASE_URL: postgresql://dbuser:dbpassword@postgres:5432/social_media_db
      MONGODB_URI: mongodb://mongodb:27017/
      REDIS_URL: redis://redis:6379/0

  celery_worker:
    build: ./backend
    command: celery -A app.tasks worker --loglevel=info
    depends_on:
      - redis
      - postgres
      - mongodb
    environment:
      DATABASE_URL: postgresql://dbuser:dbpassword@postgres:5432/social_media_db
      REDIS_URL: redis://redis:6379/0

  celery_beat:
    build: ./backend
    command: celery -A app.tasks beat --loglevel=info
    depends_on:
      - redis
    environment:
      REDIS_URL: redis://redis:6379/0

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
  mongo_data:
```

**Run with Docker Compose**:
```bash
docker-compose up -d
```

---

### Cloud Deployment (AWS)

**Architecture**:
```
User → CloudFront (CDN) → S3 (Frontend Static Files)
                        ↓
User → Route 53 (DNS) → ALB (Load Balancer)
                        ↓
                    ECS (Backend Containers)
                        ↓
                ├─→ RDS (PostgreSQL)
                ├─→ DocumentDB (MongoDB)
                ├─→ ElastiCache (Redis)
                └─→ S3 (Media Storage)
```

**Services Used**:
- **ECS Fargate**: Run Docker containers
- **RDS**: Managed PostgreSQL
- **DocumentDB**: MongoDB-compatible database
- **ElastiCache**: Managed Redis
- **S3**: Media file storage
- **CloudFront**: CDN for frontend
- **Route 53**: DNS management
- **ALB**: Application Load Balancer
- **ECR**: Docker image registry
- **CloudWatch**: Logging and monitoring

---

### Environment Variables by Environment

| Variable | Development | Production |
|----------|------------|------------|
| DATABASE_URL | localhost | RDS endpoint |
| MONGODB_URI | localhost | DocumentDB endpoint |
| REDIS_URL | localhost | ElastiCache endpoint |
| CORS_ORIGINS | * | Specific domain |
| DEBUG | true | false |
| LOG_LEVEL | DEBUG | INFO |
| SENTRY_DSN | (empty) | Sentry DSN |

---

### CI/CD Pipeline (GitHub Actions)

**.github/workflows/deploy.yml**:
```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Run backend tests
        run: |
          cd backend
          pip install -r requirements.txt
          pytest
      
      - name: Run frontend tests
        run: |
          cd frontend
          npm install
          npm test

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v1
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Build and push Docker images
        run: |
          # Backend
          cd backend
          docker build -t social-media-backend .
          docker tag social-media-backend:latest $ECR_REGISTRY/backend:latest
          docker push $ECR_REGISTRY/backend:latest
          
          # Frontend
          cd ../frontend
          docker build -t social-media-frontend .
          docker tag social-media-frontend:latest $ECR_REGISTRY/frontend:latest
          docker push $ECR_REGISTRY/frontend:latest
      
      - name: Deploy to ECS
        run: |
          aws ecs update-service --cluster production --service backend --force-new-deployment
          aws ecs update-service --cluster production --service frontend --force-new-deployment
```

---

### Monitoring & Logging

**CloudWatch Logs**:
- Application logs from ECS containers
- Alarms for error rates
- Dashboard for key metrics

**Sentry** (Error Tracking):
```python
import sentry_sdk

sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    environment="production",
    traces_sample_rate=0.1
)
```

---

# 17. Mermaid Diagrams

## High-Level Architecture Diagram

```mermaid
graph TB
    subgraph "Frontend (React + Vite)"
        UI[User Interface]
        Auth[Authentication]
        PostCreation[Post Creation]
        Analytics[Analytics Dashboard]
    end

    subgraph "Backend (FastAPI)"
        API[REST API]
        VideoService[Video Analysis Service]
        PublishService[Publishing Service]
        AuthService[Auth Service]
    end

    subgraph "Databases"
        Postgres[(PostgreSQL)]
        Mongo[(MongoDB)]
        Redis[(Redis)]
    end

    subgraph "AI Services"
        Whisper[Whisper - Transcription]
        BLIP2[BLIP2 - Vision]
        EasyOCR[EasyOCR - Text Detection]
        Gemini[Gemini - Caption Generation]
    end

    subgraph "External APIs"
        Instagram[Instagram Graph API]
        Facebook[Facebook Graph API]
        YouTube[YouTube Data API]
        Twitter[Twitter API]
        LinkedIn[LinkedIn API]
        TikTok[TikTok API]
    end

    subgraph "Background Jobs"
        Celery[Celery Worker]
        Beat[Celery Beat]
    end

    UI --> API
    Auth --> API
    PostCreation --> API
    Analytics --> API

    API --> VideoService
    API --> PublishService
    API --> AuthService

    VideoService --> Whisper
    VideoService --> BLIP2
    VideoService --> EasyOCR
    VideoService --> Gemini

    PublishService --> Instagram
    PublishService --> Facebook
    PublishService --> YouTube
    PublishService --> Twitter
    PublishService --> LinkedIn
    PublishService --> TikTok

    API --> Postgres
    API --> Mongo
    API --> Redis

    Celery --> Postgres
    Celery --> Redis
    Beat --> Redis
    Beat --> Celery

    style Whisper fill:#90EE90
    style BLIP2 fill:#90EE90
    style EasyOCR fill:#90EE90
    style Gemini fill:#FFD700
    style Postgres fill:#336791
    style Mongo fill:#4DB33D
    style Redis fill:#DC382D
```

---

## End-to-End Video Processing Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant VideoService
    participant Whisper
    participant BLIP2
    participant OCR
    participant Gemini
    participant MongoDB
    participant PostgreSQL

    User->>Frontend: Upload video.mp4
    Frontend->>API: POST /posts/upload
    API->>VideoService: analyze_video_file()

    rect rgb(240, 248, 255)
        Note over VideoService: Step 1-3: Frame Extraction
        VideoService->>VideoService: Save to /tmp
        VideoService->>VideoService: Extract frames (OpenCV)
        VideoService->>VideoService: Select key frames
    end

    rect rgb(255, 250, 240)
        Note over VideoService,Whisper: Step 4: Audio Transcription
        VideoService->>Whisper: transcribe_audio()
        Whisper-->>VideoService: {text, segments, language}
    end

    rect rgb(240, 255, 240)
        Note over VideoService,BLIP2: Step 5: Visual Analysis
        VideoService->>BLIP2: analyze_frames()
        BLIP2-->>VideoService: {descriptions, objects}
    end

    rect rgb(255, 240, 245)
        Note over VideoService,OCR: Step 6: Text Detection
        VideoService->>OCR: detect_text()
        OCR-->>VideoService: {on_screen_text, ocr_results}
    end

    rect rgb(255, 255, 224)
        Note over VideoService,Gemini: Step 7: Caption Generation
        VideoService->>VideoService: Aggregate insights
        VideoService->>Gemini: generate_caption()
        Gemini-->>VideoService: {caption, hashtags, title}
    end

    VideoService->>MongoDB: Store video_analysis
    VideoService->>VideoService: Cleanup temp files
    VideoService-->>API: Return results
    API-->>Frontend: {caption, analysis, hashtags}
    Frontend-->>User: Display generated caption

    User->>Frontend: Customize caption
    User->>Frontend: Click "Publish"
    Frontend->>API: POST /posts/{id}/publish
    API->>PostgreSQL: Create Post record
    PostgreSQL-->>API: post_id
    API-->>Frontend: {post_id, status: "published"}
```

---

## Post Publishing Sequence Diagram

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant PublishService
    participant PostgreSQL
    participant Instagram
    participant YouTube
    participant Facebook

    User->>Frontend: Click "Publish Now"
    Frontend->>API: POST /posts/{id}/publish?platforms=1,2,5
    API->>PostgreSQL: Load post, media, accounts
    PostgreSQL-->>API: Post data + OAuth tokens

    par Publish to Instagram
        API->>PublishService: publish_to_instagram()
        PublishService->>Instagram: Check token expiration
        Instagram-->>PublishService: Token valid
        PublishService->>Instagram: Upload video
        Instagram-->>PublishService: media_id
        PublishService->>Instagram: Publish with caption
        Instagram-->>PublishService: post_id, url
        PublishService->>PostgreSQL: Update post_platforms (success)
    and Publish to YouTube
        API->>PublishService: publish_to_youtube()
        PublishService->>YouTube: Initiate upload
        YouTube-->>PublishService: upload_url
        PublishService->>YouTube: Upload chunks
        YouTube-->>PublishService: video_id
        PublishService->>YouTube: Set metadata
        YouTube-->>PublishService: success
        PublishService->>PostgreSQL: Update post_platforms (success)
    and Publish to Facebook
        API->>PublishService: publish_to_facebook()
        PublishService->>Facebook: Check token
        Facebook-->>PublishService: Token expired
        PublishService->>Facebook: Refresh token
        Facebook-->>PublishService: new_token
        PublishService->>Facebook: Upload video
        Facebook-->>PublishService: Error: Rate limit
        PublishService->>PostgreSQL: Update post_platforms (failed)
    end

    PublishService-->>API: Aggregated results
    API-->>Frontend: {successful: 2, failed: 1, details: [...]}
    Frontend-->>User: Show publication status
```

---

## Database ER Diagram

```mermaid
erDiagram
    USER ||--o{ POST : creates
    USER ||--o{ SOCIAL_ACCOUNT : owns
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ TEAM_MEMBER : belongs
    
    ORGANIZATION ||--o{ TEAM_MEMBER : has
    ORGANIZATION ||--o{ POST : owns
    ORGANIZATION ||--o{ SOCIAL_ACCOUNT : owns
    
    POST ||--o{ POST_PLATFORM : "published to"
    POST ||--o{ MEDIA : contains
    POST ||--o{ SCHEDULE : scheduled
    POST ||--o{ ANALYTICS : tracks
    POST ||--o{ COMMENT : has
    POST }o--o{ TAG : tagged
    
    PLATFORM ||--o{ SOCIAL_ACCOUNT : type
    PLATFORM ||--o{ POST_PLATFORM : platform
    
    SOCIAL_ACCOUNT ||--o{ POST_PLATFORM : "publishes through"
    SOCIAL_ACCOUNT ||--o{ ANALYTICS : tracks
    
    USER {
        int id PK
        string email UK
        string hashed_password
        string name
        boolean is_active
        datetime created_at
    }
    
    POST {
        int id PK
        int user_id FK
        text caption
        enum status
        datetime scheduled_for
        datetime published_at
        json post_metadata
    }
    
    SOCIAL_ACCOUNT {
        int id PK
        int user_id FK
        int platform_id FK
        string account_id
        string username
        text access_token
        text refresh_token
        datetime token_expires_at
    }
    
    POST_PLATFORM {
        int id PK
        int post_id FK
        int platform_id FK
        int social_account_id FK
        string external_post_id
        enum status
        datetime published_at
    }
    
    PLATFORM {
        int id PK
        string name UK
        enum platform_type UK
        boolean is_active
    }
    
    MEDIA {
        int id PK
        int user_id FK
        int post_id FK
        string filename
        string file_path
        enum media_type
        int file_size
        json media_metadata
    }
    
    ANALYTICS {
        int id PK
        int post_id FK
        int social_account_id FK
        datetime date
        int views
        int likes
        int comments
        float engagement_rate
    }
```

---

## Scheduled Post Execution Flow

```mermaid
graph TB
    Start([Celery Beat - Every Minute]) --> Query[Query schedules table]
    Query --> Check{scheduled_at <= NOW<br/>AND is_sent = false?}
    Check -->|No| End([Wait for next run])
    Check -->|Yes| GetPosts[Get scheduled posts]
    
    GetPosts --> ForEach{For each post}
    ForEach --> LoadData[Load post + platforms + media]
    LoadData --> GetPlatforms[Get post_platforms]
    
    GetPlatforms --> Platform1{Platform 1}
    Platform1 --> CheckToken1[Check token expiration]
    CheckToken1 --> Publish1[Publish to platform API]
    Publish1 --> Update1[Update post_platforms status]
    
    Platform1 --> Platform2{Platform 2?}
    Platform2 --> CheckToken2[Check token expiration]
    CheckToken2 --> Publish2[Publish to platform API]
    Publish2 --> Update2[Update post_platforms status]
    
    Platform2 --> PlatformN{More platforms?}
    PlatformN -->|Yes| LoopBack[Process next platform]
    PlatformN -->|No| UpdateSchedule[Update schedule.is_sent = true]
    
    UpdateSchedule --> CreateNotif[Create notification]
    CreateNotif --> NextPost{More scheduled posts?}
    NextPost -->|Yes| ForEach
    NextPost -->|No| End
    
    style Start fill:#90EE90
    style End fill:#FFB6C1
    style Publish1 fill:#87CEEB
    style Publish2 fill:#87CEEB
```

---

## OAuth Connection Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant Instagram
    participant DB

    User->>Frontend: Click "Connect Instagram"
    Frontend->>Backend: POST /social-accounts/connect
    Backend->>Backend: Generate state token (CSRF)
    Backend->>Backend: Build OAuth URL
    Backend-->>Frontend: {authorization_url, state}
    
    Frontend->>User: Redirect to Instagram
    User->>Instagram: Authorize application
    Instagram->>Instagram: User approves permissions
    
    Instagram->>Frontend: Redirect with auth code
    Note over Frontend: Callback URL: /accounts/callback?code=ABC&state=XYZ
    
    Frontend->>Backend: GET /social-accounts/callback
    Backend->>Backend: Validate state token
    Backend->>Instagram: Exchange code for token
    Instagram-->>Backend: {access_token, refresh_token, expires_in}
    
    Backend->>Instagram: Fetch user profile
    Instagram-->>Backend: {id, username, name, avatar}
    
    Backend->>DB: INSERT INTO social_accounts
    DB-->>Backend: Account ID
    
    Backend-->>Frontend: {status: "connected", account: {...}}
    Frontend-->>User: Show "Instagram Connected"
```

---

# 18. Complete Request Lifecycle

## Detailed Lifecycle of Video Upload → Caption Generation

### 1. Client Initiates Upload

**Frontend (CreatePostPage.tsx)**:
```typescript
const handleUpload = async (file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('tone', 'Professional');
  
  const response = await api.post('/posts/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};
```

**HTTP Request**:
```
POST /api/v1/posts/upload HTTP/1.1
Host: localhost:8000
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary...
Content-Length: 52428800

------WebKitFormBoundary...
Content-Disposition: form-data; name="file"; filename="video.mp4"
Content-Type: video/mp4

[binary video data]
------WebKitFormBoundary...
Content-Disposition: form-data; name="tone"

Professional
------WebKitFormBoundary--
```

---

### 2. Backend Receives Request

**FastAPI (main.py)**:
1. CORS middleware checks origin
2. Request routed to `posts.py`
3. JWT middleware extracts user from token
4. Request body parsed (multipart form data)

**Endpoint (posts.py)**:
```python
@router.post("/upload", response_model=VideoAnalysisResponse)
async def upload_media(
    file: UploadFile = File(...),
    tone: str = Form("Professional"),
    current_user: User = Depends(get_current_user)
):
    # Validate file
    if not file.content_type.startswith('video/'):
        raise HTTPException(400, "Invalid file type")
    
    # Call video pipeline
    result = await analyze_video_file(file, tone=tone)
    return result
```

---

### 3. Video Analysis Pipeline Execution

**Step-by-Step Processing** (services/video/pipeline.py):

#### 3.1 File Saving
```python
job_id = uuid.uuid4().hex  # e.g., "a3f2e1d9..."
temp_root = Path(f"/tmp/video_analysis/{job_id}")
video_path = temp_root / file.filename

# Stream file to disk (memory-efficient)
with open(video_path, 'wb') as f:
    shutil.copyfileobj(file.file, f)

# Get duration
from moviepy.editor import VideoFileClip
video = VideoFileClip(str(video_path))
duration = video.duration  # 45.2 seconds
video.close()
```

#### 3.2 Frame Extraction
```python
import cv2

frame_dir = temp_root / "frames"
frame_dir.mkdir(exist_ok=True)

cap = cv2.VideoCapture(str(video_path))
fps = cap.get(cv2.CAP_PROP_FPS)  # 30 FPS
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

# Extract 1 frame per second
frame_interval = int(fps)
extracted_frames = []

for i in range(0, total_frames, frame_interval):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ret, frame = cap.read()
    if ret:
        frame_path = frame_dir / f"frame_{i:06d}.jpg"
        cv2.imwrite(str(frame_path), frame)
        extracted_frames.append(frame_path)

cap.release()
# Result: 45 frames extracted
```

#### 3.3 Key Frame Selection
```python
# Select 3-5 most diverse frames using histogram analysis
selected_frames = select_key_frames(extracted_frames, max_frames=3)
# Result: [frame_000000.jpg, frame_000015.jpg, frame_000040.jpg]
```

#### 3.4 Audio Transcription
```python
import whisper

# Extract audio
audio_path = temp_root / "audio.wav"
video.audio.write_audiofile(str(audio_path))

# Load Whisper model (cached)
model = whisper.load_model("small")

# Transcribe
result = model.transcribe(
    str(audio_path),
    language="en",
    fp16=torch.cuda.is_available()
)

transcript = result["text"]
# Result: "Hello everyone, today I want to talk about..."
```

#### 3.5 Visual Analysis (BLIP2)
```python
from transformers import Blip2Processor, Blip2ForConditionalGeneration

processor = Blip2Processor.from_pretrained("Salesforce/blip2-opt-2.7b")
model = Blip2ForConditionalGeneration.from_pretrained("Salesforce/blip2-opt-2.7b")

descriptions = []
for frame_path in selected_frames:
    image = Image.open(frame_path)
    inputs = processor(images=image, return_tensors="pt")
    outputs = model.generate(**inputs, max_length=50)
    description = processor.decode(outputs[0], skip_special_tokens=True)
    descriptions.append({
        "description": description,
        "timestamp": extract_timestamp_from_filename(frame_path.name)
    })

# Result: [
#   {"description": "a person working on laptop in office", "timestamp": 0.0},
#   {"description": "close up of hands typing", "timestamp": 15.0},
#   ...
# ]
```

#### 3.6 Text Detection (EasyOCR)
```python
import easyocr

reader = easyocr.Reader(['en'])

all_text = []
for frame_path in selected_frames:
    results = reader.readtext(str(frame_path))
    for (bbox, text, confidence) in results:
        if confidence > 0.5:
            all_text.append(text)

unique_text = list(set(all_text))
# Result: ["WELCOME", "AI TOOLS", "2024"]
```

#### 3.7 Insights Aggregation
```python
insights = {
    "transcript": transcript,
    "descriptions": descriptions,
    "on_screen_text": unique_text,
    "tagged_objects": extract_objects(descriptions),
    "duration": duration,
    "frames_analyzed": len(selected_frames)
}
```

#### 3.8 Caption Generation (Gemini)
```python
import requests

prompt = build_gemini_prompt(insights, tone="Professional")

response = requests.post(
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
    params={"key": GEMINI_API_KEY},
    json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "maxOutputTokens": 8192
        }
    },
    timeout=30
)

gemini_result = response.json()
generated_text = gemini_result["candidates"][0]["content"]["parts"][0]["text"]

# Parse JSON from Gemini response
captions_data = json.loads(generated_text)
# Result: {
#   "caption": "Discover the future of AI...",
#   "hashtags": ["#AI", "#Tech", ...],
#   "title": "AI Tools Overview"
# }
```

---

### 4. Data Storage

**MongoDB (video_analysis collection)**:
```python
analysis_doc = {
    "job_id": job_id,
    "filename": file.filename,
    "duration_seconds": duration,
    "transcript": transcript,
    "visual_analysis": {
        "descriptions": descriptions,
        "on_screen_text": unique_text
    },
    "ai_generated": captions_data,
    "created_at": datetime.utcnow()
}

mongo_db.video_analysis.insert_one(analysis_doc)
```

**MongoDB (ai_logs collection)**:
```python
ai_log = {
    "service": "gemini",
    "model": "gemini-2.5-flash",
    "prompt_length": len(prompt),
    "response_length": len(generated_text),
    "latency_ms": 850,
    "timestamp": datetime.utcnow()
}

mongo_db.ai_logs.insert_one(ai_log)
```

---

### 5. Cleanup & Response

**Cleanup**:
```python
# Delete temporary files
shutil.rmtree(temp_root, ignore_errors=True)
```

**Response Construction**:
```python
result = {
    "caption": captions_data["caption"],
    "hashtags": captions_data["hashtags"],
    "title": captions_data["title"],
    "cta": captions_data.get("cta", ""),
    "emojiSuggestions": captions_data.get("emojiSuggestions", []),
    "analysis": {
        "fileName": file.filename,
        "durationSeconds": duration,
        "framesExtracted": len(extracted_frames),
        "framesSelected": len(selected_frames),
        "transcript": transcript,
        "objects_detected": insights["tagged_objects"],
        "text_detected": unique_text
    },
    "transcription": {
        "full_text": transcript,
        "language": "en",
        "duration": duration
    }
}

return result
```

---

### 6. Response Transmission

**HTTP Response**:
```
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 1523

{
  "caption": "Discover the future of AI-powered productivity tools! 🚀",
  "hashtags": ["#AI", "#Tech", "#Productivity"],
  "title": "AI-Powered Productivity Revolution",
  "cta": "Learn more in the link below",
  "emojiSuggestions": ["🚀", "💡", "🔥"],
  "analysis": {
    "fileName": "video.mp4",
    "durationSeconds": 45.2,
    "framesExtracted": 45,
    "framesSelected": 3,
    "transcript": "Hello everyone, today I want to...",
    "objects_detected": ["person", "laptop", "office"],
    "text_detected": ["WELCOME", "AI TOOLS", "2024"]
  },
  "transcription": {
    "full_text": "Hello everyone, today I want to...",
    "language": "en",
    "duration": 45.2
  }
}
```

---

### 7. Frontend Processing

**Response Handling** (CreatePostPage.tsx):
```typescript
const response = await api.post('/posts/upload', formData);

// Store in state
setCaption(response.data.caption);
setHashtags(response.data.hashtags);
setAnalysis(response.data.analysis);

// Navigate to customize page
navigate('/posts/customize', {
  state: {
    caption: response.data.caption,
    hashtags: response.data.hashtags,
    videoPath: response.data.analysis.fileName
  }
});
```

**UI Update**:
```typescript
// CustomizePage.tsx displays:
// 1. Generated caption in editable textarea
// 2. Hashtags as removable chips
// 3. Video preview
// 4. AI analysis insights (transcript, detected objects)
// 5. "Next" button to proceed to publishing
```

---

### Total Request Time Breakdown

| Step | Duration | Cumulative |
|------|----------|------------|
| Upload (50MB) | 5s | 5s |
| Frame extraction | 2s | 7s |
| Audio transcription (Whisper) | 8s | 15s |
| Visual analysis (BLIP2) | 6s | 21s |
| Text detection (OCR) | 3s | 24s |
| Caption generation (Gemini) | 1s | 25s |
| Data storage | 0.5s | 25.5s |
| Cleanup & response | 0.5s | 26s |

**Total: ~26 seconds** for complete video analysis and caption generation.

---

# 19. Dependencies

## Backend Dependencies (Python)

### Core Framework

| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | 0.104.1 | Web framework for building REST APIs |
| uvicorn | 0.24.0 | ASGI server for running FastAPI |
| pydantic | 2.5.2 | Data validation using Python type hints |
| python-multipart | 0.0.6 | Form data parsing (file uploads) |

---

### Database & ORM

| Package | Version | Purpose |
|---------|---------|---------|
| sqlalchemy | 2.0.23 | SQL toolkit and ORM for PostgreSQL |
| psycopg2-binary | 2.9.9 | PostgreSQL adapter for Python |
| pymongo | 4.6.0 | MongoDB driver |
| alembic | 1.13.0 | Database migration tool (optional) |

---

### Authentication & Security

| Package | Version | Purpose |
|---------|---------|---------|
| python-jose | 3.3.0 | JWT token implementation |
| passlib | 1.7.4 | Password hashing (bcrypt) |
| bcrypt | 4.1.1 | Bcrypt password hashing algorithm |
| cryptography | 41.0.7 | Encryption for OAuth tokens |

---

### Video Processing

| Package | Version | Purpose |
|---------|---------|---------|
| opencv-python | 4.8.1.78 | Computer vision (frame extraction) |
| moviepy | 1.0.3 | Video editing (audio extraction, duration) |
| pillow | 10.1.0 | Image processing library |

---

### AI Models

| Package | Version | Purpose |
|---------|---------|---------|
| openai-whisper | 20231117 | Audio transcription (speech-to-text) |
| torch | 2.1.1+cu118 | PyTorch deep learning framework (GPU) |
| torchvision | 0.16.1 | Vision models and utilities |
| torchaudio | 2.1.1 | Audio processing for PyTorch |
| transformers | 4.36.0 | HuggingFace Transformers (BLIP2) |
| easyocr | 1.7.1 | Optical character recognition (text detection) |
| google-generativeai | 0.3.2 | Google Gemini API client |

---

### Google Cloud & APIs

| Package | Version | Purpose |
|---------|---------|---------|
| google-api-python-client | 2.108.0 | YouTube Data API client |
| google-auth | 2.25.2 | Google authentication |
| google-auth-oauthlib | 1.2.0 | OAuth 2.0 flow for Google APIs |
| google-auth-httplib2 | 0.2.0 | HTTP library for Google Auth |

---

### Background Tasks

| Package | Version | Purpose |
|---------|---------|---------|
| celery | 5.3.4 | Distributed task queue |
| redis | 5.0.1 | Redis client (Celery broker) |
| celery-beat | (included) | Periodic task scheduler |

---

### HTTP & Networking

| Package | Version | Purpose |
|---------|---------|---------|
| requests | 2.31.0 | HTTP library for API calls |
| httpx | 0.25.2 | Async HTTP client |
| aiohttp | 3.9.1 | Async HTTP client/server |

---

### Utilities

| Package | Version | Purpose |
|---------|---------|---------|
| python-dotenv | 1.0.0 | Load environment variables from .env |
| python-dateutil | 2.8.2 | Date/time manipulation |
| pytz | 2023.3 | Timezone support |
| pydantic-settings | 2.1.0 | Settings management |

---

### Development Tools

| Package | Version | Purpose |
|---------|---------|---------|
| pytest | 7.4.3 | Testing framework |
| pytest-asyncio | 0.21.1 | Async support for pytest |
| black | 23.12.0 | Code formatter |
| flake8 | 6.1.0 | Code linter |
| mypy | 1.7.1 | Static type checker |

---

## Frontend Dependencies (Node.js)

### Core Framework

| Package | Version | Purpose |
|---------|---------|---------|
| react | 18.3.1 | UI library |
| react-dom | 18.3.1 | React DOM renderer |
| react-router-dom | 7.13.0 | Client-side routing |

---

### Build Tools

| Package | Version | Purpose |
|---------|---------|---------|
| vite | 6.3.5 | Build tool and dev server |
| @vitejs/plugin-react | 4.4.4 | Vite plugin for React |
| typescript | 5.7.3 | TypeScript compiler |

---

### UI Components

| Package | Version | Purpose |
|---------|---------|---------|
| @radix-ui/react-dialog | 1.1.4 | Dialog/modal component |
| @radix-ui/react-dropdown-menu | 2.1.4 | Dropdown menu component |
| @radix-ui/react-popover | 1.1.4 | Popover component |
| @radix-ui/react-select | 2.1.9 | Select/dropdown component |
| @radix-ui/react-tabs | 1.1.4 | Tabs component |
| @radix-ui/react-toast | 1.2.4 | Toast notifications |
| lucide-react | 0.487.0 | Icon library |

---

### Styling

| Package | Version | Purpose |
|---------|---------|---------|
| tailwindcss | 4.1.12 | Utility-first CSS framework |
| tailwindcss-animate | 1.0.7 | Animation utilities for Tailwind |
| clsx | 2.1.1 | Conditional className utility |
| tailwind-merge | 2.7.0 | Merge Tailwind classes |

---

### Forms & Validation

| Package | Version | Purpose |
|---------|---------|---------|
| react-hook-form | 7.55.0 | Form state management & validation |
| zod | 3.24.2 | Schema validation (optional) |

---

### Data Visualization

| Package | Version | Purpose |
|---------|---------|---------|
| recharts | 2.15.2 | Chart library for analytics |

---

### Utilities

| Package | Version | Purpose |
|---------|---------|---------|
| axios | 1.7.9 | HTTP client |
| date-fns | 3.6.0 | Date manipulation |
| motion | 12.23.24 | Animation library |

---

### Development Tools

| Package | Version | Purpose |
|---------|---------|---------|
| eslint | 8.57.0 | JavaScript linter |
| prettier | 3.4.2 | Code formatter |
| @types/react | 18.3.18 | React TypeScript types |
| @types/react-dom | 18.3.5 | React DOM TypeScript types |

---

## System Dependencies

### Required System Packages (Ubuntu/Debian)

```bash
# PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# MongoDB
sudo apt-get install mongodb

# Redis
sudo apt-get install redis-server

# Python build dependencies
sudo apt-get install python3-dev build-essential

# FFmpeg (for video processing)
sudo apt-get install ffmpeg

# CUDA (optional, for GPU acceleration)
# Follow: https://developer.nvidia.com/cuda-downloads
```

### GPU Support (Optional)

**NVIDIA GPU Requirements**:
- CUDA-capable GPU (Compute Capability 3.5 or higher)
- NVIDIA Driver 450.80.02 or higher
- CUDA Toolkit 11.8+
- 8GB+ GPU VRAM (for BLIP2)

**Install CUDA-enabled PyTorch**:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**Benefits**:
- Whisper: 10-32x faster
- BLIP2: 5-10x faster
- EasyOCR: 2-3x faster
- Overall video processing: 5-10x faster

---

## Dependency Management

### Backend (requirements.txt)

**Production Dependencies**:
```txt
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pymongo==4.6.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
opencv-python==4.8.1.78
moviepy==1.0.3
openai-whisper==20231117
torch==2.1.1+cu118
transformers==4.36.0
easyocr==1.7.1
google-generativeai==0.3.2
celery==5.3.4
redis==5.0.1
requests==2.31.0
python-dotenv==1.0.0
```

**Install**:
```bash
pip install -r requirements.txt
```

---

### Frontend (package.json)

**Dependencies**:
```json
{
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^7.13.0",
    "@radix-ui/react-dialog": "^1.1.4",
    "@radix-ui/react-dropdown-menu": "^2.1.4",
    "tailwindcss": "^4.1.12",
    "axios": "^1.7.9",
    "recharts": "^2.15.2",
    "react-hook-form": "^7.55.0",
    "motion": "^12.23.24",
    "lucide-react": "^0.487.0"
  },
  "devDependencies": {
    "vite": "^6.3.5",
    "@vitejs/plugin-react": "^4.4.4",
    "typescript": "^5.7.3",
    "@types/react": "^18.3.18",
    "eslint": "^8.57.0",
    "prettier": "^3.4.2"
  }
}
```

**Install**:
```bash
npm install
```

---

## Version Compatibility

### Python Version
- **Required**: Python 3.10 or higher
- **Recommended**: Python 3.10 (best compatibility with PyTorch)
- **Not supported**: Python 3.7 or lower

### Node.js Version
- **Required**: Node.js 18 or higher
- **Recommended**: Node.js 20 LTS
- **Not supported**: Node.js 16 or lower

### Database Versions
- PostgreSQL: 14+ (recommended: 15)
- MongoDB: 5.0+ (recommended: 6.0)
- Redis: 6.0+ (recommended: 7.0)

---

## Security Updates

**Regular Updates**:
- Check for security vulnerabilities: `pip check` / `npm audit`
- Update dependencies quarterly
- Monitor GitHub security advisories
- Pin critical dependencies to specific versions

**Update Commands**:
```bash
# Backend
pip list --outdated
pip install --upgrade <package>

# Frontend
npm outdated
npm update
```

---

# 20. Developer Guide

## Getting Started

### Prerequisites Checklist

- [ ] Python 3.10+ installed
- [ ] Node.js 18+ installed
- [ ] PostgreSQL 14+ installed and running
- [ ] MongoDB 6.0+ installed and running
- [ ] Redis 7.0+ installed and running (for Celery)
- [ ] Git installed
- [ ] Code editor (VS Code recommended)

---

### Initial Setup (Step-by-Step)

#### 1. Clone Repository

```bash
git clone https://github.com/yourusername/social-media-platform.git
cd social-media-platform
```

---

#### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

**Required .env Variables**:
```bash
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/social_media_db
MONGODB_URI=mongodb://localhost:27017/

# JWT Secret (generate with: openssl rand -base64 32)
JWT_SECRET_KEY=your-secret-key-here

# Gemini AI
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_API_URL=https://generativelanguage.googleapis.com/v1beta/models

# Instagram OAuth (get from https://developers.facebook.com/)
INSTAGRAM_CLIENT_ID=your-client-id
INSTAGRAM_CLIENT_SECRET=your-client-secret

# Other platforms (optional for now)
FACEBOOK_APP_ID=
YOUTUBE_CLIENT_ID=
```

**Initialize Database**:
```bash
# Create PostgreSQL database
createdb social_media_db

# Start backend (tables auto-created on startup)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Start Celery (separate terminal)**:
```bash
# Activate virtual environment first
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Start worker
celery -A app.tasks worker --loglevel=info

# Start beat scheduler (in another terminal)
celery -A app.tasks beat --loglevel=info
```

Backend now running at: `http://localhost:8000`

API docs available at: `http://localhost:8000/docs`

---

#### 3. Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install

# Create .env.local file
cp .env.example .env.local

# Edit .env.local
nano .env.local
```

**Required .env.local Variables**:
```bash
VITE_API_URL=http://localhost:8000
```

**Start Development Server**:
```bash
npm run dev
```

Frontend now running at: `http://localhost:3000`

---

### Verify Installation

**Check Backend**:
1. Open `http://localhost:8000` - should see API status
2. Open `http://localhost:8000/docs` - should see Swagger UI
3. Open `http://localhost:8000/health` - should show database status

**Check Frontend**:
1. Open `http://localhost:3000` - should see login page
2. Register a new account
3. Try uploading a video (may take time if AI models need to download)

---

## Project Structure Overview

```
social-media-platform/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API endpoints
│   │   ├── services/        # Business logic
│   │   ├── models/          # Database models
│   │   ├── database/        # DB connections
│   │   ├── integrations/    # External APIs
│   │   ├── utils/           # Utilities
│   │   └── main.py          # Entry point
│   ├── uploads/             # Temp file storage
│   ├── requirements.txt     # Python dependencies
│   └── .env                 # Environment variables
│
├── frontend/
│   ├── src/
│   │   ├── features/        # Feature modules
│   │   ├── components/      # Reusable components
│   │   ├── lib/             # Utilities & API client
│   │   ├── hooks/           # Custom hooks
│   │   ├── types/           # TypeScript types
│   │   ├── App.tsx          # Root component
│   │   └── main.tsx         # Entry point
│   ├── package.json         # Node dependencies
│   └── .env.local           # Environment variables
│
└── README.md
```

---

## Common Development Tasks

### Adding a New API Endpoint

1. **Create endpoint in `app/api/v1/<resource>.py`**:
```python
@router.get("/my-endpoint")
def my_endpoint(db: Session = Depends(get_db)):
    # Your logic here
    return {"message": "Success"}
```

2. **Add to router in `app/main.py`**:
```python
app.include_router(my_router, prefix="/api/v1/my-resource", tags=["my_resource"])
```

3. **Test endpoint**:
```bash
curl http://localhost:8000/api/v1/my-resource/my-endpoint
```

---

### Adding a New Database Table

1. **Define model in `app/models/base.py`**:
```python
class MyNewTable(Base):
    __tablename__ = 'my_new_table'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

2. **Restart backend** (tables auto-created):
```bash
uvicorn app.main:app --reload
```

3. **Verify table created**:
```sql
psql social_media_db
\dt  -- List tables
```

---

### Adding a New Frontend Page

1. **Create page component in `src/features/<feature>/pages/`**:
```typescript
// src/features/my-feature/pages/MyPage.tsx
export const MyPage = () => {
  return <div>My New Page</div>;
};
```

2. **Add route in `src/App.tsx`**:
```typescript
import { MyPage } from './features/my-feature/pages/MyPage';

// In <Routes>
<Route path="/my-page" element={<MyPage />} />
```

3. **Navigate to page**:
```
http://localhost:3000/my-page
```

---

## Debugging Tips

### Backend Debugging

**Enable Debug Mode**:
```python
# app/main.py
app = FastAPI(debug=True)
```

**View SQL Queries**:
```python
# app/database/connection.py
engine = create_engine(DATABASE_URL, echo=True)
```

**Add Breakpoints** (VS Code):
1. Install Python extension
2. Add breakpoint (click left of line number)
3. Run > Start Debugging > Python > FastAPI

---

### Frontend Debugging

**React DevTools**:
1. Install React DevTools browser extension
2. Open browser DevTools > Components tab
3. Inspect component state and props

**Network Requests**:
1. Open browser DevTools > Network tab
2. Filter by XHR/Fetch
3. View request/response details

**Console Logging**:
```typescript
console.log('Debug:', data);
console.error('Error:', error);
```

---

## Testing

### Backend Tests

```bash
# Install pytest
pip install pytest pytest-asyncio

# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

**Example Test**:
```python
# tests/test_posts.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_post():
    response = client.post("/api/v1/posts", json={
        "title": "Test Post",
        "caption": "Test Caption",
        "user_id": 1
    })
    assert response.status_code == 200
    assert response.json()["title"] == "Test Post"
```

---

### Frontend Tests

```bash
# Install testing libraries
npm install --save-dev vitest @testing-library/react

# Run tests
npm test

# Run with coverage
npm run test:coverage
```

**Example Test**:
```typescript
// src/components/Button.test.tsx
import { render, screen } from '@testing-library/react';
import { Button } from './Button';

test('renders button with text', () => {
  render(<Button>Click Me</Button>);
  expect(screen.getByText('Click Me')).toBeInTheDocument();
});
```

---

## Environment Setup for Different Scenarios

### GPU Development (Video Processing)

**Check GPU Availability**:
```python
import torch
print(torch.cuda.is_available())  # Should print True
print(torch.cuda.get_device_name(0))  # GPU name
```

**Install CUDA PyTorch**:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

---

### Production Setup

**Backend Production Settings**:
```bash
# .env (production)
DEBUG=false
LOG_LEVEL=INFO
CORS_ORIGINS=https://yourdomain.com
SENTRY_DSN=your-sentry-dsn
```

**Frontend Production Build**:
```bash
npm run build
# Outputs to: dist/
```

---

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'app'`
**Solution**: Ensure virtual environment is activated and dependencies installed.

**Issue**: `Connection refused` to PostgreSQL
**Solution**: Start PostgreSQL: `sudo service postgresql start`

**Issue**: Whisper model download fails
**Solution**: Manually download from HuggingFace and place in `~/.cache/whisper/`

**Issue**: Frontend can't connect to backend
**Solution**: Check CORS settings in backend `main.py` and `VITE_API_URL` in `.env.local`

**Issue**: Gemini API returns 401
**Solution**: Verify `GEMINI_API_KEY` in `.env`, check key is active in Google AI Studio

---

## Contributing

### Code Style

**Backend (Python)**:
- Follow PEP 8 style guide
- Use Black for formatting: `black app/`
- Type hints for all functions
- Docstrings for public functions

**Frontend (TypeScript)**:
- Use Prettier for formatting: `npm run format`
- TypeScript strict mode enabled
- Functional components with hooks
- Named exports preferred

---

### Git Workflow

1. Create feature branch: `git checkout -b feature/my-feature`
2. Make changes and commit: `git commit -m "Add my feature"`
3. Push to remote: `git push origin feature/my-feature`
4. Create pull request on GitHub
5. Wait for code review and approval
6. Merge to main branch

---

## Resources

**Documentation Links**:
- FastAPI: https://fastapi.tiangolo.com/
- React: https://react.dev/
- SQLAlchemy: https://docs.sqlalchemy.org/
- Tailwind CSS: https://tailwindcss.com/docs
- Whisper: https://github.com/openai/whisper
- Gemini API: https://ai.google.dev/docs

**Community Support**:
- GitHub Issues: Report bugs and feature requests
- Discord: Join community discussions (link in README)
- Stack Overflow: Tag questions with `social-media-platform`

---

## Next Steps

After setup, try these tasks:
1. Create a test post with video upload
2. Connect a social media account (Instagram)
3. Publish a test post
4. View analytics dashboard
5. Explore API documentation at `/docs`

**Happy Coding! 🚀**

---

## Conclusion

This documentation provides a comprehensive overview of the Social Media Management Platform. For questions or issues, please:
- Check this documentation first
- Search existing GitHub issues
- Create a new issue with detailed information
- Join the community Discord for real-time help

**Version**: 1.0.0  
**Last Updated**: January 2025  
**Maintained By**: Development Team
