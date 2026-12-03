"""Tests for TreeSHAP explainability, Mahalanobis OOD simulator, and WeatherClient."""

import numpy as np
import pandas as pd
import pytest

from AgroIntel.src.decision.ranking_engine import RiskAwareDecisionEngine
from AgroIntel.src.explainability.shap_explainer import AgroIntelExplainer
from AgroIntel.src.models.crop_classifier import CropSuitabilityEngine
from AgroIntel.src.risk.climate_risk_engine import ClimateRiskEngine
from AgroIntel.src.scenarios.whatif_simulator import ScenarioInput, WhatIfSimulator
from AgroIntel.src.weather.weather_client import WeatherClient


def test_treeshap_explainer_and_grouped_contributions():
    cr_df = pd.read_csv("AgroIntel/data/silver/crop_recommendation_silver.csv")
    eng = CropSuitabilityEngine(random_state=42)
    clf = eng.fit_primary(cr_df)

    explainer = AgroIntelExplainer(clf, feature_names=CropSuitabilityEngine.FEATURES)
    row = cr_df.iloc[0]
    x_vec = np.array([row[f] for f in CropSuitabilityEngine.FEATURES], dtype=float)
    summary = explainer.explain_instance(x_vec, crop_name=str(row["crop"]).title(), predicted_value=0.95, class_index=0)

    assert len(summary.top_positive_features) + len(summary.top_negative_features) > 0
    assert "Soil Nutrients & pH" in summary.grouped_contributions


def test_mahalanobis_ood_detection_and_weather_fallback():
    cr_df = pd.read_csv("AgroIntel/data/silver/crop_recommendation_silver.csv")
    eng = CropSuitabilityEngine(random_state=42)
    eng.fit_primary(cr_df)

    sim = WhatIfSimulator(
        crop_classifier=eng,
        yield_regressor=None,
        risk_engine=ClimateRiskEngine(),
        ranking_engine=RiskAwareDecisionEngine("Balanced"),
    )

    in_ood, _, m_in = sim.check_ood(temp=27.0, rain=800.0, moisture=48.0)
    extreme_ood, warn, m_out = sim.check_ood(temp=52.0, rain=5.0, moisture=2.0)

    assert in_ood is False
    assert m_in < m_out
    assert extreme_ood is True
    assert warn is not None and "Mahalanobis" in warn

    wc = WeatherClient()
    w = wc.get_seasonal_weather(16.17, 75.66, "2014-06-01", "2014-09-30", use_network=False)
    assert w.total_rainfall > 0
