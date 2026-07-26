"""
inference-svc -- a deliberately tiny stand-in for a real model-serving app.

This is NOT a real ML model. It's a stub that returns a
prediction-shaped response using a handful of keyword rules, so this
whole exercise stays free, fast, and fully offline -- the point of this
session is the container around the service, not the service itself.

Endpoints:
  GET  /healthz  -> liveness check used by the Dockerfile's HEALTHCHECK
  POST /predict  -> {"text": "..."} -> {"label", "confidence", "model_version"}
"""
from flask import Flask, jsonify, request

app = Flask(__name__)

MODEL_VERSION = "stub-1.0.0"

POSITIVE_WORDS = {"good", "great", "love", "excellent", "amazing", "happy"}
NEGATIVE_WORDS = {"bad", "hate", "terrible", "awful", "broken", "angry"}


def classify(text):
    """A canned, deterministic stand-in for a real model's forward pass."""
    words = set(text.lower().split())
    if words & NEGATIVE_WORDS:
        return "negative", 0.91
    if words & POSITIVE_WORDS:
        return "positive", 0.87
    return "neutral", 0.60


@app.get("/healthz")
def healthz():
    return jsonify(status="ok", model_version=MODEL_VERSION)


@app.post("/predict")
def predict():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        return jsonify(error="request body must include a non-empty 'text' string"), 400

    label, confidence = classify(text)
    return jsonify(label=label, confidence=confidence, model_version=MODEL_VERSION)


if __name__ == "__main__":
    # 0.0.0.0 because inside a container "localhost" would only mean
    # the container's own loopback -- port mapping needs a real bind.
    app.run(host="0.0.0.0", port=8080)
