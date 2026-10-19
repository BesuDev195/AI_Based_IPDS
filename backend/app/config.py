"""Application Configuration Module.

Loads configuration from environment variables or .env file using Pydantic Settings.
"""

from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "AI-Based Network Intrusion Detection and Prevention System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database Settings (PostgreSQL / Supabase)
    # Default is a local SQLite database for zero-config testing and local development
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./ai_nidps.db",
        description="Async PostgreSQL or SQLite connection string"
    )

    # Supabase Client Credentials (Optional direct API access)
    SUPABASE_URL: str = Field(default="", description="Supabase project URL")
    SUPABASE_KEY: str = Field(default="", description="Supabase API key")

    # CORS Settings (Allowed Frontend Origins)
    CORS_ORIGINS: Union[List[str], str] = Field(
        default="http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173",
        description="List of origins allowed to make CORS requests"
    )

    # Machine Learning Settings
    ML_MODEL_PATH: str = "app/ml/saved_models/model.joblib"
    ML_SCALER_PATH: str = "app/ml/saved_models/scaler.joblib"
    DETECTION_CONFIDENCE_THRESHOLD: float = Field(
        default=0.75, ge=0.0, le=1.0,
        description="Minimum confidence score required to trigger prevention actions"
    )
    ALERT_CONFIDENCE_THRESHOLD: float = Field(
        default=0.50, ge=0.0, le=1.0,
        description="Minimum confidence score required to generate a security incident alert"
    )
    BLOCK_CONFIDENCE_THRESHOLD: float = Field(
        default=0.80, ge=0.0, le=1.0,
        description="Minimum confidence score required to trigger IP blocking"
    )
    ML_FALLBACK_SIMULATION_ENABLED: bool = Field(
        default=True,
        description="Whether to use fallback heuristic model when no model file is present"
    )

    # Intrusion Prevention Settings
    AUTO_PREVENTION_ENABLED: bool = Field(
        default=False,
        description="Automatically block IP if attack is detected with high confidence (disabled by default in development)"
    )
    FIREWALL_BACKEND: str = Field(
        default="simulation",
        description="Firewall adapter: 'simulation' or 'iptables'"
    )
    DEFAULT_BLOCK_DURATION_MINUTES: int = Field(
        default=60,
        description="Default duration for IP block in minutes (0 for permanent)"
    )
    IP_WHITELIST: List[str] = Field(
        default=["127.0.0.1", "::1", "localhost"],
        description="List of protected IP addresses or subnets that are never blocked"
    )
    AGENT_API_KEY_HEADER: str = Field(
        default="X-Agent-Key",
        description="HTTP header name used by Target Server IPDS Agents for authentication"
    )
    AGENT_PING_INTERVAL_SECONDS: int = Field(
        default=20,
        description="Interval in seconds for periodic background ping health check of enrolled agent devices"
    )
    AGENT_PING_TIMEOUT_SECONDS: float = Field(
        default=1.0,
        description="Timeout in seconds for ping reachability checks"
    )

    # Security & Auth
    SECRET_KEY: str = "default-development-secret-change-in-production-32chars"
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Initial Sysadmin Account Bootstrap
    FIRST_SYSADMIN_EMAIL: str = "admin@ai-nidps.local"
    FIRST_SYSADMIN_USERNAME: str = "sysadmin"
    FIRST_SYSADMIN_PASSWORD: str = "Admin@NIDPS2026!"

    API_KEY_HEADER_NAME: str = "X-API-Key"
    API_KEY: str = ""

    def get_jwt_secret(self) -> str:
        """Returns dedicated JWT secret if set, otherwise SECRET_KEY."""
        return self.JWT_SECRET_KEY if self.JWT_SECRET_KEY else self.SECRET_KEY

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            value = value.strip()
            # Normalize schema for SQLAlchemy + asyncpg
            if value.startswith("postgresql://"):
                value = "postgresql+asyncpg://" + value[len("postgresql://"):]
            elif value.startswith("postgres://"):
                value = "postgresql+asyncpg://" + value[len("postgres://"):]
            
            # asyncpg does not accept pgbouncer query parameter; remove it
            if "pgbouncer=" in value:
                import re
                value = re.sub(r'[\?&]pgbouncer=[^&]*', '', value)
                if '?' not in value and '&' in value:
                    value = value.replace('&', '?', 1)

            # asyncpg does not accept sslmode query parameter; convert to ssl
            if "sslmode=" in value:
                value = value.replace("sslmode=require", "ssl=require").replace("sslmode=prefer", "ssl=prefer").replace("sslmode=disable", "ssl=disable")
        return value

    @field_validator("SUPABASE_URL", mode="before")
    @classmethod
    def validate_supabase_url(cls, value: str) -> str:
        if isinstance(value, str):
            value = value.strip().rstrip("/")
            # Strip trailing /rest/v1 if user copied the REST URL
            if value.endswith("/rest/v1"):
                value = value[:-len("/rest/v1")]
        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            # Split comma-separated string and strip whitespace
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        elif isinstance(value, list):
            return value
        return []

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


# Instantiate a singleton settings object
settings = Settings()
