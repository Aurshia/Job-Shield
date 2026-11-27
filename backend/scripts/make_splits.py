"""Milestone 4: build leakage-safe train/validation/test files.

Run from the project root:  python backend/scripts/make_splits.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.splits import dedupe, describe_split, prepare_frame, split_frame  # noqa: E402

RAW = ROOT / "data" / "raw" / "fake_job_postings.csv"
OUT = ROOT / "data" / "processed"
MET = ROOT / "reports" / "metrics"


def main():
    if not RAW.exists():
        raise SystemExit(f"Dataset not found at {RAW}")
    OUT.mkdir(parents=True, exist_ok=True)
    MET.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW)
    frame = prepare_frame(df)
    frame, removed = dedupe(frame)
    train, val, test = split_frame(frame, seed=42)

    # leakage checks (the script stops if any fails)
    for a_name, a in (("train", train), ("val", val), ("test", test)):
        for b_name, b in (("train", train), ("val", val), ("test", test)):
            if a_name < b_name:
                assert not set(a["group"]) & set(b["group"]), f"group overlap {a_name}/{b_name}"
                assert not set(a["text"]) & set(b["text"]), f"text overlap {a_name}/{b_name}"
                assert not set(a["job_id"]) & set(b["job_id"]), f"job_id overlap {a_name}/{b_name}"

    for name, part in (("train", train), ("val", val), ("test", test)):
        part.to_csv(OUT / f"{name}.csv", index=False)

    summary = {
        "rows_loaded": int(len(df)),
        "exact_duplicate_texts_removed": int(removed),
        "rows_after_dedup": int(len(frame)),
        "seed": 42,
        "splits": [describe_split("train", train), describe_split("val", val), describe_split("test", test)],
        "leakage_checks": "no shared group, text or job_id between any two splits",
    }
    (MET / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Rows loaded:", summary["rows_loaded"], "| duplicates removed:", removed, "| after dedup:", len(frame))
    for s in summary["splits"]:
        print(f"{s['split']:>5}: rows={s['rows']:>5}  fraud={s['fraudulent']:>4}  fraud_share={s['fraud_share']}  groups={s['groups']}")
    print("Leakage checks passed. Saved to", OUT)


if __name__ == "__main__":
    main()
