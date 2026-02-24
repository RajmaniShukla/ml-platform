"""Experiment tracking service."""
from typing import Optional
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from mlplatform.core.database import Experiment, Run, RunStatus

logger = structlog.get_logger()


class ExperimentService:
    """Service for experiment tracking operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_experiment(
        self,
        name: str,
        description: Optional[str] = None,
        tags: list[str] = None
    ) -> Experiment:
        """Create a new experiment."""
        experiment = Experiment(
            name=name,
            description=description,
            tags=tags or []
        )
        self.db.add(experiment)
        await self.db.commit()
        await self.db.refresh(experiment)
        
        logger.info("experiment.created", experiment_id=experiment.id, name=name)
        return experiment
    
    async def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        """Get experiment by ID."""
        result = await self.db.execute(
            select(Experiment).where(Experiment.id == experiment_id)
        )
        return result.scalar_one_or_none()
    
    async def get_experiment_by_name(self, name: str) -> Optional[Experiment]:
        """Get experiment by name."""
        result = await self.db.execute(
            select(Experiment).where(Experiment.name == name)
        )
        return result.scalar_one_or_none()
    
    async def list_experiments(
        self,
        limit: int = 100,
        offset: int = 0,
        search: Optional[str] = None
    ) -> list[Experiment]:
        """List all experiments."""
        query = select(Experiment).order_by(Experiment.updated_at.desc())
        
        if search:
            query = query.where(Experiment.name.ilike(f"%{search}%"))
        
        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_experiment(
        self,
        experiment_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[list[str]] = None
    ) -> Optional[Experiment]:
        """Update experiment."""
        experiment = await self.get_experiment(experiment_id)
        if not experiment:
            return None
        
        if name:
            experiment.name = name
        if description is not None:
            experiment.description = description
        if tags is not None:
            experiment.tags = tags
        
        experiment.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(experiment)
        
        return experiment
    
    async def delete_experiment(self, experiment_id: str) -> bool:
        """Delete experiment and all runs."""
        experiment = await self.get_experiment(experiment_id)
        if not experiment:
            return False
        
        await self.db.delete(experiment)
        await self.db.commit()
        
        logger.info("experiment.deleted", experiment_id=experiment_id)
        return True
    
    # Run operations
    async def create_run(
        self,
        experiment_id: str,
        name: Optional[str] = None,
        parameters: dict = None,
        tags: list[str] = None
    ) -> Optional[Run]:
        """Create a new run."""
        experiment = await self.get_experiment(experiment_id)
        if not experiment:
            return None
        
        run = Run(
            experiment_id=experiment_id,
            name=name,
            parameters=parameters or {},
            tags=tags or [],
            status=RunStatus.RUNNING
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        
        logger.info("run.created", run_id=run.id, experiment_id=experiment_id)
        return run
    
    async def get_run(self, run_id: str) -> Optional[Run]:
        """Get run by ID."""
        result = await self.db.execute(
            select(Run).where(Run.id == run_id)
        )
        return result.scalar_one_or_none()
    
    async def list_runs(
        self,
        experiment_id: str,
        status: Optional[RunStatus] = None,
        limit: int = 100
    ) -> list[Run]:
        """List runs for an experiment."""
        query = select(Run).where(Run.experiment_id == experiment_id)
        
        if status:
            query = query.where(Run.status == status)
        
        query = query.order_by(Run.start_time.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def log_metric(
        self,
        run_id: str,
        key: str,
        value: float,
        step: Optional[int] = None
    ) -> bool:
        """Log a metric to a run."""
        run = await self.get_run(run_id)
        if not run:
            return False
        
        metrics = run.metrics or {}
        if key not in metrics:
            metrics[key] = []
        
        entry = {"value": value, "timestamp": datetime.utcnow().isoformat()}
        if step is not None:
            entry["step"] = step
        
        metrics[key].append(entry)
        run.metrics = metrics
        
        await self.db.commit()
        return True
    
    async def log_param(self, run_id: str, key: str, value: any) -> bool:
        """Log a parameter to a run."""
        run = await self.get_run(run_id)
        if not run:
            return False
        
        params = run.parameters or {}
        params[key] = value
        run.parameters = params
        
        await self.db.commit()
        return True
    
    async def log_artifact(self, run_id: str, artifact_path: str) -> bool:
        """Log an artifact path to a run."""
        run = await self.get_run(run_id)
        if not run:
            return False
        
        artifacts = run.artifacts or []
        if artifact_path not in artifacts:
            artifacts.append(artifact_path)
        run.artifacts = artifacts
        
        await self.db.commit()
        return True
    
    async def end_run(
        self,
        run_id: str,
        status: RunStatus = RunStatus.COMPLETED
    ) -> Optional[Run]:
        """End a run."""
        run = await self.get_run(run_id)
        if not run:
            return None
        
        run.status = status
        run.end_time = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(run)
        
        logger.info("run.ended", run_id=run_id, status=status.value)
        return run
    
    async def get_experiment_run_count(self, experiment_id: str) -> int:
        """Get run count for an experiment."""
        result = await self.db.execute(
            select(func.count(Run.id)).where(Run.experiment_id == experiment_id)
        )
        return result.scalar() or 0
