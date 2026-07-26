import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config.update(TESTING=True)
    with flask_app.test_client() as c:
        yield c


def test_healthz(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "ok"
    assert "model_version" in body


def test_predict_positive(client):
    resp = client.post("/predict", json={"text": "this is a great and amazing day"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["label"] == "positive"
    assert 0.0 < body["confidence"] <= 1.0


def test_predict_negative(client):
    resp = client.post("/predict", json={"text": "the build is broken and awful"})
    assert resp.status_code == 200
    assert resp.get_json()["label"] == "negative"


def test_predict_neutral_when_no_keywords_match(client):
    resp = client.post("/predict", json={"text": "the server started on port 8080"})
    assert resp.status_code == 200
    assert resp.get_json()["label"] == "neutral"


def test_predict_rejects_missing_text(client):
    resp = client.post("/predict", json={})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_predict_rejects_blank_text(client):
    resp = client.post("/predict", json={"text": "   "})
    assert resp.status_code == 400
