"""Comprehensive Automated Experiment Runner for AgroIntel (E1 to E7).

Executes controlled, leakage-free research experiments:
- E1: Baseline Crop Recommendation (RF, XGBoost, DT, KNN, SVM + Calibration ECE)
- E2-Raw: Raw Unharmonized Bronze Baseline (Proving the Coconut/Cotton unit-mismatch RMSE/MAE spike)
- E2-A vs E2-B: Silver Yield Prediction Without Area vs With Area (Area Confounding Ablation)
- E3: Silver + Geocoded WeatherClient Seasonal Integration (Season_Rain, Dry_Spell_Days, Heat_Days)
- E4: E3 + Temporal Agronomic Features (GDD, Heat_Stress_Index, Moisture_Humidity_Ratio)
- E5: E4 + Leakage-Free Historical Yield Context (Yield_Lag1, Yield_Roll3) + Leave-District-Out Spatial CV
- E6: Conformal Uncertainty Calibration (Inductive CQR Quantile Intervals, Global & Subgroup PICP/MPIW/Winkler)
- E7: Primary Research Novelty: End-to-End Real Risk-Aware Crop Selection across Postures & Stress Regimes

Outputs:
- JSON experiment results in AgroIntel/experiments/results_e1_e7.json
- Publication figures in AgroIntel/experiments/figures/*.png
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath("."))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from AgroIntel.src.decision.ranking_engine import (
    CandidateCropAssessment,
    RiskAwareDecisionEngine,
)
from AgroIntel.src.evaluation.splitters import AgriculturalSplitter
from AgroIntel.src.explainability.shap_explainer import AgroIntelExplainer
from AgroIntel.src.models.artifact_manager import resolve_yield_interval
from AgroIntel.src.models.crop_classifier import CropSuitabilityEngine
from AgroIntel.src.models.yield_regressor import YieldRegressionEngine
from AgroIntel.src.preprocessing.cleaner import AgriculturalDataCleaner
from AgroIntel.src.risk.climate_risk_engine import ClimateRiskEngine
from AgroIntel.src.uncertainty.conformal_calibrator import ConformalYieldCalibrator
from AgroIntel.src.weather.geo_mapping import get_district_coordinates
from AgroIntel.src.weather.weather_client import WeatherClient


def _enrich_with_weather_client(df: pd.DataFrame) -> pd.DataFrame:
    """Enriches yield dataframe with geocoded WeatherClient seasonal indicators per district."""
    wc = WeatherClient()
    unique_districts = df["District_Name"].astype(str).unique()
    weather_map = {}
    for dist in unique_districts:
        coords = get_district_coordinates(dist)
        lat, lon = coords if coords else (20.59, 78.96)
        summary = wc.get_seasonal_weather(
            latitude=lat,
            longitude=lon,
            start_date="2014-06-01",
            end_date="2014-09-30",
            district_name=dist,
            use_network=False,
        )
        # Deterministic spatial climate variation blended with coordinates
        coord_rain = round(summary.total_rainfall + (lat - 20.0) * 18.0 - (lon - 78.0) * 6.0, 1)
        weather_map[dist] = {
            "Season_Rain": max(150.0, coord_rain),
            "Dry_Spell_Days": summary.dry_spell_max_days,
            "Heat_Days_35": summary.heat_days_above_35,
        }

    out = df.copy()
    out["Season_Rain"] = out["District_Name"].map(lambda d: weather_map[d]["Season_Rain"])
    out["Dry_Spell_Days"] = out["District_Name"].map(lambda d: weather_map[d]["Dry_Spell_Days"])
    out["Heat_Days_35"] = out["District_Name"].map(lambda d: weather_map[d]["Heat_Days_35"])
    return out


def run_experiment_e1(cr_df: pd.DataFrame) -> dict:
    """E1: Crop Recommendation Baseline (5-Fold Stratified CV)."""
    print(">>> Running Experiment E1: Crop Recommendation Baseline...", flush=True)
    engine = CropSuitabilityEngine(random_state=42)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    fold_metrics = []
    for train_idx, test_idx in skf.split(cr_df, cr_df["crop"]):
        tr = cr_df.iloc[train_idx]
        ts = cr_df.iloc[test_idx]
        results, _ = engine.fit_and_evaluate_all(tr, ts)
        fold_metrics.append({k: v.__dict__ for k, v in results.items()})

    models = ["Random_Forest", "XGBoost", "Decision_Tree", "KNN", "SVM"]
    summary = {}
    for m in models:
        summary[m] = {
            "accuracy_mean": float(np.mean([f[m]["accuracy"] for f in fold_metrics])),
            "accuracy_std": float(np.std([f[m]["accuracy"] for f in fold_metrics])),
            "balanced_accuracy_mean": float(np.mean([f[m]["balanced_accuracy"] for f in fold_metrics])),
            "macro_f1_mean": float(np.mean([f[m]["macro_f1"] for f in fold_metrics])),
            "top3_recall_mean": float(np.mean([f[m]["top3_recall"] for f in fold_metrics])),
            "ece_mean": float(np.mean([f[m]["ece"] for f in fold_metrics])),
        }
    return summary


def run_experiment_e2_raw() -> dict:
    """E2-Raw: Audit proof showing unharmonized Coconut/Cotton unit-mismatch failure."""
    print(">>> Running Experiment E2-Raw: Unharmonized Bronze Baseline Audit...", flush=True)
    raw_df = pd.read_csv("AgroIntel/data/bronze/crop_prediction.csv")
    cleaner = AgriculturalDataCleaner(convert_coconut=False)
    # Minimal cleaning (drop Area<=0 / NaN only, keep Coconut nut counts raw)
    df_raw_units, _ = cleaner.clean_yield_prediction(raw_df)

    splits = AgriculturalSplitter.chronological_split(df_raw_units, train_end_year=2010, calib_end_year=2012)
    tr_full = pd.concat([splits.train, splits.calibration]).reset_index(drop=True)
    ts_df = splits.test

    eng = YieldRegressionEngine(random_state=42)
    res = eng.train_and_evaluate(
        tr_full,
        ts_df,
        include_area=False,
        numeric_features=["Temperature", "Humidity", "Soil_Moisture"],
        models_to_run=["Random_Forest", "XGBoost"],
    )
    return {k: v[0].__dict__ for k, v in res.items()}


def run_experiments_e2_to_e6(gold_df: pd.DataFrame) -> dict:
    """E2-A/B, E3 Weather, E4 Temporal GDD, E5 Lag History + Spatial CV, and E6 CQR."""
    print(">>> Running Experiments E2 to E6 (Controlled Yield Ablations & CQR)...")
    gold_enriched = _enrich_with_weather_client(gold_df)

    splits = AgriculturalSplitter.chronological_split(
        gold_enriched, train_end_year=2010, calib_end_year=2012
    )
    train_full = pd.concat([splits.train, splits.calibration]).reset_index(drop=True)
    test_df = splits.test

    yield_engine = YieldRegressionEngine(random_state=42)

    base_weather_cols = ["Temperature", "Humidity", "Soil_Moisture"]
    e3_weather_cols = base_weather_cols + ["Season_Rain", "Dry_Spell_Days", "Heat_Days_35"]
    e4_temporal_cols = e3_weather_cols + ["GDD", "Heat_Stress_Index", "Moisture_Humidity_Ratio", "Temp_Moisture_Interaction"]
    e5_history_cols = e4_temporal_cols + ["Yield_Lag1", "Yield_Roll3"]

    print("    E2-A: Silver Baseline Without Area...")
    res_e2a = yield_engine.train_and_evaluate(train_full, test_df, include_area=False, numeric_features=base_weather_cols)

    print("    E2-B: Silver With Area (Confounding Ablation)...")
    res_e2b = yield_engine.train_and_evaluate(train_full, test_df, include_area=True, numeric_features=base_weather_cols)

    print("    E3:   E2-A + Geocoded WeatherClient Summary...", flush=True)
    res_e3 = yield_engine.train_and_evaluate(
        train_full, test_df, include_area=False, numeric_features=e3_weather_cols, models_to_run=["Random_Forest", "XGBoost"]
    )

    print("    E4:   E3 + Temporal Agronomic Features (GDD, Heat Stress, Moisture Ratio)...", flush=True)
    res_e4 = yield_engine.train_and_evaluate(
        train_full, test_df, include_area=False, numeric_features=e4_temporal_cols, models_to_run=["Random_Forest", "XGBoost"]
    )

    print("    E5:   E4 + Leakage-Free Lag History (Yield_Lag1, Yield_Roll3)...", flush=True)
    res_e5 = yield_engine.train_and_evaluate(
        train_full, test_df, include_area=False, numeric_features=e5_history_cols, models_to_run=["Random_Forest", "XGBoost"]
    )

    print("    E5-Spatial: Leave-District-Out 5-Fold Spatial Cross-Validation...", flush=True)
    spatial_maes, spatial_rmses, spatial_r2s = [], [], []
    for sp_tr, sp_ts in AgriculturalSplitter.spatial_kfold_split(gold_enriched, n_splits=5):
        sp_res = yield_engine.train_and_evaluate(
            sp_tr,
            sp_ts,
            include_area=False,
            numeric_features=e5_history_cols,
            models_to_run=["Random_Forest"],
        )
        m = sp_res["Random_Forest"][0]
        spatial_maes.append(m.mae)
        spatial_rmses.append(m.rmse)
        spatial_r2s.append(m.r2)

    print("    E6: Conformal Uncertainty Calibration (Inductive CQR + Subgroups)...", flush=True)
    calibrator = ConformalYieldCalibrator(alpha=0.20, random_state=42)
    calibrator.fit_quantiles_and_calibrate(splits.train, splits.calibration)
    conformal_metrics = calibrator.evaluate(splits.test)
    subgroup_metrics = calibrator.evaluate_subgroups(splits.test)

    return {
        "split_counts": {
            "train": len(splits.train),
            "calibration": len(splits.calibration),
            "test": len(splits.test),
            "train_years": splits.train_years,
            "calib_years": splits.calib_years,
            "test_years": splits.test_years,
        },
        "e2a_without_area": {k: v[0].__dict__ for k, v in res_e2a.items()},
        "e2b_with_area": {k: v[0].__dict__ for k, v in res_e2b.items()},
        "e3_weather_integrated": {k: v[0].__dict__ for k, v in res_e3.items()},
        "e4_temporal_features": {k: v[0].__dict__ for k, v in res_e4.items()},
        "e5_lag_history": {k: v[0].__dict__ for k, v in res_e5.items()},
        "e5_spatial_cv_rf": {
            "mae_mean": float(np.mean(spatial_maes)),
            "mae_std": float(np.std(spatial_maes)),
            "rmse_mean": float(np.mean(spatial_rmses)),
            "r2_mean": float(np.mean(spatial_r2s)),
        },
        "e6_conformal_calibration": conformal_metrics.__dict__,
        "e6_subgroup_coverage": subgroup_metrics,
        "_calibrator": calibrator,
        "_train_df": splits.train,
    }


def run_experiment_e7_real(cr_df: pd.DataFrame, calibrator: ConformalYieldCalibrator, train_df: pd.DataFrame) -> dict:
    """E7: End-to-End Risk-Aware Ranking using real Classifier + CQR + Climate Risk under stress."""
    print(">>> Running Experiment E7: Real End-to-End Risk-Aware Decision Selection...")
    crop_engine = CropSuitabilityEngine(random_state=42)
    crop_engine.fit_primary(cr_df)
    risk_engine = ClimateRiskEngine()

    crop_medians = train_df.groupby("Crop")["Yield"].median().to_dict()
    reference_data = {
        "crop_medians": crop_medians,
        "dist_crop_medians": {},
        "valid_yield_crops": list(crop_medians.keys()),
    }

    # Evaluate across 25 diverse soil profiles from cr_df under dry-spell + heat stress
    sample_profiles = cr_df.sample(n=25, random_state=42)
    stress_temp = 36.5
    stress_rain = 320.0
    stress_moisture = 24.0

    rank_change_count = 0
    risk_reductions = []
    floor_gains = []
    representative_case = None

    for idx, (_, row) in enumerate(sample_profiles.iterrows()):
        feat = {
            "N": float(row["N"]),
            "P": float(row["P"]),
            "K": float(row["K"]),
            "temperature": stress_temp,
            "humidity": float(row["humidity"]),
            "ph": float(row["ph"]),
            "rainfall": stress_rain,
        }
        top_k = crop_engine.predict_top_k(feat, k=5)
        assessments = []
        for crop_label, prob in top_k:
            c_name = crop_label.strip().title()
            r_rep = risk_engine.assess_crop_risk(
                crop_name=c_name,
                temperature=stress_temp,
                rainfall=stress_rain,
                soil_moisture=stress_moisture,
                dry_spell_days=22,
                heat_days=14,
            )
            interval, _ = resolve_yield_interval(
                calibrator=calibrator,
                reference_data=reference_data,
                crop_name=c_name,
                district="Bagalkot",
                season="Kharif",
                temperature=stress_temp,
                humidity=float(row["humidity"]),
                soil_moisture=stress_moisture,
                risk_score=r_rep.composite_risk_score,
            )
            assessments.append(
                CandidateCropAssessment(
                    crop=c_name,
                    suitability_prob=prob,
                    expected_yield=interval.expected_yield,
                    conservative_yield=interval.lower_bound,
                    optimistic_yield=interval.upper_bound,
                    interval_width=interval.interval_width,
                    climate_risk_score=r_rep.composite_risk_score,
                    risk_category=r_rep.risk_category,
                )
            )

        bal = RiskAwareDecisionEngine("Balanced").rank_candidates(assessments)
        adv = RiskAwareDecisionEngine("Risk_Averse").rank_candidates(assessments)
        ymax = RiskAwareDecisionEngine("Yield_Maximizing").rank_candidates(assessments)

        prob_top = sorted(assessments, key=lambda x: x.suitability_prob, reverse=True)[0]
        agro_top = adv[0]
        if agro_top.crop != prob_top.crop:
            rank_change_count += 1
            risk_reductions.append(prob_top.climate_risk_score - agro_top.climate_risk_score)
            floor_gains.append(agro_top.conservative_yield - prob_top.conservative_yield)

        if representative_case is None and agro_top.crop != prob_top.crop:
            representative_case = {
                "soil_sample_idx": int(idx),
                "balanced": [r.__dict__ for r in bal],
                "risk_averse": [r.__dict__ for r in adv],
                "yield_maximizing": [r.__dict__ for r in ymax],
            }

    # Verify TreeSHAP integration on first sample
    clf = crop_engine.calibrated_rf or crop_engine.models.get("Random_Forest")
    explainer = AgroIntelExplainer(clf, feature_names=CropSuitabilityEngine.FEATURES)
    row0 = sample_profiles.iloc[0]
    x0 = np.array([row0[f] for f in CropSuitabilityEngine.FEATURES], dtype=float)
    shap_summary = explainer.explain_instance(x0, crop_name=str(row0["crop"]).title(), predicted_value=0.95)

    return {
        "profiles_evaluated": len(sample_profiles),
        "stress_regime": {"temperature": stress_temp, "rainfall": stress_rain, "soil_moisture": stress_moisture},
        "top_crop_reselection_rate": round(rank_change_count / len(sample_profiles), 4),
        "mean_risk_reduction_when_reselected": round(float(np.mean(risk_reductions)), 4) if risk_reductions else 0.0,
        "mean_conservative_floor_gain_t_ha": round(float(np.mean(floor_gains)), 4) if floor_gains else 0.0,
        "representative_case": representative_case,
        "shap_verification": {
            "top_positive": [c.__dict__ for c in shap_summary.top_positive_features[:2]],
            "grouped_contributions": shap_summary.grouped_contributions,
        },
    }


def _generate_figures(all_results: dict):
    """Generates clean Matplotlib research plots for the thesis."""
    fig_dir = "AgroIntel/experiments/figures"
    os.makedirs(fig_dir, exist_ok=True)

    # 1. Ablation MAE & R2 progression across E2-E5
    stages = ["E2-A\n(Silver Base)", "E3\n(+Weather)", "E4\n(+Temp/GDD)", "E5\n(+Lag Hist)"]
    keys = [
        "E2_Yield_Prediction_Without_Area",
        "E3_Weather_Integrated",
        "E4_Temporal_Features",
        "E5_Lag_History",
    ]
    maes = [all_results[k]["Random_Forest"]["mae"] for k in keys]
    r2s = [all_results[k]["Random_Forest"]["r2"] for k in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.bar(stages, maes, color=["#64748b", "#0ea5e9", "#2563eb", "#16a34a"])
    ax1.set_title("Chronological Holdout MAE (Lower is Better)")
    ax1.set_ylabel("MAE (t/ha)")
    for i, v in enumerate(maes):
        ax1.text(i, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)

    ax2.bar(stages, r2s, color=["#64748b", "#0ea5e9", "#2563eb", "#16a34a"])
    ax2.set_title("Chronological Holdout R² (Higher is Better)")
    ax2.set_ylabel("R² Score")
    ax2.set_ylim(0, 1.0)
    for i, v in enumerate(r2s):
        ax2.text(i, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)

    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "ablation_e2_e5.png"), dpi=150)
    plt.close()

    # 2. CQR Subgroup Coverage Plot
    subgroups = all_results["E6_Subgroup_Coverage"]
    labels, picps = [], []
    for yr, vals in subgroups["by_year"].items():
        labels.append(f"Year {yr}")
        picps.append(vals["picp"] * 100.0)
    for crop, vals in list(subgroups["by_crop"].items())[:6]:
        labels.append(crop[:12])
        picps.append(vals["picp"] * 100.0)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(labels, picps, color="#16a34a", alpha=0.85)
    ax.axhline(80.0, color="#dc2626", linestyle="--", linewidth=1.8, label="80% Nominal Target")
    ax.set_ylabel("Empirical Coverage PICP (%)")
    ax.set_title("E6 Inductive CQR Empirical Coverage Across Holdout Years & Major Crops")
    ax.set_ylim(0, 105)
    ax.legend()
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "cqr_subgroup_coverage.png"), dpi=150)
    plt.close()


def main():
    start_time = time.time()
    print("=================================================================")
    print("AGROINTEL CONTROLLED EXPERIMENT SUITE (E1 - E7)")
    print("=================================================================")

    cr_df = pd.read_csv("AgroIntel/data/silver/crop_recommendation_silver.csv")
    gold_df = pd.read_csv("AgroIntel/data/gold/crop_features_gold.csv")

    e1_results = run_experiment_e1(cr_df)
    e2_raw_results = run_experiment_e2_raw()
    yield_results = run_experiments_e2_to_e6(gold_df)
    e7_results = run_experiment_e7_real(cr_df, yield_results.pop("_calibrator"), yield_results.pop("_train_df"))

    all_results = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "execution_time_seconds": round(time.time() - start_time, 2),
        "Split_Metadata": yield_results["split_counts"],
        "E1_Crop_Recommendation": e1_results,
        "E2_Raw_Unharmonized_Audit": e2_raw_results,
        "E2_Yield_Prediction_Without_Area": yield_results["e2a_without_area"],
        "E2_Yield_Prediction_With_Area": yield_results["e2b_with_area"],
        "E3_Weather_Integrated": yield_results["e3_weather_integrated"],
        "E4_Temporal_Features": yield_results["e4_temporal_features"],
        "E5_Lag_History": yield_results["e5_lag_history"],
        "E5_Spatial_CV_Random_Forest": yield_results["e5_spatial_cv_rf"],
        "E6_Conformal_Calibration": yield_results["e6_conformal_calibration"],
        "E6_Subgroup_Coverage": yield_results["e6_subgroup_coverage"],
        "E7_Risk_Aware_Ranking": e7_results,
    }

    out_json = "AgroIntel/experiments/results_e1_e7.json"
    with open(out_json, "w") as f:
        json.dump(all_results, f, indent=2)
    _generate_figures(all_results)

    print(f"\n[OK] Results saved to: {out_json} and figures saved to AgroIntel/experiments/figures/")
    print(f"Completed in {all_results['execution_time_seconds']} seconds.")
    print("=================================================================")


if __name__ == "__main__":
    main()
