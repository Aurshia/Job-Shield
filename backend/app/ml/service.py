"""Model loading (once, cached) and the analysis logic behind POST /api/analyze."""
import hashlib
import threading
import warnings
from pathlib import Path

import joblib
import sklearn
from sklearn.exceptions import InconsistentVersionWarning

from .evidence import FIELDS, extract_evidence, extract_observations
from .modeling import score
from .predict import ARTIFACT
from .preprocess import build_text, clean_text

ARTIFACT_PATH = ARTIFACT
MIN_WORDS = 20
REQUIRED_KEYS = {"pipeline", "threshold", "score_type", "metadata"}

EVIDENCE_NOTE = (
    "Highlighted phrases are shown for your attention only. They appear in some scam ads "
    "but also in genuine ones, and they are not the reason for the model's result."
)
DISCLAIMER = (
    "This is an automated screening aid. It does not verify employers or ads. "
    "Check an employer independently before sharing money or personal details."
)
MESSAGES = {
    "flagged_for_review": (
        "Flagged for review",
        "The model found this ad similar to fraudulent ads in its training data. "
        "This is not a verdict that the ad is fraudulent.",
    ),
    "not_flagged": (
        "Not flagged",
        "The model did not find this ad similar enough to the fraudulent ads it learned from. "
        "This does not confirm that the ad is genuine.",
    ),
    "insufficient_information": (
        "Insufficient information",
        "There is not enough text to assess this ad. Any highlighted phrases are shown without a model assessment.",
    ),
}


class ModelUnavailable(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


_cache = None
_lock = threading.Lock()


def reset_cache():
    global _cache
    _cache = None


def _minor(version):
    return ".".join(str(version).split(".")[:2])


def get_model():
    """Load the trained pipeline once and reuse it."""
    global _cache
    if _cache is not None:
        return _cache
    with _lock:
        if _cache is not None:
            return _cache
        path = Path(ARTIFACT_PATH)
        if not path.exists():
            raise ModelUnavailable("model_missing", "The trained model file was not found. Run backend/scripts/train_models.py first.")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", InconsistentVersionWarning)
                art = joblib.load(path)
        except Exception as exc:  # unreadable or built with another scikit-learn version
            raise ModelUnavailable("model_incompatible", f"The trained model could not be loaded ({type(exc).__name__}). Retrain it with this environment.") from exc
        if not isinstance(art, dict) or not REQUIRED_KEYS <= set(art):
            raise ModelUnavailable("model_incompatible", "The model file does not have the expected structure. Retrain it.")
        meta = art["metadata"]
        if _minor(meta.get("sklearn", "")) != _minor(sklearn.__version__):
            raise ModelUnavailable("model_incompatible", "The model was trained with a different scikit-learn version. Retrain it.")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
        info = {
            "name": f"{meta.get('model', 'model')} on TF-IDF text features",
            "version": f"{meta.get('trained_at', 'unknown')[:10]}-{digest}",
            "trained_on": "EMSCAD job ads (English, about 2012-2014)",
            "limitations": meta.get("limitations", ""),
        }
        _cache = {"artifact": art, "info": info}
        return _cache


def model_status():
    try:
        get_model()
        return "ok"
    except ModelUnavailable as exc:
        return exc.code


def word_count(record):
    return len(" ".join(clean_text(record.get(f)) for f in FIELDS).split())


def analyze(record):
    """Analyze one ad (dict of fields). Never calls Ollama."""
    evidence = extract_evidence(record)
    observations = extract_observations(record)

    if word_count(record) < MIN_WORDS:
        status, model_info = "insufficient_information", None
    else:
        loaded = get_model()
        art = loaded["artifact"]
        s = float(score(art["pipeline"], [build_text(record)])[0])
        status = "flagged_for_review" if s >= art["threshold"] else "not_flagged"
        model_info = loaded["info"]

    label, message = MESSAGES[status]
    return {
        "status": status,
        "label": label,
        "message": message,
        "evidence": evidence,
        "evidence_note": EVIDENCE_NOTE,
        "observations": observations,
        "model": model_info,
        "disclaimer": DISCLAIMER,
    }
