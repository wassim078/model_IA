from src.infer import RecommenderEngine
def run() -> None:
    engine = RecommenderEngine()
    out = engine.predict(symptom_text="baby has fever and temperature 39", has_image=False)
    assert out.predicted_class in {
        "fever_related",
        "uncertain_needs_doctor",
        "normal_observation",
        "skin_rash",
        "feeding_issue",
        "respiratory_signs",
        "abdominal_pain",
        "measles_case",
        "reflux_case",
        "acid_reflux_case",
        "anal_pain_case",
        "anger_case",
        "acne_case",
    }
    assert isinstance(out.recommendations, list) and len(out.recommendations) > 0
    print("smoke_test passed")
if __name__ == "__main__":
    run()
