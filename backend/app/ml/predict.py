"""Inference: the same fields the UI will send, the same preprocessing as training."""
from pathlib import Path

import joblib

from .modeling import score
from .preprocess import build_text

ARTIFACT = Path(__file__).resolve().parents[3] / "models" / "jobshield_pipeline.joblib"


def load_artifact(path=ARTIFACT):
    return joblib.load(path)


def predict_ad(record, artifact=None):
    """Score one ad. `record` is a dict with title/description/... or plain text.

    The result says an ad is flagged for review, not that it is a scam.
    """
    art = artifact if artifact is not None else load_artifact()
    text = build_text(record)
    threshold = art["threshold"]
    if not text:
        return {"score": None, "threshold": threshold, "flagged": False, "note": "empty input"}
    s = float(score(art["pipeline"], [text])[0])
    return {"score": s, "threshold": threshold, "flagged": bool(s >= threshold)}
