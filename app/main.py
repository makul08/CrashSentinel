"""
Main FastAPI application for CrashSentinel.
A hackathon project for detecting car crashes and triggering emergency alerts.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import create_tables
from .routers import upload_router, alert_router, events_router

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting CrashSentinel application...")
    
    try:
        # Create database tables
        create_tables()
        logger.info("Database tables created successfully")
        
        # Log configuration
        logger.info(f"Application: {settings.app_name} v{settings.app_version}")
        logger.info(f"Debug mode: {settings.debug}")
        logger.info(f"Database: {settings.database_url}")
        logger.info(f"Frame sample interval: {settings.frame_sample_interval}")
        logger.info(f"Max file size: {settings.max_file_size_mb}MB")
        
        logger.info("CrashSentinel application started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down CrashSentinel application...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## CrashSentinel: AI-Powered Crash Detection & Emergency Alert System
    
    A hackathon project that automatically detects vehicle crashes from uploaded videos or images
    using Google's Gemini Vision API and triggers emergency voice calls via Bland AI.
    
    ### Features
    - **Crash Detection**: Analyze video frames or images for crash events using AI
    - **Emergency Alerts**: Automatically call authorities and guardians when crashes are detected
    - **Event Logging**: Comprehensive audit trail for safety and compliance
    - **Real-time Processing**: Fast async processing with background task support
    
    ### How it works
    1. Upload video or images for crash analysis
    2. Gemini Vision API analyzes frames for crash indicators
    3. If crash detected, immediately call emergency authorities
    4. After 60 seconds, call victim's guardian with notification
    5. Log all events for auditing and explainability
    
    ### API Endpoints
    - `/upload` - Upload media for crash detection
    - `/alert` - Trigger and manage emergency alerts
    - `/events` - Query detection and call history
    - `/health` - System health check
    """,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for hackathon demo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "details": str(exc) if settings.debug else "An unexpected error occurred"
        }
    )


# Include routers
app.include_router(upload_router.router)
app.include_router(alert_router.router)
app.include_router(events_router.router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with basic application information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "AI-Powered Crash Detection & Emergency Alert System",
        "status": "operational",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "upload": "/upload",
            "alert": "/alert",
            "events": "/events",
            "health": "/events/health"
        }
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "timestamp": "2024-01-01T00:00:00Z"  # Placeholder
    }


# Startup validation
@app.on_event("startup")
async def startup_validation():
    """Validate required configuration on startup."""
    errors = []
    
    # Check required API keys
    if not settings.gemini_api_key:
        errors.append("GEMINI_API_KEY is required")
    
    if not settings.bland_api_key:
        errors.append("BLAND_API_KEY is required")
    
    if not settings.default_authority_phone:
        errors.append("DEFAULT_AUTHORITY_PHONE is required")
    
    # Log warnings for missing configuration
    if errors:
        error_msg = "Configuration validation failed: " + "; ".join(errors)
        logger.error(error_msg)
        # In production, you might want to raise an exception here
        # For hackathon, we'll log and continue
    
    # Test service initialization
    try:
        from .services.gemini_service import gemini_service
        from .services.bland_service import bland_service
        logger.info("Services initialized successfully")
    except Exception as e:
        logger.error(f"Service initialization failed: {str(e)}")
        errors.append(f"Service initialization: {str(e)}")
    
    if errors:
        logger.warning(f"Application started with {len(errors)} configuration issues")


# Development endpoints (only in debug mode)
if settings.debug:
    @app.get("/debug/config")
    async def debug_config():
        """Debug endpoint to view configuration (debug mode only)."""
        return {
            "app_name": settings.app_name,
            "version": settings.app_version,
            "debug": settings.debug,
            "frame_sample_interval": settings.frame_sample_interval,
            "max_file_size_mb": settings.max_file_size_mb,
            "database_url": settings.database_url,
            "gemini_configured": bool(settings.gemini_api_key),
            "bland_configured": bool(settings.bland_api_key),
            "authority_phone": settings.default_authority_phone
        }
    
    @app.get("/debug/test-services")
    async def test_services():
        """Test service connectivity (debug mode only)."""
        results = {}
        
        # Test Gemini service
        try:
            from .services.gemini_service import gemini_service
            results["gemini"] = {"status": "configured", "model": settings.gemini_model_name}
        except Exception as e:
            results["gemini"] = {"status": "error", "error": str(e)}
        
        # Test Bland service
        try:
            from .services.bland_service import bland_service
            results["bland"] = {"status": "configured", "base_url": settings.bland_api_base_url}
        except Exception as e:
            results["bland"] = {"status": "error", "error": str(e)}
        
        # Test database
        try:
            from .database import engine
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            results["database"] = {"status": "connected"}
        except Exception as e:
            results["database"] = {"status": "error", "error": str(e)}
        
        return results


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info" if not settings.debug else "debug"
    )
