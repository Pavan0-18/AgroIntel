"""Tests for chronological/spatial validation splitters and CQR conformal calibration."""

import numpy as np
import pandas as pd
import pytest

from AgroIntel.src.evaluation.splitters import AgriculturalSplitter
from AgroIntel.src.uncertainty.conformal_calibrator import ConformalYieldCalibrator


def _make_synthetic_yield_df(n_per_year: int = 20) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    districts = ["Bagalkot", "Pune", "Dharwad", "Belgaum", "Anantapur"]
    crops = ["Rice", "Wheat", "Maize"]
    for yr in range(2005, 2015):
        for i in range(n_per_year):
            crop = crops[i % len(crops)]
            dist = districts[i % len(districts)]
            temp = 26.0 + rng.normal(0, 2.0)
            hum = 65.0 + rng.normal(0, 5.0)
            moist = 45.0 + rng.normal(0, 5.0)
            lag1 = 3.0 + (0.5 if crop == "Rice" else 0.0)
            y = lag1 + 0.05 * (temp - 25.0) + rng.normal(0, 0.35)
            rows.append(
                {
                    "District_Name": dist,
                    "Crop": crop,
                    "Season": "Kharif",
                    "Crop_Year": yr,
                    "Temperature": temp,
                    "Humidity": hum,
                    "Soil_Moisture": moist,
                    "GDD": (temp - 10.0) * 120.0,
                    "Heat_Stress_Index": 0,
                    "Moisture_Humidity_Ratio": moist / hum,
                    "Yield_Lag1": lag1,
                    "Yield_Roll3": lag1,
                    "Yield": max(0.2, y),
                }
            )
    return pd.DataFrame(rows)


def test_chronological_and_spatial_splits_no_overlap():
    df = _make_synthetic_yield_df()
    splits = AgriculturalSplitter.chronological_split(df, train_end_year=2010, calib_end_year=2012)
    assert splits.train["Crop_Year"].max() <= 2010
    assert splits.calibration["Crop_Year"].min() == 2011
    assert splits.calibration["Crop_Year"].max() == 2012
    assert splits.test["Crop_Year"].min() == 2013

    for sp_tr, sp_ts in AgriculturalSplitter.spatial_kfold_split(df, n_splits=5):
        overlap = set(sp_tr["District_Name"]).intersection(set(sp_ts["District_Name"]))
        assert len(overlap) == 0


def test_cqr_calibrator_coverage_and_subgroups():
    df = _make_synthetic_yield_df(n_per_year=30)
    splits = AgriculturalSplitter.chronological_split(df, train_end_year=2010, calib_end_year=2012)

    calibrator = ConformalYieldCalibrator(alpha=0.20, random_state=42)
    calibrator.fit_quantiles_and_calibrate(splits.train, splits.calibration)
    metrics = calibrator.evaluate(splits.test)
    assert 0.55 <= metrics.empirical_picp <= 1.0
    assert metrics.mpiw > 0.0

    subgroups = calibrator.evaluate_subgroups(splits.test)
    assert "2013" in subgroups["by_year"]
    assert "2014" in subgroups["by_year"]

    single = calibrator.predict_single(
        crop="Rice",
        district="Bagalkot",
        season="Kharif",
        temperature=27.0,
        humidity=65.0,
        soil_moisture=45.0,
        yield_lag1=3.5,
    )
    assert single.lower_bound <= single.expected_yield <= single.upper_bound
