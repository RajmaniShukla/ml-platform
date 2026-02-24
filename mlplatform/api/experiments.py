"""Experiment tracking API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from mlplatform.core.database import get_db, RunStatus
from mlplatform.experiments import (
    ExperimentService,
    ExperimentCreate,
    ExperimentResponse,
    RunCreate,
    RunResponse,
    LogMetricRequest,
    LogParamRequest,
)

router = APIRouter(prefix="/experiments", tags=["Experiments"])


@router.post("", response_model=ExperimentResponse)
async def create_experiment(
    request: ExperimentCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new experiment."""
    service = ExperimentService(db)
    
    # Check if exists
    existing = await service.get_experiment_by_name(request.name)
    if existing:
        raise HTTPException(400, f"Experiment '{request.name}' already exists")
    
    experiment = await service.create_experiment(
        name=request.name,
        description=request.description,
        tags=request.tags
    )
    
    return ExperimentResponse(
        id=experiment.id,
        name=experiment.name,
        description=experiment.description,
        tags=experiment.tags,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
        run_count=0
    )


@router.get("", response_model=list[ExperimentResponse])
async def list_experiments(
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db)
):
    """List all experiments."""
    service = ExperimentService(db)
    experiments = await service.list_experiments(
        limit=limit,
        offset=offset,
        search=search
    )
    
    result = []
    for exp in experiments:
        run_count = await service.get_experiment_run_count(exp.id)
        result.append(ExperimentResponse(
            id=exp.id,
            name=exp.name,
            description=exp.description,
            tags=exp.tags,
            created_at=exp.created_at,
            updated_at=exp.updated_at,
            run_count=run_count
        ))
    
    return result


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    experiment_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get experiment by ID."""
    service = ExperimentService(db)
    experiment = await service.get_experiment(experiment_id)
    
    if not experiment:
        raise HTTPException(404, "Experiment not found")
    
    run_count = await service.get_experiment_run_count(experiment_id)
    
    return ExperimentResponse(
        id=experiment.id,
        name=experiment.name,
        description=experiment.description,
        tags=experiment.tags,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
        run_count=run_count
    )


@router.delete("/{experiment_id}")
async def delete_experiment(
    experiment_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete experiment."""
    service = ExperimentService(db)
    deleted = await service.delete_experiment(experiment_id)
    
    if not deleted:
        raise HTTPException(404, "Experiment not found")
    
    return {"status": "deleted"}


# Run endpoints
@router.post("/{experiment_id}/runs", response_model=RunResponse)
async def create_run(
    experiment_id: str,
    request: RunCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new run in an experiment."""
    service = ExperimentService(db)
    
    run = await service.create_run(
        experiment_id=experiment_id,
        name=request.name,
        parameters=request.parameters,
        tags=request.tags
    )
    
    if not run:
        raise HTTPException(404, "Experiment not found")
    
    return RunResponse(
        id=run.id,
        experiment_id=run.experiment_id,
        name=run.name,
        status=run.status.value,
        start_time=run.start_time,
        end_time=run.end_time,
        parameters=run.parameters,
        metrics=run.metrics,
        tags=run.tags,
        artifacts=run.artifacts
    )


@router.get("/{experiment_id}/runs", response_model=list[RunResponse])
async def list_runs(
    experiment_id: str,
    status: Optional[str] = None,
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db)
):
    """List runs for an experiment."""
    service = ExperimentService(db)
    
    run_status = RunStatus(status) if status else None
    runs = await service.list_runs(experiment_id, status=run_status, limit=limit)
    
    return [
        RunResponse(
            id=run.id,
            experiment_id=run.experiment_id,
            name=run.name,
            status=run.status.value,
            start_time=run.start_time,
            end_time=run.end_time,
            parameters=run.parameters,
            metrics=run.metrics,
            tags=run.tags,
            artifacts=run.artifacts
        )
        for run in runs
    ]


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get run by ID."""
    service = ExperimentService(db)
    run = await service.get_run(run_id)
    
    if not run:
        raise HTTPException(404, "Run not found")
    
    return RunResponse(
        id=run.id,
        experiment_id=run.experiment_id,
        name=run.name,
        status=run.status.value,
        start_time=run.start_time,
        end_time=run.end_time,
        parameters=run.parameters,
        metrics=run.metrics,
        tags=run.tags,
        artifacts=run.artifacts
    )


@router.post("/runs/{run_id}/metrics")
async def log_metric(
    run_id: str,
    request: LogMetricRequest,
    db: AsyncSession = Depends(get_db)
):
    """Log a metric to a run."""
    service = ExperimentService(db)
    success = await service.log_metric(
        run_id=run_id,
        key=request.key,
        value=request.value,
        step=request.step
    )
    
    if not success:
        raise HTTPException(404, "Run not found")
    
    return {"status": "logged"}


@router.post("/runs/{run_id}/params")
async def log_param(
    run_id: str,
    request: LogParamRequest,
    db: AsyncSession = Depends(get_db)
):
    """Log a parameter to a run."""
    service = ExperimentService(db)
    success = await service.log_param(
        run_id=run_id,
        key=request.key,
        value=request.value
    )
    
    if not success:
        raise HTTPException(404, "Run not found")
    
    return {"status": "logged"}


@router.post("/runs/{run_id}/end")
async def end_run(
    run_id: str,
    status: str = Query("completed"),
    db: AsyncSession = Depends(get_db)
):
    """End a run."""
    service = ExperimentService(db)
    
    try:
        run_status = RunStatus(status)
    except ValueError:
        raise HTTPException(400, f"Invalid status: {status}")
    
    run = await service.end_run(run_id, status=run_status)
    
    if not run:
        raise HTTPException(404, "Run not found")
    
    return {"status": "ended", "final_status": run.status.value}
