

from pydantic import BaseSettings, Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # API Keys
    gemini_api_key: str = Field(..., env="GEMINI_API_KEY")
    bland_api_key: str = Field(..., env="BLAND_API_KEY")
    
    # Default Contacts
    default_authority_phone: str = Field("+971500000000", env="DEFAULT_AUTHORITY_PHONE")
    
    # Processing Configuration
    frame_sample_interval: int = Field(30, env="FRAME_SAMPLE_INTERVAL")
    max_file_size_mb: int = Field(50, env="MAX_FILE_SIZE")
    
    # Database
    database_url: str = Field("sqlite:///./crashsentinel.db", env="DATABASE_URL")
    
    # Application
    debug: bool = Field(False, env="DEBUG")
    app_name: str = "CrashSentinel"
    app_version: str = "1.0.0"
    
    # Bland AI Configuration
    bland_api_base_url: str = "https://api.bland.ai/v1"
    
    # Gemini Configuration
    gemini_model_name: str = "gemini-1.5-flash"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
