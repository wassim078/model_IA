import argparse
import csv
import re
from pathlib import Path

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

NOISE_PHRASES = {
    "skip navigation",
    "cookie settings",
    "accept additional cookies",
    "reject additional cookies",
    "view cookies",
    "book mmr vaccine",
    "did you find what you were looking for",
    "page last reviewed",
    "search for",
    "change an appointment",
}

NOISE_TOKENS = {
    "home", "search", "cookies", "cookie", "settings", "copyright", "contact", "locations",
    "services", "conditions", "patients", "families", "innovation", "about", "trust", "logo",
}

def clean_text(value: str) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9\s°]", " ", text)
    for phrase in NOISE_PHRASES:
        text = text.replace(phrase, " ")
    tokens = [token for token in text.split() if token not in NOISE_TOKENS]
    return " ".join(tokens)


def normalize_sentence(value: str) -> str:
    if value is None:
        return ""
    text = str(value).replace("\n", " ").replace("\r", " ").strip()
    return re.sub(r"\s+", " ", text)


def parse_age_months(value: str) -> int | None:
    try:
        age = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    if age < 1 or age > 12:
        return None
    return age

def run(input_csv: Path, output_csv: Path) -> None:
    with input_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        raw_headers = reader.fieldnames or []
        headers = [h.lstrip("\ufeff") if isinstance(h, str) else h for h in raw_headers]
        missing = [c for c in REQUIRED_COLUMNS if c not in headers]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        rows = []
        for row in reader:
            normalized_row = {}
            for key, value in row.items():
                clean_key = key.lstrip("\ufeff") if isinstance(key, str) else key
                normalized_row[clean_key] = value
            rows.append(normalized_row)

    cleaned_rows = []
    seen = set()
    for row in rows:
        normalized = dict(row)
        normalized["symptom_text"] = clean_text(normalized.get("symptom_text", ""))
        age_months = parse_age_months(normalized.get("baby_age_months", ""))
        if age_months is None:
            continue
        normalized["baby_age_months"] = str(age_months)
        normalized["label_class"] = str(normalized.get("label_class", "")).strip().lower()
        normalized["severity"] = str(normalized.get("severity", "")).strip().lower()
        normalized["recommendation_text"] = normalize_sentence(normalized.get("recommendation_text", ""))
        normalized["warning_signs"] = normalize_sentence(normalized.get("warning_signs", ""))
        normalized["seek_help"] = str(normalized.get("seek_help", "")).strip().lower()
        normalized["source_ref"] = normalize_sentence(normalized.get("source_ref", ""))
        normalized["review_status"] = str(normalized.get("review_status", "")).strip().lower()

        has_symptom = normalized["symptom_text"] != ""
        has_image = str(normalized.get("image_file", "") or "").strip() != ""
        if not (has_symptom or has_image):
            continue

        dedup_key = (
            normalized["symptom_text"],
            normalized["label_class"],
            normalized["severity"],
            normalized["seek_help"],
            str(normalized.get("image_file", "") or "").strip(),
        )
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        cleaned_rows.append(normalized)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        for row in cleaned_rows:
            writer.writerow({key: row.get(key, "") for key in REQUIRED_COLUMNS})

    print(f"Saved cleaned dataset: {output_csv} (rows={len(cleaned_rows)})")
def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and validate dataset")
    parser.add_argument("--input", required=True, help="Input CSV path")
    parser.add_argument("--output", required=True, help="Output CSV path")
    args = parser.parse_args()
    run(Path(args.input), Path(args.output))
if __name__ == "__main__":
    main()
