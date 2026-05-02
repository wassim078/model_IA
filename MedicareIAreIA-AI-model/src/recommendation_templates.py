from pathlib import Path

from typing import Dict, List

DISCLAIMER = (
    "This output provides educational recommendations and does not replace a pediatric consultation."
)

SUMMARY_BY_CLASS: Dict[str, str] = {
    "skin_rash": "Findings look most consistent with a skin irritation/rash pattern.",
    "feeding_issue": "Symptoms suggest a feeding tolerance issue that needs close hydration monitoring.",
    "respiratory_signs": "Current pattern indicates possible respiratory discomfort and needs careful observation.",
    "fever_related": "This looks like a fever-related presentation and should be followed with temperature tracking.",
    "normal_observation": "No strong symptom pattern is detected from the provided input.",
    "uncertain_needs_doctor": "The current input is not specific enough for a reliable condition label.",
    "abdominal_pain": "Symptoms align with an abdominal pain presentation.",
    "measles_case": "Input includes signals compatible with a measles-like pattern.",
    "reflux_case": "Pattern is compatible with infant reflux-type symptoms.",
    "acid_reflux_case": "Pattern is compatible with acid reflux/heartburn-type symptoms.",
    "anal_pain_case": "Symptoms align with an anal/rectal pain pattern.",
    "acne_case": "Input is most compatible with an acne-like skin concern.",
    "anger_case": "Signals suggest emotional/behavioral stress indicators.",
}

TEMPLATES: Dict[str, List[Dict[str, str]]] = {
    "skin_rash": [
        {"title": "Gentle skin care", "detail": "Keep affected skin clean and dry, and avoid fragranced products.", "level": "watch"},
        {"title": "Monitor spread", "detail": "Track if redness spreads or develops blisters.", "level": "watch"},
    ],
    "feeding_issue": [
        {"title": "Smaller frequent feeds", "detail": "Offer small frequent feeds and monitor tolerance.", "level": "normal"},
        {"title": "Hydration check", "detail": "Track wet diapers and signs of dehydration.", "level": "watch"},
    ],
    "respiratory_signs": [
        {"title": "Breathing observation", "detail": "Watch breathing rate, effort, and chest movement closely.", "level": "urgent"},
        {"title": "Positioning", "detail": "Keep baby upright after feeds when possible.", "level": "watch"},
    ],
    "fever_related": [
        {"title": "Temperature log", "detail": "Measure and log temperature at regular intervals.", "level": "watch"},
        {"title": "Comfort care", "detail": "Keep baby hydrated and avoid overheating.", "level": "watch"},
    ],
    "normal_observation": [
        {"title": "Continue routine care", "detail": "Maintain normal feeding, sleep, and hygiene routine.", "level": "normal"},
    ],
    "uncertain_needs_doctor": [
        {"title": "Seek pediatric review", "detail": "Symptoms are not specific enough; clinical review is recommended.", "level": "watch"},
    ],
    "abdominal_pain": [
        {"title": "Hydration and comfort", "detail": "Offer fluids and maintain a light normal diet if tolerated.", "level": "watch"},
        {"title": "Pain monitoring", "detail": "Track pain duration and intensity. Escalate if persistent or worsening.", "level": "watch"},
        {"title": "Urgent review triggers", "detail": "Seek urgent care if blood in stool/urine, swollen tummy, or severe pain occurs.", "level": "urgent"},
    ],
    "measles_case": [
        {"title": "Isolation period", "detail": "Keep child at home for 4 full days after rash onset to reduce spread.", "level": "watch"},
        {"title": "Hydration and fever comfort", "detail": "Encourage fluids and use age-appropriate comfort care if child is distressed.", "level": "watch"},
        {"title": "Escalation signs", "detail": "Seek urgent care for breathing difficulty, seizures, confusion, or marked dehydration.", "level": "urgent"},
    ],
    "reflux_case": [
        {"title": "Feeding position", "detail": "Hold baby upright during feeds and keep upright after feeding when possible.", "level": "watch"},
        {"title": "Burping routine", "detail": "Burp baby regularly during feeds and avoid overfeeding in one sitting.", "level": "watch"},
        {"title": "Escalate if red flags", "detail": "Seek urgent review for green/yellow vomit, blood, projectile vomiting, dehydration, or poor weight gain.", "level": "urgent"},
    ],
    "acid_reflux_case": [
        {"title": "Meal timing", "detail": "Use smaller frequent meals and avoid eating within 3 to 4 hours before bedtime.", "level": "watch"},
        {"title": "Trigger control", "detail": "Reduce trigger foods and drinks such as spicy/fatty meals, caffeine, and excess soda.", "level": "watch"},
        {"title": "Clinical follow-up", "detail": "Seek GP or NHS 111 advice if symptoms persist most days, worsen, or include swallowing difficulty.", "level": "urgent"},
    ],
    "anal_pain_case": [
        {"title": "Stool softening", "detail": "Increase fluids and fiber intake to reduce straining and pain during bowel movements.", "level": "watch"},
        {"title": "Local comfort care", "detail": "Use warm baths, gentle wiping, and avoid scratching or fragranced products near the area.", "level": "watch"},
        {"title": "Escalate bleeding and fever", "detail": "Seek urgent care for severe pain with fever, black or dark red stool, or significant bleeding.", "level": "urgent"},
    ],
    "acne_case": [
        {"title": "Gentle skin routine", "detail": "Clean skin gently twice daily and avoid squeezing or picking lesions.", "level": "watch"},
        {"title": "Treatment monitoring", "detail": "Track response to benzoyl peroxide and stop if major irritation or swelling develops.", "level": "watch"},
        {"title": "Escalate infection signs", "detail": "Seek urgent care for spreading redness with fever, large painful lumps, or pus drainage.", "level": "urgent"},
    ],
    "anger_case": [
        {"title": "Early de-escalation", "detail": "Recognize early anger signs and pause with slow breathing or counting before reacting.", "level": "watch"},
        {"title": "Healthy coping", "detail": "Use exercise, supportive conversation, and CBT-style reframing instead of alcohol or substances.", "level": "watch"},
        {"title": "Professional support", "detail": "Seek GP or NHS 111 support if anger is affecting daily life, involves aggression, or includes self-harm risk.", "level": "urgent"},
    ],
}
RED_FLAGS: Dict[str, List[str]] = {
    "skin_rash": ["Rapidly spreading rash", "Blisters, swelling, or bleeding rash"],
    "feeding_issue": ["No urine for many hours", "Repeated vomiting with lethargy"],
    "respiratory_signs": ["Fast breathing", "Chest retractions", "Blue lips or face"],
    "fever_related": ["Persistent high fever", "Unresponsiveness", "Seizure-like activity"],
    "normal_observation": ["Any sudden worsening of baby condition"],
    "uncertain_needs_doctor": ["Any symptom escalation or parental concern"],
    "abdominal_pain": [
        "Severe pain despite pain relief",
        "Pale/floppy or difficult to wake",
        "Vomiting blood",
        "Blood in stool or urine",
        "Swollen tummy",
        "Major urination changes",
        "Testicular pain in boys"
    ],
    "measles_case": [
        "Difficulty breathing or long pauses in breathing",
        "Pale, blue, mottled, or unusually cold skin",
        "Very sleepy, confused, or difficult to wake",
        "Seizure activity",
        "No urine/wet nappy for 12 hours or more",
        "Persistent high fever or worsening condition"
    ],
    "reflux_case": [
        "Green or yellow vomit",
        "Blood in vomit or stool",
        "Projectile vomiting",
        "Swollen or tender tummy",
        "Cannot keep fluids down",
        "Poor weight gain or weight loss",
        "Persistent distress or feeding refusal"
    ],
    "acid_reflux_case": [
        "Food getting stuck in throat",
        "Frequent vomiting",
        "Unexplained weight loss",
        "Heartburn most days",
        "Worsening symptoms despite treatment",
        "Persistent painful swallowing"
    ],
    "anal_pain_case": [
        "Severe anal pain with fever or chills",
        "Black or dark red stool",
        "Bleeding that does not stop",
        "Large blood clots from bottom",
        "Rapidly worsening pain with pus discharge"
    ],
    "acne_case": [
        "Spreading redness with fever",
        "Very large spreading red streak",
        "Child looks very unwell",
        "Large painful tender lumps",
        "Yellow draining lesion that keeps enlarging",
        "Facial swelling after treatment"
    ],
    "anger_case": [
        "Self-harming behavior or thoughts",
        "Out-of-control aggression",
        "Immediate risk to self or others",
        "Violent behavior escalating quickly",
        "Unable to de-escalate despite coping steps"
    ],
}
