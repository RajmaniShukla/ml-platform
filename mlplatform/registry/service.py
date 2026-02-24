"""Model registry service."""
from typing import Optional
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from mlplatform.core.database import RegisteredModel, ModelVersion, ModelStage

logger = structlog.get_logger()


class ModelRegistryService:
    """Service for model registry operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def register_model(
        self,
        name: str,
        artifact_path: str,
        run_id: Optional[str] = None,
        model_type: Optional[str] = None,
        framework: Optional[str] = None,
        description: Optional[str] = None,
        tags: list[str] = None,
        metrics: dict = None
    ) -> ModelVersion:
        """Register a new model or create a new version."""
        # Get or create registered model
        model = await self.get_model_by_name(name)
        
        if not model:
            model = RegisteredModel(
                name=name,
                description=description,
                tags=tags or []
            )
            self.db.add(model)
            await self.db.flush()
        elif description:
            model.description = description
        
        # Get next version number
        next_version = await self._get_next_version(model.id)
        
        # Create model version
        version = ModelVersion(
            model_id=model.id,
            version=next_version,
            run_id=run_id,
            artifact_path=artifact_path,
            model_type=model_type,
            framework=framework,
            metrics=metrics or {},
            stage=ModelStage.NONE
        )
        self.db.add(version)
        
        await self.db.commit()
        await self.db.refresh(version)
        
        logger.info(
            "model.registered",
            model_name=name,
            version=next_version,
            artifact_path=artifact_path
        )
        
        return version
    
    async def get_model_by_name(self, name: str) -> Optional[RegisteredModel]:
        """Get model by name."""
        result = await self.db.execute(
            select(RegisteredModel).where(RegisteredModel.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_model(self, model_id: str) -> Optional[RegisteredModel]:
        """Get model by ID."""
        result = await self.db.execute(
            select(RegisteredModel).where(RegisteredModel.id == model_id)
        )
        return result.scalar_one_or_none()
    
    async def list_models(
        self,
        limit: int = 100,
        offset: int = 0,
        search: Optional[str] = None
    ) -> list[RegisteredModel]:
        """List all registered models."""
        query = select(RegisteredModel).order_by(RegisteredModel.updated_at.desc())
        
        if search:
            query = query.where(RegisteredModel.name.ilike(f"%{search}%"))
        
        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_model_version(
        self,
        name: str,
        version: int
    ) -> Optional[ModelVersion]:
        """Get specific model version."""
        model = await self.get_model_by_name(name)
        if not model:
            return None
        
        result = await self.db.execute(
            select(ModelVersion).where(
                ModelVersion.model_id == model.id,
                ModelVersion.version == version
            )
        )
        return result.scalar_one_or_none()
    
    async def list_model_versions(
        self,
        name: str,
        stage: Optional[ModelStage] = None
    ) -> list[ModelVersion]:
        """List all versions of a model."""
        model = await self.get_model_by_name(name)
        if not model:
            return []
        
        query = select(ModelVersion).where(
            ModelVersion.model_id == model.id
        ).order_by(ModelVersion.version.desc())
        
        if stage:
            query = query.where(ModelVersion.stage == stage)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_model_stage(
        self,
        name: str,
        version: int,
        stage: ModelStage
    ) -> Optional[ModelVersion]:
        """Update model version stage."""
        model_version = await self.get_model_version(name, version)
        if not model_version:
            return None
        
        # If promoting to production, demote current production version
        if stage == ModelStage.PRODUCTION:
            await self._demote_current_production(name, version)
        
        model_version.stage = stage
        model_version.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(model_version)
        
        logger.info(
            "model.stage_updated",
            model_name=name,
            version=version,
            stage=stage.value
        )
        
        return model_version
    
    async def get_production_version(self, name: str) -> Optional[ModelVersion]:
        """Get production version of a model."""
        model = await self.get_model_by_name(name)
        if not model:
            return None
        
        result = await self.db.execute(
            select(ModelVersion).where(
                ModelVersion.model_id == model.id,
                ModelVersion.stage == ModelStage.PRODUCTION
            )
        )
        return result.scalar_one_or_none()
    
    async def get_latest_version(self, name: str) -> Optional[ModelVersion]:
        """Get latest version of a model."""
        model = await self.get_model_by_name(name)
        if not model:
            return None
        
        result = await self.db.execute(
            select(ModelVersion).where(
                ModelVersion.model_id == model.id
            ).order_by(ModelVersion.version.desc()).limit(1)
        )
        return result.scalar_one_or_none()
    
    async def delete_model(self, name: str) -> bool:
        """Delete model and all versions."""
        model = await self.get_model_by_name(name)
        if not model:
            return False
        
        await self.db.delete(model)
        await self.db.commit()
        
        logger.info("model.deleted", model_name=name)
        return True
    
    async def delete_model_version(self, name: str, version: int) -> bool:
        """Delete specific model version."""
        model_version = await self.get_model_version(name, version)
        if not model_version:
            return False
        
        await self.db.delete(model_version)
        await self.db.commit()
        
        logger.info("model_version.deleted", model_name=name, version=version)
        return True
    
    async def _get_next_version(self, model_id: str) -> int:
        """Get next version number for a model."""
        result = await self.db.execute(
            select(func.max(ModelVersion.version)).where(
                ModelVersion.model_id == model_id
            )
        )
        max_version = result.scalar()
        return (max_version or 0) + 1
    
    async def _demote_current_production(self, name: str, exclude_version: int):
        """Demote current production version to staging."""
        model = await self.get_model_by_name(name)
        if not model:
            return
        
        result = await self.db.execute(
            select(ModelVersion).where(
                ModelVersion.model_id == model.id,
                ModelVersion.stage == ModelStage.PRODUCTION,
                ModelVersion.version != exclude_version
            )
        )
        
        for version in result.scalars():
            version.stage = ModelStage.STAGING
            version.updated_at = datetime.utcnow()
