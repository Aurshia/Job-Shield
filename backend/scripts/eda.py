"""Milestone 2: reproducible EDA for the EMSCAD dataset.

Run from the project root:  python backend/scripts/eda.py
Writes figures to reports/figures and numbers to reports/metrics/eda_summary.json
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "fake_job_postings.csv"
FIG = ROOT / "reports" / "figures"
MET = ROOT / "reports" / "metrics"

TEXT_COLS = ["title", "company_profile", "description", "requirements", "benefits"]
EXPECTED_COLS = 18


def savefig(name):
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=150)
    plt.close()


def main():
    if not RAW.exists():
        raise SystemExit(f"Dataset not found at {RAW}. Place the real EMSCAD CSV there.")
    FIG.mkdir(parents=True, exist_ok=True)
    MET.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW)
    assert df.shape[1] == EXPECTED_COLS, f"Unexpected column count: {df.shape[1]}"
    assert set(df["fraudulent"].unique()) <= {0, 1}, "Target must be 0/1"

    summary = {}
    summary["rows"] = int(len(df))
    summary["columns"] = list(df.columns)
    summary["job_id_unique"] = bool(df["job_id"].is_unique)

    # --- class balance ---
    counts = df["fraudulent"].value_counts().sort_index()
    summary["class_counts"] = {"real": int(counts[0]), "fraudulent": int(counts[1])}
    summary["fraud_share"] = round(float(df["fraudulent"].mean()), 4)
    summary["imbalance_ratio_real_per_fraud"] = round(float(counts[0] / counts[1]), 1)

    plt.figure(figsize=(5, 4))
    plt.bar(["Real", "Fraudulent"], [counts[0], counts[1]], color=["#4C78A8", "#E45756"])
    for i, v in enumerate([counts[0], counts[1]]):
        plt.text(i, v, str(v), ha="center", va="bottom")
    plt.title("Class balance (EMSCAD)")
    plt.ylabel("Number of ads")
    savefig("class_balance.png")

    # --- missingness ---
    miss = df.isna().mean().sort_values(ascending=False)
    summary["missing_share"] = {k: round(float(v), 3) for k, v in miss.items()}
    plt.figure(figsize=(7, 5))
    miss[miss > 0].sort_values().plot.barh(color="#72B7B2")
    plt.xlabel("Share of missing values")
    plt.title("Missingness per column")
    savefig("missingness.png")

    # --- duplicates ---
    no_id = df.drop(columns=["job_id"])
    dup_full = int(no_id.duplicated().sum())
    dup_text = int(df.duplicated(subset=["title", "description"]).sum())
    grp = df.groupby(["title", "description"])["fraudulent"].nunique()
    summary["duplicates"] = {
        "exact_rows_ignoring_job_id": dup_full,
        "same_title_and_description": dup_text,
        "duplicate_groups_with_conflicting_labels": int((grp > 1).sum()),
    }

    # --- text length by class ---
    lens = pd.DataFrame(
        {c: df[c].fillna("").str.len() for c in TEXT_COLS} | {"fraudulent": df["fraudulent"]}
    )
    summary["median_text_length_by_class"] = {
        c: {"real": int(lens[lens.fraudulent == 0][c].median()),
            "fraudulent": int(lens[lens.fraudulent == 1][c].median())}
        for c in TEXT_COLS
    }
    plt.figure(figsize=(6, 4))
    data = [lens[lens.fraudulent == 0]["description"].clip(upper=5000),
            lens[lens.fraudulent == 1]["description"].clip(upper=5000)]
    plt.boxplot(data, tick_labels=["Real", "Fraudulent"], showfliers=False)
    plt.ylabel("Description length (characters)")
    plt.title("Description length by class")
    savefig("description_length_by_class.png")

    # --- empty / very short text ---
    summary["empty_description"] = int((df["description"].fillna("").str.strip() == "").sum())
    summary["description_under_50_chars"] = int((df["description"].fillna("").str.len() < 50).sum())

    # --- missing-as-signal ---
    signal = {}
    for col in ["company_profile", "requirements", "benefits", "salary_range", "department"]:
        miss_rate = df[df[col].isna()]["fraudulent"].mean()
        pres_rate = df[df[col].notna()]["fraudulent"].mean()
        signal[col] = {"fraud_rate_if_missing": round(float(miss_rate), 3),
                       "fraud_rate_if_present": round(float(pres_rate), 3)}
    summary["missing_as_signal"] = signal

    plt.figure(figsize=(7, 4))
    labels = list(signal.keys())
    x = range(len(labels))
    plt.bar([i - 0.2 for i in x], [signal[c]["fraud_rate_if_missing"] for c in labels],
            width=0.4, label="Field missing", color="#E45756")
    plt.bar([i + 0.2 for i in x], [signal[c]["fraud_rate_if_present"] for c in labels],
            width=0.4, label="Field present", color="#4C78A8")
    plt.xticks(list(x), labels, rotation=20)
    plt.ylabel("Fraud rate")
    plt.title("Fraud rate when a field is missing vs present")
    plt.legend()
    savefig("missing_as_signal.png")

    # --- binary flags and categorical fraud rates ---
    summary["fraud_rate_by_flag"] = {
        c: {str(k): round(float(v), 3) for k, v in df.groupby(c)["fraudulent"].mean().items()}
        for c in ["telecommuting", "has_company_logo", "has_questions"]
    }
    emp = df.groupby(df["employment_type"].fillna("MISSING"))["fraudulent"].agg(["mean", "count"])
    summary["fraud_rate_by_employment_type"] = {
        k: {"fraud_rate": round(float(r["mean"]), 3), "count": int(r["count"])}
        for k, r in emp.iterrows()
    }

    # --- masked tokens (emails, urls, phones are replaced by placeholders) ---
    tokens = {}
    for col in ["description", "requirements", "company_profile", "benefits"]:
        s = df[col].fillna("")
        tokens[col] = {
            "url_tokens": int(s.str.contains(r"#URL_[0-9a-f]+#").sum()),
            "email_tokens": int(s.str.contains(r"#EMAIL_[0-9a-f]+#").sum()),
            "phone_tokens": int(s.str.contains(r"#PHONE_[0-9a-f]+#").sum()),
            "literal_at_sign": int(s.str.contains("@", regex=False).sum()),
            "html_tags": int(s.str.contains(r"<[a-zA-Z/][^>]*>").sum()),
        }
    summary["masked_tokens_and_html"] = tokens

    out = MET / "eda_summary.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Rows:", summary["rows"], "| Fraud share:", summary["fraud_share"])
    print("Class counts:", summary["class_counts"])
    print("Duplicates:", summary["duplicates"])
    print("Empty descriptions:", summary["empty_description"])
    print("Missing-as-signal:", json.dumps(signal, indent=1))
    print("Saved:", out)
    print("Figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
