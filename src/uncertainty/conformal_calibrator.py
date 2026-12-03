"""Conformalized Quantile Regression (CQR) and Yield Uncertainty Engine.

Implements:
- Quantile Regression for lower (10th), median (50th), and upper (90th) percentiles.
- Split Conformal Calibration (CQR) using an independent calibration dataset.
- Formal uncertainty metrics:
  - PICP (Prediction Interval Coverage Probability)
  - MPIW (Mean Prediction Interval Width)
  - Winkler Interval Score
  - Subgroup coverage across years, districts and crops.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


@dataclass
class ConformalEvaluationMetrics:
    nominal_coverage: float
    empirical_picp: float
    mpiw: float
    winkler_score: float
    q_margin: float


@dataclass
class CalibratedYieldInterval:
    crop: str
    expected_yield: float
    lower_bound: float
    upper_bound: float
    interval_width: float
    confidence_level: float


class ConformalYieldCalibrator:
    """Trains quantile models and calibrates yield prediction intervals with finite-sample guarantees."""

    CATEGORICAL_FEATURES = ["Crop", "Season", "District_Name"]
    NUMERIC_FEATURES = [
        "Temperature",
        "Humidity",
        "Soil_Moisture",
        "GDD",
        "Heat_Stress_Index",
        "Moisture_Humidity_Ratio",
        "Yield_Lag1",
        "Yield_Roll3",
    ]

    def __init__(self, alpha: float = 0.20, random_state: int = 42):
        """Alpha=0.20 corresponds to nominal 80% coverage interval."""
        self.alpha = alpha
        self.random_state = random_state
        self.quantile_models: Dict[str, Pipeline] = {}
        self.conformal_margin: float = 0.0

    def _build_preprocessor(self) -> ColumnTransformer:
        return ColumnTransformer(
            transformers=[
                (
                    "cat",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=True),
                    self.CATEGORICAL_FEATURES,
                ),
                ("num", StandardScaler(), self.NUMERIC_FEATURES),
            ],
            remainder="drop",
        )

    def fit_quantiles_and_calibrate(
        self,
        train_df: pd.DataFrame,
        calib_df: pd.DataFrame,
    ) -> float:
        """Trains pinball quantile regressors (0.1, 0.5, 0.9) on train_df and calibrates on calib_df."""
        y_train = train_df["Yield"].values
        y_calib = calib_df["Yield"].values

        quantiles = {"q_low": self.alpha / 2.0, "q_med": 0.50, "q_high": 1.0 - (self.alpha / 2.0)}

        # Fit quantile models on training partition
        for name, q in quantiles.items():
            preprocessor = self._build_preprocessor()
            reg = GradientBoostingRegressor(
                loss="quantile",
                alpha=q,
                n_estimators=100,
                max_depth=5,
                learning_rate=0.08,
                random_state=self.random_state,
            )
            pipe = Pipeline([("prep", preprocessor), ("reg", reg)])
            pipe.fit(train_df, y_train)
            self.quantile_models[name] = pipe

        # Inductive Conformal Calibration on holdout calib_df
        q_low_cal = self.quantile_models["q_low"].predict(calib_df)
        q_high_cal = self.quantile_models["q_high"].predict(calib_df)

        # Non-conformity score E_i = max(q_low(x_i) - y_i, y_i - q_high(x_i))
        scores = np.maximum(q_low_cal - y_calib, y_calib - q_high_cal)

        n = len(scores)
        # Empirical (1 - alpha)(1 + 1/n) quantile of non-conformity scores
        p_level = min(1.0, (1.0 - self.alpha) * (1.0 + 1.0 / n))
        self.conformal_margin = float(np.quantile(scores, p_level))

        return self.conformal_margin

    def predict_intervals(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Predicts lower bound, median point forecast, and upper bound."""
        if not self.quantile_models:
            raise ValueError("Calibrator is not fitted yet.")

        q_low = self.quantile_models["q_low"].predict(df)
        q_med = self.quantile_models["q_med"].predict(df)
        q_high = self.quantile_models["q_high"].predict(df)

        # Apply conformal margin and non-negativity constraint
        calib_low = np.clip(q_low - self.conformal_margin, 0.0, None)
        calib_med = np.clip(q_med, 0.0, None)
        calib_high = np.clip(q_high + self.conformal_margin, 0.0, None)

        return calib_low, calib_med, calib_high

    def evaluate(self, test_df: pd.DataFrame) -> ConformalEvaluationMetrics:
        """Evaluates empirical coverage (PICP), width (MPIW), and Winkler interval score."""
        y_test = test_df["Yield"].values
        q_low, _, q_high = self.predict_intervals(test_df)

        # PICP: Proportion of test points inside interval
        covered = (y_test >= q_low) & (y_test <= q_high)
        picp = float(np.mean(covered))

        # MPIW: Mean Prediction Interval Width
        widths = q_high - q_low
        mpiw = float(np.mean(widths))

        # Winkler Score: Width + penalty for missed observations
        penalties = widths.copy()
        under_mask = y_test < q_low
        over_mask = y_test > q_high

        penalties[under_mask] += (2.0 / self.alpha) * (q_low[under_mask] - y_test[under_mask])
        penalties[over_mask] += (2.0 / self.alpha) * (y_test[over_mask] - q_high[over_mask])
        winkler = float(np.mean(penalties))

        return ConformalEvaluationMetrics(
            nominal_coverage=1.0 - self.alpha,
            empirical_picp=picp,
            mpiw=mpiw,
            winkler_score=winkler,
            q_margin=self.conformal_margin,
        )

    def predict_single(
        self,
        crop: str,
        district: str,
        season: str,
        temperature: float,
        humidity: float,
        soil_moisture: float,
        yield_lag1: float,
        yield_roll3: Optional[float] = None,
    ) -> CalibratedYieldInterval:
        """Predicts calibrated conformal interval for a single crop & climate scenario."""
        fe_temp = float(temperature)
        from AgroIntel.src.features.temporal_features import TemporalFeatureEngineer

        fe = TemporalFeatureEngineer()
        thresholds = fe.get_crop_thermal_thresholds(crop)
        gdd = fe.compute_gdd(crop, fe_temp)
        heat_idx = 1 if fe_temp > thresholds["Tcrit"] - 3.0 else 0
        m_ratio = float(soil_moisture) / (float(humidity) + 1e-4)
        roll3 = float(yield_roll3) if yield_roll3 is not None else float(yield_lag1)

        row_df = pd.DataFrame(
            [
                {
                    "Crop": crop,
                    "Season": season,
                    "District_Name": district,
                    "Temperature": fe_temp,
                    "Humidity": float(humidity),
                    "Soil_Moisture": float(soil_moisture),
                    "GDD": gdd,
                    "Heat_Stress_Index": heat_idx,
                    "Moisture_Humidity_Ratio": m_ratio,
                    "Yield_Lag1": float(yield_lag1),
                    "Yield_Roll3": roll3,
                }
            ]
        )
        c_low, c_med, c_high = self.predict_intervals(row_df)
        low_val = round(float(c_low[0]), 2)
        med_val = round(float(c_med[0]), 2)
        high_val = round(float(c_high[0]), 2)
        # Enforce monotone ordering low <= med <= high
        med_val = max(low_val, min(med_val, high_val))
        return CalibratedYieldInterval(
            crop=crop,
            expected_yield=med_val,
            lower_bound=low_val,
            upper_bound=high_val,
            interval_width=round(max(0.0, high_val - low_val), 2),
            confidence_level=1.0 - self.alpha,
        )

    def evaluate_subgroups(
        self, test_df: pd.DataFrame, top_n_crops: int = 8
    ) -> Dict[str, Dict[str, dict]]:
        """Evaluates PICP and MPIW across years, major crops, and top districts."""
        y_test = test_df["Yield"].values
        q_low, _, q_high = self.predict_intervals(test_df)
        covered = (y_test >= q_low) & (y_test <= q_high)
        widths = q_high - q_low

        eval_df = pd.DataFrame(
            {
                "Crop_Year": test_df["Crop_Year"].values,
                "Crop": test_df["Crop"].values,
                "District_Name": test_df["District_Name"].values,
                "covered": covered,
                "width": widths,
            }
        )

        by_year = {}
        for yr, grp in eval_df.groupby("Crop_Year"):
            by_year[str(int(yr))] = {
                "n": int(len(grp)),
                "picp": round(float(grp["covered"].mean()), 4),
                "mpiw": round(float(grp["width"].mean()), 4),
            }

        top_crops = eval_df["Crop"].value_counts().head(top_n_crops).index.tolist()
        by_crop = {}
        for crop in top_crops:
            grp = eval_df[eval_df["Crop"] == crop]
            by_crop[str(crop)] = {
                "n": int(len(grp)),
                "picp": round(float(grp["covered"].mean()), 4),
                "mpiw": round(float(grp["width"].mean()), 4),
            }

        top_districts = eval_df["District_Name"].value_counts().head(5).index.tolist()
        by_district = {}
        for dist in top_districts:
            grp = eval_df[eval_df["District_Name"] == dist]
            by_district[str(dist)] = {
                "n": int(len(grp)),
                "picp": round(float(grp["covered"].mean()), 4),
                "mpiw": round(float(grp["width"].mean()), 4),
            }

        return {"by_year": by_year, "by_crop": by_crop, "by_district": by_district}
