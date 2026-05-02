import csv
import random
import re
from pathlib import Path

NUM_ROWS = 50000          # Quality over quantity – 50k diverse examples
OUTPUT_FILE = Path("dataset_raw.csv")
SEED = 42
random.seed(SEED)

# ------------------------------------------------------------------
# Realistic symptom templates per class (natural language)
# Each template has placeholders for concrete details
# ------------------------------------------------------------------
TEMPLATES = {
    "skin_rash": [
        "My baby has {location} that is {appearance}. It started {time_ago}.",
        "Red {appearance} on {location}, {itchy} and seems {severity}.",
        "I noticed a {appearance} rash on the {location} – it's {itchy} and {spreading}."
    ],
    "feeding_issue": [
        "Baby refuses to drink milk for {duration}. Last feed was only {amount} ml.",
        "After feeding, baby {vomits_or_spits} and cries. {hydration} wet diapers today.",
        "Poor weight gain – only gained {weight_gain} in last month. Feeding seems {difficulty}."
    ],
    "respiratory_signs": [
        "Cough sounds like {cough_type}. Breathing rate is {rate} and {extra_effort}.",
        "Wheezing when {trigger}. Chest {retractions} and baby looks {color} around lips.",
        "Runny nose with fever, but the cough is {cough_type} and worse at night."
    ],
    "fever_related": [
        "Temperature {temp}°C for {duration}. Baby is {behavior} and {feeding_status}.",
        "High fever started {time_ago}. {other_symptoms} No improvement with paracetamol.",
        "Fever with {symptom2}. Very {behavior} – difficult to wake."
    ],
    "abdominal_pain": [
        "Crying and pulling legs to chest. Belly feels {abdomen_feel}. {stool_info}",
        "Constipation for {constipation_days} days. Strains and cries when pooping.",
        "Blood in stool – {blood_color}. Baby is {behavior} and vomited {vomit_times} times."
    ],
    "reflux_case": [
        "Spits up after every feed, {volume}. Arching back and crying. Weight gain is {weight_status}.",
        "Frequent hiccups and wet burps. Coughs when lying down. Seems {irritability}."
    ],
    "acid_reflux_case": [
        "Sour taste in mouth, {hoarse}. Painful swallowing – refuses to eat. Worse when lying down."
    ],
    "measles_case": [
        "High fever with cough and red eyes. Then rash appeared {rash_location}. {mouth_spots}",
        "Child not vaccinated for MMR. Now has {symptoms_list}. Very irritable and not drinking."
    ],
    "acne_case": [
        "Tiny {pimple_type} on {location}. No fever, baby seems happy. Just wondering if normal.",
        "Whiteheads on cheeks and chin. Spreading to {area}. No other symptoms."
    ],
    "anal_pain_case": [
        "Pain when pooping – screams. Stool is {stool_consistency}. {blood_on_paper}",
        "Holds back bowel movements for {holding_days} days. Cries when trying."
    ],
    "uncertain_needs_doctor": [
        "Very sleepy and floppy. Not waking for feeds. {other_warning}",
        "High pitched cry and pale skin. Shivering but no fever. Parent very worried."
    ],
    "normal_observation": [
        "Just a routine checkup. Baby is {mood} and feeding well. No concerns.",
        "Mild sniffles but playful – no fever. Just want reassurance."
    ]
}

# ------------------------------------------------------------------
# Realistic options for placeholders
# ------------------------------------------------------------------
OPTIONS = {
    "location": ["cheeks", "neck", "belly", "back", "arms", "legs", "diaper area", "face", "behind knees"],
    "appearance": ["raised bumps", "flat red spots", "dry scaly patches", "blisters", "hives", "pustules"],
    "itchy": ["very itchy", "mildly itchy", "not itchy at all"],
    "severity": ["getting worse", "staying the same", "improving slightly"],
    "spreading": ["spreading fast", "spreading slowly", "not spreading"],
    "duration": ["2 hours", "6 hours", "12 hours", "24 hours", "2 days", "3 days", "1 week"],
    "amount": ["30 ml", "60 ml", "90 ml", "120 ml", "150 ml", "200 ml"],
    "vomits_or_spits": ["spits up large amount", "vomits forcefully", "gags and vomits small amount"],
    "hydration": ["fewer than 4", "only 2", "normal number of"],
    "weight_gain": ["50 grams", "100 grams", "150 grams", "200 grams"],
    "difficulty": ["difficult – pulls away", "normal but refuses after few sucks", "very hard – cries at sight of bottle"],
    "cough_type": ["barking like a seal", "wet with phlegm", "dry hacking", "croupy"],
    "rate": ["fast (over 60/min)", "normal (40-60/min)", "very fast (>80/min)"],
    "extra_effort": ["nostrils flaring", "chest pulling in", "grunting with each breath"],
    "color": ["blueish", "pale", "normal pink"],
    "trigger": ["crying", "after feeding", "during sleep"],
    "retractions": ["slight chest retractions", "severe retractions", "no retractions"],
    "temp": ["38.5", "39.0", "39.5", "40.0", "40.5"],
    "behavior": ["sleepy", "irritable", "lethargic", "fussy but consolable"],
    "feeding_status": ["refusing all feeds", "drinking less than half", "eating normally"],
    "other_symptoms": ["No other symptoms", "Runny nose", "Cough", "Diarrhea", "Rash"],
    "time_ago": ["last night", "yesterday morning", "two days ago", "this afternoon"],
    "symptom2": ["diarrhea", "vomiting", "ear pain", "stiff neck"],
    "abdomen_feel": ["hard and bloated", "soft but tender", "very hard"],
    "stool_info": ["No stool for 2 days", "Stool is hard pebbles", "Diarrhea 5 times today"],
    "constipation_days": ["2", "3", "4", "5", "7"],
    "blood_color": ["bright red", "dark red", "maroon", "black tarry"],
    "vomit_times": ["once", "twice", "three times", "many times"],
    "volume": ["small amounts", "large amounts", "projectile"],
    "weight_status": "poor|normal|excellent",
    "irritability": "very irritable|moderately fussy|comfortable between feeds",
    "hoarse": "hoarse voice|normal voice",
    "rash_location": "on face and neck|on chest and back|all over body",
    "mouth_spots": "White spots inside mouth|No spots inside mouth",
    "symptoms_list": "cough, runny nose, red eyes|fever, rash, conjunctivitis",
    "pimple_type": "red bumps|whiteheads|blackheads|pus-filled spots",
    "area": "chest|back|shoulders",
    "stool_consistency": "hard like pebbles|very dry|soft but painful",
    "blood_on_paper": "Bright red blood on toilet paper|No blood seen",
    "holding_days": "2|3|4|5",
    "other_warning": "Has a stiff neck|Vomiting green liquid|Not responding to voice",
    "mood": "happy and active|calm|sleeping well"
}

def fill_template(template, label):
    """Replace placeholders in template with random realistic values."""
    # find all {xxx} placeholders
    result = template
    for match in re.findall(r"\{([^}]+)\}", template):
        options = OPTIONS.get(match, [])
        if not options:
            continue
        if isinstance(options, list):
            val = random.choice(options)
        else:
            # special: use label-specific logic (simplified)
            val = random.choice(options.split("|"))
        result = result.replace("{" + match + "}", val)
    return result

def generate_symptom_text(label):
    templates = TEMPLATES[label]
    base = random.choice(templates)
    return fill_template(base, label)

# ------------------------------------------------------------------
# Main generation loop with label distribution that matches real world
# ------------------------------------------------------------------
# Balanced distribution (except uncertain and normal are less frequent)
LABEL_WEIGHTS = {
    "skin_rash": 0.12,
    "feeding_issue": 0.12,
    "respiratory_signs": 0.12,
    "fever_related": 0.12,
    "abdominal_pain": 0.12,
    "reflux_case": 0.08,
    "acid_reflux_case": 0.06,
    "measles_case": 0.06,
    "acne_case": 0.06,
    "anal_pain_case": 0.06,
    "uncertain_needs_doctor": 0.04,
    "normal_observation": 0.04
}
labels = list(LABEL_WEIGHTS.keys())
weights = [LABEL_WEIGHTS[l] for l in labels]

rows = []
for i in range(1, NUM_ROWS + 1):
    true_label = random.choices(labels, weights=weights)[0]
    symptom_text = generate_symptom_text(true_label)
    
    # Add occasional noise (punctuation, typos)
    if random.random() < 0.1:
        symptom_text = symptom_text.replace("baby", "babby")
    if random.random() < 0.05:
        symptom_text = symptom_text.upper()
    
    # 90% correct label, 10% mislabeled to simulate noise
    if random.random() < 0.1:
        other = [l for l in labels if l != true_label]
        label = random.choice(other)
    else:
        label = true_label
    
    age = str(random.randint(1, 12))
    severity = random.choice(["normal", "watch", "urgent"])
    seek_help = "yes" if severity == "urgent" else "no"
    # Simplified recommendation text (will be fetched from template later)
    rec_text = f"Recommendation for {label}"
    rows.append({
        "sample_id": f"raw_{i}",
        "image_file": "",
        "symptom_text": symptom_text,
        "baby_age_months": age,
        "label_class": label,
        "severity": severity,
        "recommendation_template_id": f"tmpl_{label}",
        "recommendation_text": rec_text,
        "warning_signs": "Seek immediate care if baby has trouble breathing, becomes lethargic, or refuses all feeds.",
        "seek_help": seek_help,
        "source_ref": "simulated",
        "annotator": "system",
        "review_status": "approved"
    })

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(f"Generated {len(rows)} rows with rich realistic text.")