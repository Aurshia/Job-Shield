"""Model pipelines, scoring, metrics and threshold selection."""
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

SEED = 42


def make_vectorizer(max_features=200000):
    # fitted only when the pipeline is fitted, i.e. on training text only
    return TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=max_features,
        dtype=np.float32,
    )


def make_pipeline(kind, C=1.0, class_weight=None, seed=SEED):
    if kind == "majority":
        return Pipeline([("clf", DummyClassifier(strategy="prior"))])
    if kind == "logreg":
        clf = LogisticRegression(C=C, class_weight=class_weight, max_iter=2000, solver="liblinear", random_state=seed)
        return Pipeline([("tfidf", make_vectorizer()), ("clf", clf)])
    if kind == "svm":
        clf = LinearSVC(C=C, class_weight=class_weight, max_iter=5000, random_state=seed)
        return Pipeline([("tfidf", make_vectorizer()), ("clf", clf)])
    if kind == "rf":
        clf = RandomForestClassifier(
            n_estimators=150,
            class_weight="balanced_subsample",
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=seed,
        )
        return Pipeline([("tfidf", make_vectorizer(max_features=20000)), ("clf", clf)])
    raise ValueError(f"Unknown model kind: {kind}")


def score(pipeline, texts):
    """Fraud-class score: probability if available, otherwise the SVM margin."""
    if hasattr(pipeline, "predict_proba"):
        return pipeline.predict_proba(texts)[:, 1]
    return pipeline.decision_function(texts)


def score_type(pipeline):
    return "probability" if hasattr(pipeline, "predict_proba") else "decision_function"


def choose_threshold(y_true, scores, min_precision=0.60):
    """Review-risk rule (validation only).

    A missed scam is worse than an extra manual review, so pick the threshold with
    the highest recall whose precision is still at least `min_precision`.
    If no threshold reaches that precision, fall back to the best F1.
    """
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    precision, recall = precision[:-1], recall[:-1]
    ok = precision >= min_precision
    if ok.any():
        idx = np.where(ok)[0]
        best = idx[np.lexsort((precision[idx], recall[idx]))[-1]]
        rule = f"highest recall with precision >= {min_precision}"
    else:
        f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
        best = int(np.argmax(f1))
        rule = "best F1 (no threshold reached the precision floor)"
    return float(thresholds[best]), rule


def metrics_at(y_true, scores, threshold):
    y_true = np.asarray(y_true)
    pred = (np.asarray(scores) >= threshold).astype(int)
    tp = int(((pred == 1) & (y_true == 1)).sum())
    fp = int(((pred == 1) & (y_true == 0)).sum())
    fn = int(((pred == 0) & (y_true == 1)).sum())
    tn = int(((pred == 0) & (y_true == 0)).sum())
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "threshold": round(float(threshold), 6),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "pr_auc": round(float(average_precision_score(y_true, scores)), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }
