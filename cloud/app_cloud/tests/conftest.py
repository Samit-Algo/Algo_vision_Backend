import os
import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


@pytest.fixture(autouse=True)
def _set_test_env(monkeypatch: pytest.MonkeyPatch):
    # Stable secrets for deterministic tests
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "5")
    # Avoid real DB by pointing to a non-existent local URI (won't be used in pure unit tests)
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_DB_NAME", "algo_vision_app_cloud_test")
    yield


@pytest.fixture
def app():
    return create_application()


@pytest.fixture
def client(app):
    return TestClient(app)



