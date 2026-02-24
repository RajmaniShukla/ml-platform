# ML Platform 🤖

A mini internal ML platform with full MLOps capabilities for experiment tracking, model registry, deployment pipelines, and monitoring.

## Features

### Experiment Tracking
- 📊 Track experiments with metrics, parameters, and artifacts
- 🏷️ Tag and compare experiments
- 📈 Visualize training curves and metrics
- 🔍 Search and filter experiments

### Model Registry
- 📦 Version-controlled model storage
- 🚀 Model staging (Development → Staging → Production)
- 📝 Model metadata and lineage tracking
- ⚡ Fast model deployment

### Deployment Pipeline
- 🔄 Automated deployment workflows
- 🧪 A/B testing support
- 📊 Canary deployments
- ⏮️ Version rollback

### Monitoring
- 📈 Real-time inference metrics
- 🔍 Data drift detection
- ⚠️ Performance alerts
- 📊 Feature distribution monitoring

### Additional Features
- 🔄 Auto-retraining triggers
- ✅ Data validation
- 🗃️ Feature store simulation
- 📊 Model performance dashboard

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         ML Platform                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │  Experiment │  │   Model     │  │  Deployment │             │
│  │  Tracking   │  │  Registry   │  │  Pipeline   │             │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘             │
│         │                │                │                     │
│         └────────────────┼────────────────┘                     │
│                          │                                       │
│  ┌─────────────┐  ┌──────┴──────┐  ┌─────────────┐             │
│  │  Monitoring │  │   Storage   │  │  Feature    │             │
│  │  & Alerts   │  │   (S3/DB)   │  │  Store      │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

- **API Framework**: FastAPI
- **Experiment Tracking**: MLflow-compatible API
- **Storage**: S3-compatible (MinIO) + PostgreSQL
- **Pipeline**: Kubeflow-inspired workflow engine
- **Monitoring**: Prometheus + custom drift detection

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- PostgreSQL (or use Docker)

### Installation

```bash
# Clone and setup
cd ml-platform
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start dependencies
docker-compose up -d postgres minio

# Run API
uvicorn mlplatform.main:app --reload
```

### API Usage

```python
from mlplatform.client import MLPlatformClient

# Initialize client
client = MLPlatformClient("http://localhost:8000")

# Create experiment
exp = client.create_experiment("my-experiment")

# Log run
with client.start_run(exp.id) as run:
    run.log_param("learning_rate", 0.01)
    run.log_metric("accuracy", 0.95)
    run.log_artifact("model.pkl", model_bytes)

# Register model
client.register_model(
    name="my-model",
    run_id=run.id,
    stage="staging"
)

# Deploy model
client.deploy_model("my-model", version=1, environment="production")
```

## API Endpoints

### Experiments
- `POST /api/v1/experiments` - Create experiment
- `GET /api/v1/experiments` - List experiments
- `GET /api/v1/experiments/{id}` - Get experiment
- `POST /api/v1/experiments/{id}/runs` - Create run
- `PATCH /api/v1/runs/{id}` - Update run (log metrics/params)

### Model Registry
- `POST /api/v1/models` - Register model
- `GET /api/v1/models` - List models
- `GET /api/v1/models/{name}/versions` - List versions
- `PATCH /api/v1/models/{name}/versions/{version}` - Update stage

### Deployments
- `POST /api/v1/deployments` - Create deployment
- `GET /api/v1/deployments` - List deployments
- `POST /api/v1/deployments/{id}/rollback` - Rollback

### Monitoring
- `GET /api/v1/monitoring/drift` - Get drift metrics
- `GET /api/v1/monitoring/performance` - Get performance metrics
- `POST /api/v1/monitoring/alerts` - Configure alerts

## Configuration

```yaml
# config.yaml
storage:
  type: s3  # or local
  bucket: ml-artifacts
  endpoint: http://localhost:9000

database:
  url: postgresql://user:pass@localhost:5432/mlplatform

monitoring:
  drift_threshold: 0.1
  alert_channels:
    - slack
    - email
```

## License

MIT
