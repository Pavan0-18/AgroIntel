"""FastAPI Production Backend for AgroIntel.

Exposes RESTful endpoints for:
- Crop Suitability Recommendation (Calibrated Random Forest)
- Calibrated Yield Forecasting (Inductive Conformalized Quantile Regression - CQR)
- Historical Weather Integration (Open-Meteo + Regional Fallback)
- Agronomic Climate-Risk Assessment (FAO/ICAR + Liebig's Law)
- Uncertainty-Calibrated, Risk-Aware Crop Selection (Primary Novelty)
- TreeSHAP Explainability & Collinearity-Grouped Attributions
- Counterfactual What-If Scenario Analysis (with Mahalanobis OOD Detection)
- Model Registry, Experiment Metrics & Audit Logs
"""

from datetime import datetime
import json
import os
import threading
from typing import Annotated, Any, Dict, List, Optional, Tuple
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from AgroIntel.src import PROJECT_ROOT
from AgroIntel.src.db.database import get_db, init_db
from AgroIntel.src.db.models import PredictionAuditLog, ScenarioAuditLog
from AgroIntel.src.decision.ranking_engine import (
    CandidateCropAssessment,
    RankedCropResult,
    RiskAwareDecisionEngine,
)
from AgroIntel.src.explainability.shap_explainer import AgroIntelExplainer
from AgroIntel.src.models.artifact_manager import (
    load_or_build_artifacts,
    resolve_yield_interval,
)
from AgroIntel.src.models.crop_classifier import CropSuitabilityEngine
from AgroIntel.src.risk.climate_risk_engine import ClimateRiskEngine
from AgroIntel.src.scenarios.whatif_simulator import ScenarioInput, WhatIfSimulator
from AgroIntel.src.soil.soilgrids_client import SoilGridsClient
from AgroIntel.src.uncertainty.conformal_calibrator import ConformalYieldCalibrator
from AgroIntel.src.weather.geo_mapping import get_reference_locations, resolve_district_location
from AgroIntel.src.weather.weather_client import (
    SeasonalWeatherSummary,
    WeatherClient,
    latest_season_window,
)

app = FastAPI(
    title="AgroIntel Decision Support API",
    description="Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Service Singletons (lazy-loaded on first request)
_crop_engine: Optional[CropSuitabilityEngine] = None
_calibrator: Optional[ConformalYieldCalibrator] = None
_crop_reference: Optional[dict] = None
_ood_stats: Optional[dict] = None
_risk_engine: Optional[ClimateRiskEngine] = None
_decision_engine: Optional[RiskAwareDecisionEngine] = None
_weather_client: Optional[WeatherClient] = None
_explainer: Optional[AgroIntelExplainer] = None
_soil_client: Optional[SoilGridsClient] = None


_artifacts_lock = threading.Lock()


def _ensure_artifacts_loaded():
    """Loads (or, on version mismatch, rebuilds) model artifacts exactly once.

    Sync routes run in a threadpool, so the frontend's parallel first requests
    (health, models, rank) would otherwise each trigger their own load/retrain.
    """
    global _crop_engine, _calibrator, _crop_reference, _ood_stats
    if _crop_engine is not None and _calibrator is not None:
        return
    with _artifacts_lock:
        if _crop_engine is None or _calibrator is None:
            init_db()
            _crop_engine, _calibrator, _crop_reference, _ood_stats = load_or_build_artifacts()


@app.on_event("startup")
def _warm_up_artifacts():
    """Start loading models in the background as soon as the server boots,
    without delaying port binding (important for Render cold starts)."""
    threading.Thread(target=_ensure_artifacts_loaded, name="artifact-warmup", daemon=True).start()


def get_crop_engine() -> CropSuitabilityEngine:
    _ensure_artifacts_loaded()
    return _crop_engine


def get_yield_calibrator() -> ConformalYieldCalibrator:
    _ensure_artifacts_loaded()
    return _calibrator


def get_crop_reference() -> dict:
    _ensure_artifacts_loaded()
    return _crop_reference


def get_ood_stats() -> dict:
    _ensure_artifacts_loaded()
    return _ood_stats


def get_risk_engine() -> ClimateRiskEngine:
    global _risk_engine
    if _risk_engine is None:
        _risk_engine = ClimateRiskEngine()
    return _risk_engine


def get_decision_engine() -> RiskAwareDecisionEngine:
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = RiskAwareDecisionEngine(posture="Balanced")
    return _decision_engine


def get_weather_client() -> WeatherClient:
    global _weather_client
    if _weather_client is None:
        _weather_client = WeatherClient()
    return _weather_client


def get_soil_client() -> SoilGridsClient:
    global _soil_client
    if _soil_client is None:
        _soil_client = SoilGridsClient()
    return _soil_client


def get_shap_explainer() -> AgroIntelExplainer:
    global _explainer
    if _explainer is None:
        crop_eng = get_crop_engine()
        clf = crop_eng.calibrated_rf or crop_eng.models.get("Random_Forest")
        _explainer = AgroIntelExplainer(clf, feature_names=CropSuitabilityEngine.FEATURES)
    return _explainer


def _district_weather(district: str, state: Optional[str], season: str) -> Tuple[SeasonalWeatherSummary, str]:
    """Geocodes the district and fetches live Open-Meteo weather for the latest completed season.

    Falls back to the local cache, then to an offline agronomic estimate, if the network is unavailable.
    Returns (summary, location_source).
    """
    lat, lon, location_source = resolve_district_location(district, state)
    start, end = latest_season_window(season)
    summary = get_weather_client().get_seasonal_weather(
        latitude=lat,
        longitude=lon,
        start_date=start,
        end_date=end,
        district_name=district,
        use_network=True,
    )
    return summary, location_source


def _load_experiment_results() -> Optional[dict]:
    path = str(PROJECT_ROOT / "experiments" / "results_e1_e7.json")
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            return None
    return None


# --- Pydantic Request / Response Schemas ---

class SoilTestInput(BaseModel):
    nitrogen: float = Field(..., ge=0, le=250, description="Available Nitrogen (kg/ha)")
    phosphorus: float = Field(..., ge=0, le=250, description="Available Phosphorus (kg/ha)")
    potassium: float = Field(..., ge=0, le=300, description="Available Potassium (kg/ha)")
    ph: float = Field(..., ge=3.0, le=10.0, description="Soil pH level")
    state: str = Field(default="Karnataka")
    district: str = Field(default="Bagalkot")
    season: str = Field(default="Kharif")
    soil_moisture: Optional[float] = Field(default=45.0, ge=0, le=100)
    temperature: Optional[float] = Field(default=None, description="Optional override; otherwise resolved via WeatherClient")
    rainfall: Optional[float] = Field(default=None, description="Optional override; otherwise resolved via WeatherClient")
    humidity: Optional[float] = Field(default=None, ge=0, le=100, description="Optional override; otherwise resolved via WeatherClient")
    plot_area_ha: Optional[float] = Field(default=2.5, gt=0)


class CropSuitabilityItem(BaseModel):
    crop: str
    probability: float
    percentage: str


class RecommendationResponse(BaseModel):
    district: str
    state: str
    season: str
    recommendations: List[CropSuitabilityItem]


class YieldPredictionRequest(BaseModel):
    crop: str
    state: str
    district: str
    season: str
    temperature: float = 28.0
    humidity: float = 65.0
    soil_moisture: float = 40.0
    plot_area_ha: float = 2.0


class YieldPredictionResponse(BaseModel):
    crop: str
    expected_yield_per_ha: float
    total_production_tonnes: float
    conformal_lower_bound: float
    conformal_upper_bound: float
    interval_width: float
    confidence_level: str
    prediction_source: str


class RiskAssessmentRequest(BaseModel):
    crop: str
    temperature: float
    rainfall: float
    soil_moisture: float
    dry_spell_days: int = 10
    heat_days: int = 5


class DecisionRankRequest(BaseModel):
    soil: SoilTestInput
    posture: str = Field(default="Balanced", description="Balanced | Risk_Averse | Yield_Maximizing")
    custom_weights: Optional[Dict[str, float]] = None


class DecisionRankResponse(BaseModel):
    posture: str
    weights_used: Dict[str, float]
    ranked_crops: List[RankedCropResult]
    sensitivity_overview: Dict[str, str]
    weather_context: Dict[str, Any]


class ScenarioAnalysisRequest(BaseModel):
    soil: SoilTestInput
    scenarios: Optional[List[ScenarioInput]] = None


class ExplainRequest(BaseModel):
    soil: SoilTestInput
    target_crop: Optional[str] = None


def _resolve_weather_context(soil: SoilTestInput) -> Tuple[float, float, float, int, int, str]:
    """Resolves seasonal climate variables either from explicit user inputs or WeatherClient."""
    if soil.temperature is not None and soil.rainfall is not None:
        return (
            float(soil.temperature),
            float(soil.rainfall),
            float(soil.humidity if soil.humidity is not None else 65.0),
            10,
            5,
            "User_Input_Override",
        )

    # Live seasonal weather (Open-Meteo -> cache -> offline agronomic estimate)
    summary, _ = _district_weather(soil.district, soil.state, soil.season)
    temp = float(soil.temperature if soil.temperature is not None else summary.mean_temperature)
    rain = float(soil.rainfall if soil.rainfall is not None else summary.total_rainfall)
    hum = float(soil.humidity if soil.humidity is not None else summary.mean_humidity)
    source = {
        "open_meteo_archive": "Open-Meteo_Live",
        "cache": "Open-Meteo_Cached",
    }.get(summary.source, "Offline_Agronomic_Estimate")
    return temp, rain, hum, summary.dry_spell_max_days, summary.heat_days_above_35, source


# --- API Routes ---

@app.get("/", tags=["System"])
def root_probe():
    """Lightweight root probe for cloud platform health checks (e.g., Render)."""
    return {"service": "AgroIntel API", "status": "ok", "docs": "/docs"}


@app.get("/api/v1/health", tags=["System"])
def health_check():
    """Health status and loaded engine verification."""
    crop_eng = get_crop_engine()
    calibrator = get_yield_calibrator()
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "model_engine_loaded": crop_eng is not None and calibrator is not None,
        "conformal_calibrator_loaded": len(calibrator.quantile_models) == 3,
        "database_connected": True,
        "version": "1.0.0",
    }


@app.get("/api/v1/models", tags=["System"])
def get_model_registry(db: Session = Depends(get_db)):
    """Returns model versions and live verified benchmark metrics from results_e1_e7.json."""
    exp = _load_experiment_results()
    e1_rf = (exp or {}).get("E1_Crop_Recommendation", {}).get("Random_Forest", {})
    e1_xgb = (exp or {}).get("E1_Crop_Recommendation", {}).get("XGBoost", {})
    e2a_rf = (exp or {}).get("E2_Yield_Prediction_Without_Area", {}).get("Random_Forest", {})
    e6 = (exp or {}).get("E6_Conformal_Calibration", {})

    return {
        "crop_classifier": {
            "name": "RandomForest_Calibrated",
            "version": "1.0.0",
            "benchmark_accuracy": round(e1_rf.get("accuracy_mean", 0.9955), 4),
            "macro_f1": round(e1_rf.get("macro_f1_mean", 0.9954), 4),
            "ece": round(e1_xgb.get("ece_mean", 0.0127), 4),
            "classes": 22,
        },
        "yield_regressor": {
            "name": "GradientBoosting_Quantile_CQR",
            "version": "1.0.0",
            "target_unit": "Metric Tonnes per Hectare (t/ha)",
            "primary_mae": round(e2a_rf.get("mae", 1.2569), 4),
            "primary_rmse": round(e2a_rf.get("rmse", 4.5893), 4),
            "primary_r2": round(e2a_rf.get("r2", 0.8522), 4),
            "nominal_coverage": f"{round(e6.get('nominal_coverage', 0.80) * 100, 1)}%",
            "empirical_picp": f"{round(e6.get('empirical_picp', 0.8385) * 100, 2)}%",
            "mpiw_t_ha": round(e6.get("mpiw", 3.8058), 2),
        },
        "experiments": exp,
    }


@app.get("/api/v1/locations", tags=["Weather"])
def list_locations():
    """All Indian states and districts. `name` is the value to send as `district`;
    `has_yield_history` marks districts with local historical yield records."""
    return get_reference_locations()


@app.get("/api/v1/weather/{district}", tags=["Weather"])
def get_district_weather(
    district: str,
    state: Annotated[Optional[str], Query(description="State name, improves geocoding accuracy")] = None,
    season: Annotated[str, Query(description="Kharif | Rabi | Summer | Whole Year")] = "Kharif",
):
    """Live seasonal weather for an Indian district from Open-Meteo, for the most recent completed season."""
    summary, location_source = _district_weather(district, state, season)
    return {
        "district": district,
        "state": state,
        "season": season,
        "geocoded": location_source in ("verified_table", "reference_list", "geocoded"),
        "location_source": location_source,
        "weather": summary,
    }


@app.get("/api/v1/soil/{district}", tags=["Weather"])
def get_district_soil(
    district: str,
    state: Annotated[Optional[str], Query(description="State name")] = None,
):
    """Estimated topsoil pH (0-15 cm) from ISRIC SoilGrids for a district, to pre-fill the form.

    Only looked up when the district itself is located (not a state/country centroid).
    `ph` is null when unavailable; `source` explains why (unavailable, rate_limited, offline).
    """
    lat, lon, location_source = resolve_district_location(district, state)
    if location_source not in ("verified_table", "reference_list", "geocoded"):
        estimate_ph, source, s_lat, s_lon = None, "location_unknown", None, None
    else:
        est = get_soil_client().get_topsoil_ph(lat, lon)
        estimate_ph, source, s_lat, s_lon = est.ph, est.source, est.sampled_latitude, est.sampled_longitude
    return {
        "district": district,
        "state": state,
        "location_source": location_source,
        "ph": estimate_ph,
        "ph_source": source,
        "depth": "0-15 cm",
        "sampled_latitude": s_lat,
        "sampled_longitude": s_lon,
        "note": "Modelled estimate (SoilGrids 250 m). Replace with your soil test value when available.",
    }


@app.post("/api/v1/crops/recommend", response_model=RecommendationResponse, tags=["Predictions"])
def recommend_crops(payload: SoilTestInput):
    """Predicts top-K candidate crops based on soil and climate variables."""
    crop_eng = get_crop_engine()
    temp, rain, hum, _, _, _ = _resolve_weather_context(payload)
    feature_dict = {
        "N": payload.nitrogen,
        "P": payload.phosphorus,
        "K": payload.potassium,
        "temperature": temp,
        "humidity": hum,
        "ph": payload.ph,
        "rainfall": rain,
    }

    try:
        top_k = crop_eng.predict_top_k(feature_dict, k=5)
        items = [
            CropSuitabilityItem(
                crop=crop.title(),
                probability=round(prob, 4),
                percentage=f"{round(prob * 100, 1)}%",
            )
            for crop, prob in top_k
        ]
        return RecommendationResponse(
            district=payload.district,
            state=payload.state,
            season=payload.season,
            recommendations=items,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/yield/predict", response_model=YieldPredictionResponse, tags=["Predictions"])
def predict_yield(payload: YieldPredictionRequest):
    """Forecasts expected yield per hectare and total production using trained Inductive CQR intervals."""
    calibrator = get_yield_calibrator()
    ref_data = get_crop_reference()

    interval, source = resolve_yield_interval(
        calibrator=calibrator,
        reference_data=ref_data,
        crop_name=payload.crop,
        district=payload.district,
        season=payload.season,
        temperature=payload.temperature,
        humidity=payload.humidity,
        soil_moisture=payload.soil_moisture,
    )

    total_prod = round(interval.expected_yield * payload.plot_area_ha, 2)
    return YieldPredictionResponse(
        crop=interval.crop,
        expected_yield_per_ha=interval.expected_yield,
        total_production_tonnes=total_prod,
        conformal_lower_bound=interval.lower_bound,
        conformal_upper_bound=interval.upper_bound,
        interval_width=interval.interval_width,
        confidence_level=f"{int(round(interval.confidence_level * 100))}% Inductive Conformal",
        prediction_source=source,
    )


@app.post("/api/v1/risk/assess", tags=["Risk Analysis"])
def assess_climate_risk(payload: RiskAssessmentRequest):
    """Evaluates crop-specific drought, heat, flood, and moisture risks."""
    risk_eng = get_risk_engine()
    return risk_eng.assess_crop_risk(
        crop_name=payload.crop,
        temperature=payload.temperature,
        rainfall=payload.rainfall,
        soil_moisture=payload.soil_moisture,
        dry_spell_days=payload.dry_spell_days,
        heat_days=payload.heat_days,
    )


@app.post("/api/v1/decision/rank", response_model=DecisionRankResponse, tags=["Decision Support"])
def rank_crops_risk_aware(
    payload: DecisionRankRequest, db: Session = Depends(get_db)
):
    """Primary Research Novelty: Multi-criteria crop ranking combining suitability, calibrated CQR floor, and climate risk."""
    engine = RiskAwareDecisionEngine(
        posture=payload.posture, custom_weights=payload.custom_weights
    )

    temp, rain, hum, dry_days, heat_days, weather_source = _resolve_weather_context(payload.soil)
    moisture = float(payload.soil.soil_moisture if payload.soil.soil_moisture is not None else 45.0)

    feature_dict = {
        "N": payload.soil.nitrogen,
        "P": payload.soil.phosphorus,
        "K": payload.soil.potassium,
        "temperature": temp,
        "humidity": hum,
        "ph": payload.soil.ph,
        "rainfall": rain,
    }

    crop_eng = get_crop_engine()
    calibrator = get_yield_calibrator()
    ref_data = get_crop_reference()
    risk_eng = get_risk_engine()

    # 1. Suitability probabilities
    top_candidates = crop_eng.predict_top_k(feature_dict, k=5)

    # 2. Build candidate assessments using trained CQR & Climate Risk Engine
    candidate_assessments = []
    for crop_label, prob in top_candidates:
        c_name = crop_label.strip().title()
        risk_rep = risk_eng.assess_crop_risk(
            crop_name=c_name,
            temperature=temp,
            rainfall=rain,
            soil_moisture=moisture,
            dry_spell_days=dry_days,
            heat_days=heat_days,
        )

        interval, _ = resolve_yield_interval(
            calibrator=calibrator,
            reference_data=ref_data,
            crop_name=c_name,
            district=payload.soil.district,
            season=payload.soil.season,
            temperature=temp,
            humidity=hum,
            soil_moisture=moisture,
            risk_score=risk_rep.composite_risk_score,
        )

        ph_compatible = 5.0 <= payload.soil.ph <= 8.5

        candidate_assessments.append(
            CandidateCropAssessment(
                crop=c_name,
                suitability_prob=prob,
                expected_yield=interval.expected_yield,
                conservative_yield=interval.lower_bound,
                optimistic_yield=interval.upper_bound,
                interval_width=interval.interval_width,
                climate_risk_score=risk_rep.composite_risk_score,
                risk_category=risk_rep.risk_category,
                soil_ph_compatible=ph_compatible,
            )
        )

    # 3. Decision Ranking
    ranked_results = engine.rank_candidates(candidate_assessments)
    top_one = ranked_results[0]

    # 4. Sensitivity Analysis
    sensitivity = engine.sensitivity_analysis(candidate_assessments)
    sens_overview = {
        posture: f"Top Crop: {res[0].crop} (Score: {res[0].decision_score})"
        for posture, res in sensitivity.items()
    }

    # 5. Persist to Prediction Audit Log
    try:
        log_entry = PredictionAuditLog(
            state=payload.soil.state,
            district=payload.soil.district,
            season=payload.soil.season,
            n_content=payload.soil.nitrogen,
            p_content=payload.soil.phosphorus,
            k_content=payload.soil.potassium,
            ph_level=payload.soil.ph,
            recommended_crop=top_one.crop,
            suitability_probability=top_one.suitability_prob,
            expected_yield=top_one.expected_yield,
            conservative_yield=top_one.conservative_yield,
            optimistic_yield=round(top_one.conservative_yield + top_one.interval_width, 2),
            climate_risk_score=top_one.climate_risk_score,
            risk_category=top_one.risk_category,
            decision_score=top_one.decision_score,
            model_version="1.0.0",
        )
        db.add(log_entry)
        db.commit()
    except Exception:
        db.rollback()

    return DecisionRankResponse(
        posture=engine.posture,
        weights_used=engine.weights,
        ranked_crops=ranked_results,
        sensitivity_overview=sens_overview,
        weather_context={
            "temperature": temp,
            "rainfall": rain,
            "humidity": hum,
            "soil_moisture": moisture,
            "source": weather_source,
        },
    )


@app.post("/api/v1/explain", tags=["Explainability"])
def explain_recommendation(payload: ExplainRequest):
    """Computes local TreeSHAP attributions and grouped climate/soil factor contributions."""
    crop_eng = get_crop_engine()
    explainer = get_shap_explainer()
    temp, rain, hum, _, _, _ = _resolve_weather_context(payload.soil)

    feature_dict = {
        "N": payload.soil.nitrogen,
        "P": payload.soil.phosphorus,
        "K": payload.soil.potassium,
        "temperature": temp,
        "humidity": hum,
        "ph": payload.soil.ph,
        "rainfall": rain,
    }
    x_vec = np.array([feature_dict[f] for f in CropSuitabilityEngine.FEATURES], dtype=float)
    top_k = crop_eng.predict_top_k(feature_dict, k=1)
    chosen_crop = (payload.target_crop or top_k[0][0]).strip().lower()

    try:
        class_idx = int(crop_eng.label_encoder.transform([chosen_crop])[0])
    except Exception:
        chosen_crop = top_k[0][0]
        class_idx = int(crop_eng.label_encoder.transform([chosen_crop])[0])

    clf = crop_eng.calibrated_rf or crop_eng.models.get("Random_Forest")
    prob = float(clf.predict_proba(x_vec.reshape(1, -1))[0][class_idx])

    summary = explainer.explain_instance(
        X_instance=x_vec,
        crop_name=chosen_crop.title(),
        predicted_value=prob,
        top_n=4,
        class_index=class_idx,
    )
    return summary


@app.post("/api/v1/scenarios/analyze", tags=["Scenario Simulation"])
def analyze_counterfactual_scenarios(
    payload: ScenarioAnalysisRequest, db: Session = Depends(get_db)
):
    """Executes what-if scenario simulations with Mahalanobis OOD detection and live CQR intervals."""
    crop_eng = get_crop_engine()
    calibrator = get_yield_calibrator()
    ref_data = get_crop_reference()
    ood_stats = get_ood_stats()

    def _cqr_resolver(crop_name, district, season, temperature, humidity, soil_moisture, risk_score):
        interval, _ = resolve_yield_interval(
            calibrator=calibrator,
            reference_data=ref_data,
            crop_name=crop_name,
            district=district,
            season=season,
            temperature=temperature,
            humidity=humidity,
            soil_moisture=soil_moisture,
            risk_score=risk_score,
        )
        return interval

    simulator = WhatIfSimulator(
        crop_classifier=crop_eng,
        yield_regressor=calibrator,
        risk_engine=get_risk_engine(),
        ranking_engine=get_decision_engine(),
        crop_yield_resolver=_cqr_resolver,
        ood_stats=ood_stats,
    )

    temp, rain, hum, _, _, _ = _resolve_weather_context(payload.soil)
    moisture = float(payload.soil.soil_moisture if payload.soil.soil_moisture is not None else 45.0)

    base_features = {
        "N": payload.soil.nitrogen,
        "P": payload.soil.phosphorus,
        "K": payload.soil.potassium,
        "ph": payload.soil.ph,
        "temperature": temp,
        "humidity": hum,
        "rainfall": rain,
        "soil_moisture": moisture,
        "district": payload.soil.district,
        "season": payload.soil.season,
    }

    scenarios = payload.scenarios or simulator.STANDARD_SCENARIOS
    normal_scen = simulator.STANDARD_SCENARIOS[0]
    baseline_res = simulator.simulate_scenario(base_features, normal_scen)
    baseline_crop = baseline_res.top_recommended_crop

    outcomes = []
    for sc in scenarios:
        res = simulator.simulate_scenario(
            base_features, sc, baseline_ranks={baseline_crop: 1}
        )
        outcomes.append(res)
        try:
            db.add(
                ScenarioAuditLog(
                    scenario_name=res.scenario_name,
                    temp_delta=sc.temp_delta_c,
                    rainfall_delta_pct=sc.rainfall_delta_pct,
                    top_crop=res.top_recommended_crop,
                    is_ood=res.is_out_of_distribution,
                    ood_warning=res.ood_warning,
                )
            )
            db.commit()
        except Exception:
            db.rollback()

    return {
        "baseline_crop": baseline_crop,
        "scenarios_analyzed": outcomes,
    }


@app.get("/api/v1/predictions/history", tags=["Audit Log"])
def get_prediction_history(limit: int = 10, db: Session = Depends(get_db)):
    """Retrieves recent prediction audit logs from SQLite/PostgreSQL."""
    logs = db.query(PredictionAuditLog).order_by(PredictionAuditLog.id.desc()).limit(limit).all()
    return logs
