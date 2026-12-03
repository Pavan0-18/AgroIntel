"""Tests for temporal and agronomic feature engineering and leakage prevention."""

import numpy as np
import pandas as pd
import pytest
from AgroIntel.src.features.temporal_features import TemporalFeatureEngineer


def test_gdd_calculation():
    fe = TemporalFeatureEngineer()
    # Rice base temperature Tb = 10.0
    # Mean temperature = 25.0, 120 season days -> (25 - 10) * 120 = 1800 GDD
    rice_gdd = fe.compute_gdd("Rice", t_mean=25.0, season_days=120)
    assert rice_gdd == 1800.0

    # Wheat base temperature Tb = 5.0
    # Mean temperature = 20.0, 120 season days -> (20 - 5) * 120 = 1800 GDD
    wheat_gdd = fe.compute_gdd("Wheat", t_mean=20.0, season_days=120)
    assert wheat_gdd == 1800.0


def test_temporal_leakage_safeguard():
    """Verifies that for year t, Yield_Lag1 equals Yield at year t-1, and future yields never leak."""
    fe = TemporalFeatureEngineer()
    df = pd.DataFrame({
        "District_Name": ["Pune", "Pune", "Pune", "Pune"],
        "Crop": ["Wheat", "Wheat", "Wheat", "Wheat"],
        "Crop_Year": [2000, 2001, 2002, 2003],
        "Temperature": [22.0, 23.0, 21.0, 24.0],
        "Humidity": [60.0, 62.0, 58.0, 65.0],
        "Soil_Moisture": [40.0, 42.0, 38.0, 45.0],
        "Yield": [2.5, 3.0, 3.5, 4.0],
    })
    gold_df = fe.engineer_gold_features(df)

    # For year 2001, Lag1 should be 2.5 (year 2000 yield)
    lag_2001 = gold_df[gold_df["Crop_Year"] == 2001]["Yield_Lag1"].iloc[0]
    assert lag_2001 == 2.5

    # For year 2002, Lag1 should be 3.0 (year 2001 yield)
    lag_2002 = gold_df[gold_df["Crop_Year"] == 2002]["Yield_Lag1"].iloc[0]
    assert lag_2002 == 3.0

    # For year 2003, Roll3 should be mean of [2.5, 3.0, 3.5] = 3.0
    roll_2003 = gold_df[gold_df["Crop_Year"] == 2003]["Yield_Roll3"].iloc[0]
    assert round(roll_2003, 2) == 3.0
