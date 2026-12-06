"""API tests with FastAPI's TestClient (runs the app in-process, no server needed)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from src.samples import SAMPLE_CLIENTS


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:     # `with` runs the startup that loads the model
        yield test_client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True,
                               "model_version": "1.0.0", "threshold": 0.137}


def test_home_page_and_api_index(client):
    assert "Deposit Predictor" in client.get("/").text
    body = client.get("/api").json()
    assert body["fields"]["month"]["levels"][0] == "apr"
    assert body["fields"]["age"] == {"min": 18, "max": 95}


def test_predict_valid_client(client):
    response = client.post("/predict", json=SAMPLE_CLIENTS[2])
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "call" and 0.5 < body["probability"] <= 1


def test_predict_invalid_client_returns_422_with_every_field(client):
    bad = dict(SAMPLE_CLIENTS[0], age=-5, month="May", duration=300)
    response = client.post("/predict", json=bad)
    assert response.status_code == 422
    fields = {item["field"] for item in response.json()["detail"]}
    assert fields == {"age", "month", "duration"}


def test_text_number_is_not_silently_converted(client):
    response = client.post("/predict", json=dict(SAMPLE_CLIENTS[0], age="35"))
    assert response.status_code == 422


def test_pdays_zero_is_rejected(client):
    response = client.post("/predict", json=dict(SAMPLE_CLIENTS[0], pdays=0))
    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == "pdays"


def test_predict_batch(client):
    response = client.post("/predict_batch", json={"clients": list(SAMPLE_CLIENTS)})
    assert response.status_code == 200
    body = response.json()
    assert body["n"] == 3 and body["n_call"] == 2 and len(body["results"]) == 3


def test_batch_error_names_the_client(client):
    response = client.post("/predict_batch",
                           json={"clients": [SAMPLE_CLIENTS[0], dict(SAMPLE_CLIENTS[1], job="pilot")]})
    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == "clients[1].job"


def test_metrics_report_matches_metadata(client):
    report = client.get("/metrics").json()
    test_metrics = client.get("/model").json()["test_metrics"]
    chosen = report["thresholds"]["chosen"]
    assert chosen["confusion_matrix"] == {"tn": 6973, "fp": 1012, "fn": 412, "tp": 646}
    for name in ("recall", "precision", "f1"):              # metadata is rounded to 4 decimals
        assert abs(chosen[name] - test_metrics[name]) < 5e-5
    assert sum(1 for m in report["cv_models"] if m["selected"]) == 1


def test_api_lists_the_example_clients(client):
    examples = client.get("/api").json()["examples"]
    assert examples == list(SAMPLE_CLIENTS)


def test_model_metadata(client):
    body = client.get("/model").json()
    assert body["model_version"] == "1.0.0" and body["test_metrics"]["pr_auc"] == 0.4715
