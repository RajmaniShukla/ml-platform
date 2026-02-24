"""Pydantic schemas for model registry."""
from typing import Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field


class RegisterModelRequest(BaseModel):
    """Register model request."""
    name: str = Field(..., min_length=1, max_length=255)
    run_id: Optional[str] = None
    artifact_path: str
    model_type: Optional[str] = None
    framework: Optional[str] = None
    description: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    metrics: dict[str, float] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    """Model response."""
    id: str
    name: str
    description: Optional[str]
    tags: list[str]
    created_at: datetime
    updated_at: datetime
    latest_version: Optional[int] = None
    production_version: Optional[int] = None
    
    model_config = {"from_attributes": True}


class ModelVersionResponse(BaseModel):
    """Model version response."""
    id: str
    model_id: str
    version: int
    run_id: Optional[str]
    stage: str
    artifact_path: str
    model_type: Optional[str]
    framework: Optional[str]
    metrics: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class UpdateStageRequest(BaseModel):
    """Update model version stage."""
    stage: str = Field(..., pattern="^(none|development|staging|production|archived)$")


class SearchModelsRequest(BaseModel):
    """Search models request."""
    name_pattern: Optional[str] = None
    tags: Optional[list[str]] = None
    max_results: int = 100


class ModelCompareRequest(BaseModel):
    """Compare model versions request."""
    model_name: str
    versions: list[int]
    metrics: Optional[list[str]] = None
