from __future__ import annotations

import sys
sys.modules['image_model'] = sys.modules[__name__]

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

import joblib
import numpy as np
from PIL import Image


def _safe_div(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.divide(a, b, out=np.zeros_like(a), where=b != 0)


def extract_image_features(image: Image.Image) -> np.ndarray:
    """Extract compact numeric features for triage-style image matching."""
    rgb = image.convert("RGB").resize((96, 96))
    arr = np.asarray(rgb, dtype=np.float32)

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    # Channel stats
    means = np.array([r.mean(), g.mean(), b.mean()], dtype=np.float32)
    stds = np.array([r.std(), g.std(), b.std()], dtype=np.float32)

    # Ratios useful for rough skin/inflammation relevance
    max_rgb = np.maximum(np.maximum(r, g), b)
    min_rgb = np.minimum(np.minimum(r, g), b)
    sat = _safe_div(max_rgb - min_rgb, np.maximum(max_rgb, 1.0))

    skin_mask = (
        (r > 95)
        & (g > 40)
        & (b > 20)
        & ((max_rgb - min_rgb) > 15)
        & (np.abs(r - g) > 15)
        & (r > g)
        & (r > b)
    )
    red_mask = (r > 120) & ((r - g) > 35) & ((r - b) > 35) & (sat > 0.22)
    green_mask = (g > r * 1.22) & (g > b * 1.22)

    ratios = np.array(
        [
            float(np.mean(skin_mask)),
            float(np.mean(red_mask)),
            float(np.mean(green_mask)),
            float(arr.std()),
        ],
        dtype=np.float32,
    )

    # Normalized per-channel histograms
    hist_parts: List[np.ndarray] = []
    for channel in (r, g, b):
        hist, _ = np.histogram(channel, bins=16, range=(0, 255), density=True)
        hist_parts.append(hist.astype(np.float32))
    hist_feat = np.concatenate(hist_parts, axis=0)

    # Edge-like texture stats
    dx = np.abs(np.diff(arr, axis=1)).mean()
    dy = np.abs(np.diff(arr, axis=0)).mean()
    texture = np.array([dx, dy], dtype=np.float32)

    features = np.concatenate([means, stds, ratios, hist_feat, texture], axis=0)
    norm = np.linalg.norm(features)
    if norm > 0:
        features = features / norm
    return features.astype(np.float32)


def extract_image_features_from_bytes(image_bytes: bytes) -> np.ndarray:
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    return extract_image_features(image)


@dataclass
class ImageCentroidModelData:
    labels: List[str]
    centroids: np.ndarray
    unknown_similarity_threshold: float


class ImageCentroidClassifier:
    """Simple centroid classifier for image-only baby symptom routing."""

    def __init__(self, unknown_similarity_threshold: float = 0.86) -> None:
        self.labels: List[str] = []
        self.centroids: np.ndarray = np.empty((0, 0), dtype=np.float32)
        self.unknown_similarity_threshold = float(unknown_similarity_threshold)

    def fit(self, features: np.ndarray, labels: Sequence[str]) -> None:
        if features.ndim != 2:
            raise ValueError("features must be 2D")
        if len(labels) != len(features):
            raise ValueError("labels length must match features rows")
        if len(features) == 0:
            raise ValueError("cannot train image classifier with zero samples")

        y = np.asarray(labels, dtype=object)
        unique_labels = sorted({str(v) for v in y.tolist()})
        centroids: List[np.ndarray] = []

        for label in unique_labels:
            class_vectors = features[y == label]
            centroid = class_vectors.mean(axis=0)
            norm = np.linalg.norm(centroid)
            if norm > 0:
                centroid = centroid / norm
            centroids.append(centroid.astype(np.float32))

        self.labels = unique_labels
        self.centroids = np.vstack(centroids).astype(np.float32)

    def fit_from_paths(self, image_paths: Iterable[Path], labels: Sequence[str]) -> int:
        feature_rows: List[np.ndarray] = []
        kept_labels: List[str] = []

        for image_path, label in zip(image_paths, labels):
            try:
                image = Image.open(image_path).convert("RGB")
                feature_rows.append(extract_image_features(image))
                kept_labels.append(str(label))
            except Exception:
                continue

        if not feature_rows:
            raise ValueError("No readable images found for image classifier training")

        x = np.vstack(feature_rows)
        self.fit(x, kept_labels)
        return len(kept_labels)

    def predict_features(self, features: np.ndarray) -> Tuple[str, float]:
        if self.centroids.size == 0 or not self.labels:
            raise RuntimeError("Image model is not trained")

        x = features.astype(np.float32)
        if x.ndim != 1:
            raise ValueError("features must be 1D for prediction")

        sims = np.dot(self.centroids, x)
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])

        if best_sim < self.unknown_similarity_threshold:
            return "uncertain_needs_doctor", max(0.40, best_sim)

        return self.labels[best_idx], max(0.40, best_sim)

    def predict_bytes(self, image_bytes: bytes) -> Tuple[str, float]:
        feat = extract_image_features_from_bytes(image_bytes)
        return self.predict_features(feat)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = ImageCentroidModelData(
            labels=list(self.labels),
            centroids=np.array(self.centroids, dtype=np.float32),
            unknown_similarity_threshold=float(self.unknown_similarity_threshold),
        )
        joblib.dump(payload, path)

    @classmethod
    def load(cls, path: Path) -> "ImageCentroidClassifier":
        payload = joblib.load(path)
        model = cls(unknown_similarity_threshold=float(payload.unknown_similarity_threshold))
        model.labels = list(payload.labels)
        model.centroids = np.array(payload.centroids, dtype=np.float32)
        return model