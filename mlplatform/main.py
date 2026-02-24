"""Main FastAPI application for ML Platform."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mlplatform.core.config import settings
from mlplatform.core.database import init_db, close_db
from mlplatform.api import experiments_router, registry_router, monitoring_router

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan handler."""
    logger.info("application.starting", environment=settings.environment)
    
    # Initialize database
    await init_db()
    logger.info("database.initialized")
    
    yield
    
    # Cleanup
    logger.info("application.shutting_down")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## ML Platform API
    
    A comprehensive MLOps platform for experiment tracking, model registry, 
    deployment pipelines, and monitoring.
    
    ### Features
    
    - **Experiment Tracking**: Track experiments with metrics, parameters, and artifacts
    - **Model Registry**: Version-controlled model storage with staging workflows
    - **Monitoring**: Data drift detection and alerting
    
    ### API Modules
    
    - `/api/v1/experiments` - Experiment and run management
    - `/api/v1/models` - Model registry operations
    - `/api/v1/monitoring` - Drift detection and alerts
    """,
    version=settings.version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(experiments_router, prefix="/api/v1")
app.include_router(registry_router, prefix="/api/v1")
app.include_router(monitoring_router, prefix="/api/v1")


@app.get("/", tags=["System"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.version,
        "environment": settings.environment
    }


@app.get("/ready", tags=["System"])
async def readiness_check():
    """Readiness probe for Kubernetes."""
    return {"status": "ready"}


@app.get("/live", tags=["System"])
async def liveness_check():
    """Liveness probe for Kubernetes."""
    return {"status": "alive"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "mlplatform.main:app",
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.debug,
    )
