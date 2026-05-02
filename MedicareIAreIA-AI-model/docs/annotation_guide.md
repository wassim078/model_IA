# Annotation Guide (Baby-Care Recommendations)
## Objective
Label symptom cases to support a recommendation model (not diagnosis chatbot).
## Labels
1. `skin_rash`
2. `feeding_issue`
3. `respiratory_signs`
4. `fever_related`
5. `normal_observation`
6. `uncertain_needs_doctor`
7. `abdominal_pain`
8. `measles_case`
9. `reflux_case`
10. `acid_reflux_case`
11. `anal_pain_case`
12. `anger_case`
13. `acne_case`

## Dataset Columns (Required)
- `sample_id`: unique row id
- `image_file`: optional image filename
- `symptom_text`: cleaned symptom description used by model
- `baby_age_months`: age in months
- `label_class`: target class for recommendation
- `severity`: `low` | `medium` | `high`
- `recommendation_template_id`: internal tracking id
- `recommendation_text`: parent-facing recommendation shown in dashboard
- `warning_signs`: pipe-separated red flags for escalation
- `seek_help`: one of `self_care`, `gp`, `urgent_gp_111`, `emergency_999`
- `source_ref`: source + section reference
- `annotator`: who created the row
- `review_status`: `pending`, `approved`, `rejected`
## Severity
- `low`: mild, stable symptoms
- `medium`: noticeable issue, requires close monitoring
- `high`: urgent warning signs
## Red Flag Rules
Mark high risk when text includes any of:
- trouble breathing, chest retractions, blue lips
- persistent high fever
- repeated vomiting + lethargy
- dehydration signs (very low urine, dry mouth, no tears)
## Labeling Rules
- If symptoms are unclear or conflicting, use `uncertain_needs_doctor`.
- If only wellness observation and no warning signs, use `normal_observation`.
- If rash is dominant symptom, use `skin_rash` even with minor secondary text.
- If cough/breathing dominates, use `respiratory_signs`.
## Quality Control
- At least 20% samples double-reviewed.
- Keep `review_status` updated (`pending`, `approved`, `rejected`).

## Template ID Convention
- `recommendation_template_id` is an internal key for tracking example groups.
- Use readable IDs in the form `<label>_<severity>_<index>`.
- Examples: `abdominal_pain_high_1`, `measles_case_medium_2`.
- Avoid short opaque IDs like `abd_1` in future rows.


## Abdominal Pain Label Rules
- Use `abdominal_pain` when tummy pain is the dominant symptom.
- Assign `high` severity for red flags: blood in stool/urine, severe persistent pain, swollen tummy, drowsy/floppy child, vomiting blood, dehydration signs, or testicular pain in boys.
- Assign `medium` severity when pain persists and needs urgent GP/111 but no immediate life-threatening signs.
- Assign `low` severity when symptoms are mild and improve with self-care.

## Measles Label Rules
- Use `measles_case` only when measles is diagnosed or the symptom pattern is clearly measles-like (fever + cough/coryza/conjunctivitis + spreading rash).
- Assign `high` severity when breathing difficulty, seizures, confusion, poor responsiveness, persistent dehydration, or extreme temperature concerns are present.
- Assign `medium` severity for stable measles symptoms requiring close monitoring and routine medical follow-up.

## Reflux Label Rules
- Use `reflux_case` when feeding-related symptoms match reflux patterns (bringing up milk after feeds, gulping, unsettled feeding, hiccups/cough during feeds).
- Assign `low` severity when baby is otherwise happy, healthy, and gaining weight.
- Assign `medium` severity when symptoms persist or interfere with feeding/settling and need routine GP review.
- Assign `high` severity with red flags: green/yellow vomit, blood in vomit/stool, projectile vomiting, dehydration, or poor weight gain.

## Heartburn / Acid Reflux Label Rules
- Use `acid_reflux_case` for heartburn/GORD-like symptoms (burning chest pain, sour taste, reflux worse after meals/lying down, recurrent regurgitation).
- Assign `low` severity for occasional symptoms improved by lifestyle changes and no danger signs.
- Assign `medium` severity for frequent symptoms requiring pharmacist or GP review.
- Assign `high` severity for warning patterns: food getting stuck, frequent vomiting, unexplained weight loss, or worsening symptoms despite treatment.

## Anal Pain Label Rules
- Use `anal_pain_case` for bottom/anus pain patterns linked to constipation, piles, fissures, or suspected local infection.
- Assign `low` severity for mild symptoms improved by stool-softening and local self-care.
- Assign `medium` severity when pain persists for several days or includes minor bleeding that needs GP review.
- Assign `high` severity for severe pain with fever/chills, black or dark red stool, non-stop bleeding, large clots, or rapidly worsening symptoms.

## Anger Support Label Rules
- Use `anger_case` when symptoms describe problematic anger affecting emotions, body signals, behavior, or relationships.
- Assign `low` severity for early signs manageable with self-help coping and no immediate safety concerns.
- Assign `medium` severity when anger repeatedly affects daily life and requires GP referral or structured support.
- Assign `high` severity for violent escalation, self-harm indicators, or immediate danger to self or others.

## Acne Label Rules
- Use `acne_case` for pimples/blackheads and blocked pore patterns.
- Assign `low` severity for mild acne without fever or spreading redness.
- Assign `medium` severity for tender large lumps, pus-draining lesions, or no improvement after 2 months of treatment.
- Assign `high` severity for spreading red area with fever, facial swelling after treatment, or child appearing very unwell.

