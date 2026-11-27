"""Leakage-aware dataset preparation and train/validation/test splitting.

Steps:
1. Build the model text with the shared preprocessing (same as inference).
2. Drop exact duplicate texts.
3. Group ads that share the same cleaned title + description, so near copies
   can never be split across train, validation and test.
4. Split with StratifiedGroupKFold so every split keeps a similar fraud share.
"""
import hashlib
import re

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from .preprocess import build_text, clean_text


def _norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def group_key(record):
    base = _norm(clean_text(record.get("title"))) + "|" + _norm(clean_text(record.get("description")))
    return hashlib.md5(base.encode("utf-8")).hexdigest()


def prepare_frame(df):
    """Return a frame with job_id, text, fraudulent and a duplicate-group id."""
    out = pd.DataFrame(
        {
            "job_id": df["job_id"].to_numpy(),
            "text": df.apply(build_text, axis=1).to_numpy(),
            "fraudulent": df["fraudulent"].to_numpy(),
            "group": df.apply(group_key, axis=1).to_numpy(),
        }
    )
    return out


def dedupe(frame):
    """Remove rows whose full model text is identical. Returns (frame, removed)."""
    before = len(frame)
    frame = frame.drop_duplicates(subset=["text"]).reset_index(drop=True)
    return frame, before - len(frame)


def split_frame(frame, seed=42):
    """Split into train (~72%), validation (~14%) and test (~14%) without group overlap."""
    outer = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=seed)
    rest_idx, test_idx = next(outer.split(frame, frame["fraudulent"], frame["group"]))
    rest = frame.iloc[rest_idx]
    inner = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=seed)
    tr_idx, va_idx = next(inner.split(rest, rest["fraudulent"], rest["group"]))
    train = rest.iloc[tr_idx].reset_index(drop=True)
    val = rest.iloc[va_idx].reset_index(drop=True)
    test = frame.iloc[test_idx].reset_index(drop=True)
    return train, val, test


def describe_split(name, part):
    return {
        "split": name,
        "rows": int(len(part)),
        "fraudulent": int(part["fraudulent"].sum()),
        "fraud_share": round(float(part["fraudulent"].mean()), 4),
        "groups": int(part["group"].nunique()),
    }
