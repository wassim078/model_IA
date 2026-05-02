# Baby Disease Model Dataset

This folder contains the rule-based dataset used by `BabyDiseaseModelService`.

## File
- `baby_disease_dataset.psv`

## Format
Each line is pipe-delimited (`|`) with exactly 7 columns:

`disease|min_age_months|max_age_months|symptoms|risk_factors|precautions|medicines`

- `symptoms`, `risk_factors`, `precautions`, and `medicines` are semicolon-delimited lists (`;`).
- Model token matching is text-based; keep terms simple, lowercase-friendly, and clinically relevant.
- Current model supports children from `0` to `24` months.
- You can override the dataset path with:
  - `baby.disease.dataset.path=classpath:ml/baby_disease_dataset.psv`

## Quality Rules Used
- Keep age ranges realistic and infant-focused.
- Keep one row clinically coherent (no mixed unrelated diseases in one row).
- Put only signs/symptoms in `symptoms`, only exposure/background in `risk_factors`.
- Write `precautions` as clear caregiver actions.
- Keep `medicines` generic and safe (for display only, not dosing instructions).
- Avoid duplicate disease rows unless age bands are intentionally different.
