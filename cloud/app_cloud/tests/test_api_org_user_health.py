from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


def test_organization_and_user_health():
    app = create_application()
    client = TestClient(app)
    r1 = client.get("/organizations/health")
    r2 = client.get("/users/health")
    assert r1.status_code == 200 and r1.json()["status"] == "ok"
    assert r2.status_code == 200 and r2.json()["status"] == "ok"



