from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.recommendation_templates import DISCLAIMER, RED_FLAGS, SUMMARY_BY_CLASS, TEMPLATES
from src.image_model import ImageCentroidClassifier

@dataclass
class PredictionResult:
    predicted_class: str
    confidence: float
    recommendations: List[Dict[str, str]]
    red_flags: List[str]
    summary: str
    disclaimer: str = DISCLAIMER


class RecommenderEngine:
    def __init__(self, model_path: Optional[Path] = None) -> None:
        self.model = None
        self.model_path = model_path
        self.image_model: Optional[ImageCentroidClassifier] = None
        if model_path and model_path.exists():
            try:
                import joblib
                self.model = joblib.load(model_path)
            except Exception:
                self.model = None

        image_model_path = Path("artifacts/image_classifier.joblib")
        print(f"Looking for image model at: {image_model_path.absolute()}")
        print(f"File exists: {image_model_path.exists()}")
        if image_model_path.exists():
            try:
                self.image_model = ImageCentroidClassifier.load(image_model_path)
                print(f"Image model loaded successfully. Classes: {self.image_model.labels}")
            except Exception as e:
                print(f"Failed to load image model: {e}")
                self.image_model = None
        else:
            print("Image model file not found")

    def has_image_model(self) -> bool:
        return self.image_model is not None

    def predict(
        self,
        symptom_text: str = "",
        has_image: bool = False,
        concern_tag: Optional[str] = None,
        prefer_rule_based: bool = False,
        image_bytes: Optional[bytes] = None,
    ) -> PredictionResult:
        symptom_text = (symptom_text or "").strip().lower()

        image_predicted: Optional[str] = None
        image_confidence: Optional[float] = None
        if image_bytes and self.image_model is not None:
            try:
                image_predicted, image_confidence = self.image_model.predict_bytes(image_bytes)
            except Exception:
                image_predicted, image_confidence = None, None

        # For image-only requests, prefer the image model when available.
        if has_image and not symptom_text and image_predicted:
            if image_predicted not in TEMPLATES:
                image_predicted = "uncertain_needs_doctor"
            predicted = image_predicted
            confidence = float(image_confidence or 0.60)
            recs = TEMPLATES.get(predicted, TEMPLATES["uncertain_needs_doctor"])
            red_flags = RED_FLAGS.get(predicted, RED_FLAGS["uncertain_needs_doctor"])
            summary = SUMMARY_BY_CLASS.get(predicted, SUMMARY_BY_CLASS["uncertain_needs_doctor"])
            return PredictionResult(
                predicted_class=predicted,
                confidence=round(confidence, 4),
                recommendations=recs,
                red_flags=red_flags,
                summary=summary,
            )

        if self.model is not None and symptom_text and not prefer_rule_based:
            try:
                probs = self.model.predict_proba([symptom_text])[0]
                labels = self.model.classes_
                idx = int(probs.argmax())
                predicted = str(labels[idx])
                confidence = float(probs[idx])

                # Prevent over-confident but weakly separable predictions.
                if confidence < 0.40:
                    predicted = "uncertain_needs_doctor"
            except Exception:
                predicted, confidence = self._rule_based(symptom_text, has_image, concern_tag)
        else:
            predicted, confidence = self._rule_based(symptom_text, has_image, concern_tag)

        text_lower = symptom_text.lower()
        
        # Skin rash (red spots, rash, itchy, spreading, location words)
        if any(k in text_lower for k in ["rash", "red spots", "itchy", "redness", "spots on", "cheeks", "neck", "arms", "legs", "blisters", "hives"]):
            predicted = "skin_rash"
            confidence = 0.90
            print("Override: skin_rash")
        # Acne (pimples, whiteheads, blackheads)
        elif any(k in text_lower for k in ["pimples", "whiteheads", "blackheads", "acne", "tiny bumps", "pus spots"]):
            predicted = "acne_case"
            confidence = 0.90
            print("Override: acne_case")
        # Feeding issue (refusing milk, not eating, poor feeding, low wet diapers)
        elif any(k in text_lower for k in ["refused all milk", "refusing all feeds", "not eaten for", "no feeding for", 
                                           "refuses to eat", "poor weight gain", "only 2 wet diapers", "fewer than 4 wet", 
                                           "vomiting and refusing", "no appetite", "hasn't eaten", "spits up", "gagging"]):
            predicted = "feeding_issue"
            confidence = 0.88
            print("Override: feeding_issue")
        # Respiratory (cough, breathing, wheeze, chest)
        elif any(k in text_lower for k in ["cough", "breathing", "wheeze", "chest pulling", "nostrils flaring", "grunting", "barking seal"]):
            predicted = "respiratory_signs"
            confidence = 0.88
            print("Override: respiratory_signs")
        # Fever (temperature numbers, high fever, feels hot)
        elif any(k in text_lower for k in ["temperature", "fever", "temp", "hot to touch"]) and any(c.isdigit() for c in text_lower):
            predicted = "fever_related"
            confidence = 0.85
            print("Override: fever_related")
        # Abdominal pain (tummy ache, constipation, blood in stool, pulling legs)
        elif any(k in text_lower for k in ["tummy", "abdominal", "stomach ache", "constipation", "blood in stool", "pulling legs", "crying and pulling", "belly hard"]):
            predicted = "abdominal_pain"
            confidence = 0.85
            print("Override: abdominal_pain")
            
        # If both image and text are present, fuse predictions instead of using a hard override.
        if has_image and image_predicted and image_confidence is not None:
            if image_predicted not in TEMPLATES:
                image_predicted = "uncertain_needs_doctor"

            text_conf = float(confidence)
            img_conf = float(image_confidence)

            if predicted == image_predicted:
                confidence = min(0.99, (0.55 * text_conf) + (0.45 * img_conf) + 0.08)
            elif img_conf >= 0.78 and text_conf < 0.62:
                predicted = image_predicted
                confidence = min(0.95, (0.40 * text_conf) + (0.60 * img_conf))
            elif text_conf >= 0.70 and img_conf >= 0.70:
                predicted = "uncertain_needs_doctor"
                confidence = min(0.85, max(text_conf, img_conf))

        recs = TEMPLATES.get(predicted, TEMPLATES["uncertain_needs_doctor"])
        red_flags = RED_FLAGS.get(predicted, RED_FLAGS["uncertain_needs_doctor"])
        summary = SUMMARY_BY_CLASS.get(predicted, SUMMARY_BY_CLASS["uncertain_needs_doctor"])
        return PredictionResult(
            predicted_class=predicted,
            confidence=round(confidence, 4),
            recommendations=recs,
            red_flags=red_flags,
            summary=summary,
        )

    def _rule_based(self, text: str, has_image: bool, concern_tag: Optional[str] = None) -> tuple[str, float]:
        normalized_tag = (concern_tag or "").strip().lower()
        if normalized_tag in {"skin", "feeding", "respiratory", "sleep", "abdominal", "measles", "infectious", "reflux", "heartburn", "acid_reflux", "gord", "anal_pain", "rectal", "anger", "mental_health", "acne"}:
            mapped = {
                "skin": "skin_rash",
                "feeding": "feeding_issue",
                "respiratory": "respiratory_signs",
                "sleep": "normal_observation",
                "abdominal": "abdominal_pain",
                "measles": "measles_case",
                "infectious": "measles_case",
                "reflux": "reflux_case",
                "heartburn": "acid_reflux_case",
                "acid_reflux": "acid_reflux_case",
                "gord": "acid_reflux_case",
                "anal_pain": "anal_pain_case",
                "rectal": "anal_pain_case",
                "anger": "anger_case",
                "mental_health": "anger_case",
                "acne": "acne_case",
            }[normalized_tag]
            return mapped, 0.62
        if any(k in text for k in [
            "no visible symptom",
            "normal appearance",
            "looks healthy",
            "healthy baby",
            "smiling baby and active",
        ]):
            return "normal_observation", 0.67
        if any(k in text for k in ["acne", "pimple", "pimples", "blackheads", "benzoyl peroxide", "blocked pores"]):
            return "acne_case", 0.8
        if any(k in text for k in ["anger", "angry", "irritated", "clenched fists", "starting fights", "breaking things", "self harm", "self-harm", "aggressive"]):
            return "anger_case", 0.82
        if any(k in text for k in ["anal pain", "pain in bottom", "anus pain", "piles", "haemorrhoids", "anal fissure", "blood after wiping", "rectal pain"]):
            return "anal_pain_case", 0.81
        if any(k in text for k in ["heartburn", "acid reflux", "gord", "sour taste", "food stuck", "hoarse voice", "indigestion"]):
            return "acid_reflux_case", 0.8
        if any(k in text for k in ["reflux", "silent reflux", "spit up", "brings up milk", "gulping after feeding", "projectile vomiting"]):
            return "reflux_case", 0.78
        if any(k in text for k in ["measles", "mmr", "conjunctivitis", "koplik", "spots in mouth", "rash behind ears"]):
            return "measles_case", 0.79
        if any(k in text for k in ["rash", "redness", "spots", "skin"]):
            return "skin_rash", 0.72
        if any(k in text for k in ["tummy", "abdominal", "stomach ache", "constipation", "blood in stool", "blood in urine", "swollen tummy"]):
            return "abdominal_pain", 0.75
        if any(k in text for k in ["milk", "feeding", "vomit", "appetite", "refuse"]):
            return "feeding_issue", 0.70
        if any(k in text for k in ["cough", "breathing", "wheeze", "chest"]):
            return "respiratory_signs", 0.74
        if any(k in text for k in ["fever", "temperature", "hot", "38", "39"]):
            return "fever_related", 0.73
        if has_image:
            return "uncertain_needs_doctor", 0.52
        if text:
            return "uncertain_needs_doctor", 0.55
        return "normal_observation", 0.51


# ---------- Standalone helper functions ----------
def apply_qcm_modifications(base_result: PredictionResult, answers: dict, predicted_class: str) -> PredictionResult:
    rules_path = Path("qcm_rules.json")
    if not rules_path.exists():
        return base_result

    with open(rules_path, "r", encoding="utf-8") as f:
        all_rules = json.load(f)

    class_rules = all_rules.get(predicted_class, {})
    new_recommendations = list(base_result.recommendations)
    new_red_flags = list(base_result.red_flags)
    severity_points = 0.0

    for q_id, selected_options in answers.items():
        if q_id not in class_rules:
            continue
        rule = class_rules[q_id]
        if not isinstance(selected_options, list):
            selected_options = [selected_options]

        for opt in selected_options:
            if opt in rule.get("options", {}):
                actions = rule["options"][opt]
                if "add_recommendation" in actions:
                    recommendation = actions["add_recommendation"]
                    new_recommendations.append(recommendation)
                    level = str(recommendation.get("level", "")).lower()
                    if level == "urgent":
                        severity_points += 2.0
                    elif level == "watch":
                        severity_points += 1.0
                    else:
                        severity_points += 0.5
                if "add_red_flag" in actions:
                    new_red_flags.append(actions["add_red_flag"])
                    severity_points += 1.5

    # Deduplicate while preserving order.
    dedup_recommendations = []
    seen_recommendation_keys = set()
    for rec in new_recommendations:
        key = (str(rec.get("title", "")).strip().lower(), str(rec.get("detail", "")).strip().lower())
        if key in seen_recommendation_keys:
            continue
        seen_recommendation_keys.add(key)
        dedup_recommendations.append(rec)

    dedup_red_flags = []
    seen_red_flags = set()
    for red_flag in new_red_flags:
        red_flag_key = str(red_flag).strip().lower()
        if not red_flag_key or red_flag_key in seen_red_flags:
            continue
        seen_red_flags.add(red_flag_key)
        dedup_red_flags.append(red_flag)

    adjusted_class = base_result.predicted_class
    adjusted_summary = base_result.summary
    if severity_points >= 3.0 and adjusted_class == "normal_observation":
        adjusted_class = "uncertain_needs_doctor"
        adjusted_summary = SUMMARY_BY_CLASS.get("uncertain_needs_doctor", adjusted_summary)

    confidence_boost = min(0.20, severity_points * 0.04)
    adjusted_confidence = min(0.99, float(base_result.confidence) + confidence_boost)

    return PredictionResult(
        predicted_class=adjusted_class,
        confidence=round(adjusted_confidence, 4),
        recommendations=dedup_recommendations,
        red_flags=dedup_red_flags,
        summary=adjusted_summary,
        disclaimer=base_result.disclaimer
    )


def to_dict(result: PredictionResult) -> Dict[str, Any]:
    return {
        "predicted_class": result.predicted_class,
        "confidence": result.confidence,
        "summary": result.summary,
        "recommendations": result.recommendations,
        "red_flags": result.red_flags,
        "disclaimer": result.disclaimer,
    }