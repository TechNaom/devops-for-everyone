"""A tiny, dependency-free "model": a keyword-weighted urgency classifier
for support tickets.

It's deliberately not a real ML model with a training loop -- the point of
this exercise is the *gate around* a model artifact, not the model itself.
`model.json` plays the role a trained model file would play in a real
pipeline: something versioned in the repo that this script scores against
a held-out golden dataset before it's allowed to reach production.
"""
import json
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "model.json"


def load_model(path=MODEL_PATH):
    """Load the model artifact (keyword weights + decision threshold)."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def score(text, model):
    """Sum the weights of every urgent-keyword that appears in the text."""
    text_lower = text.lower()
    return sum(
        weight
        for keyword, weight in model["urgent_keywords"].items()
        if keyword in text_lower
    )


def classify(text, model=None):
    """Classify a ticket as 'urgent' or 'not_urgent'."""
    model = model if model is not None else load_model()
    return "urgent" if score(text, model) >= model["threshold"] else "not_urgent"
