"""Tests for primary novelty: Uncertainty-calibrated, risk-aware crop selection."""

import pytest
from AgroIntel.src.decision.ranking_engine import (
    CandidateCropAssessment,
    RiskAwareDecisionEngine,
)


def test_risk_aware_ranking_promotes_resilient_crop():
    """Verifies that Crop B (lower expected yield, but much higher conservative yield and low risk)

    is promoted over Crop A (slightly higher suitability, but severe climate risk and wide uncertainty).
    """
    engine = RiskAwareDecisionEngine(posture="Risk_Averse")

    crop_a = CandidateCropAssessment(
        crop="Vulnerable_Crop",
        suitability_prob=0.45,
        expected_yield=5.2,
        conservative_yield=1.5,  # Wide uncertainty, drops to 1.5
        optimistic_yield=6.8,
        interval_width=5.3,
        climate_risk_score=0.85,  # High risk
        risk_category="High",
    )

    crop_b = CandidateCropAssessment(
        crop="Resilient_Crop",
        suitability_prob=0.40,
        expected_yield=4.6,
        conservative_yield=3.8,  # High safety floor
        optimistic_yield=5.1,
        interval_width=1.3,
        climate_risk_score=0.15,  # Low risk
        risk_category="Low",
    )

    ranked = engine.rank_candidates([crop_a, crop_b])

    # Crop B must be ranked #1 despite lower probability and lower point yield
    assert ranked[0].crop == "Resilient_Crop"
    assert ranked[0].rank == 1
    assert ranked[1].crop == "Vulnerable_Crop"
    assert ranked[1].rank == 2


def test_posture_sensitivity_shift():
    """Under Yield_Maximizing posture, high point yield gets higher priority."""
    engine_yield = RiskAwareDecisionEngine(posture="Yield_Maximizing")

    crop_a = CandidateCropAssessment(
        crop="High_Yield_Crop",
        suitability_prob=0.30,
        expected_yield=8.0,
        conservative_yield=4.0,
        optimistic_yield=10.0,
        interval_width=6.0,
        climate_risk_score=0.50,
        risk_category="Moderate",
    )

    crop_b = CandidateCropAssessment(
        crop="Low_Yield_Stable_Crop",
        suitability_prob=0.35,
        expected_yield=2.0,
        conservative_yield=1.8,
        optimistic_yield=2.2,
        interval_width=0.4,
        climate_risk_score=0.10,
        risk_category="Low",
    )

    ranked = engine_yield.rank_candidates([crop_a, crop_b])
    assert ranked[0].crop == "High_Yield_Crop"
