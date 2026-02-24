"""Monitoring API routes."""
from typing import Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from mlplatform.core.database import get_db
from mlplatform.monitoring import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


class DriftCheckRequest(BaseModel):
    """Request to check drift."""
    model_name: str
    feature_name: str
    reference_data: list[float]
    current_data: list[float]
    method: str = Field(default="psi", pattern="^(psi|ks|js|mean_std)$")


class DriftCheckResponse(BaseModel):
    """Drift check result."""
    feature_name: str
    drift_score: float
    drift_type: str
    is_drifted: bool
    threshold: float
    reference_stats: dict
    current_stats: dict


class AlertResponse(BaseModel):
    """Alert response."""
    id: str
    name: str
    severity: str
    message: str
    model_name: Optional[str]
    metric_name: Optional[str]
    metric_value: Optional[float]
    threshold: Optional[float]
    acknowledged: bool
    created_at: str


@router.post("/drift/check", response_model=DriftCheckResponse)
async def check_drift(
    request: DriftCheckRequest,
    db: AsyncSession = Depends(get_db)
):
    """Check for data drift."""
    service = MonitoringService(db)
    
    if len(request.reference_data) < 10 or len(request.current_data) < 10:
        raise HTTPException(400, "Need at least 10 data points for drift detection")
    
    result = await service.check_drift(
        model_name=request.model_name,
        feature_name=request.feature_name,
        reference_data=request.reference_data,
        current_data=request.current_data,
        method=request.method
    )
    
    return DriftCheckResponse(
        feature_name=result.feature_name,
        drift_score=result.drift_score,
        drift_type=result.drift_type,
        is_drifted=result.is_drifted,
        threshold=result.threshold,
        reference_stats=result.reference_stats,
        current_stats=result.current_stats
    )


@router.get("/drift/{model_name}")
async def get_drift_history(
    model_name: str,
    feature_name: Optional[str] = None,
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db)
):
    """Get drift metrics history for a model."""
    service = MonitoringService(db)
    
    metrics = await service.get_drift_history(
        model_name=model_name,
        feature_name=feature_name,
        hours=hours
    )
    
    return [
        {
            "id": m.id,
            "feature_name": m.feature_name,
            "drift_score": m.drift_score,
            "drift_type": m.drift_type,
            "reference_stats": m.reference_stats,
            "current_stats": m.current_stats,
            "timestamp": m.timestamp.isoformat()
        }
        for m in metrics
    ]


@router.get("/performance/{model_name}")
async def get_model_performance(
    model_name: str,
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db)
):
    """Get performance summary for a model."""
    service = MonitoringService(db)
    summary = await service.get_model_performance_summary(model_name, hours=hours)
    return summary


@router.get("/alerts", response_model=list[AlertResponse])
async def get_alerts(
    model_name: Optional[str] = None,
    severity: Optional[str] = Query(None, pattern="^(info|warning|critical)$"),
    acknowledged: Optional[bool] = None,
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db)
):
    """Get alerts."""
    service = MonitoringService(db)
    
    alerts = await service.get_alerts(
        model_name=model_name,
        severity=severity,
        acknowledged=acknowledged,
        limit=limit
    )
    
    return [
        AlertResponse(
            id=a.id,
            name=a.name,
            severity=a.severity,
            message=a.message,
            model_name=a.model_name,
            metric_name=a.metric_name,
            metric_value=a.metric_value,
            threshold=a.threshold,
            acknowledged=bool(a.acknowledged),
            created_at=a.created_at.isoformat()
        )
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Acknowledge an alert."""
    service = MonitoringService(db)
    alert = await service.acknowledge_alert(alert_id)
    
    if not alert:
        raise HTTPException(404, "Alert not found")
    
    return {"status": "acknowledged"}
