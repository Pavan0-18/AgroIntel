"""Constrained What-If Counterfactual Scenario Engine for AgroIntel.

Simulates:
1. Normal / Baseline Conditions
2. Reduced Rainfall (Drought stress: -20%, -40%)
3. Increased Temperature (Heat stress: +2°C, +4°C)
4. Improved Soil Moisture (Irrigation intervention: +15%)
5. Combined Climate Shock (-30% rainfall, +3°C temperature)

Includes:
- Out-of-Distribution (OOD) distance and bounding box checks.
- Recalculation of GDD, suitability probabilities, yield intervals, and risk scores.
- Comparative rank shift tracking vs baseline.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np


@dataclass
class ScenarioInput:
    scenario_name: str
    rainfall_delta_pct: float  # e.g. -0.20 for -20%
    temp_delta_c: float        # e.g. +2.5 for +2.5 deg C
    soil_moisture_delta_pct: float
    description: str


@dataclass
class ScenarioOutcome:
    scenario_name: str
    is_out_of_distribution: bool
    ood_warning: Optional[str]
    mahalanobis_distance: float
    ood_threshold: float
    input_temperature: float
    input_rainfall: float
    input_soil_moisture: float
    top_recommended_crop: str
    top_crop_score: float
    top_crop_expected_yield: float
    top_crop_interval: Tuple[float, float]
    top_crop_risk_category: str
    rank_shifts: Dict[str, int]  # crop -> position change vs baseline


class WhatIfSimulator:
    """Executes constrained counterfactual climate perturbations with Mahalanobis + box OOD safeguards."""

    # Agronomic plausible boundary bounds (based on Indian agricultural training distribution)
    MIN_PLAUSIBLE_TEMP = 10.0
    MAX_PLAUSIBLE_TEMP = 48.0
    MIN_PLAUSIBLE_RAIN = 10.0
    MAX_PLAUSIBLE_RAIN = 3500.0
    MIN_PLAUSIBLE_MOISTURE = 5.0
    MAX_PLAUSIBLE_MOISTURE = 95.0

    # Chi-square 99% critical value for p=3 climate variables (Temperature, Rainfall/Humidity, Moisture)
    DEFAULT_OOD_THRESHOLD = 3.368  # sqrt(11.345) = 3.368

    STANDARD_SCENARIOS = [
        ScenarioInput("Normal Conditions", 0.0, 0.0, 0.0, "Historical baseline climate and soil conditions."),
        ScenarioInput("Moderate Drought", -0.25, 0.5, -0.15, "25% reduction in seasonal rainfall with slight warming."),
        ScenarioInput("Severe Heatwave", -0.10, 3.5, -0.10, "+3.5°C thermal spike representing intense heat exposure."),
        ScenarioInput("Irrigation Intervention", 0.0, 0.0, 0.25, "+25% soil moisture improvement through supplemental irrigation."),
        ScenarioInput("Compound Climate Shock", -0.35, 3.0, -0.25, "Simultaneous 35% rainfall deficit and +3°C heat anomaly."),
    ]

    def __init__(
        self,
        crop_classifier,
        yield_regressor,
        risk_engine,
        ranking_engine,
        crop_yield_resolver=None,
        ood_stats: Optional[Dict] = None,
    ):
        self.crop_classifier = crop_classifier
        self.yield_regressor = yield_regressor  # ConformalYieldCalibrator instance if provided
        self.risk_engine = risk_engine
        self.ranking_engine = ranking_engine
        self.crop_yield_resolver = crop_yield_resolver

        if ood_stats:
            self.mu = np.array(ood_stats["mu"], dtype=float)
            self.inv_cov = np.array(ood_stats["inv_cov"], dtype=float)
            self.ood_threshold = float(ood_stats.get("threshold", self.DEFAULT_OOD_THRESHOLD))
        else:
            # Conservative empirical Indian climate statistics fallback: [temp, rain, soil_moisture]
            self.mu = np.array([26.8, 850.0, 48.0], dtype=float)
            cov = np.diag([25.0, 160000.0, 225.0])
            self.inv_cov = np.linalg.inv(cov)
            self.ood_threshold = self.DEFAULT_OOD_THRESHOLD

    def fit_ood_detector(self, temps: np.ndarray, rains: np.ndarray, moistures: np.ndarray):
        """Fits multivariate Gaussian Mahalanobis envelope on training climate vectors."""
        X = np.column_stack([temps, rains, moistures]).astype(float)
        self.mu = np.mean(X, axis=0)
        cov = np.cov(X, rowvar=False) + np.eye(3) * 1e-4
        self.inv_cov = np.linalg.inv(cov)
        diffs = X - self.mu
        dists = np.sqrt(np.einsum("ij,jk,ik->i", diffs, self.inv_cov, diffs))
        self.ood_threshold = float(np.quantile(dists, 0.99))

    def compute_mahalanobis(self, temp: float, rain: float, moisture: float) -> float:
        x = np.array([temp, rain, moisture], dtype=float)
        diff = x - self.mu
        d2 = float(diff.T @ self.inv_cov @ diff)
        return float(np.sqrt(max(0.0, d2)))

    def check_ood(self, temp: float, rain: float, moisture: float) -> Tuple[bool, Optional[str], float]:
        """Verifies whether perturbed inputs fall outside training support via Mahalanobis + bounds."""
        m_dist = self.compute_mahalanobis(temp, rain, moisture)
        warnings = []
        if m_dist > self.ood_threshold:
            warnings.append(
                f"Mahalanobis distance D_M={m_dist:.2f} exceeds 99% training envelope ({self.ood_threshold:.2f})."
            )
        if temp < self.MIN_PLAUSIBLE_TEMP or temp > self.MAX_PLAUSIBLE_TEMP:
            warnings.append(f"Temperature {round(temp, 1)}°C exceeds physical envelope [{self.MIN_PLAUSIBLE_TEMP}, {self.MAX_PLAUSIBLE_TEMP}].")
        if rain < self.MIN_PLAUSIBLE_RAIN or rain > self.MAX_PLAUSIBLE_RAIN:
            warnings.append(f"Rainfall {round(rain, 1)} mm exceeds physical envelope [{self.MIN_PLAUSIBLE_RAIN}, {self.MAX_PLAUSIBLE_RAIN}].")
        if moisture < self.MIN_PLAUSIBLE_MOISTURE or moisture > self.MAX_PLAUSIBLE_MOISTURE:
            warnings.append(f"Soil moisture {round(moisture, 1)}% exceeds physical envelope [{self.MIN_PLAUSIBLE_MOISTURE}, {self.MAX_PLAUSIBLE_MOISTURE}].")

        is_ood = len(warnings) > 0
        warning_msg = " ".join(warnings) if is_ood else None
        return is_ood, warning_msg, round(m_dist, 3)

    def simulate_scenario(
        self,
        base_features: dict,
        scenario: ScenarioInput,
        baseline_ranks: Optional[Dict[str, int]] = None,
    ) -> ScenarioOutcome:
        """Runs end-to-end inference pipeline under perturbed counterfactual conditions."""
        # 1. Apply perturbations
        p_temp = float(base_features.get("temperature", 28.0)) + float(scenario.temp_delta_c)
        p_rain = max(0.0, float(base_features.get("rainfall", 750.0)) * (1.0 + float(scenario.rainfall_delta_pct)))
        p_moisture = float(
            np.clip(
                float(base_features.get("soil_moisture", 45.0)) * (1.0 + float(scenario.soil_moisture_delta_pct)),
                0.0,
                100.0,
            )
        )
        p_humidity = float(base_features.get("humidity", 65.0))
        district = str(base_features.get("district", "Bagalkot"))
        season = str(base_features.get("season", "Kharif"))

        is_ood, ood_warn, m_dist = self.check_ood(p_temp, p_rain, p_moisture)

        # 2. Update feature dictionary
        sim_features = dict(base_features)
        sim_features["temperature"] = p_temp
        sim_features["rainfall"] = p_rain
        sim_features["soil_moisture"] = p_moisture
        sim_features["Soil_Moisture"] = p_moisture
        sim_features["Temperature"] = p_temp

        # 3. Predict suitability
        top_crops = self.crop_classifier.predict_top_k(sim_features, k=5)

        # 4. Assess risk and build candidate assessments using live CQR model if available
        candidates = []
        from AgroIntel.src.decision.ranking_engine import CandidateCropAssessment

        for crop_name, prob in top_crops:
            risk_rep = self.risk_engine.assess_crop_risk(
                crop_name=crop_name,
                temperature=p_temp,
                rainfall=p_rain,
                soil_moisture=p_moisture,
                dry_spell_days=15 if scenario.rainfall_delta_pct < -0.2 else 8,
                heat_days=12 if scenario.temp_delta_c > 2.0 else 4,
            )

            if self.crop_yield_resolver is not None:
                interval = self.crop_yield_resolver(
                    crop_name=crop_name,
                    district=district,
                    season=season,
                    temperature=p_temp,
                    humidity=p_humidity,
                    soil_moisture=p_moisture,
                    risk_score=risk_rep.composite_risk_score,
                )
                exp_yield = interval.expected_yield
                c_low = interval.lower_bound
                c_high = interval.upper_bound
            elif self.yield_regressor is not None and hasattr(self.yield_regressor, "predict_single"):
                interval = self.yield_regressor.predict_single(
                    crop=crop_name.strip().title(),
                    district=district,
                    season=season,
                    temperature=p_temp,
                    humidity=p_humidity,
                    soil_moisture=p_moisture,
                    yield_lag1=3.0,
                )
                exp_yield = interval.expected_yield
                c_low = interval.lower_bound
                c_high = interval.upper_bound
            else:
                base_yield = 3.5
                stress_penalty = 1.0 - (0.4 * risk_rep.composite_risk_score)
                exp_yield = round(max(0.5, base_yield * stress_penalty), 2)
                c_low = round(max(0.2, exp_yield * 0.75), 2)
                c_high = round(exp_yield * 1.25, 2)

            candidates.append(
                CandidateCropAssessment(
                    crop=crop_name,
                    suitability_prob=prob,
                    expected_yield=exp_yield,
                    conservative_yield=c_low,
                    optimistic_yield=c_high,
                    interval_width=round(max(0.0, c_high - c_low), 2),
                    climate_risk_score=risk_rep.composite_risk_score,
                    risk_category=risk_rep.risk_category,
                )
            )

        # 5. Rank
        ranked = self.ranking_engine.rank_candidates(candidates)
        top_crop = ranked[0]

        # 6. Compute rank shifts vs baseline
        rank_shifts = {}
        if baseline_ranks:
            for r in ranked:
                b_pos = baseline_ranks.get(r.crop, r.rank)
                rank_shifts[r.crop] = b_pos - r.rank

        return ScenarioOutcome(
            scenario_name=scenario.scenario_name,
            is_out_of_distribution=is_ood,
            ood_warning=ood_warn,
            mahalanobis_distance=m_dist,
            ood_threshold=round(self.ood_threshold, 3),
            input_temperature=round(p_temp, 1),
            input_rainfall=round(p_rain, 1),
            input_soil_moisture=round(p_moisture, 1),
            top_recommended_crop=top_crop.crop,
            top_crop_score=top_crop.decision_score,
            top_crop_expected_yield=top_crop.expected_yield,
            top_crop_interval=(top_crop.conservative_yield, round(top_crop.conservative_yield + top_crop.interval_width, 2)),
            top_crop_risk_category=top_crop.risk_category,
            rank_shifts=rank_shifts,
        )
