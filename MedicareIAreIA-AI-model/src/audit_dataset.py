from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "sample_id",
    "image_file",
    "symptom_text",
    "baby_age_months",
    "label_class",
    "severity",
    "recommendation_template_id",
    "recommendation_text",
    "warning_signs",
    "seek_help",
    "source_ref",
    "annotator",
    "review_status",
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(data_path: Path) -> dict:
    df = pd.read_csv(data_path)

    missing_columns = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    duplicate_exact = int(df.duplicated().sum())
    duplicate_semantic = int(
        df.duplicated(subset=["symptom_text", "label_class", "image_file"], keep=False).sum()
    ) if all(c in df.columns for c in ["symptom_text", "label_class", "image_file"]) else -1

    age_series = pd.to_numeric(df.get("baby_age_months", pd.Series(dtype="float64")), errors="coerce")
    age_out_of_range = int(((age_series < 1) | (age_series > 12)).fillna(True).sum())

    image_series = df.get("image_file", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
    symptom_series = df.get("symptom_text", pd.Series(dtype="object")).fillna("").astype(str).str.strip()

    report = {
        "file": str(data_path),
        "sha256": file_sha256(data_path),
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_required_columns": missing_columns,
        "null_count_by_column": {k: int(v) for k, v in df.isna().sum().to_dict().items()},
        "empty_symptom_text_rows": int(symptom_series.eq("").sum()),
        "rows_with_image_path": int(image_series.ne("").sum()),
        "rows_without_image_path": int(image_series.eq("").sum()),
        "duplicate_exact_rows": duplicate_exact,
        "duplicate_semantic_rows": duplicate_semantic,
        "age_min": float(age_series.min()) if age_series.notna().any() else None,
        "age_max": float(age_series.max()) if age_series.notna().any() else None,
        "age_out_of_range_rows": age_out_of_range,
        "class_distribution": df.get("label_class", pd.Series(dtype="object")).value_counts().to_dict(),
        "review_status_distribution": df.get("review_status", pd.Series(dtype="object")).value_counts(dropna=False).to_dict(),
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit dataset quality for model-defense and data governance")
    parser.add_argument("--data", required=True, help="CSV path to audit")
    parser.add_argument("--out", default="", help="Optional JSON output path")
    args = parser.parse_args()

    data_path = Path(args.data)
    report = run(data_path)

    pretty = json.dumps(report, indent=2, ensure_ascii=True)
    print(pretty)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(pretty + "\n", encoding="utf-8")
        print(f"Saved audit report: {out_path}")


if __name__ == "__main__":
    main()

