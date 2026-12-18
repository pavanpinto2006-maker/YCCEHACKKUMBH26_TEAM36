
from backend.app import create_app


def setup_client():
    app = create_app({"TESTING": True})
    return app.test_client()


def test_homepage():
    client = setup_client()
    response = client.get("/")
    assert response.status_code == 200


def test_health():
    client = setup_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "running"


def test_valid_consultation():
    client = setup_client()
    response = client.post(
        "/api/consultation",
        json={"message": "I have a headache"}
    )
    assert response.status_code == 200
    assert response.get_json()["success"] is True


def test_empty_consultation():
    client = setup_client()
    response = client.post(
        "/api/consultation",
        json={"message": ""}
    )
    assert response.status_code == 400


def test_invalid_json():
    client = setup_client()
    response = client.post(
        "/api/consultation",
        data="invalid",
        content_type="application/json"
    )
    assert response.status_code == 400
