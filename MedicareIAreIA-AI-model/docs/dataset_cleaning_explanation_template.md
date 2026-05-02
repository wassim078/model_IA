# Dataset Cleaning Explanation Template
Use this template to explain clearly:
1) what changed from raw to clean,
2) which file does the cleaning,
3) how the cleaning pipeline works.
---
## 1) One-Minute Presentation Script
"We start from a raw dataset that contains noise and inconsistencies. Then we run one cleaning script to standardize fields, validate age, normalize labels/text, and remove unusable or duplicate rows. The output is a clean dataset used for model training and inference. This improves data quality and model reliability."
---
## 2) File and Command That Generate the Clean Dataset
- Cleaning code file: `src/data_prep.py`
- Input raw file (current): `data/labels/dataset_fresh.csv`
- Output clean file: `data/processed/clean_dataset.csv`
Command:
```powershell
python -m src.data_prep --input data/labels/dataset_fresh.csv --output data/processed/clean_dataset.csv
```
---
## 3) What Exactly the Cleaning Code Does (`src/data_prep.py`)
### A. Schema validation
- Checks required columns exist (`REQUIRED_COLUMNS`).
- If any required column is missing, it stops with an error.
### B. Header normalization
- Removes UTF-8 BOM from header names (fixes `sample_id` header corruption).
### C. Text cleaning
- `clean_text()`:
  - lowercases text
  - removes URLs and punctuation
  - removes website/navigation noise terms
- Used mainly for `symptom_text`.
### D. Sentence normalization
- `normalize_sentence()`:
  - removes line breaks
  - compresses extra spaces
- Applied to fields like `recommendation_text`, `warning_signs`, `source_ref`.
### E. Age validation
- `parse_age_months()` accepts only integer age in range `1..12`.
- Any row outside this range is dropped.
### F. Categorical normalization
- Lowercases and trims: `label_class`, `severity`, `seek_help`, `review_status`.
### G. Keep only usable samples
- Keeps a row only if it has at least one input signal:
  - non-empty `symptom_text` OR
  - non-empty `image_file`
### H. Deduplication
- Removes duplicates using this key:
  - `symptom_text`, `label_class`, `severity`, `seek_help`, `image_file`
### I. Writes clean output
- Saves only required columns in consistent order to `clean_dataset.csv`.
---
## 4) Raw vs Clean Difference Table (Fill This in)
| Metric | Raw (`dataset_fresh.csv`) | Clean (`clean_dataset.csv`) | Change |
|---|---:|---:|---:|
| Rows | ... | ... | ... |
| Duplicate rows | ... | ... | ... |
| Empty `baby_age_months` | ... | ... | ... |
| Empty `recommendation_text` | ... | ... | ... |
| Non-normalized labels | ... | ... | ... |
---
## 5) Current Project Numbers (Auto-filled snapshot)
Based on the latest files in this project:
| Metric | Raw (`dataset_fresh.csv`) | Clean (`clean_dataset.csv`) |
|---|---:|---:|
| Rows | 50 | 38 |
| Duplicate rows (full row) | 1 | 0 |
| Empty `baby_age_months` | 1 | 0 |
| Empty `recommendation_text` | 2 | 0 |
| Non-lowercase `label_class` | 2 | 0 |
Interpretation:
- Row count decreases because invalid/duplicate/unusable rows are filtered.
- Clean file has stricter consistency, which is safer for training.
---
## 6) Before/After Example (Use in Slide)
### Raw row example
- `label_class`: ` Acne_case `
- `baby_age_months`: `6 months`
- `symptom_text`: `acid reflux + sour taste + hoarse voice <br> at night`
- `review_status`: `APPROVED `
### Clean row result
- `label_class`: `acne_case`
- `baby_age_months`: `6`
- `symptom_text`: `acid reflux sour taste hoarse voice at night`
- `review_status`: `approved`
---
## 7) Important Safety Note for Professor
- The model should train/infer from `data/processed/clean_dataset.csv`.
- `data/labels/dataset_fresh.csv` is the raw source (can be messy for demonstration).
- Keeping raw and clean separated preserves reproducibility and prevents accidental model drift.
---
## 8) Q&A Ready Answers
### "Which code makes it clean?"
- `src/data_prep.py` (functions: `clean_text`, `normalize_sentence`, `parse_age_months`, and `run`).
### "How does it make it clean?"
- By validating schema, normalizing formats, filtering invalid rows, and deduplicating with deterministic rules.
### "Why does row count drop?"
- Invalid ages, unusable rows, and duplicates are intentionally removed.
### "Can I reproduce it?"
- Yes, by running one command (section 2) on the same raw input.
