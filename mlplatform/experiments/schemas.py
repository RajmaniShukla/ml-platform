"""Pydantic schemas for experiments."""
from typing import Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ExperimentCreate(BaseModel):
    """Create experiment request."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class ExperimentResponse(BaseModel):
    """Experiment response."""
    id: str
    name: str
    description: Optional[str]
    tags: list[str]
    created_at: datetime
    updated_at: datetime
    run_count: int = 0
    
    model_config = {"from_attributes": True}


class RunCreate(BaseModel):
    """Create run request."""
    name: Optional[str] = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class RunResponse(BaseModel):
    """Run response."""
    id: str
    experiment_id: str
    name: Optional[str]
    status: str
    start_time: datetime
    end_time: Optional[datetime]
    parameters: dict[str, Any]
    metrics: dict[str, Any]
    tags: list[str]
    artifacts: list[str]
    
    model_config = {"from_attributes": True}


class LogMetricRequest(BaseModel):
    """Log metric request."""
    key: str
    value: float
    step: Optional[int] = None
    timestamp: Optional[datetime] = None


class LogParamRequest(BaseModel):
    """Log parameter request."""
    key: str
    value: Any


class LogArtifactRequest(BaseModel):
    """Log artifact request."""
    path: str
    artifact_type: str = "file"


class SearchRunsRequest(BaseModel):
    """Search runs request."""
    experiment_id: Optional[str] = None
    filter_string: Optional[str] = None
    order_by: Optional[list[str]] = None
    max_results: int = 100
    page_token: Optional[str] = None


class CompareRunsRequest(BaseModel):
    """Compare runs request."""
    run_ids: list[str]
    metrics: Optional[list[str]] = None
