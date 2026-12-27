"""GutGuard Mobile — Phase 1 Backend Verification Tests.

Verifies application creation, extensions, and the /api/health endpoint.
"""
import sys
from pathlib import Path

# Add project root and backend to sys.path
TEST_DIR = Path(__file__).resolve().parent
BACKEND_DIR = TEST_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent
for p in (PROJECT_ROOT, BACKEND_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest
try:
    from backend.app import create_app
    from backend.app.config import TestingConfig
except ImportError:
    from app import create_app
    from app.config import TestingConfig


@pytest.fixture
def app():
    """Create test application."""
    test_app = create_app(TestingConfig)
    return test_app


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


def test_health_check_returns_200(client):
    """Verify /api/health returns HTTP 200 and valid JSON."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "GutGuard Mobile REST API"
    assert data["version"] == "1.0.0"
    assert "timestamp" in data


def test_404_handler_returns_json(client):
    """Verify unknown routes return clean JSON error instead of HTML."""
    response = client.get("/api/non-existent-route")
    assert response.status_code == 404
    data = response.get_json()
    assert data["status_code"] == 404
    assert "error" in data
