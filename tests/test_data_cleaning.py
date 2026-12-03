"""Unit and validation tests for data cleaning and unit harmonization."""

import numpy as np
import pandas as pd
import pytest
from AgroIntel.src.preprocessing.cleaner import AgriculturalDataCleaner


def test_clean_crop_recommendation():
    raw_data = pd.DataFrame({
        "Nitrogen": [90, 85],
        "Phosphorus": [42, 58],
        "Potassium": [43, 41],
        "Temperature": [20.87, 21.77],
        "Humidity": [82.0, 80.3],
        "pH_Value": [6.5, 7.0],
        "Rainfall": [202.9, 226.6],
        "Crop": [" Rice ", "Maize  "],
    })
    cleaner = AgriculturalDataCleaner()
    clean_df = cleaner.clean_crop_recommendation(raw_data)

    assert "crop" in clean_df.columns
    assert clean_df["crop"].tolist() == ["rice", "maize"]
    assert clean_df["N"].tolist() == [90.0, 85.0]
    assert len(clean_df) == 2


def test_clean_yield_prediction_unit_harmonization():
    raw_data = pd.DataFrame({
        "State_Name": ["Karnataka", "Karnataka", "Maharashtra"],
        "District_Name": ["Bagalkot", "Bagalkot", "Pune"],
        "Crop_Year": [2000, 2001, 2000],
        "Season": ["Kharif", "Kharif", "Rabi"],
        "Crop": ["Rice", "Coconut ", "Cotton"],
        "Temperature": [26.0, 27.0, 24.0],
        "Humidity": [70.0, 75.0, 60.0],
        "Soil_Moisture": [50.0, 55.0, 40.0],
        "Area": [100.0, 10.0, 50.0],
        "Production": [300.0, 50000.0, 100.0],  # Coconut has 50000 nuts, Cotton has 100 bales
    })
    cleaner = AgriculturalDataCleaner(convert_coconut=True)
    clean_df, report = cleaner.clean_yield_prediction(raw_data)

    assert report.cleaned_rows == 3
    assert report.coconut_rows_converted == 1
    
    # Coconut yield must be in realistic metric tonnes per ha, not 5000 nuts/ha
    coconut_yield = clean_df[clean_df["Crop"] == "Coconut"]["Yield"].iloc[0]
    assert coconut_yield < 10.0  # 50000 * 0.00068 / 10 = 3.4 t/ha

    # Rice yield: 300 / 100 = 3.0 t/ha
    rice_yield = clean_df[clean_df["Crop"] == "Rice"]["Yield"].iloc[0]
    assert rice_yield == 3.0


def test_invalid_area_rejection():
    raw_data = pd.DataFrame({
        "State_Name": ["Karnataka"],
        "District_Name": ["Bagalkot"],
        "Crop_Year": [2000],
        "Season": ["Kharif"],
        "Crop": ["Rice"],
        "Temperature": [26.0],
        "Humidity": [70.0],
        "Soil_Moisture": [50.0],
        "Area": [0.0],  # Invalid area
        "Production": [10.0],
    })
    cleaner = AgriculturalDataCleaner()
    clean_df, report = cleaner.clean_yield_prediction(raw_data)
    assert len(clean_df) == 0
    assert report.invalid_area_dropped == 1
