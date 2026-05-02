from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from image_model import ImageCentroidClassifier


def run(data_path: Path, artifacts_dir: Path, threshold: float = 0.86) -> None:
    df = pd.read_csv(data_path)
    required = {"image_file", "label_class"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset missing columns: {sorted(missing)}")

    # Keep only rows that have image path and label.
    image_df = df.copy()
    image_df["image_file"] = image_df["image_file"].fillna("").astype(str).str.strip()
    image_df["label_class"] = image_df["label_class"].fillna("").astype(str).str.strip().str.lower()
    image_df = image_df[(image_df["image_file"] != "") & (image_df["label_class"] != "")]

    if image_df.empty:
        raise ValueError("No image rows found in dataset for image model training")

    # Resolve image paths relative to project root.
    project_root = Path.cwd()
    resolved_paths = []
    labels = []
    for _, row in image_df.iterrows():
        rel_path = Path(str(row["image_file"]))
        abs_path = rel_path if rel_path.is_absolute() else (project_root / rel_path)
        if abs_path.exists():
            resolved_paths.append(abs_path)
            labels.append(str(row["label_class"]))

    if not resolved_paths:
        raise ValueError("Image rows exist but no image files were found on disk")

    model = ImageCentroidClassifier(unknown_similarity_threshold=threshold)
    used_count = model.fit_from_paths(resolved_paths, labels)

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    out_path = artifacts_dir / "image_classifier.joblib"
    model.save(out_path)

    print(f"Trained image model with {used_count} samples across {len(set(labels))} classes")
    print(f"Saved model: {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train image centroid classifier")
    parser.add_argument("--data", required=True, help="Path to cleaned dataset CSV")
    parser.add_argument("--artifacts", default="artifacts", help="Artifact output folder")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.86,
        help="Similarity threshold below which prediction falls back to uncertain_needs_doctor",
    )
    args = parser.parse_args()
    run(Path(args.data), Path(args.artifacts), threshold=args.threshold)

