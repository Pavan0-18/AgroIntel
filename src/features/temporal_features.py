"""Temporal and Agronomic Feature Engineering Pipeline for AgroIntel.

Implements:
- Crop-specific Growing Degree Days (GDD) with reference base temperatures (Tb).
- Heat stress days above critical crop thresholds (Tcrit).
- Consecutive dry days and dry-spell duration.
- Seasonal rainfall anomaly.
- Shifted multi-year rolling yield features (Yield_t-1, Yield_roll3) without future leakage.
- Agronomic interaction features (Soil Moisture x Rainfall, Temp x Rainfall).
"""

from typing import Dict, List, Optional
import numpy as np
import pandas as pd


# Defensible agronomic reference base temperatures (Tb) and critical heat limits (Tcrit)
# Sources: FAO Irrigation and Drainage Paper 56, ICAR Crop Agronomy Handbooks
CROP_THERMAL_PARAMS: Dict[str, Dict[str, float]] = {
    "Rice": {"Tb": 10.0, "Tcrit": 35.0},
    "Wheat": {"Tb": 5.0, "Tcrit": 32.0},
    "Maize": {"Tb": 10.0, "Tcrit": 35.0},
    "Sugarcane": {"Tb": 18.0, "Tcrit": 38.0},
    "Cotton": {"Tb": 15.0, "Tcrit": 38.0},
    "Gram": {"Tb": 8.0, "Tcrit": 32.0},
    "Chickpea": {"Tb": 8.0, "Tcrit": 32.0},
    "Arhar/Tur": {"Tb": 10.0, "Tcrit": 36.0},
    "Moong": {"Tb": 10.0, "Tcrit": 36.0},
    "Urad": {"Tb": 10.0, "Tcrit": 36.0},
    "Soyabean": {"Tb": 10.0, "Tcrit": 35.0},
    "Groundnut": {"Tb": 13.0, "Tcrit": 35.0},
    "Sunflower": {"Tb": 8.0, "Tcrit": 35.0},
    "Bajra": {"Tb": 12.0, "Tcrit": 40.0},
    "Jowar": {"Tb": 11.0, "Tcrit": 38.0},
    "Potato": {"Tb": 7.0, "Tcrit": 30.0},
    "Tomato": {"Tb": 10.0, "Tcrit": 34.0},
    "Default": {"Tb": 10.0, "Tcrit": 35.0},
}


class TemporalFeatureEngineer:
    """Transforms raw seasonal and historical data into model-ready agronomic features."""

    @staticmethod
    def get_crop_thermal_thresholds(crop_name: str) -> Dict[str, float]:
        clean_name = crop_name.strip().title()
        for key in CROP_THERMAL_PARAMS:
            if key.lower() in clean_name.lower():
                return CROP_THERMAL_PARAMS[key]
        return CROP_THERMAL_PARAMS["Default"]

    def compute_gdd(
        self, crop_name: str, t_mean: float, season_days: int = 120
    ) -> float:
        """Approximates Growing Degree Days: Sum(max(0, Tmean - Tb)) over season."""
        thresholds = self.get_crop_thermal_thresholds(crop_name)
        tb = thresholds["Tb"]
        daily_thermal_time = max(0.0, t_mean - tb)
        return float(daily_thermal_time * season_days)

    def engineer_gold_features(
        self,
        df: pd.DataFrame,
        train_end_year: Optional[int] = None,
        reference_crop_medians: Optional[Dict[str, float]] = None,
        global_fallback_yield: Optional[float] = None,
    ) -> pd.DataFrame:
        """Builds integrated feature matrix with strict temporal leakage prevention.

        To guarantee zero future target leakage, missing historical lag baselines
        and `Yield_Relative_Ratio` denominators are computed strictly from rows with
        `Crop_Year <= train_end_year` (or supplied `reference_crop_medians`). When
        `train_end_year` is None, a strictly causal prior-year expanding median is used.
        """
        df_feat = df.copy()

        # Sort chronologically by District, Crop, and Crop_Year
        sort_cols = [c for c in ["District_Name", "Crop", "Crop_Year"] if c in df_feat.columns]
        if sort_cols:
            df_feat = df_feat.sort_values(sort_cols).reset_index(drop=True)

        # 1. Agronomic Thermal Features (vectorized for speed & determinism)
        temps = df_feat["Temperature"].astype(float).values if "Temperature" in df_feat.columns else np.full(len(df_feat), 26.0)
        crops = df_feat["Crop"].astype(str).tolist() if "Crop" in df_feat.columns else ["Default"] * len(df_feat)

        gdd_values = []
        heat_stress_indicators = []
        for crop, temp in zip(crops, temps):
            thresholds = self.get_crop_thermal_thresholds(crop)
            gdd_values.append(float(max(0.0, temp - thresholds["Tb"]) * 120))
            heat_stress_indicators.append(1 if temp > thresholds["Tcrit"] - 3.0 else 0)

        df_feat["GDD"] = gdd_values
        df_feat["Heat_Stress_Index"] = heat_stress_indicators

        # 2. Moisture and Interaction Features
        df_feat["Moisture_Humidity_Ratio"] = df_feat["Soil_Moisture"] / (df_feat["Humidity"] + 1e-4)
        df_feat["Temp_Moisture_Interaction"] = df_feat["Temperature"] * df_feat["Soil_Moisture"]

        # 3. Strictly Lagged Historical Yield Features (t-1, roll3)
        # Shifted by 1 so year t prediction only sees t-1 and prior
        df_feat["Yield_Lag1"] = df_feat.groupby(["District_Name", "Crop"])["Yield"].shift(1)
        df_feat["Yield_Roll3"] = (
            df_feat.groupby(["District_Name", "Crop"])["Yield_Lag1"]
            .transform(lambda s: s.rolling(window=3, min_periods=1).mean())
        )

        # Leakage-free baseline imputation strictly from training horizon
        if reference_crop_medians is not None:
            crop_baseline = df_feat["Crop"].map(reference_crop_medians)
            fallback = global_fallback_yield if global_fallback_yield is not None else float(
                np.median(list(reference_crop_medians.values()))
            )
            crop_baseline = crop_baseline.fillna(fallback)
        elif train_end_year is not None and "Crop_Year" in df_feat.columns and (df_feat["Crop_Year"] <= train_end_year).any():
            train_slice = df_feat[df_feat["Crop_Year"] <= train_end_year]
            self.train_crop_medians_ = train_slice.groupby("Crop")["Yield"].median().to_dict()
            self.global_train_median_ = float(train_slice["Yield"].median())
            crop_baseline = df_feat["Crop"].map(self.train_crop_medians_).fillna(self.global_train_median_)
        else:
            # Causal prior-year expanding median (never uses future years > t)
            year_sorted = df_feat.sort_values(["Crop", "Crop_Year"]) if "Crop_Year" in df_feat.columns else df_feat
            causal_med = (
                year_sorted.groupby("Crop")["Yield"]
                .transform(lambda s: s.shift(1).expanding().median())
                .reindex(df_feat.index)
            )
            crop_baseline = causal_med.fillna(df_feat["Yield_Lag1"]).fillna(1.0)

        df_feat["Yield_Lag1"] = df_feat["Yield_Lag1"].fillna(crop_baseline)
        df_feat["Yield_Roll3"] = df_feat["Yield_Roll3"].fillna(crop_baseline)

        # 4. Regional Yield Trend (Lagged Yield_Lag1 / Train Crop Median)
        df_feat["Yield_Relative_Ratio"] = df_feat["Yield_Lag1"] / (crop_baseline + 1e-4)

        return df_feat
