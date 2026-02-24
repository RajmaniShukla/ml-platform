"""Configuration management for ML Platform."""
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    url: str = Field(
        default="sqlite+aiosqlite:///./mlplatform.db",
        description="Database connection URL"
    )
    pool_size: int = 5
    max_overflow: int = 10


class StorageSettings(BaseSettings):
    """Artifact storage configuration."""
    type: str = Field(default="local", description="Storage type: local, s3")
    local_path: str = Field(default="./artifacts")
    s3_bucket: str = Field(default="ml-artifacts")
    s3_endpoint: Optional[str] = None
    s3_access_key: Optional[str] = None
    s3_secret_key: Optional[str] = None


class MonitoringSettings(BaseSettings):
    """Monitoring configuration."""
    drift_threshold: float = 0.1
    performance_window_hours: int = 24
    enable_alerts: bool = True
    metrics_port: int = 9090


class ServerSettings(BaseSettings):
    """Server configuration."""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    workers: int = 4


class Settings(BaseSettings):
    """Main application settings."""
    model_config = SettingsConfigDict(
        env_prefix="MLPLATFORM_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )
    
    # Sub-settings
    server: ServerSettings = Field(default_factory=ServerSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)
    
    # Application
    app_name: str = "ML Platform"
    version: str = "1.0.0"
    environment: str = Field(default="development")


# Global settings instance
settings = Settings()
