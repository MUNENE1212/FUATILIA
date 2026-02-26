"""
Application Configuration Module
Handles all environment variables and application settings
"""

from functools import lru_cache
from pathlib import Path
from typing import List, Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator

# Get the directory of this file
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    app_name: str = Field(default="SmartBiz v2", description="Application name")
    app_version: str = Field(default="2.0.0", description="Application version")
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Environment (development, staging, production)"
    )
    debug: bool = Field(default=False, description="Debug mode")
    secret_key: str = Field(..., description="Secret key for encryption")
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")

    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    workers: int = Field(default=4, description="Number of worker processes")

    # Database - PostgreSQL
    database_url: str = Field(
        ...,
        description="PostgreSQL database URL (asyncpg)"
    )
    database_echo: bool = Field(default=False, description="Echo SQL queries")
    database_pool_size: int = Field(default=20, description="Database pool size")
    database_max_overflow: int = Field(
        default=40,
        description="Database max overflow connections"
    )

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis URL")
    redis_max_connections: int = Field(default=50, description="Max Redis connections")

    # ClickHouse (Analytics)
    clickhouse_host: str = Field(default="localhost", description="ClickHouse host")
    clickhouse_port: int = Field(default=9000, description="ClickHouse port")
    clickhouse_user: str = Field(default="default", description="ClickHouse user")
    clickhouse_password: str = Field(default="", description="ClickHouse password")
    clickhouse_database: str = Field(
        default="smartbiz_v2_analytics",
        description="ClickHouse database name"
    )

    # JWT Settings
    jwt_secret_key: str = Field(..., description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(
        default=15,
        description="Access token expiration in minutes"
    )
    refresh_token_expire_days: int = Field(
        default=7,
        description="Refresh token expiration in days"
    )

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="Allowed CORS origins"
    )
    cors_allow_credentials: bool = Field(default=True, description="Allow credentials")
    cors_allow_methods: List[str] = Field(default=["*"], description="Allowed methods")
    cors_allow_headers: List[str] = Field(default=["*"], description="Allowed headers")

    # Email (SMTP)
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_user: str = Field(default="", description="SMTP username")
    smtp_password: str = Field(default="", description="SMTP password")
    smtp_from: str = Field(default="SmartBiz <noreply@smartbiz.io>", description="From email")
    smtp_tls: bool = Field(default=True, description="Use TLS")

    # M-Pesa
    mpesa_consumer_key: str = Field(default="", description="M-Pesa consumer key")
    mpesa_consumer_secret: str = Field(default="", description="M-Pesa consumer secret")
    mpesa_passkey: str = Field(default="", description="M-Pesa passkey")
    mpesa_shortcode: str = Field(default="174379", description="M-Pesa shortcode")
    mpesa_environment: Literal["sandbox", "production"] = Field(
        default="sandbox",
        description="M-Pesa environment"
    )

    # File Storage (S3 or Cloudinary)
    storage_backend: Literal["s3", "cloudinary"] = Field(
        default="s3",
        description="Storage backend"
    )
    aws_access_key_id: str = Field(default="", description="AWS access key")
    aws_secret_access_key: str = Field(default="", description="AWS secret key")
    aws_region: str = Field(default="us-east-1", description="AWS region")
    aws_s3_bucket: str = Field(
        default="smartbiz-v2-uploads",
        description="S3 bucket name"
    )

    # Cloudinary
    cloudinary_cloud_name: str = Field(default="", description="Cloudinary cloud name")
    cloudinary_api_key: str = Field(default="", description="Cloudinary API key")
    cloudinary_api_secret: str = Field(default="", description="Cloudinary API secret")

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_per_minute: int = Field(default=100, description="Rate limit per minute")
    rate_limit_burst: int = Field(default=200, description="Rate limit burst")

    # Pagination
    default_page_size: int = Field(default=20, description="Default page size")
    max_page_size: int = Field(default=100, description="Maximum page size")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Log level"
    )
    log_format: Literal["json", "text"] = Field(default="json", description="Log format")

    # Security
    password_min_length: int = Field(default=8, description="Minimum password length")
    password_require_uppercase: bool = Field(default=True, description="Require uppercase")
    password_require_lowercase: bool = Field(default=True, description="Require lowercase")
    password_require_digit: bool = Field(default=True, description="Require digit")
    password_require_special: bool = Field(default=True, description="Require special char")
    max_login_attempts: int = Field(default=5, description="Max login attempts")
    account_lockout_minutes: int = Field(
        default=15,
        description="Account lockout duration in minutes"
    )

    # Celery
    celery_broker_url: str = Field(
        default="redis://localhost:6379/1",
        description="Celery broker URL"
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2",
        description="Celery result backend"
    )

    # Feature Flags
    enable_registration: bool = Field(default=True, description="Enable user registration")
    enable_2fa: bool = Field(default=False, description="Enable two-factor authentication")
    enable_websockets: bool = Field(default=True, description="Enable WebSockets")
    enable_analytics: bool = Field(default=True, description="Enable analytics features")

    # AI/LLM Configuration
    openai_api_key: str = Field(default="", description="OpenAI API key")
    llm_model: str = Field(default="gpt-4-turbo-preview", description="LLM model to use")
    llm_temperature: float = Field(default=0.1, description="LLM temperature (0-1)")
    llm_max_tokens: int = Field(default=2000, description="Max tokens for LLM response")
    embedding_model: str = Field(default="text-embedding-3-small", description="Embedding model")
    embedding_dimensions: int = Field(default=1536, description="Embedding vector dimensions")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment == "development"

    @property
    def database_url_sync(self) -> str:
        """Get synchronous database URL for Alembic"""
        return self.database_url.replace("+asyncpg", "").replace("postgresql+asyncpg", "postgresql")


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance
    This function is cached to avoid reloading settings on every call
    """
    return Settings()


# Export settings instance
settings = get_settings()
