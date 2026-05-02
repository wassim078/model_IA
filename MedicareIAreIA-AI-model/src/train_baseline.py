import argparse
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

def run(data_path: Path, artifacts_dir: Path) -> None:
    df = pd.read_csv(data_path)
    if "symptom_text" not in df or "label_class" not in df:
        raise ValueError("Dataset must contain symptom_text and label_class columns")
    
    X = df["symptom_text"].astype(str)
    y = df["label_class"].astype(str)
    
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # TF‑IDF vectorizer
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 3),
        analyzer='word',
        min_df=3,
        max_df=0.9,
        sublinear_tf=True,
        max_features=15000      # Reduced a bit for speed
    )
    
    # Random Forest with built-in balanced class weights
    clf = RandomForestClassifier(
        n_estimators=200,
        class_weight='balanced',   # Automatically handles imbalance
        random_state=42,
        n_jobs=-1,
        max_depth=30,
        min_samples_split=5
    )
    
    # Build pipeline
    model = Pipeline([
        ("tfidf", vectorizer),
        ("clf", clf)
    ])
    
    model.fit(X_train, y_train)
    
    y_pred = model.predict(X_val)
    print(classification_report(y_val, y_pred, zero_division=0))
    
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_dir / "text_classifier.joblib"
    joblib.dump(model, model_path)
    print(f"Saved model: {model_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="Path to cleaned dataset CSV")
    parser.add_argument("--artifacts", default="artifacts")
    args = parser.parse_args()
    run(Path(args.data), Path(args.artifacts))