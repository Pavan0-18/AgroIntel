"""Crop Yield Regressor Suite for AgroIntel.

Implements:
- Linear Regression (Baseline)
- Random Forest Regressor (Nonlinear ensemble)
- XGBoost Regressor (Gradient-boosted decision trees)

Evaluates:
- Model A: Without Area (Primary Defensible Model)
- Model B: With Area (Ablation Comparison to test scale-confounding)

Metrics:
- MAE, RMSE, R²
- Per-crop MAE and residual distribution analysis
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import xgboost as xgb


@dataclass
class RegressionMetrics:
    model_name: str
    with_area: bool
    mae: float
    rmse: float
    r2: float
    rmse_mae_ratio: float


class YieldRegressionEngine:
    """Manages training and evaluation of crop yield forecasting pipelines."""

    CATEGORICAL_FEATURES = ["Crop", "Season", "District_Name"]
    NUMERIC_WITHOUT_AREA = [
        "Temperature",
        "Humidity",
        "Soil_Moisture",
        "GDD",
        "Heat_Stress_Index",
        "Moisture_Humidity_Ratio",
        "Yield_Lag1",
        "Yield_Roll3",
    ]

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.fitted_pipelines: Dict[str, Pipeline] = {}

    def _build_preprocessor(self, include_area: bool) -> ColumnTransformer:
        numeric = list(self.NUMERIC_WITHOUT_AREA)
        if include_area:
            numeric.append("Area")

        preprocessor = ColumnTransformer(
            transformers=[
                (
                    "cat",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=True),
                    self.CATEGORICAL_FEATURES,
                ),
                ("num", StandardScaler(), numeric),
            ],
            remainder="drop",
        )
        return preprocessor

    def train_and_evaluate(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        include_area: bool = False,
        numeric_features: Optional[List[str]] = None,
        models_to_run: Optional[List[str]] = None,
    ) -> Dict[str, Tuple[RegressionMetrics, Pipeline]]:
        """Trains models and benchmarks regression performance."""
        target = "Yield"
        y_train = train_df[target].values
        y_test = test_df[target].values

        base_numeric = list(numeric_features) if numeric_features is not None else list(self.NUMERIC_WITHOUT_AREA)
        if include_area and "Area" not in base_numeric:
            base_numeric.append("Area")

        def _make_prep() -> ColumnTransformer:
            return ColumnTransformer(
                transformers=[
                    (
                        "cat",
                        OneHotEncoder(handle_unknown="ignore", sparse_output=True),
                        self.CATEGORICAL_FEATURES,
                    ),
                    ("num", StandardScaler(), base_numeric),
                ],
                remainder="drop",
            )

        models = {
            "Linear_Regression": Ridge(alpha=1.0, random_state=self.random_state),
            "Random_Forest": RandomForestRegressor(
                n_estimators=80,
                max_depth=16,
                max_features=0.35,
                random_state=self.random_state,
                n_jobs=4,
            ),
            "XGBoost": xgb.XGBRegressor(
                n_estimators=120,
                max_depth=7,
                learning_rate=0.08,
                tree_method="hist",
                random_state=self.random_state,
                n_jobs=1,
            ),
        }
        if models_to_run is not None:
            models = {k: v for k, v in models.items() if k in models_to_run}

        results = {}
        tag = "with_area" if include_area else "without_area"

        for name, reg in models.items():
            pipeline = Pipeline([
                ("preprocessor", _make_prep()),
                ("regressor", reg),
            ])
            pipeline.fit(train_df, y_train)
            
            key = f"{name}_{tag}"
            self.fitted_pipelines[key] = pipeline

            preds = pipeline.predict(test_df)
            # Clip physical yield at 0
            preds = np.clip(preds, 0.0, None)

            mae = float(mean_absolute_error(y_test, preds))
            rmse = float(root_mean_squared_error(y_test, preds))
            r2 = float(r2_score(y_test, preds))
            ratio = float(rmse / mae) if mae > 0 else 0.0

            metrics = RegressionMetrics(
                model_name=name,
                with_area=include_area,
                mae=mae,
                rmse=rmse,
                r2=r2,
                rmse_mae_ratio=ratio,
            )
            results[name] = (metrics, pipeline)

        return results
