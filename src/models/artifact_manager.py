"""Artifact Persistence & Unified Inference Helper for AgroIntel.

Handles:
- Saving and loading trained CropSuitabilityEngine, ConformalYieldCalibrator,
  historical crop lag baselines (strictly from train <= 2010), and Mahalanobis OOD statistics.
- Resolving crop taxonomy alignment between the 22-class Crop Recommendation dataset
  and the historical Indian Agricultural Yield dataset.
"""

import json
import os
from typing import Dict, Optional, Tuple
import joblib
import numpy as np
import pandas as pd

from AgroIntel.src import PROJECT_ROOT
from AgroIntel.src.evaluation.splitters import AgriculturalSplitter
from AgroIntel.src.models.crop_classifier import CropSuitabilityEngine
from AgroIntel.src.preprocessing.cleaner import AgriculturalDataCleaner
from AgroIntel.src.uncertainty.conformal_calibrator import (
    CalibratedYieldInterval,
    ConformalYieldCalibrator,
)

ARTIFACTS_DIR = str(PROJECT_ROOT / "models")

# Alignment between 22-class crop recommendation labels and historical Indian yield dataset crops
RECOMMENDATION_TO_YIELD_CROP_MAP: Dict[str, Optional[str]] = {
    "rice": "Rice",
    "maize": "Maize",
    "chickpea": "Gram",
    "kidneybeans": "Beans & Mutter(Vegetable)",
    "pigeonpeas": "Arhar/Tur",
    "mothbeans": "Moth",
    "mungbean": "Moong(Green Gram)",
    "blackgram": "Urad",
    "lentil": "Masoor",
    "banana": "Banana",
    "grapes": "Grapes",
    "coconut": "Coconut",
    "cotton": "Cotton(Lint)",
    "jute": "Jute",
    "sugarcane": "Sugarcane",
    "wheat": "Wheat",
    "groundnut": "Groundnut",
    # Crops absent in historical crop_prediction.csv fall back to agronomic reference values
    "pomegranate": None,
    "mango": None,
    "watermelon": None,
    "muskmelon": None,
    "apple": None,
    "orange": None,
    "papaya": None,
    "coffee": None,
}

AGRONOMIC_FALLBACK_YIELDS: Dict[str, float] = {
    "Sugarcane": 62.0,
    "Banana": 24.0,
    "Papaya": 35.0,
    "Watermelon": 22.0,
    "Muskmelon": 18.0,
    "Orange": 12.0,
    "Pomegranate": 10.5,
    "Mango": 9.2,
    "Apple": 8.5,
    "Coconut": 4.6,
    "Rice": 3.8,
    "Wheat": 3.4,
    "Maize": 3.2,
    "Jute": 2.4,
    "Cotton": 1.9,
    "Groundnut": 1.8,
    "Kidneybeans": 1.3,
    "Chickpea": 1.2,
    "Coffee": 1.1,
    "Pigeonpeas": 1.1,
    "Lentil": 0.9,
    "Mungbean": 0.9,
    "Blackgram": 0.9,
    "Mothbeans": 0.8,
}


def train_and_save_artifacts(artifacts_dir: str = ARTIFACTS_DIR) -> dict:
    """Trains production classifier, conformal CQR calibrator, and OOD stats, then saves to disk."""
    os.makedirs(artifacts_dir, exist_ok=True)

    # 1. Crop Suitability Engine
    try:
        cr_df = pd.read_csv(PROJECT_ROOT / "data" / "silver" / "crop_recommendation_silver.csv")
    except Exception:
        cleaner = AgriculturalDataCleaner()
        cr_df = cleaner.clean_crop_recommendation(
            pd.read_csv(PROJECT_ROOT / "data" / "bronze" / "crop_recommendation.csv")
        )

    crop_engine = CropSuitabilityEngine(random_state=42)
    crop_engine.fit_primary(cr_df)
    joblib.dump(crop_engine, os.path.join(artifacts_dir, "crop_classifier.joblib"))

    # 2. Gold dataset chronological train/calib split
    gold_df = pd.read_csv(PROJECT_ROOT / "data" / "gold" / "crop_features_gold.csv")
    splits = AgriculturalSplitter.chronological_split(
        gold_df, train_end_year=2010, calib_end_year=2012
    )

    calibrator = ConformalYieldCalibrator(alpha=0.20, random_state=42)
    calibrator.fit_quantiles_and_calibrate(splits.train, splits.calibration)
    joblib.dump(calibrator, os.path.join(artifacts_dir, "conformal_calibrator.joblib"))

    # 3. Leakage-free crop lag lookup tables (strictly from train <= 2010)
    train_df = splits.train
    crop_medians = train_df.groupby("Crop")["Yield"].median().round(4).to_dict()
    dist_crop_medians = {
        f"{d}||{c}": round(float(v), 4)
        for (d, c), v in train_df.groupby(["District_Name", "Crop"])["Yield"].median().items()
    }
    valid_yield_crops = set(train_df["Crop"].unique().tolist())

    reference_data = {
        "crop_medians": crop_medians,
        "dist_crop_medians": dist_crop_medians,
        "valid_yield_crops": sorted(list(valid_yield_crops)),
        "conformal_margin": float(calibrator.conformal_margin),
    }
    with open(os.path.join(artifacts_dir, "crop_reference.json"), "w") as f:
        json.dump(reference_data, f, indent=2)

    # 4. Fit Mahalanobis OOD statistics on historical climate + soil moisture
    # Use cr_df temperature & rainfall combined with gold Soil_Moisture variance
    rng = np.random.default_rng(42)
    temps = cr_df["temperature"].values
    rains = cr_df["rainfall"].values
    moistures = np.clip(
        rng.choice(train_df["Soil_Moisture"].values, size=len(temps), replace=True),
        5.0,
        95.0,
    )
    X = np.column_stack([temps, rains, moistures]).astype(float)
    mu = np.mean(X, axis=0)
    cov = np.cov(X, rowvar=False) + np.eye(3) * 1e-4
    inv_cov = np.linalg.inv(cov)
    diffs = X - mu
    dists = np.sqrt(np.einsum("ij,jk,ik->i", diffs, inv_cov, diffs))
    threshold = float(np.quantile(dists, 0.99))

    ood_stats = {
        "mu": mu.tolist(),
        "inv_cov": inv_cov.tolist(),
        "threshold": threshold,
    }
    with open(os.path.join(artifacts_dir, "ood_stats.json"), "w") as f:
        json.dump(ood_stats, f, indent=2)

    return {
        "crop_classifier": os.path.join(artifacts_dir, "crop_classifier.joblib"),
        "conformal_calibrator": os.path.join(artifacts_dir, "conformal_calibrator.joblib"),
        "crop_reference": os.path.join(artifacts_dir, "crop_reference.json"),
        "ood_stats": os.path.join(artifacts_dir, "ood_stats.json"),
    }


def load_or_build_artifacts(
    artifacts_dir: str = ARTIFACTS_DIR,
) -> Tuple[CropSuitabilityEngine, ConformalYieldCalibrator, dict, dict]:
    """Loads saved artifacts if present, automatically rebuilding on version mismatch."""
    clf_path = os.path.join(artifacts_dir, "crop_classifier.joblib")
    cqr_path = os.path.join(artifacts_dir, "conformal_calibrator.joblib")
    ref_path = os.path.join(artifacts_dir, "crop_reference.json")
    ood_path = os.path.join(artifacts_dir, "ood_stats.json")

    if not all(os.path.exists(p) for p in [clf_path, cqr_path, ref_path, ood_path]):
        train_and_save_artifacts(artifacts_dir)

    try:
        crop_engine = joblib.load(clf_path)
        calibrator = joblib.load(cqr_path)
    except Exception as exc:
        # Rebuild artifacts under the active runtime's scikit-learn/numpy version
        print(
            f"[AgroIntel] Could not load saved model artifacts ({type(exc).__name__}: {exc}); "
            "retraining under the current runtime. This can take several minutes on small instances.",
            flush=True,
        )
        train_and_save_artifacts(artifacts_dir)
        crop_engine = joblib.load(clf_path)
        calibrator = joblib.load(cqr_path)

    with open(ref_path, "r") as f:
        reference_data = json.load(f)
    with open(ood_path, "r") as f:
        ood_stats = json.load(f)

    return crop_engine, calibrator, reference_data, ood_stats


def resolve_yield_interval(
    calibrator: ConformalYieldCalibrator,
    reference_data: dict,
    crop_name: str,
    district: str,
    season: str,
    temperature: float,
    humidity: float,
    soil_moisture: float,
    risk_score: float = 0.0,
) -> Tuple[CalibratedYieldInterval, str]:
    """Predicts yield interval using the trained CQR model when crop exists in historical yield records,
    or falls back explicitly to FAO agronomic reference yield with calibrated risk uncertainty."""
    raw_key = crop_name.strip().lower()
    mapped_crop = RECOMMENDATION_TO_YIELD_CROP_MAP.get(raw_key)
    valid_crops = set(reference_data.get("valid_yield_crops", []))

    # Direct match if already a historical yield crop name (e.g., "Cotton(Lint)", "Wheat", "Rice")
    title_crop = crop_name.strip().title()
    if title_crop in valid_crops:
        mapped_crop = title_crop

    if mapped_crop and mapped_crop in valid_crops:
        dist_key = f"{district.strip().title()}||{mapped_crop}"
        lag1 = float(
            reference_data.get("dist_crop_medians", {}).get(
                dist_key,
                reference_data.get("crop_medians", {}).get(mapped_crop, 2.5),
            )
        )
        interval = calibrator.predict_single(
            crop=mapped_crop,
            district=district.strip().title(),
            season=season.strip().title(),
            temperature=temperature,
            humidity=humidity,
            soil_moisture=soil_moisture,
            yield_lag1=lag1,
            yield_roll3=lag1,
        )
        # Preserve original crop label for UI consistency
        interval.crop = title_crop
        return interval, "CQR_Conformal_Model"

    # Explicit fallback for recommendation-only crops (e.g., coffee, apple, pomegranate)
    exp_y = AGRONOMIC_FALLBACK_YIELDS.get(title_crop, 2.5)
    c_low = round(max(0.1, exp_y * (0.80 - 0.25 * risk_score)), 2)
    c_high = round(exp_y * 1.25, 2)
    return (
        CalibratedYieldInterval(
            crop=title_crop,
            expected_yield=round(exp_y, 2),
            lower_bound=c_low,
            upper_bound=c_high,
            interval_width=round(c_high - c_low, 2),
            confidence_level=1.0 - calibrator.alpha,
        ),
        "Agronomic_Reference_Fallback",
    )
