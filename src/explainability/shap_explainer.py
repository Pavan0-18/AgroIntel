"""SHAP-Based Explainability Engine for AgroIntel.

Provides:
- Global feature importance for crop recommendation and yield forecasting.
- Local feature attribution (waterfall / force values) for individual farm predictions.
- Identification of positive and negative drivers.
- Collinearity-aware grouping for correlated climate variables.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import shap


@dataclass
class LocalFeatureContribution:
    feature: str
    feature_value: float
    shap_value: float
    direction: str  # 'positive' or 'negative'


@dataclass
class ExplanationSummary:
    model_type: str
    target_crop: str
    predicted_value: float
    base_value: float
    top_positive_features: List[LocalFeatureContribution]
    top_negative_features: List[LocalFeatureContribution]
    grouped_contributions: Dict[str, float]
    collinearity_notes: str


class AgroIntelExplainer:
    """Computes and formats TreeSHAP explanations for classification and regression models."""

    FEATURE_GROUPS = {
        "N": "Soil Nutrients & pH",
        "P": "Soil Nutrients & pH",
        "K": "Soil Nutrients & pH",
        "ph": "Soil Nutrients & pH",
        "temperature": "Climate & Thermal Stress",
        "Temperature": "Climate & Thermal Stress",
        "GDD": "Climate & Thermal Stress",
        "Heat_Stress_Index": "Climate & Thermal Stress",
        "humidity": "Moisture & Precipitation",
        "Humidity": "Moisture & Precipitation",
        "rainfall": "Moisture & Precipitation",
        "Soil_Moisture": "Moisture & Precipitation",
        "Moisture_Humidity_Ratio": "Moisture & Precipitation",
        "Yield_Lag1": "Historical Yield Context",
        "Yield_Roll3": "Historical Yield Context",
    }

    def __init__(self, model_pipeline, feature_names: List[str]):
        self.pipeline = model_pipeline
        self.feature_names = feature_names
        self.explainer: Optional[shap.TreeExplainer] = None
        self._init_explainer()

    def _init_explainer(self):
        # Extract underlying tree model from pipeline or CalibratedClassifierCV if needed
        model = self.pipeline
        if hasattr(self.pipeline, "named_steps"):
            model = (
                self.pipeline.named_steps.get("regressor")
                or self.pipeline.named_steps.get("classifier")
                or self.pipeline.named_steps.get("svm")
                or self.pipeline
            )
        elif hasattr(self.pipeline, "calibrated_classifiers_") and self.pipeline.calibrated_classifiers_:
            model = self.pipeline.calibrated_classifiers_[0].estimator

        try:
            self.explainer = shap.TreeExplainer(model)
        except Exception:
            self.explainer = None

    def _extract_class_shap(
        self, shap_values, class_index: int
    ) -> Tuple[np.ndarray, float]:
        """Normalizes SHAP array shapes across binary/multi-class/regression outputs."""
        ev = getattr(self.explainer, "expected_value", 0.0)
        if isinstance(shap_values, list):
            idx = min(max(0, class_index), len(shap_values) - 1)
            vec = np.asarray(shap_values[idx][0], dtype=float)
            base = float(ev[idx]) if isinstance(ev, (list, np.ndarray)) else float(ev)
            return vec, base

        arr = np.asarray(shap_values, dtype=float)
        if arr.ndim == 3:
            # shape: (n_samples, n_features, n_classes)
            idx = min(max(0, class_index), arr.shape[2] - 1)
            vec = arr[0, :, idx]
            base = float(ev[idx]) if isinstance(ev, (list, np.ndarray)) and len(ev) > idx else float(np.mean(ev))
            return vec, base
        if arr.ndim == 2:
            vec = arr[0]
            base = float(ev[0]) if isinstance(ev, (list, np.ndarray)) else float(ev)
            return vec, base
        return arr.ravel(), float(ev) if np.isscalar(ev) else 0.0

    def explain_instance(
        self,
        X_instance: np.ndarray,
        crop_name: str,
        predicted_value: float,
        top_n: int = 4,
        class_index: int = 0,
    ) -> ExplanationSummary:
        """Computes local TreeSHAP attribution for a single prediction vector."""
        if X_instance.ndim == 1:
            X_instance = X_instance.reshape(1, -1)

        if self.explainer is not None:
            shap_values = self.explainer.shap_values(X_instance)
            shap_vec, base_val = self._extract_class_shap(shap_values, class_index)
        else:
            shap_vec = np.zeros(len(self.feature_names), dtype=float)
            base_val = predicted_value

        contributions = []
        grouped_sums: Dict[str, float] = {}
        for i, feat in enumerate(self.feature_names[: len(shap_vec)]):
            val = float(X_instance[0, i]) if i < X_instance.shape[1] else 0.0
            sv = float(shap_vec[i])
            contributions.append(
                LocalFeatureContribution(
                    feature=feat,
                    feature_value=round(val, 2),
                    shap_value=round(sv, 4),
                    direction="positive" if sv >= 0 else "negative",
                )
            )
            group = self.FEATURE_GROUPS.get(feat, "Other Agronomic Factors")
            grouped_sums[group] = round(grouped_sums.get(group, 0.0) + sv, 4)

        positives = sorted(
            [c for c in contributions if c.direction == "positive"],
            key=lambda x: abs(x.shap_value),
            reverse=True,
        )[:top_n]
        negatives = sorted(
            [c for c in contributions if c.direction == "negative"],
            key=lambda x: abs(x.shap_value),
            reverse=True,
        )[:top_n]

        return ExplanationSummary(
            model_type="Yield_Regression" if "Yield_Lag1" in self.feature_names else "Crop_Recommendation",
            target_crop=crop_name,
            predicted_value=round(predicted_value, 4),
            base_value=round(base_val, 4),
            top_positive_features=positives,
            top_negative_features=negatives,
            grouped_contributions=grouped_sums,
            collinearity_notes=(
                "Correlated climate/moisture variables are aggregated into domain groups "
                "('Climate & Thermal Stress' vs 'Moisture & Precipitation') to mitigate collinearity attribution splitting."
            ),
        )
