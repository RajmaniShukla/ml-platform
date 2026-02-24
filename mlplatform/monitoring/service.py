"""Monitoring service for ML platform."""
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
import structlog
import numpy as np

from mlplatform.core.database import DriftMetric, Alert
from mlplatform.core.config import settings
from .drift import DriftDetector, DriftResult

logger = structlog.get_logger()


class MonitoringService:
    """Service for monitoring ML models in production."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.drift_detector = DriftDetector(
            threshold=settings.monitoring.drift_threshold
        )
    
    async def record_drift_metric(
        self,
        model_name: str,
        feature_name: str,
        drift_result: DriftResult
    ) -> DriftMetric:
        """Record drift metric to database."""
        metric = DriftMetric(
            model_name=model_name,
            feature_name=feature_name,
            drift_score=drift_result.drift_score,
            drift_type=drift_result.drift_type,
            reference_stats=drift_result.reference_stats,
            current_stats=drift_result.current_stats
        )
        self.db.add(metric)
        await self.db.commit()
        await self.db.refresh(metric)
        
        # Create alert if drift detected
        if drift_result.is_drifted:
            await self.create_alert(
                name=f"Drift detected: {feature_name}",
                severity="warning",
                message=f"Feature '{feature_name}' in model '{model_name}' has drifted. "
                        f"Score: {drift_result.drift_score:.4f} (threshold: {drift_result.threshold})",
                model_name=model_name,
                metric_name=f"drift_{drift_result.drift_type}",
                metric_value=drift_result.drift_score,
                threshold=drift_result.threshold
            )
        
        return metric
    
    async def get_drift_history(
        self,
        model_name: str,
        feature_name: Optional[str] = None,
        hours: int = 24
    ) -> list[DriftMetric]:
        """Get drift metrics history."""
        since = datetime.utcnow() - timedelta(hours=hours)
        
        query = select(DriftMetric).where(
            and_(
                DriftMetric.model_name == model_name,
                DriftMetric.timestamp >= since
            )
        )
        
        if feature_name:
            query = query.where(DriftMetric.feature_name == feature_name)
        
        query = query.order_by(DriftMetric.timestamp.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def check_drift(
        self,
        model_name: str,
        feature_name: str,
        reference_data: list[float],
        current_data: list[float],
        method: str = "psi"
    ) -> DriftResult:
        """Check for drift using specified method."""
        ref_array = np.array(reference_data)
        cur_array = np.array(current_data)
        
        if method == "psi":
            result = self.drift_detector.detect_psi(ref_array, cur_array, feature_name)
        elif method == "ks":
            result = self.drift_detector.detect_ks(ref_array, cur_array, feature_name)
        elif method == "js":
            result = self.drift_detector.detect_js_divergence(ref_array, cur_array, feature_name)
        else:
            result = self.drift_detector.detect_mean_std_drift(ref_array, cur_array, feature_name)
        
        # Record metric
        await self.record_drift_metric(model_name, feature_name, result)
        
        logger.info(
            "drift.checked",
            model_name=model_name,
            feature_name=feature_name,
            method=method,
            score=result.drift_score,
            is_drifted=result.is_drifted
        )
        
        return result
    
    async def create_alert(
        self,
        name: str,
        severity: str,
        message: str,
        model_name: Optional[str] = None,
        metric_name: Optional[str] = None,
        metric_value: Optional[float] = None,
        threshold: Optional[float] = None
    ) -> Alert:
        """Create a monitoring alert."""
        alert = Alert(
            name=name,
            severity=severity,
            message=message,
            model_name=model_name,
            metric_name=metric_name,
            metric_value=metric_value,
            threshold=threshold
        )
        self.db.add(alert)
        await self.db.commit()
        await self.db.refresh(alert)
        
        logger.warning(
            "alert.created",
            alert_id=alert.id,
            severity=severity,
            name=name
        )
        
        return alert
    
    async def get_alerts(
        self,
        model_name: Optional[str] = None,
        severity: Optional[str] = None,
        acknowledged: Optional[bool] = None,
        limit: int = 100
    ) -> list[Alert]:
        """Get alerts with optional filters."""
        query = select(Alert)
        
        conditions = []
        if model_name:
            conditions.append(Alert.model_name == model_name)
        if severity:
            conditions.append(Alert.severity == severity)
        if acknowledged is not None:
            conditions.append(Alert.acknowledged == (1 if acknowledged else 0))
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Alert.created_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def acknowledge_alert(self, alert_id: str) -> Optional[Alert]:
        """Acknowledge an alert."""
        result = await self.db.execute(
            select(Alert).where(Alert.id == alert_id)
        )
        alert = result.scalar_one_or_none()
        
        if alert:
            alert.acknowledged = 1
            await self.db.commit()
            await self.db.refresh(alert)
            logger.info("alert.acknowledged", alert_id=alert_id)
        
        return alert
    
    async def get_model_performance_summary(
        self,
        model_name: str,
        hours: int = 24
    ) -> dict:
        """Get performance summary for a model."""
        drift_metrics = await self.get_drift_history(model_name, hours=hours)
        alerts = await self.get_alerts(model_name=model_name)
        
        # Calculate summary stats
        drift_scores = [m.drift_score for m in drift_metrics]
        drifted_features = [m.feature_name for m in drift_metrics if m.drift_score > settings.monitoring.drift_threshold]
        
        return {
            "model_name": model_name,
            "time_period_hours": hours,
            "total_drift_checks": len(drift_metrics),
            "avg_drift_score": float(np.mean(drift_scores)) if drift_scores else 0.0,
            "max_drift_score": float(np.max(drift_scores)) if drift_scores else 0.0,
            "drifted_features": list(set(drifted_features)),
            "active_alerts": len([a for a in alerts if not a.acknowledged]),
            "total_alerts": len(alerts)
        }
