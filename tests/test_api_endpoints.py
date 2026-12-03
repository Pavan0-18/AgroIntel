"""Direct integration tests for AgroIntel API route functions."""

import pytest
from AgroIntel.src.api.main import (
    health_check,
    get_model_registry,
    get_district_weather,
    recommend_crops,
    predict_yield,
    assess_climate_risk,
    rank_crops_risk_aware,
    explain_recommendation,
    analyze_counterfactual_scenarios,
    SoilTestInput,
    YieldPredictionRequest,
    RiskAssessmentRequest,
    DecisionRankRequest,
    ScenarioAnalysisRequest,
    ExplainRequest,
)
from AgroIntel.src.db.database import get_db


def test_health_check_endpoint():
    data = health_check()
    assert data["status"] == "healthy"
    assert data["version"] == "1.0.0"
    assert data["database_connected"] is True


def test_models_registry_endpoint():
    db = next(get_db())
    data = get_model_registry(db)
    assert "crop_classifier" in data
    assert "yield_regressor" in data
    assert data["crop_classifier"]["version"] == "1.0.0"


def test_crop_recommendation_endpoint():
    payload = SoilTestInput(
        nitrogen=90.0,
        phosphorus=45.0,
        potassium=40.0,
        ph=6.5,
        state="Karnataka",
        district="Bagalkot",
        season="Kharif",
        soil_moisture=50.0,
        temperature=27.5,
        rainfall=800.0,
    )
    res = recommend_crops(payload)
    assert len(res.recommendations) == 5
    assert res.district == "Bagalkot"
    assert res.recommendations[0].probability > 0


def test_yield_prediction_endpoint():
    payload = YieldPredictionRequest(
        crop="Rice",
        state="Karnataka",
        district="Bagalkot",
        season="Kharif",
        temperature=28.0,
        humidity=70.0,
        soil_moisture=55.0,
        plot_area_ha=3.0,
    )
    res = predict_yield(payload)
    assert res.expected_yield_per_ha > 0
    assert res.total_production_tonnes > 0
    assert res.conformal_lower_bound <= res.conformal_upper_bound


def test_decision_rank_endpoint():
    db = next(get_db())
    payload = DecisionRankRequest(
        soil=SoilTestInput(
            nitrogen=80.0,
            phosphorus=40.0,
            potassium=45.0,
            ph=6.8,
            state="Karnataka",
            district="Bagalkot",
            season="Kharif",
            soil_moisture=45.0,
            temperature=28.0,
            rainfall=720.0,
            plot_area_ha=2.0,
        ),
        posture="Balanced",
    )
    res = rank_crops_risk_aware(payload, db=db)
    assert len(res.ranked_crops) > 0
    assert res.ranked_crops[0].rank == 1
    assert res.posture == "Balanced"


def test_scenario_analysis_endpoint():
    payload = ScenarioAnalysisRequest(
        soil=SoilTestInput(
            nitrogen=85.0,
            phosphorus=50.0,
            potassium=40.0,
            ph=6.5,
        )
    )
    res = analyze_counterfactual_scenarios(payload, db=next(get_db()))
    assert "baseline_crop" in res
    assert len(res["scenarios_analyzed"]) == 5


def test_explain_and_weather_endpoints():
    exp = explain_recommendation(
        ExplainRequest(
            soil=SoilTestInput(nitrogen=90.0, phosphorus=45.0, potassium=40.0, ph=6.5)
        )
    )
    assert len(exp.grouped_contributions) > 0
    assert exp.target_crop != ""

    w_res = get_district_weather("Bagalkot")
    assert w_res["geocoded"] is True
    assert w_res["weather"].total_rainfall > 0
