import json
from pathlib import Path
from io import BytesIO
from typing import Optional, List, Dict, Tuple
from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from PIL import Image
from copy import deepcopy
import re
from src.infer import RecommenderEngine, to_dict, apply_qcm_modifications, PredictionResult
from src.recommendation_templates import DISCLAIMER

# ================== KEYWORD CONSTANTS (unchanged) ==================
PEDIATRIC_KEYWORDS = {
    # ... (keep your existing keyword set exactly as it is)
    "baby", "infant", "newborn", "toddler", "child", "months", "month", "week", "day", "year",
    "fever", "temperature", "hot", "cold", "chills", "sweating", "warm",
    "rash", "red", "spots", "bumps", "hives", "blister", "scaly", "dry", "itchy", "itching", "redness",
    "whiteheads", "blackheads", "pimples", "acne", "pus", "pimple", "scaly", "patches", "cheeks", "chin", "face",
    "cough", "coughing", "barking", "seal", "wheeze", "wheezing", "breathing", "breath", "respiratory",
    "fast breathing", "chest", "nostril", "flaring", "retractions", "grunting", "blue lips", "blueish",
    "vomit", "vomiting", "reflux", "spit", "spitting", "spit up", "milk", "feeding", "feed", "feeds",
    "eat", "eating", "refuse", "refuses", "refusing", "gag", "gagging", "appetite", "hungry",
    "diarrhea", "diarrhoea", "constipation", "stool", "poop", "pooping", "blood in stool", "dark red",
    "pain", "tummy", "abdominal", "belly", "stomach", "cramps", "cramping", "gas",
    "sleep", "sleepy", "lethargic", "tired", "irritable", "fussy", "crying", "high pitched", "pitched", "cry", "strange",
    "difficult to wake", "waking", "pale", "floppy", "unusual fussiness", "won't", "stop",
    "sour", "taste", "hoarse", "voice", "heartburn", "acid", "reflux", "hiccup", "hiccups",
    "pebble", "pebbles", "rabbit", "droppings", "hard stool", "holds back", "bottom", "anus",
    "checkup", "healthy", "normal", "happy", "active", "well",
    "bab", "not", "won", "cant", "will", "for", "while", "has", "with", "and", "the", "a", "is", "feeds"
}

LOCATION_KEYWORDS = [
    "cheeks", "neck", "face", "arms", "legs", "belly", "back", "diaper", "chest", "chin", "forehead", "all over",
]

ACNE_LOCATION_KEYWORDS = [
    "face", "cheek", "chin", "forehead", "chest", "back", "body", "arm", "leg",
]


def filter_questions_by_text(
    questions: List[dict],
    text: str,
    predicted_class: str,
    image_locations: Optional[List[str]] = None,
) -> List[dict]:
    """
    Remove or trim questions whose answers are already present in the user's text.
    Returns a new list of questions.
    """
    text_lower = (text or "").lower()
    location_evidence = {loc.lower() for loc in (image_locations or []) if isinstance(loc, str) and loc.strip()}
    filtered = []
    
    for q in questions:
        q_id = q["id"]
        options = q["options"]
        multi = q.get("multi", False)
        
        # ----- SKIN RASH -----
        if predicted_class == "skin_rash" and q_id == "sr_q1":
            if any(kw in text_lower for kw in LOCATION_KEYWORDS) or bool(location_evidence):
                continue  # skip location question
            filtered.append(q)

        elif predicted_class == "acne_case" and q_id == "acn_q1":
            # If image already localizes acne (often face), skip redundant location question.
            if any(kw in text_lower for kw in ACNE_LOCATION_KEYWORDS) or bool(location_evidence):
                continue
            filtered.append(q)

        elif predicted_class == "skin_rash" and q_id == "sr_q2":
            # Remove already‑mentioned feature options
            feature_map = {
                "Itching": ["itchy", "itching"],
                "Blisters": ["blisters", "blister"],
                "Redness spreading": ["spreading", "spreads", "getting bigger", "expanding"],
                "Oozing": ["oozing", "weeping", "pus"],
                "None": ["none", "no other"]
            }
            new_options = []
            for opt in options:
                # If this option is mentioned in text, skip adding it
                if any(kw in text_lower for kw in feature_map.get(opt, [opt.lower()])):
                    continue
                new_options.append(opt)
            if new_options:
                new_q = deepcopy(q)
                new_q["options"] = new_options
                filtered.append(new_q)
            # else entire question can be omitted
        
        # ----- FEEDING ISSUE -----
        elif predicted_class == "feeding_issue" and q_id == "fi_q1":
            # Duration already mentioned?
            duration_pattern = r'\d+\s*(hours?|hrs?|days?)'
            if re.search(duration_pattern, text_lower):
                continue
            filtered.append(q)
        
        # ----- FEVER RELATED -----
        elif predicted_class == "fever_related" and q_id == "fr_q1":
            # Temperature already mentioned?
            temp_pattern = r'\d{2,3}\.?\d*\s*°?c?'
            if re.search(temp_pattern, text_lower):
                continue
            filtered.append(q)
        
        elif predicted_class == "fever_related" and q_id == "fr_q2":
            # Fever duration already mentioned?
            if re.search(r'\d+\s*(hours?|days?)', text_lower):
                continue
            filtered.append(q)
        
        # ----- RESPIRATORY SIGNS -----
        elif predicted_class == "respiratory_signs" and q_id == "rs_q1":
            # Breathing rate already described?
            rate_keywords = ["fast breathing", "breathing faster", "rapid breathing", "slow breathing"]
            if any(kw in text_lower for kw in rate_keywords):
                continue
            filtered.append(q)
        
        # For all other questions, keep them unchanged
        else:
            filtered.append(q)
    
    return filtered
def looks_like_gibberish(text: str) -> bool:
    words = text.split()
    if len(words) < 2:
        return True
    known = sum(1 for w in words if w in PEDIATRIC_KEYWORDS)
    return known / len(words) < 0.2

def _normalize_text(value: str) -> str:
    return " ".join((value or "").strip().lower().split())

def _is_relevant_symptom_text(value: str) -> bool:
    text = _normalize_text(value)
    if len(text) < 3:
        return False
    if _is_gibberish(text):
        return False
    tokens = [t.strip(".,;:!?()[]{}\"'") for t in text.split()]
    hit_count = sum(1 for t in tokens if t in PEDIATRIC_KEYWORDS)
    return hit_count >= 1

def _is_gibberish(text: str) -> bool:
    words = text.split()
    if len(words) <= 4:
        return False
    known = sum(1 for w in words if w in PEDIATRIC_KEYWORDS)
    return known / len(words) < 0.10

# ================== IMAGE ANALYSIS (single) ==================
def _analyze_image(image_bytes: bytes) -> dict:
    try:
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
    except Exception:
        return {"relevant": False, "error": "Could not read image file."}

    w, h = img.size
    if w < 96 or h < 96:
        return {"relevant": False, "error": "Image too small. Upload a clearer close‑up."}

    img = img.resize((256, 256))
    arr = np.array(img, dtype=np.float32)
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    # Skin mask
    skin_mask = (
        (r > 85) & (g > 30) & (b > 20) &
        ((np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)) > 20) &
        (np.abs(r - g) > 12) & (r > g) & (r > b) &
        (r - g > 15) & (r - b > 15)
    )
    skin_ratio = float(np.mean(skin_mask))

    # Edge density – compute early because it may be used later
    gx = np.abs(r[:, 1:] - r[:, :-1])
    gy = np.abs(r[1:, :] - r[:-1, :])
    edge_map = np.zeros_like(r, dtype=bool)
    edge_map[:, 1:] |= (gx > 35)
    edge_map[1:, :] |= (gy > 35)
    edge_density = float(np.mean(edge_map))

    # Redness – stricter version (no OR condition)
    max_rgb = np.maximum(np.maximum(r, g), b)
    min_rgb = np.minimum(np.minimum(r, g), b)
    sat = np.where(max_rgb > 0, (max_rgb - min_rgb) / max_rgb, 0.0)
    red_mask = (r > 130) & ((r - g) > 40) & ((r - b) > 40) & (sat > 0.35)
    red_ratio = float(np.mean(red_mask))

    # Green/blue rejection
    green_mask = (g > r * 1.2) & (g > b * 1.2) & (g > 80)
    green_ratio = float(np.mean(green_mask))
    blue_mask = (b > r * 1.2) & (b > g * 1.2) & (b > 100)
    blue_ratio = float(np.mean(blue_mask))

    # Reject irrelevant
    if green_ratio > 0.15 and skin_ratio < 0.10:
        return {"relevant": False, "error": "Image seems to be a landscape or object. Please upload a close photo of baby skin."}
    if blue_ratio > 0.20 and skin_ratio < 0.10:
        return {"relevant": False, "error": "Image seems unrelated to baby symptoms. Upload a close‑up of the affected area."}
    if skin_ratio < 0.06:
        return {"relevant": False, "error": "No skin detected. Upload a close‑up of the affected area."}
    if edge_density < 0.02 and skin_ratio < 0.12:
        return {"relevant": False, "error": "Image not clear enough. Use a well‑lit close‑up."}
    if red_ratio < 0.002 and skin_ratio < 0.10:
        return {"relevant": False, "error": "No clear symptom visible. Please upload a photo of a rash, acne, or affected area."}

    return {
        "relevant": True,
        "error": "",
        "skin_ratio": skin_ratio,
        "red_ratio": red_ratio,
        "edge_density": edge_density,
        "green_ratio": green_ratio,
        "blue_ratio": blue_ratio,
        "location": "",
        "location_confidence": 0.0,
    }

def _classify_image_only(metrics: dict) -> tuple[str, float]:
    if not metrics["relevant"]:
        return "uncertain_needs_doctor", 0.40
    sr = metrics["skin_ratio"]
    rr = metrics["red_ratio"]
    ed = metrics["edge_density"]

    print(f"[CLASSIFY] sr={sr:.4f}, rr={rr:.4f}, ed={ed:.4f}")

    # Acne: moderate redness + high edge density (many small spots)
    if sr > 0.10 and 0.012 <= rr < 0.050 and ed > 0.07:
        return "acne_case", 0.78

    # Rash: strong, diffuse redness (needs to be very red)
    if rr >= 0.050 and sr > 0.10:
        return "skin_rash", 0.82

    # Normal – very low redness
    if sr > 0.18 and rr < 0.018:
        return "normal_observation", 0.85
    if sr > 0.12 and rr < 0.022:
        return "normal_observation", 0.70

    # Uncertain – covers mild flush, blurry, or non‑symptom
    return "uncertain_needs_doctor", 0.55


# ================== MULTI-IMAGE ANALYSIS ==================
def analyse_multiple_images(images_bytes: List[bytes]) -> Tuple[str, float, List[str], List[str]]:
    vote_scores: Dict[str, float] = {}
    hint_texts: List[str] = []
    location_votes: Dict[str, float] = {}
    for img_bytes in images_bytes:
        metrics = _analyze_image(img_bytes)
        if not metrics["relevant"]:
            continue
        pred_class, pred_confidence = _classify_image_only(metrics)
        vote_scores[pred_class] = vote_scores.get(pred_class, 0.0) + float(pred_confidence)

        location = str(metrics.get("location") or "").strip().lower()
        if location:
            loc_conf = float(metrics.get("location_confidence") or 0.0)
            location_votes[location] = location_votes.get(location, 0.0) + max(0.1, loc_conf)

        if pred_class == "skin_rash":
            hint_texts.append("baby has red rash on skin")
        elif pred_class == "acne_case":
            if location == "face":
                hint_texts.append("baby has acne spots on face")
            else:
                hint_texts.append("baby has acne spots on skin")
        elif pred_class == "normal_observation":
            hint_texts.append("baby skin appears normal")
        else:
            hint_texts.append("baby shows unclear symptom")

    if not vote_scores:
        return "uncertain_needs_doctor", 0.40, [], []

    predicted_class = max(vote_scores.items(), key=lambda item: item[1])[0]
    total_score = float(sum(vote_scores.values()))
    confidence = float(vote_scores[predicted_class] / max(total_score, 1e-6))

    sorted_locations = [k for k, _ in sorted(location_votes.items(), key=lambda item: item[1], reverse=True)]
    return predicted_class, max(0.40, confidence), hint_texts, sorted_locations

# ================== FASTAPI APP ==================
app = FastAPI(title="MedicareIAreIA Baby Recommendation API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = RecommenderEngine(model_path=Path("artifacts/text_classifier.joblib"))

QUESTIONS_FILE = Path("questions.json")
if QUESTIONS_FILE.exists():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        QUESTION_MAP = json.load(f)
else:
    QUESTION_MAP = {}
    print("Warning: questions.json not found, QCM will be disabled")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.options("/predict")
async def predict_options() -> Response:
    return Response(status_code=204)

# ---------- Original /predict (keep as is, but fix missing hint function) ----------
def _image_relevance_and_hint(image_bytes: bytes) -> tuple[bool, str, str]:
    # Simple wrapper to keep compatibility with existing /predict code
    metrics = _analyze_image(image_bytes)
    if not metrics["relevant"]:
        return False, metrics.get("error", "Invalid image"), ""
    # Generate a simple hint
    hint = "baby has visible skin symptom" if metrics["red_ratio"] > 0.02 else "baby skin appears normal"
    return True, "", hint


async def _collect_valid_images(images: List[UploadFile], *, reject_irrelevant: bool) -> List[bytes]:
    if len(images) > 3:
        raise HTTPException(status_code=400, detail="Upload up to 3 images only.")

    images_bytes: List[bytes] = []
    for img in images:
        if img is None:
            continue
        if img.content_type and not img.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Uploaded files must be images.")

        img_bytes = await img.read()
        if not img_bytes:
            if reject_irrelevant:
                raise HTTPException(status_code=400, detail="Empty image file was uploaded.")
            continue
        images_bytes.append(img_bytes)

    return images_bytes


def _predict_images_with_model(images_bytes: List[bytes]) -> Tuple[str, float, List[str], List[str]]:
    if not images_bytes:
        return "uncertain_needs_doctor", 0.40, [], []

    if not engine.has_image_model() or engine.image_model is None:
        raise HTTPException(
            status_code=503,
            detail="Image model is not available. Train artifacts/image_classifier.joblib first.",
        )

    vote_scores: Dict[str, float] = {}
    hint_texts: List[str] = []
    for image_bytes in images_bytes:
        predicted_class, confidence = engine.image_model.predict_bytes(image_bytes)
        conf = float(confidence)
        vote_scores[predicted_class] = vote_scores.get(predicted_class, 0.0) + conf
        hint_texts.append(f"image suggests {predicted_class}")

    best_class = max(vote_scores.items(), key=lambda item: item[1])[0]
    total_score = float(sum(vote_scores.values()))
    best_confidence = float(vote_scores[best_class] / max(total_score, 1e-6))
    return best_class, max(0.40, best_confidence), hint_texts, []


def _fuse_text_and_image_prediction(
    text_class: str,
    text_confidence: float,
    image_class: Optional[str],
    image_confidence: Optional[float],
) -> Tuple[str, float]:
    if not image_class or image_confidence is None:
        return text_class, text_confidence

    text_conf = float(text_confidence)
    image_conf = float(image_confidence)

    if text_class == image_class:
        return text_class, min(0.99, (0.55 * text_conf) + (0.45 * image_conf) + 0.08)

    # Let high-confidence image correct weak text when multimodal evidence disagrees.
    if image_conf >= 0.78 and text_conf < 0.62:
        return image_class, min(0.95, (0.40 * text_conf) + (0.60 * image_conf))

    # If both are strong but disagree, avoid overconfident wrong label.
    if image_conf >= 0.70 and text_conf >= 0.70:
        return "uncertain_needs_doctor", min(0.85, max(text_conf, image_conf))

    return text_class, text_conf

@app.post("/predict")
async def predict(
    symptom_text: str = Form(default=""),
    baby_age_months: int = Form(default=1),
    concern_tag: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
) -> dict:
    # This endpoint unchanged, only fixed the missing _image_relevance_and_hint
    has_image = image is not None
    clean_text = _normalize_text(symptom_text)
    user_has_text = bool(clean_text)

    if baby_age_months < 1 or baby_age_months > 12:
        raise HTTPException(status_code=400, detail="baby_age_months must be between 1 and 12.")

    if not (user_has_text or has_image):
        raise HTTPException(status_code=400, detail="Provide symptom_text, image, or both.")

    image_hint = ""
    text_relevant = False
    image_bytes: bytes = b""
    image_predicted_class: Optional[str] = None
    image_confidence: Optional[float] = None
    if has_image:
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image upload.")
        if image.content_type and not image.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Uploaded file must be an image.")
        image_bytes = await image.read()
        image_predicted_class, image_confidence, image_hint_texts, _ = _predict_images_with_model([image_bytes])
        if image_hint_texts:
            image_hint = image_hint_texts[0]

    text_relevant = _is_relevant_symptom_text(clean_text) if user_has_text else False
    if user_has_text and not text_relevant:
        if has_image and image_predicted_class is not None:
            clean_text = "" if engine.has_image_model() else image_hint
            user_has_text = False
        else:
            raise HTTPException(
                status_code=400,
                detail="Text seems unrelated to baby symptoms. Please describe signs like fever, rash, cough, feeding, sleep, or pain.",
            )
    elif not user_has_text and has_image and image_predicted_class is not None:
        clean_text = "" if engine.has_image_model() else image_hint

    if has_image and not user_has_text and image_predicted_class == "uncertain_needs_doctor":
        raise HTTPException(
            status_code=400,
            detail="Image is outside trained classes or unclear. Use images from trained categories only.",
        )

    result = engine.predict(
        symptom_text=clean_text,
        has_image=has_image,
        concern_tag=concern_tag,
        prefer_rule_based=(has_image and not user_has_text),
        image_bytes=image_bytes if has_image else None,
    )
    payload = to_dict(result)
    payload["baby_age_months"] = baby_age_months
    payload["input_mode"] = "both" if (user_has_text and has_image) else ("text_only" if user_has_text else "image_only")
    return payload

# ---------- MODIFIED /predict/initial – now accepts multiple images ----------
@app.post("/predict/initial")
async def predict_initial(
    symptom_text: str = Form(default=""),
    baby_age_months: int = Form(default=1),
    images: List[UploadFile] = File(default=[]),   # <-- changed: now list of images
) -> dict:
    """
    Step 1: analyse text/image(s), return predicted class and questions.
    """
    has_images = len(images) > 0
    clean_text = _normalize_text(symptom_text)
    user_has_text = bool(clean_text)

    if baby_age_months < 1 or baby_age_months > 12:
        raise HTTPException(status_code=400, detail="baby_age_months must be between 1 and 12.")

    if not (user_has_text or has_images):
        raise HTTPException(status_code=400, detail="Provide symptom_text, image(s), or both.")

    images_bytes: List[bytes] = []
    image_predicted_class: Optional[str] = None
    image_confidence: Optional[float] = None
    image_hint_texts: List[str] = []
    image_locations: List[str] = []

    if has_images:
        images_bytes = await _collect_valid_images(images, reject_irrelevant=not user_has_text)
        if not images_bytes and not user_has_text:
            raise HTTPException(status_code=400, detail="No valid symptom images were uploaded.")
        if images_bytes:
            image_predicted_class, image_confidence, image_hint_texts, image_locations = _predict_images_with_model(images_bytes)

    # --- IMAGE-ONLY (no text) ---
    if has_images and not user_has_text:
        predicted_class = image_predicted_class or "uncertain_needs_doctor"
        confidence = float(image_confidence or 0.40)

        if predicted_class == "uncertain_needs_doctor":
            raise HTTPException(
                status_code=400,
                detail="Image is outside trained classes or unclear. Use images from trained categories only.",
            )
        questions = QUESTION_MAP.get(predicted_class, [])
        questions = filter_questions_by_text(questions, "", predicted_class, image_locations=image_locations)
        return {
            "predicted_class": predicted_class,
            "confidence": confidence,
            "questions": questions,
            "image_location_evidence": image_locations,
            "message": "Please answer the following questions to refine the recommendation."
        }
    # --- TEXT (with or without images) ---
    if user_has_text:
        if _is_gibberish(clean_text):
            raise HTTPException(
                status_code=400,
                detail="Please describe a real baby symptom (e.g., fever, rash, pain, feeding issue)."
            )
        if not _is_relevant_symptom_text(clean_text):
            raise HTTPException(
                status_code=400,
                detail="Text does not describe a baby symptom. Please describe signs like fever, rash, cough, feeding problem, or pain."
            )

    # Blend text with image hints when available so text model benefits from visual cues.
    enriched_text = clean_text
    if image_hint_texts:
        enriched_text = (clean_text + " " + " ".join(image_hint_texts[:2])).strip()

    first_image_bytes = images_bytes[0] if images_bytes else None

    result = engine.predict(
        symptom_text=enriched_text,
        has_image=bool(images_bytes),
        concern_tag=None,
        prefer_rule_based=False,
        image_bytes=first_image_bytes,
    )
    predicted_class, confidence = _fuse_text_and_image_prediction(
        result.predicted_class,
        float(result.confidence),
        image_predicted_class,
        image_confidence,
    )

    base_questions = QUESTION_MAP.get(predicted_class, [])

    questions = filter_questions_by_text(
        base_questions,
        clean_text,
        predicted_class,
        image_locations=image_locations,
    )

    # If confidence low and no questions remain, maybe still show some? Keep original fallback
    if confidence < 0.40 and len(questions) == 0:
        # Show uncertain questions as fallback
        questions = QUESTION_MAP.get("uncertain_needs_doctor", [])

    return {
        "predicted_class": predicted_class,
        "confidence": confidence,
        "questions": questions,
        "image_location_evidence": image_locations,
        "message": "Please answer the following questions to refine the recommendation."
    }

# ---------- MODIFIED /predict/final – now accepts multiple images ----------
@app.post("/predict/final")
async def predict_final(
    symptom_text: str = Form(default=""),
    baby_age_months: int = Form(default=1),
    answers: str = Form(...),   # JSON string: {"q1":"value","q2":["a","b"]}
    predicted_class: str = Form(default=""), 
    images: List[UploadFile] = File(default=[]),   # <-- changed: list of images
) -> dict:
    """
    Step 2: receive answers, return enriched recommendations.
    """
    try:
        answers_dict = json.loads(answers)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid answers format.")
    if predicted_class:
        from src.recommendation_templates import TEMPLATES, RED_FLAGS, SUMMARY_BY_CLASS
        base_recs = TEMPLATES.get(predicted_class, TEMPLATES["uncertain_needs_doctor"])
        base_red_flags = RED_FLAGS.get(predicted_class, RED_FLAGS["uncertain_needs_doctor"])
        base_summary = SUMMARY_BY_CLASS.get(predicted_class, SUMMARY_BY_CLASS["uncertain_needs_doctor"])
        result = PredictionResult(
            predicted_class=predicted_class,
            confidence=0.85,
            recommendations=base_recs,
            red_flags=base_red_flags,
            summary=base_summary,
            disclaimer=DISCLAIMER
        )
        enriched_result = apply_qcm_modifications(result, answers_dict, result.predicted_class)
        payload = to_dict(enriched_result)
        payload["baby_age_months"] = baby_age_months
        payload["answers_used"] = answers_dict
        payload["image_location_evidence"] = []   # optional, can be omitted
        return payload
    has_images = len(images) > 0
    clean_text = _normalize_text(symptom_text)

    if baby_age_months < 1 or baby_age_months > 12:
        raise HTTPException(status_code=400, detail="baby_age_months must be between 1 and 12.")

    images_bytes: List[bytes] = []
    image_locations: List[str] = []
    image_predicted_class: Optional[str] = None
    image_confidence: Optional[float] = None
    image_hint_texts: List[str] = []

    if has_images:
        images_bytes = await _collect_valid_images(images, reject_irrelevant=not bool(clean_text))
        if images_bytes:
            image_predicted_class, image_confidence, image_hint_texts, image_locations = _predict_images_with_model(images_bytes)
            if not clean_text and image_predicted_class == "uncertain_needs_doctor":
                raise HTTPException(
                    status_code=400,
                    detail="Image is outside trained classes or unclear. Use images from trained categories only.",
                )

    enriched_text = clean_text
    if image_hint_texts:
        enriched_text = (clean_text + " " + " ".join(image_hint_texts[:2])).strip()

    first_image_bytes = images_bytes[0] if images_bytes else None

    result = engine.predict(
        symptom_text=enriched_text,
        has_image=bool(images_bytes),
        concern_tag=None,
        prefer_rule_based=False,
        image_bytes=first_image_bytes,
    )

    fused_class, fused_confidence = _fuse_text_and_image_prediction(
        result.predicted_class,
        float(result.confidence),
        image_predicted_class,
        image_confidence,
    )
    result.predicted_class = fused_class
    result.confidence = round(float(fused_confidence), 4)

    enriched_result = apply_qcm_modifications(result, answers_dict, result.predicted_class)

    payload = to_dict(enriched_result)
    payload["baby_age_months"] = baby_age_months
    payload["answers_used"] = answers_dict
    payload["image_location_evidence"] = image_locations
    return payload