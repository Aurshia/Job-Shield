from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.ml.modeling import choose_threshold, make_pipeline, metrics_at, score
from app.ml.predict import ARTIFACT, load_artifact, predict_ad
from app.ml.preprocess import build_text
from app.ml.splits import dedupe, prepare_frame, split_frame

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"


def synthetic_df(n=420, seed=0):
    rng = np.random.default_rng(seed)
    words = [f"w{i}" for i in range(60)]
    scam = ["wire", "fee", "urgent", "bonus", "guaranteed"]
    rows = []
    for i in range(n):
        fraud = int(rng.random() < 0.12)
        pool = words + (scam * 4 if fraud else [])
        desc = " ".join(rng.choice(pool, 25))
        rows.append({"job_id": i, "title": f"Job {i % 90}", "description": desc, "fraudulent": fraud})
    df = pd.DataFrame(rows)
    # add exact copies and near copies (same title + description)
    copies = df.sample(40, random_state=1).copy()
    copies["job_id"] = copies["job_id"] + 10_000
    return pd.concat([df, copies], ignore_index=True)


def test_split_has_no_group_text_or_id_overlap():
    frame, removed = dedupe(prepare_frame(synthetic_df()))
    assert removed > 0
    train, val, test = split_frame(frame, seed=42)
    parts = {"train": train, "val": val, "test": test}
    for a in parts:
        for b in parts:
            if a < b:
                assert not set(parts[a]["group"]) & set(parts[b]["group"])
                assert not set(parts[a]["text"]) & set(parts[b]["text"])
                assert not set(parts[a]["job_id"]) & set(parts[b]["job_id"])
    assert len(train) + len(val) + len(test) == len(frame)
    for p in parts.values():
        assert p["fraudulent"].sum() > 0


def test_vectorizer_is_fitted_on_train_only():
    train_texts = ["alpha beta gamma", "alpha beta delta", "alpha gamma delta", "beta gamma delta"] * 3
    train_y = [0, 1, 0, 1] * 3
    pipe = make_pipeline("logreg")
    pipe.fit(train_texts, train_y)
    pipe.predict(["zzuniqueword alpha"])  # transform only, must not change the vocabulary
    assert "zzuniqueword" not in pipe.named_steps["tfidf"].vocabulary_


def test_threshold_respects_precision_floor_on_validation():
    rng = np.random.default_rng(0)
    y = np.array([1] * 40 + [0] * 400)
    s = np.concatenate([rng.normal(2, 1, 40), rng.normal(0, 1, 400)])
    thr, _ = choose_threshold(y, s, min_precision=0.6)
    m = metrics_at(y, s, thr)
    assert m["precision"] >= 0.6


def _tiny_artifact():
    df = synthetic_df()
    frame, _ = dedupe(prepare_frame(df))
    pipe = make_pipeline("svm")
    pipe.fit(frame["text"], frame["fraudulent"])
    s = score(pipe, frame["text"])
    thr, _ = choose_threshold(frame["fraudulent"], s, 0.6)
    return {"pipeline": pipe, "threshold": thr, "score_type": "decision_function", "metadata": {}}


def test_empty_input_is_handled():
    art = _tiny_artifact()
    for empty in ({}, "", {"description": None, "title": ""}):
        out = predict_ad(empty, artifact=art)
        assert out["flagged"] is False and out["score"] is None


def test_inference_uses_same_features_as_training():
    art = _tiny_artifact()
    record = {"title": "Job 3", "description": "<p>wire fee urgent bonus</p>"}
    via_predict = predict_ad(record, artifact=art)["score"]
    direct = float(score(art["pipeline"], [build_text(record)])[0])
    assert via_predict == pytest.approx(direct)


def test_saved_model_loads_and_predicts_from_ui_fields():
    if not ARTIFACT.exists():
        pytest.skip("trained model not present yet")
    art = load_artifact()
    assert {"pipeline", "threshold", "score_type", "metadata"} <= set(art)
    out = predict_ad({"title": "Work from home", "description": "Pay a fee to start. No experience."}, artifact=art)
    assert out["score"] is not None and isinstance(out["flagged"], bool)
    assert predict_ad({}, artifact=art)["flagged"] is False


def test_saved_splits_have_no_leakage():
    if not (PROCESSED / "train.csv").exists():
        pytest.skip("splits not generated yet")
    parts = {n: pd.read_csv(PROCESSED / f"{n}.csv", keep_default_na=False) for n in ("train", "val", "test")}
    for a in parts:
        for b in parts:
            if a < b:
                assert not set(parts[a]["group"]) & set(parts[b]["group"])
                assert not set(parts[a]["text"]) & set(parts[b]["text"])
                assert not set(parts[a]["job_id"]) & set(parts[b]["job_id"])
