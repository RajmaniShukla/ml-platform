"""Database models and connection management."""
import uuid
from datetime import datetime
from typing import Optional, AsyncGenerator
from sqlalchemy import Column, String, Float, Integer, DateTime, JSON, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship
import enum

from .config import settings

# Create async engine
engine = create_async_engine(
    settings.database.url,
    echo=settings.server.debug,
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
)

# Session factory
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Base model
Base = declarative_base()


def generate_uuid() -> str:
    """Generate a new UUID."""
    return str(uuid.uuid4())


class RunStatus(enum.Enum):
    """Run status enum."""
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    KILLED = "killed"


class ModelStage(enum.Enum):
    """Model stage enum."""
    NONE = "none"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


class DeploymentStatus(enum.Enum):
    """Deployment status enum."""
    PENDING = "pending"
    DEPLOYING = "deploying"
    RUNNING = "running"
    FAILED = "failed"
    STOPPED = "stopped"


# Database Models
class Experiment(Base):
    """Experiment model."""
    __tablename__ = "experiments"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    runs = relationship("Run", back_populates="experiment", cascade="all, delete-orphan")


class Run(Base):
    """Experiment run model."""
    __tablename__ = "runs"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    experiment_id = Column(String(36), ForeignKey("experiments.id"), nullable=False)
    name = Column(String(255), nullable=True)
    status = Column(SQLEnum(RunStatus), default=RunStatus.RUNNING)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    
    # Run data
    parameters = Column(JSON, default=dict)
    metrics = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    artifacts = Column(JSON, default=list)  # List of artifact paths
    
    # Relationships
    experiment = relationship("Experiment", back_populates="runs")


class RegisteredModel(Base):
    """Registered model in the model registry."""
    __tablename__ = "registered_models"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    versions = relationship("ModelVersion", back_populates="model", cascade="all, delete-orphan")


class ModelVersion(Base):
    """Model version in the registry."""
    __tablename__ = "model_versions"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    model_id = Column(String(36), ForeignKey("registered_models.id"), nullable=False)
    version = Column(Integer, nullable=False)
    run_id = Column(String(36), ForeignKey("runs.id"), nullable=True)
    stage = Column(SQLEnum(ModelStage), default=ModelStage.NONE)
    
    # Model info
    artifact_path = Column(String(512), nullable=False)
    model_type = Column(String(100), nullable=True)
    framework = Column(String(100), nullable=True)
    metrics = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    model = relationship("RegisteredModel", back_populates="versions")


class Deployment(Base):
    """Model deployment."""
    __tablename__ = "deployments"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    model_name = Column(String(255), nullable=False)
    model_version = Column(Integer, nullable=False)
    environment = Column(String(50), nullable=False)
    status = Column(SQLEnum(DeploymentStatus), default=DeploymentStatus.PENDING)
    
    # Deployment config
    replicas = Column(Integer, default=1)
    cpu_limit = Column(String(20), default="1")
    memory_limit = Column(String(20), default="2Gi")
    config = Column(JSON, default=dict)
    
    # Traffic split for A/B testing
    traffic_percent = Column(Integer, default=100)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DriftMetric(Base):
    """Data drift metrics."""
    __tablename__ = "drift_metrics"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    model_name = Column(String(255), nullable=False)
    feature_name = Column(String(255), nullable=False)
    drift_score = Column(Float, nullable=False)
    drift_type = Column(String(50), nullable=False)  # psi, ks_stat, js_divergence
    reference_stats = Column(JSON, default=dict)
    current_stats = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    """Monitoring alerts."""
    __tablename__ = "alerts"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    severity = Column(String(20), nullable=False)  # info, warning, critical
    message = Column(Text, nullable=False)
    model_name = Column(String(255), nullable=True)
    metric_name = Column(String(255), nullable=True)
    metric_value = Column(Float, nullable=True)
    threshold = Column(Float, nullable=True)
    acknowledged = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


# Database session dependency
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()
