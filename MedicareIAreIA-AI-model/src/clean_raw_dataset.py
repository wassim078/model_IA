import csv
import re
from collections import Counter, defaultdict
from pathlib import Path
import random

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------
INPUT_RAW = Path("dataset_raw.csv")
OUTPUT_CLEAN = Path("data/processed/clean_dataset.csv")
OUTPUT_TRAIN = Path("data/processed/train_dataset.csv")
OUTPUT_VAL = Path("data/processed/val_dataset.csv")
OUTPUT_TEST = Path("data/processed/test_dataset.csv")
VALID_AGE_MIN = 1
VALID_AGE_MAX = 12
SEED = 42

random.seed(SEED)

# Allowed labels (baby‑only)
VALID_LABELS = {
    "skin_rash", "feeding_issue", "respiratory_signs", "fever_related",
    "abdominal_pain", "reflux_case", "acid_reflux_case", "measles_case",
    "acne_case", "anal_pain_case", "uncertain_needs_doctor", "normal_observation"
}

# Keywords that indicate an adult disease – drop the row
ADULT_KEYWORDS = {
    "diabetes", "hypertension", "arthritis", "heart attack", "stroke", "tuberculosis",
    "aids", "hiv", "hepatitis", "cirrhosis", "parkinson", "alcoholic", "varicose veins",
    "migraine", "cervical spondylosis", "osteoarthristis", "hyperthyroidism", "hypothyroidism"
}

# Symptoms that should force label to uncertain_needs_doctor
UNCERTAIN_KEYWORDS = {
    "burning micturition", "continuous feel of urine", "foul smell of urine", "bladder discomfort",
    "polyuria", "excessive hunger", "irregular sugar level", "yellowish skin", "yellowing of eyes",
    "dark urine", "weight loss", "abnormal menstruation", "mood swings", "fatigue"
}

# ------------------------------------------------------------------
def clean_symptom_text(text: str) -> str:
    """Remove noise phrases, extra spaces, and normalize."""
    if not text:
        return ""
    text = text.lower()
    noise_phrases = [
        "skip navigation", "cookie settings", "accept additional cookies", "reject additional cookies",
        "search for", "page last reviewed", "book mmr vaccine", "did you find what you were looking for",
        "home", "contact", "locations"
    ]
    for phrase in noise_phrases:
        text = text.replace(phrase, "")
    text = re.sub(r"[^a-z\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def is_adult_row(symptom_text: str) -> bool:
    text_lower = symptom_text.lower()
    for kw in ADULT_KEYWORDS:
        if kw in text_lower:
            return True
    return False

def normalize_text(value: str) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())

def fix_label(original_label: str, symptom_text: str) -> str:
    symptom_lower = symptom_text.lower()
    for kw in UNCERTAIN_KEYWORDS:
        if kw in symptom_lower:
            return "uncertain_needs_doctor"
    if original_label in VALID_LABELS:
        return original_label
    return "uncertain_needs_doctor"

def parse_age(age_str) -> int or None:
    try:
        age = int(str(age_str).strip())
    except (ValueError, TypeError):
        return None
    if VALID_AGE_MIN <= age <= VALID_AGE_MAX:
        return age
    return None

# ------------------------------------------------------------------
raw_rows = []
with open(INPUT_RAW, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        raw_rows.append(row)

print(f"Raw rows: {len(raw_rows)}")

cleaned = []
seen = set()
for row in raw_rows:
    age = parse_age(row.get("baby_age_months", ""))
    if age is None:
        continue
    
    raw_text = row.get("symptom_text", "")
    if not raw_text:
        continue
    
    if is_adult_row(raw_text):
        continue
    
    clean_text = clean_symptom_text(raw_text)
    if len(clean_text) < 3:
        continue
    
    label = fix_label(normalize_text(row["label_class"]), clean_text)
    if label not in VALID_LABELS:
        continue
    
    key = (clean_text, label, age)
    if key in seen:
        continue
    seen.add(key)
    
    cleaned_row = {
        "sample_id": row["sample_id"],
        "image_file": "",
        "symptom_text": clean_text,
        "baby_age_months": age,
        "label_class": label,
        "severity": row.get("severity", "normal").lower(),
        "recommendation_template_id": row.get("recommendation_template_id", ""),
        "recommendation_text": row.get("recommendation_text", ""),
        "warning_signs": row.get("warning_signs", ""),
        "seek_help": row.get("seek_help", "no").lower(),
        "source_ref": row.get("source_ref", ""),
        "annotator": "cleaning_script",
        "review_status": "approved"
    }
    cleaned.append(cleaned_row)

print(f"After cleaning: {len(cleaned)} rows")

if len(cleaned) < 1000:
    print(f"Warning: only {len(cleaned)} rows after cleaning. Increase NUM_ROWS in generation script.")

by_label = defaultdict(list)
for r in cleaned:
    by_label[r["label_class"]].append(r)

train, val, test = [], [], []
for label, items in by_label.items():
    random.shuffle(items)
    n = len(items)
    n_train = int(n * 0.8)
    n_val = int(n * 0.1)
    train.extend(items[:n_train])
    val.extend(items[n_train:n_train + n_val])
    test.extend(items[n_train + n_val:])

def write_csv(path, data, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

fieldnames = list(cleaned[0].keys()) if cleaned else []
write_csv(OUTPUT_CLEAN, cleaned, fieldnames)
write_csv(OUTPUT_TRAIN, train, fieldnames)
write_csv(OUTPUT_VAL, val, fieldnames)
write_csv(OUTPUT_TEST, test, fieldnames)

print(f"Clean dataset: {OUTPUT_CLEAN} ({len(cleaned)} rows)")
print(f"Train: {len(train)}, Val: {len(val)}, Test: {len(test)}")
cnt = Counter(r["label_class"] for r in cleaned)
print("Label distribution after cleaning:")
for lbl, c in sorted(cnt.items()):
    print(f"  {lbl}: {c}")