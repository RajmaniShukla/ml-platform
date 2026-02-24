"""Tests for experiment tracking."""
import pytest
from httpx import AsyncClient


class TestExperiments:
    """Tests for experiment endpoints."""
    
    @pytest.mark.asyncio
    async def test_create_experiment(self, client: AsyncClient):
        """Test creating an experiment."""
        response = await client.post(
            "/api/v1/experiments",
            json={
                "name": "test-experiment",
                "description": "Test description",
                "tags": ["test"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "test-experiment"
        assert "id" in data
    
    @pytest.mark.asyncio
    async def test_list_experiments(self, client: AsyncClient):
        """Test listing experiments."""
        response = await client.get("/api/v1/experiments")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_create_run(self, client: AsyncClient):
        """Test creating a run."""
        # First create experiment
        exp_response = await client.post(
            "/api/v1/experiments",
            json={"name": "run-test-experiment"}
        )
        exp_id = exp_response.json()["id"]
        
        # Create run
        response = await client.post(
            f"/api/v1/experiments/{exp_id}/runs",
            json={
                "name": "test-run",
                "parameters": {"learning_rate": 0.01}
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["experiment_id"] == exp_id
        assert data["parameters"]["learning_rate"] == 0.01


class TestModels:
    """Tests for model registry."""
    
    @pytest.mark.asyncio
    async def test_register_model(self, client: AsyncClient):
        """Test registering a model."""
        response = await client.post(
            "/api/v1/models",
            json={
                "name": "test-model",
                "artifact_path": "/path/to/model.pkl",
                "model_type": "sklearn",
                "framework": "scikit-learn",
                "metrics": {"accuracy": 0.95}
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 1
        assert data["artifact_path"] == "/path/to/model.pkl"
    
    @pytest.mark.asyncio
    async def test_list_models(self, client: AsyncClient):
        """Test listing models."""
        response = await client.get("/api/v1/models")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_update_model_stage(self, client: AsyncClient):
        """Test updating model stage."""
        # First register model
        await client.post(
            "/api/v1/models",
            json={
                "name": "stage-test-model",
                "artifact_path": "/path/to/model.pkl"
            }
        )
        
        # Update stage
        response = await client.patch(
            "/api/v1/models/stage-test-model/versions/1/stage",
            json={"stage": "production"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["stage"] == "production"


class TestMonitoring:
    """Tests for monitoring endpoints."""
    
    @pytest.mark.asyncio
    async def test_check_drift(self, client: AsyncClient):
        """Test drift detection."""
        import random
        
        reference = [random.gauss(0, 1) for _ in range(100)]
        current = [random.gauss(0.5, 1) for _ in range(100)]  # Shifted distribution
        
        response = await client.post(
            "/api/v1/monitoring/drift/check",
            json={
                "model_name": "test-model",
                "feature_name": "feature1",
                "reference_data": reference,
                "current_data": current,
                "method": "psi"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "drift_score" in data
        assert "is_drifted" in data
    
    @pytest.mark.asyncio
    async def test_get_alerts(self, client: AsyncClient):
        """Test getting alerts."""
        response = await client.get("/api/v1/monitoring/alerts")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
