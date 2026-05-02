from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path
from typing import Dict, List

SUPPORTED_FOLDERS: Dict[str, str] = {
    "Acne": "acne_case",
    "Animal or Human Bite": "skin_rash",
    "Arm Injury": "uncertain_needs_doctor",
    "Athlete's Foot": "skin_rash",
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

COLUMNS = [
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


def stable_split(path_str: str) -> str:
    value = int(hashlib.md5(path_str.encode("utf-8")).hexdigest()[:8], 16) % 100
    if value < 80:
        return "train"
    if value < 90:
        return "val"
    return "test"


def default_seek_help(label_class: str) -> str:
    if label_class in {"uncertain_needs_doctor"}:
        return "urgent_gp_111"
    if label_class in {"skin_rash"}:
        return "gp"
    return "self_care"


def build_rows(images_root: Path, project_root: Path) -> List[dict]:
    rows: List[dict] = []
    for folder_name, label_class in SUPPORTED_FOLDERS.items():
        folder = images_root / folder_name
        if not folder.exists() or not folder.is_dir():
            continue

        files = sorted(
            p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )
        for idx, image_path in enumerate(files, start=1):
            rel = image_path.relative_to(project_root).as_posix()
            split = stable_split(rel)
            rows.append(
                {
                    "sample_id": f"img_{label_class}_{idx:05d}",
                    "image_file": rel,
                    "symptom_text": f"image sample for {label_class}",
                    "baby_age_months": "6",
                    "label_class": label_class,
                    "severity": "moderate" if label_class != "uncertain_needs_doctor" else "high",
                    "recommendation_template_id": label_class,
                    "recommendation_text": f"Auto-generated image sample for {label_class}",
                    "warning_signs": "",
                    "seek_help": default_seek_help(label_class),
                    "source_ref": folder_name,
                    "annotator": "auto_image_builder",
                    "review_status": "approved",
                    "split": split,
                }
            )
    return rows


def write_csv(rows: List[dict], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS + ["split"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build clean image dataset CSV from selected folders")
    parser.add_argument(
        "--images-root",
        default="data/raw/images",
        help="Root folder containing image class folders",
    )
    parser.add_argument(
        "--out",
        default="data/processed/clean_image_dataset.csv",
        help="Output CSV path",
    )
    args = parser.parse_args()

    project_root = Path.cwd()
    images_root = (project_root / args.images_root).resolve()
    out_csv = (project_root / args.out).resolve()

    rows = build_rows(images_root, project_root)
    if not rows:
        raise ValueError(
            "No images found in requested folders. Expected folders: " + ", ".join(SUPPORTED_FOLDERS.keys())
        )

    write_csv(rows, out_csv)

    by_label: Dict[str, int] = {}
    for row in rows:
        by_label[row["label_class"]] = by_label.get(row["label_class"], 0) + 1

    print(f"Saved image dataset CSV: {out_csv}")
    print(f"Rows: {len(rows)}")
    print(f"Class distribution: {by_label}")


if __name__ == "__main__":
    main()



