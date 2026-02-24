"""Model registry API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from mlplatform.core.database import get_db, ModelStage
from mlplatform.registry import (
    ModelRegistryService,
    RegisterModelRequest,
    ModelResponse,
    ModelVersionResponse,
    UpdateStageRequest,
)

router = APIRouter(prefix="/models", tags=["Model Registry"])


@router.post("", response_model=ModelVersionResponse)
async def register_model(
    request: RegisterModelRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new model or create a new version."""
    service = ModelRegistryService(db)
    
    version = await service.register_model(
        name=request.name,
        artifact_path=request.artifact_path,
        run_id=request.run_id,
        model_type=request.model_type,
        framework=request.framework,
        description=request.description,
        tags=request.tags,
        metrics=request.metrics
    )
    
    return ModelVersionResponse(
        id=version.id,
        model_id=version.model_id,
        version=version.version,
        run_id=version.run_id,
        stage=version.stage.value,
        artifact_path=version.artifact_path,
        model_type=version.model_type,
        framework=version.framework,
        metrics=version.metrics,
        created_at=version.created_at,
        updated_at=version.updated_at
    )


@router.get("", response_model=list[ModelResponse])
async def list_models(
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db)
):
    """List all registered models."""
    service = ModelRegistryService(db)
    models = await service.list_models(
        limit=limit,
        offset=offset,
        search=search
    )
    
    result = []
    for model in models:
        latest = await service.get_latest_version(model.name)
        prod = await service.get_production_version(model.name)
        
        result.append(ModelResponse(
            id=model.id,
            name=model.name,
            description=model.description,
            tags=model.tags,
            created_at=model.created_at,
            updated_at=model.updated_at,
            latest_version=latest.version if latest else None,
            production_version=prod.version if prod else None
        ))
    
    return result


@router.get("/{model_name}", response_model=ModelResponse)
async def get_model(
    model_name: str,
    db: AsyncSession = Depends(get_db)
):
    """Get model by name."""
    service = ModelRegistryService(db)
    model = await service.get_model_by_name(model_name)
    
    if not model:
        raise HTTPException(404, f"Model '{model_name}' not found")
    
    latest = await service.get_latest_version(model_name)
    prod = await service.get_production_version(model_name)
    
    return ModelResponse(
        id=model.id,
        name=model.name,
        description=model.description,
        tags=model.tags,
        created_at=model.created_at,
        updated_at=model.updated_at,
        latest_version=latest.version if latest else None,
        production_version=prod.version if prod else None
    )


@router.get("/{model_name}/versions", response_model=list[ModelVersionResponse])
async def list_model_versions(
    model_name: str,
    stage: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all versions of a model."""
    service = ModelRegistryService(db)
    
    model_stage = ModelStage(stage) if stage else None
    versions = await service.list_model_versions(model_name, stage=model_stage)
    
    return [
        ModelVersionResponse(
            id=v.id,
            model_id=v.model_id,
            version=v.version,
            run_id=v.run_id,
            stage=v.stage.value,
            artifact_path=v.artifact_path,
            model_type=v.model_type,
            framework=v.framework,
            metrics=v.metrics,
            created_at=v.created_at,
            updated_at=v.updated_at
        )
        for v in versions
    ]


@router.get("/{model_name}/versions/{version}", response_model=ModelVersionResponse)
async def get_model_version(
    model_name: str,
    version: int,
    db: AsyncSession = Depends(get_db)
):
    """Get specific model version."""
    service = ModelRegistryService(db)
    model_version = await service.get_model_version(model_name, version)
    
    if not model_version:
        raise HTTPException(404, f"Model '{model_name}' version {version} not found")
    
    return ModelVersionResponse(
        id=model_version.id,
        model_id=model_version.model_id,
        version=model_version.version,
        run_id=model_version.run_id,
        stage=model_version.stage.value,
        artifact_path=model_version.artifact_path,
        model_type=model_version.model_type,
        framework=model_version.framework,
        metrics=model_version.metrics,
        created_at=model_version.created_at,
        updated_at=model_version.updated_at
    )


@router.patch("/{model_name}/versions/{version}/stage", response_model=ModelVersionResponse)
async def update_model_stage(
    model_name: str,
    version: int,
    request: UpdateStageRequest,
    db: AsyncSession = Depends(get_db)
):
    """Update model version stage."""
    service = ModelRegistryService(db)
    
    try:
        stage = ModelStage(request.stage)
    except ValueError:
        raise HTTPException(400, f"Invalid stage: {request.stage}")
    
    model_version = await service.update_model_stage(model_name, version, stage)
    
    if not model_version:
        raise HTTPException(404, f"Model '{model_name}' version {version} not found")
    
    return ModelVersionResponse(
        id=model_version.id,
        model_id=model_version.model_id,
        version=model_version.version,
        run_id=model_version.run_id,
        stage=model_version.stage.value,
        artifact_path=model_version.artifact_path,
        model_type=model_version.model_type,
        framework=model_version.framework,
        metrics=model_version.metrics,
        created_at=model_version.created_at,
        updated_at=model_version.updated_at
    )


@router.delete("/{model_name}")
async def delete_model(
    model_name: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete model and all versions."""
    service = ModelRegistryService(db)
    deleted = await service.delete_model(model_name)
    
    if not deleted:
        raise HTTPException(404, f"Model '{model_name}' not found")
    
    return {"status": "deleted"}


@router.delete("/{model_name}/versions/{version}")
async def delete_model_version(
    model_name: str,
    version: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete specific model version."""
    service = ModelRegistryService(db)
    deleted = await service.delete_model_version(model_name, version)
    
    if not deleted:
        raise HTTPException(404, f"Model '{model_name}' version {version} not found")
    
    return {"status": "deleted"}
