# MedicareIAreIA AI Model (MVP)
This folder contains a complete starter AI project for **baby-care recommendations** (not chatbot).
## What Is Included
- Dataset schema and starter CSV (`data/labels/dataset.csv`)
- Pending source queue CSV (`data/labels/pending_source_entries.csv`)
- Annotation guide (`docs/annotation_guide.md`)
- Data cleaning and validation script (`src/data_prep.py`)
- Baseline training script (text classification) (`src/train_baseline.py`)
- Inference engine with safe recommendation templates (`src/infer.py`)
- FastAPI serving app (`src/api.py`)
- Demo runner (`src/demo_runner.py`)
- Smoke test (`tests/smoke_test.py`)
## Quick Start
### 1) Create venv and install
```powershell
cd "C:\Users\wassi\Desktop\MedicareIAreIA-AI-model"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```
### 2) Prepare data
```powershell
python -m src.merge_pending_entries
python -m src.data_prep --input data/labels/dataset.csv --output data/processed/clean_dataset.csv
```

If you are rebuilding from scratch, use the fresh seed file:

```powershell
python -m src.data_prep --input data/labels/dataset_fresh.csv --output data/processed/clean_dataset.csv
```

### Dataset columns (important)
`dataset.csv` and `pending_source_entries.csv` use the same schema, including parent-facing fields:

- `recommendation_text`: message parents can see in dashboard
- `warning_signs`: pipe-separated urgent warning signs
- `seek_help`: triage level (`self_care`, `gp`, `urgent_gp_111`, `emergency_999`)
- `source_ref`: source provenance for the row
### 3) Train baseline
```powershell
python -m src.train_baseline --data data/processed/clean_dataset.csv --artifacts artifacts
```

### 3-bis) Train image baseline (for image-only predictions)
```powershell
python -m src.build_image_dataset --images-root data/raw/images --out data/processed/clean_image_dataset.csv
python -m src.train_image_baseline --data data/processed/clean_image_dataset.csv --artifacts artifacts
```

The image dataset builder uses only these folders:
- `data/raw/images/Acne`
- `data/raw/images/Animal or Human Bite`
- `data/raw/images/Arm Injury`
- `data/raw/images/Athlete's Foot`

Class mapping used by the builder:
- `Acne` -> `acne_case`
- `Animal or Human Bite` -> `skin_rash`
- `Arm Injury` -> `uncertain_needs_doctor`
- `Athlete's Foot` -> `skin_rash`

If you want stricter rejection for non-trained images:
```powershell
python -m src.train_image_baseline --data data/processed/clean_image_dataset.csv --artifacts artifacts
python -m src.train_image_baseline --data data/processed/clean_image_dataset.csv --artifacts artifacts --threshold 0.90
```
### 4) Run demo inference
```powershell
python -m src.demo_runner
```
### 5) Run smoke test
```powershell
python -m tests.smoke_test
```

### 5-bis) Audit CSV quality (for demo/prof defense)
```powershell
python -m src.audit_dataset --data src/dataset_raw.csv --out artifacts/dataset_audit_report.json
```
### 6) Run API server
```powershell
python -m uvicorn src.api:app --reload --host 127.0.0.1 --port 8000
```
Test endpoint:
```powershell
curl http://localhost:8000/health
```
## API Contract (MVP)
### `POST /predict` (multipart/form-data)
Fields:
- `symptom_text` (string, optional)
- `baby_age_months` (int, required range: `1` to `12`)
- `concern_tag` (string, optional)
- `image` (file, optional)

Valid input modes:
- `text_only` (`symptom_text` only)
- `image_only` (`image` only)
- `both` (`symptom_text` + `image`)

If both text and image are missing, API returns `400`.

Response:
- `predicted_class`
- `confidence`
- `recommendations[]`
- `red_flags[]`
- `disclaimer`
- `input_mode`
## Notes
- Current MVP supports robust rule-based fallback and optional ML classifier if artifacts are present.
- Keep all outputs recommendation-focused; do not implement chatbot conversation flow.
- `/predict/initial` and `/predict/final` now support up to 3 images and fuse image+text evidence.
- Normal/non-symptomatic photos are rejected with a clear message instead of showing symptom QCM.
- Location QCM questions are skipped when location is already visible in image evidence (for example acne on face).
