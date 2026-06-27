"""
Routers package for CrashSentinel.
"""

from .upload_router import router as upload_router
from .alert_router import router as alert_router
from .events_router import router as events_router

__all__ = ["upload_router", "alert_router", "events_router"]
