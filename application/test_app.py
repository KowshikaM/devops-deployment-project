import app as application


def test_homepage_returns_application():
    client = application.app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Automated Website Deployment" in response.data


def test_health_endpoint_is_healthy_by_default(monkeypatch):
    monkeypatch.setattr(application, "SIMULATE_FAILURE", False)
    response = application.app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_health_endpoint_reports_failure_for_rollback_demo(monkeypatch):
    monkeypatch.setattr(application, "SIMULATE_FAILURE", True)
    response = application.app.test_client().get("/health")
    assert response.status_code == 503
    assert response.get_json()["status"] == "unhealthy"


def test_prometheus_metrics_endpoint_exists():
    response = application.app.test_client().get("/metrics")
    assert response.status_code == 200
