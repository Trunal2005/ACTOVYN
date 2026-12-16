from unittest.mock import patch
from urllib.error import URLError

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import Capability, Health, ModelStatus, SystemInfo

client = TestClient(app, base_url="http://127.0.0.1:8000")


def test_health():
    result = client.get("/api/v1/health")
    assert result.status_code == 200
    data = Health.model_validate(result.json())
    assert data.name == "ACTOVYN"
    assert data.timestamp.utcoffset().total_seconds() == 0


def test_system_info_contract():
    result = client.get("/api/v1/system/info")
    assert result.status_code == 200
    assert set(result.json()) == set(SystemInfo.model_fields)
    assert SystemInfo.model_validate(result.json()).os


def test_model_connection_failure():
    with patch("app.local.build_opener") as opener, patch("app.local.shutil.which", return_value="ollama"):
        opener.return_value.open.side_effect = URLError("offline")
        status = ModelStatus.model_validate(client.get("/api/v1/models/status").json())
    assert status.installed and status.checked
    assert not status.reachable
    assert not status.model_readiness_checked


def test_model_probe_reachable():
    with patch("app.local.build_opener") as opener:
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = b'{"version":"0.1.0"}'
        status = ModelStatus.model_validate(client.get("/api/v1/models/status").json())
    assert status.reachable and not status.model_readiness_checked


def test_capabilities():
    result = client.get("/api/v1/capabilities")
    assert result.status_code == 200
    capabilities = {item["id"]: Capability.model_validate(item).status for item in result.json()}
    assert capabilities["workspace"] == capabilities["vyn-guide"] == "available"
    assert capabilities["documents"] == capabilities["memory"] == "available"
    assert capabilities["action-agent"] == "available"
    assert capabilities["smart-engine"] == "available"
    assert capabilities["screen-coach"] == "available"
    assert capabilities["artifact-studio"] == capabilities["teach-once"] == "available"


def test_docs_use_local_assets():
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "/docs-assets/swagger-ui-bundle.js" in docs.text
    assert client.get("/docs-assets/swagger-ui.css").status_code == 200
