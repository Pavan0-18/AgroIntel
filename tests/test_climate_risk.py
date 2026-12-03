"""Tests for climate risk engine and threshold evaluations."""

import pytest
from AgroIntel.src.risk.climate_risk_engine import ClimateRiskEngine


def test_drought_risk_trigger():
    engine = ClimateRiskEngine()
    # Rice requires at least 900mm of rain. Testing with 400mm and 20 dry days -> High drought risk
    rep = engine.assess_crop_risk(
        crop_name="Rice",
        temperature=28.0,
        rainfall=400.0,
        soil_moisture=30.0,
        dry_spell_days=20,
    )
    assert rep.drought_score > 0.4
    assert rep.risk_category in ["Moderate", "High"]
    assert any("deficit" in tr.lower() for tr in rep.triggering_indicators)


def test_heat_stress_trigger():
    engine = ClimateRiskEngine()
    # Wheat Tcrit is 32.0. Testing with 36.0 deg C -> High heat stress
    rep = engine.assess_crop_risk(
        crop_name="Wheat",
        temperature=36.0,
        rainfall=500.0,
        soil_moisture=40.0,
        heat_days=12,
    )
    assert rep.heat_score > 0.5
    assert rep.risk_category in ["Moderate", "High"]
    assert any("critical limit" in tr.lower() for tr in rep.triggering_indicators)
