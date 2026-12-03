"""AgroIntel: Interactive Research & Farmer Decision-Support Dashboard.

Integrates live ML pipelines with zero hardcoded results:
- Farmer Input, District Geocoding & WeatherClient Defaults
- Calibrated Crop Suitability + Inductive CQR Yield Prediction Intervals
- Agronomic Climate-Risk Profiling (Drought, Heat, Waterlogging, Moisture)
- Primary Novelty: Uncertainty-Calibrated, Risk-Aware Crop Selection
- TreeSHAP Explainability & Grouped Collinearity Attributions
- Constrained Counterfactual What-If Simulator with Mahalanobis OOD Gating
- Empirical Ablation & CQR Subgroup Coverage Dashboard (loaded from results_e1_e7.json)
"""

import json
import os
import numpy as np
import pandas as pd
import streamlit as st

from AgroIntel.src.decision.ranking_engine import (
    CandidateCropAssessment,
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
from AgroIntel.src.weather.geo_mapping import get_district_coordinates
from AgroIntel.src.weather.weather_client import WeatherClient

# Page Configuration
st.set_page_config(
    page_title="AgroIntel | Research & Decision Support",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🌱 AgroIntel")
st.subheader("An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System")
st.markdown(
    """
    **Primary Novelty:** *Uncertainty-Calibrated, Risk-Aware Crop Selection*  
    Combines **Calibrated Crop Suitability**, **Inductive Conformal Yield Intervals (CQR)**, **Agronomic Climate-Risk Assessment**, and **TreeSHAP Explainability**.
    """
)


@st.cache_resource
def load_system_engines():
    crop_engine, calibrator, ref_data, ood_stats = load_or_build_artifacts()
    risk_eng = ClimateRiskEngine()
    wc = WeatherClient()
    clf = crop_engine.calibrated_rf or crop_engine.models.get("Random_Forest")
    explainer = AgroIntelExplainer(clf, feature_names=CropSuitabilityEngine.FEATURES)
    return crop_engine, calibrator, ref_data, ood_stats, risk_eng, wc, explainer


crop_engine, calibrator, ref_data, ood_stats, risk_engine, weather_client, explainer = load_system_engines()

# Sidebar: Farmer & Soil Input Controls
st.sidebar.header("📍 Location & Farm Context")
state = st.sidebar.selectbox("State", ["Karnataka", "Maharashtra", "Andhra Pradesh", "Tamil Nadu", "Uttar Pradesh"])
district = st.sidebar.selectbox("District", ["Bagalkot", "Belgaum", "Dharwad", "Ahmednagar", "Pune", "Anantapur", "Coimbatore"])
season = st.sidebar.selectbox("Season", ["Kharif", "Rabi", "Summer", "Whole Year"])
plot_area = st.sidebar.number_input("Cultivated Plot Area (Hectares)", min_value=0.5, max_value=50.0, value=2.5, step=0.5)

coords = get_district_coordinates(district)
lat, lon = coords if coords else (16.17, 75.66)
weather_summary = weather_client.get_seasonal_weather(
    latitude=lat, longitude=lon, start_date="2014-06-01", end_date="2014-09-30", district_name=district, use_network=False
)

st.sidebar.header("🧪 Soil Health Parameters")
col_s1, col_s2 = st.sidebar.columns(2)
with col_s1:
    nitrogen = st.number_input("Nitrogen (N) kg/ha", min_value=0.0, max_value=250.0, value=85.0)
    potassium = st.number_input("Potassium (K) kg/ha", min_value=0.0, max_value=250.0, value=42.0)
with col_s2:
    phosphorus = st.number_input("Phosphorus (P) kg/ha", min_value=0.0, max_value=250.0, value=55.0)
    ph = st.number_input("Soil pH", min_value=3.5, max_value=9.5, value=6.8, step=0.1)

st.sidebar.header("🌦️ Climate & Moisture Context")
temperature = st.sidebar.slider("Mean Temperature (°C)", 12.0, 44.0, float(round(weather_summary.mean_temperature, 1)), 0.5)
rainfall = st.sidebar.slider("Seasonal Rainfall (mm)", 100.0, 2500.0, float(round(weather_summary.total_rainfall, 0)), 25.0)
humidity = st.sidebar.slider("Relative Humidity (%)", 20.0, 95.0, float(round(weather_summary.mean_humidity, 1)), 1.0)
soil_moisture = st.sidebar.slider("Volumetric Soil Moisture (%)", 10.0, 90.0, 48.0)

st.sidebar.header("⚖️ Decision Posture")
posture = st.sidebar.radio(
    "Select Decision Profile:",
    ["Balanced (Default)", "Risk-Averse (Smallholder)", "Yield-Maximizing (Commercial)"],
    index=0,
)
posture_key = "Balanced"
if "Risk-Averse" in posture:
    posture_key = "Risk_Averse"
elif "Yield-Maximizing" in posture:
    posture_key = "Yield_Maximizing"

decision_engine = RiskAwareDecisionEngine(posture=posture_key)

# Prepare inference inputs
soil_dict = {
    "N": nitrogen,
    "P": phosphorus,
    "K": potassium,
    "temperature": temperature,
    "humidity": humidity,
    "ph": ph,
    "rainfall": rainfall,
}

top_candidates = crop_engine.predict_top_k(soil_dict, k=5)

candidate_assessments = []
yield_sources = {}
risk_reports = {}
for crop_label, prob in top_candidates:
    c_name = crop_label.strip().title()
    risk_rep = risk_engine.assess_crop_risk(
        crop_name=c_name,
        temperature=temperature,
        rainfall=rainfall,
        soil_moisture=soil_moisture,
        dry_spell_days=weather_summary.dry_spell_max_days,
        heat_days=weather_summary.heat_days_above_35,
    )
    risk_reports[c_name] = risk_rep

    interval, src = resolve_yield_interval(
        calibrator=calibrator,
        reference_data=ref_data,
        crop_name=c_name,
        district=district,
        season=season,
        temperature=temperature,
        humidity=humidity,
        soil_moisture=soil_moisture,
        risk_score=risk_rep.composite_risk_score,
    )
    yield_sources[c_name] = src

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
            soil_ph_compatible=(5.0 <= ph <= 8.5),
        )
    )

ranked_results = decision_engine.rank_candidates(candidate_assessments)

# Navigation Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Risk-Aware Recommendations & SHAP",
    "🔮 Calibrated Yield & Conformal Intervals",
    "⛈️ Climate-Risk Profile",
    "🧪 What-If Scenario Analysis",
    "📊 Research Metrics & Ablations",
])

# --- TAB 1: Risk-Aware Recommendations + TreeSHAP ---
with tab1:
    st.markdown("### 🌾 Primary Novelty: Uncertainty-Calibrated Crop Ranking")
    st.markdown(
        f"**Decision Formula:** $S(c) = \\alpha \\widetilde{{P}}(c) + \\beta \\widetilde{{L}}(c) - \\gamma R(c) - \\delta \\widetilde{{U}}(c)$  \n"
        f"**Current Posture:** `{posture_key}` | "
        f"Weights: $\\alpha={decision_engine.weights['alpha']}$, $\\beta={decision_engine.weights['beta']}$, "
        f"$\\gamma={decision_engine.weights['gamma']}$, $\\delta={decision_engine.weights['delta']}$"
    )

    cols = st.columns(len(ranked_results))
    for idx, r in enumerate(ranked_results):
        with cols[idx]:
            st.metric(
                label=f"Rank #{r.rank}: {r.crop}",
                value=f"Score: {r.decision_score}",
                delta=f"Rank Shift: {r.rank_change_vs_prob:+d}" if r.rank_change_vs_prob != 0 else "Baseline Rank",
            )
            st.caption(f"Suitability: **{round(r.suitability_prob*100, 1)}%**")
            st.caption(f"Conservative Floor: **{r.conservative_yield} t/ha**")
            st.caption(f"Climate Risk: **{r.risk_category}** ({r.climate_risk_score})")

    st.markdown("---")
    st.markdown("#### Detailed Decision Comparison Table")
    table_data = []
    for r in ranked_results:
        table_data.append({
            "Rank": r.rank,
            "Crop": r.crop,
            "Decision Score S(c)": r.decision_score,
            "Suitability Prob P(c)": f"{round(r.suitability_prob*100, 1)}%",
            "Prob-Only Rank": r.prob_rank,
            "Expected Yield (t/ha)": r.expected_yield,
            "Conservative Yield (t/ha)": r.conservative_yield,
            "Yield Source": yield_sources.get(r.crop, "CQR_Model"),
            "Climate Risk": f"{r.risk_category} ({r.climate_risk_score})",
            "Reasoning": r.explanation,
        })
    st.dataframe(pd.DataFrame(table_data), use_container_width=True)

    st.markdown("#### 🔍 Local TreeSHAP Explanation for Top Recommended Crop")
    top_crop_lower = ranked_results[0].crop.strip().lower()
    try:
        class_idx = int(crop_engine.label_encoder.transform([top_crop_lower])[0])
    except Exception:
        class_idx = 0
    x_vec = np.array([soil_dict[f] for f in CropSuitabilityEngine.FEATURES], dtype=float)
    shap_summary = explainer.explain_instance(
        X_instance=x_vec,
        crop_name=ranked_results[0].crop,
        predicted_value=ranked_results[0].suitability_prob,
        top_n=4,
        class_index=class_idx,
    )
    scol1, scol2 = st.columns(2)
    with scol1:
        st.markdown("**Top Feature Drivers (TreeSHAP)**")
        for item in shap_summary.top_positive_features:
            st.write(f"🟢 `{item.feature}` = {item.feature_value} → **+{item.shap_value}**")
        for item in shap_summary.top_negative_features:
            st.write(f"🔴 `{item.feature}` = {item.feature_value} → **{item.shap_value}**")
    with scol2:
        st.markdown("**Grouped Collinearity Contributions**")
        st.bar_chart(pd.Series(shap_summary.grouped_contributions))
    st.caption(shap_summary.collinearity_notes)

# --- TAB 2: Calibrated Yield & Conformal Intervals ---
with tab2:
    st.markdown("### 🔮 Calibrated Yield Intervals (80% Conformalized Quantile Regression)")
    st.markdown("Uses trained quantile regressors calibrated via split conformal inference on 2011–2012 records.")

    interval_chart_data = []
    for r in ranked_results:
        total_p = round(r.expected_yield * plot_area, 2)
        interval_chart_data.append({
            "Crop": r.crop,
            "Conservative Bound (10th)": r.conservative_yield,
            "Expected Yield (50th)": r.expected_yield,
            "Optimistic Bound (90th)": round(r.conservative_yield + r.interval_width, 2),
            "Estimated Farm Production (Tonnes)": total_p,
        })
    df_chart = pd.DataFrame(interval_chart_data).set_index("Crop")
    st.bar_chart(df_chart[["Conservative Bound (10th)", "Expected Yield (50th)", "Optimistic Bound (90th)"]])

    st.info(
        f"💡 Based on your cultivated plot area of **{plot_area} hectares**, the top crop (**{ranked_results[0].crop}**) "
        f"has an expected harvest of **{round(ranked_results[0].expected_yield * plot_area, 1)} Metric Tonnes**, "
        f"with a calibrated safety floor of **{round(ranked_results[0].conservative_yield * plot_area, 1)} Metric Tonnes**."
    )

# --- TAB 3: Climate-Risk Profile ---
with tab3:
    st.markdown("### ⛈️ Crop-Specific Climate-Risk Assessment")
    selected_crop = st.selectbox("Inspect Crop Risk Profile", [r.crop for r in ranked_results], index=0)
    risk_report = risk_reports[selected_crop]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Drought Stress Index", risk_report.drought_score)
    c2.metric("Heat Stress Index", risk_report.heat_score)
    c3.metric("Excess Rainfall Index", risk_report.excess_rain_score)
    c4.metric("Moisture Deficit Index", risk_report.moisture_deficit_score)

    st.markdown(f"**Primary Driver:** `{risk_report.primary_risk_factor}` | **Overall Rating:** `{risk_report.risk_category}` (`{risk_report.composite_risk_score}`)")
    st.markdown("**Triggering Diagnostic Factors:**")
    if risk_report.triggering_indicators:
        for tr in risk_report.triggering_indicators:
            st.write(f"- {tr}")
    else:
        st.write("- All assessed agro-climatic stressors remain within optimal physiological ranges.")

# --- TAB 4: What-If Scenario Analysis ---
with tab4:
    st.markdown("### 🧪 Constrained Counterfactual Scenario Analysis (with Mahalanobis OOD Gating)")
    col_w1, col_w2, col_w3 = st.columns(3)
    with col_w1:
        temp_shift = st.slider("Temperature Perturbation (°C)", -5.0, 8.0, 2.0, 0.5)
    with col_w2:
        rain_shift_pct = st.slider("Rainfall Adjustment (%)", -60, 60, -25, 5)
    with col_w3:
        moisture_shift_pct = st.slider("Soil Moisture Adjustment (%)", -40, 40, -10, 5)

    def _cqr_resolver(crop_name, dist, seas, temp_val, hum_val, moist_val, risk_sc):
        interval, _ = resolve_yield_interval(
            calibrator=calibrator,
            reference_data=ref_data,
            crop_name=crop_name,
            district=dist,
            season=seas,
            temperature=temp_val,
            humidity=hum_val,
            soil_moisture=moist_val,
            risk_score=risk_sc,
        )
        return interval

    simulator = WhatIfSimulator(
        crop_classifier=crop_engine,
        yield_regressor=calibrator,
        risk_engine=risk_engine,
        ranking_engine=decision_engine,
        crop_yield_resolver=_cqr_resolver,
        ood_stats=ood_stats,
    )

    custom_scen = ScenarioInput(
        scenario_name="Interactive Perturbation",
        rainfall_delta_pct=rain_shift_pct / 100.0,
        temp_delta_c=temp_shift,
        soil_moisture_delta_pct=moisture_shift_pct / 100.0,
        description="User-defined interactive climate stress simulation.",
    )
    base_feats = {**soil_dict, "soil_moisture": soil_moisture, "district": district, "season": season}
    baseline_ranks = {r.crop: r.rank for r in ranked_results}
    outcome = simulator.simulate_scenario(base_feats, custom_scen, baseline_ranks=baseline_ranks)

    if outcome.is_out_of_distribution:
        st.error(
            f"⚠️ **Out-of-Distribution (OOD) Warning** ($D_M = {outcome.mahalanobis_distance}$ > threshold ${outcome.ood_threshold}$): {outcome.ood_warning}"
        )
    else:
        st.success(
            f"✅ Within training manifold ($D_M = {outcome.mahalanobis_distance} \\le {outcome.ood_threshold}$): "
            f"Temp = {outcome.input_temperature}°C, Rain = {outcome.input_rainfall} mm, Moisture = {outcome.input_soil_moisture}%"
        )

    st.metric(
        "Perturbed Top Recommendation",
        f"{outcome.top_recommended_crop} ({outcome.top_crop_risk_category} Risk)",
        delta=f"Expected Yield: {outcome.top_crop_expected_yield} t/ha | Interval: {outcome.top_crop_interval}",
    )
    if outcome.rank_shifts:
        st.write("**Rank Shifts vs Baseline:**", outcome.rank_shifts)

# --- TAB 5: Research Metrics & Ablations ---
with tab5:
    st.markdown("### 📊 Live Empirical Research Benchmarks (from `results_e1_e7.json`)")
    results_path = "AgroIntel/experiments/results_e1_e7.json"
    if os.path.exists(results_path):
        with open(results_path, "r") as f:
            exp_data = json.load(f)

        e2_raw = exp_data.get("E2_Raw_Unharmonized_Audit", {}).get("Random_Forest", {})
        e2a = exp_data.get("E2_Yield_Prediction_Without_Area", {}).get("Random_Forest", {})
        e2b = exp_data.get("E2_Yield_Prediction_With_Area", {}).get("Random_Forest", {})
        e3 = exp_data.get("E3_Weather_Integrated", {}).get("Random_Forest", {})
        e4 = exp_data.get("E4_Temporal_Features", {}).get("Random_Forest", {})
        e5 = exp_data.get("E5_Lag_History", {}).get("Random_Forest", {})

        rows = []
        for label, m in [
            ("E2-Raw: Unharmonized Bronze", e2_raw),
            ("E2-A: Silver Unit-Harmonized (No Area)", e2a),
            ("E2-B: Silver With Area (Ablation)", e2b),
            ("E3: E2-A + WeatherClient Context", e3),
            ("E4: E3 + Temporal GDD & Stress", e4),
            ("E5: E4 + Lagged Yield History", e5),
        ]:
            if m:
                rows.append({
                    "Experiment": label,
                    "MAE (t/ha)": round(m.get("mae", 0), 4),
                    "RMSE (t/ha)": round(m.get("rmse", 0), 4),
                    "R2": round(m.get("r2", 0), 4),
                    "RMSE/MAE Ratio": round(m.get("rmse_mae_ratio", 0), 2),
                })
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

        e6 = exp_data.get("E6_Conformal_Calibration", {})
        if e6:
            st.markdown("#### Conformal Interval Calibration (80% Nominal Target on 2013–2014 Holdout)")
            c_df = pd.DataFrame([
                {"Metric": "Nominal Target Coverage", "Value": f"{round(e6.get('nominal_coverage', 0.8)*100, 1)}%"},
                {"Metric": "Empirical Coverage (PICP)", "Value": f"{round(e6.get('empirical_picp', 0)*100, 2)}%"},
                {"Metric": "Mean Interval Width (MPIW)", "Value": f"{round(e6.get('mpiw', 0), 2)} t/ha"},
                {"Metric": "Winkler Interval Score", "Value": f"{round(e6.get('winkler_score', 0), 2)}"},
                {"Metric": "Conformal Margin (Q_hat)", "Value": f"{round(e6.get('q_margin', 0), 4)} t/ha"},
            ])
            st.dataframe(c_df, use_container_width=True)
    else:
        st.warning("Run `python AgroIntel/experiments/run_experiments.py` to generate live empirical benchmarks.")
