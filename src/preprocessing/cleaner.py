"""Data Cleaning and Unit Standardization Pipeline for AgroIntel.

Handles:
- String stripping and standard casing.
- Crop name normalization.
- Handling of missing production values.
- Crucial unit harmonization: Converting Cotton bales to Metric Tonnes (MT)
  and handling Coconut nut counts to resolve the 14x RMSE/MAE artifact.
- Filtering invalid zero or negative Area.
- Deriving clean Yield = Production / Area.
"""

from dataclasses import dataclass
from typing import Optional, Tuple
import numpy as np
import pandas as pd


@dataclass
class CleaningReport:
    initial_rows: int
    cleaned_rows: int
    missing_production_handled: int
    invalid_area_dropped: int
    coconut_rows_converted: int
    yield_mean: float
    yield_std: float
    yield_max: float


class AgriculturalDataCleaner:
    """Bronze to Silver transformer for Indian Agricultural Datasets."""

    # Standard conversion factors to Metric Tonnes (MT)
    COTTON_BALE_WEIGHT_MT = 0.170  # 1 bale = 170 kg = 0.170 MT
    JUTE_BALE_WEIGHT_MT = 0.180  # 1 bale = 180 kg = 0.180 MT
    COCONUT_NUT_WEIGHT_MT = 0.00068  # 1 nut ≈ 0.68 kg = 0.00068 MT (or 680 kg per 1000 nuts)

    CROP_NAME_MAPPING = {
        "paddy": "Rice",
        "rice": "Rice",
        "wheat": "Wheat",
        "maize": "Maize",
        "sugarcane": "Sugarcane",
        "cotton": "Cotton",
        "cotton(lint)": "Cotton",
        "coconut": "Coconut",
        "jute": "Jute",
        "groundnut": "Groundnut",
        "gram": "Gram",
        "arhar/tur": "Arhar/Tur",
        "moong(green gram)": "Moong",
        "urad": "Urad",
        "soyabean": "Soyabean",
        "sunflower": "Sunflower",
    }

    def __init__(self, convert_coconut: bool = True):
        self.convert_coconut = convert_coconut

    def clean_crop_recommendation(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardizes the 2,200-row crop recommendation dataset."""
        df_clean = df.copy()
        
        # Standardize column names
        col_rename = {
            "Nitrogen": "N",
            "Phosphorus": "P",
            "Potassium": "K",
            "Temperature": "temperature",
            "Humidity": "humidity",
            "pH_Value": "ph",
            "pH": "ph",
            "Rainfall": "rainfall",
            "Crop": "crop",
            "label": "crop"
        }
        df_clean = df_clean.rename(columns=col_rename)

        # Normalize crop label strings
        df_clean["crop"] = df_clean["crop"].astype(str).str.strip().str.lower()
        
        # Ensure numeric types
        numeric_cols = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
        for col in numeric_cols:
            df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")

        # Validate ranges
        df_clean = df_clean.dropna().reset_index(drop=True)
        return df_clean

    def clean_yield_prediction(
        self, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, CleaningReport]:
        """Cleans historical agricultural records and derives valid yield per hectare."""
        initial_count = len(df)
        df_clean = df.copy()

        # 1. Clean column strings and values
        df_clean.columns = [c.strip() for c in df_clean.columns]
        for str_col in ["State_Name", "District_Name", "Season", "Crop"]:
            if str_col in df_clean.columns:
                df_clean[str_col] = df_clean[str_col].astype(str).str.strip().str.title()

        # 2. Reject non-positive Area
        invalid_area_mask = (df_clean["Area"] <= 0) | df_clean["Area"].isna()
        invalid_area_count = int(invalid_area_mask.sum())
        df_clean = df_clean[~invalid_area_mask].copy()

        # 3. Handle missing Production
        missing_prod_count = int(df_clean["Production"].isna().sum())
        # Impute missing production with district-crop median, or drop if no history exists
        district_crop_median = df_clean.groupby(["District_Name", "Crop"])["Production"].transform("median")
        crop_median = df_clean.groupby("Crop")["Production"].transform("median")
        df_clean["Production"] = df_clean["Production"].fillna(district_crop_median).fillna(crop_median)
        df_clean = df_clean.dropna(subset=["Production"]).copy()

        # 4. Standardize Production Units
        coconut_converted = 0
        is_coconut = df_clean["Crop"].str.contains("Coconut", case=False, na=False)
        is_cotton = df_clean["Crop"].str.contains("Cotton", case=False, na=False)
        is_jute = df_clean["Crop"].str.contains("Jute", case=False, na=False)

        if self.convert_coconut:
            # Convert Coconut nut counts to metric tonnes equivalent
            coconut_converted = int(is_coconut.sum())
            df_clean.loc[is_coconut, "Production"] = (
                df_clean.loc[is_coconut, "Production"] * self.COCONUT_NUT_WEIGHT_MT
            )

        # Standardize Cotton and Jute bales to metric tonnes
        df_clean.loc[is_cotton, "Production"] = (
            df_clean.loc[is_cotton, "Production"] * self.COTTON_BALE_WEIGHT_MT
        )
        df_clean.loc[is_jute, "Production"] = (
            df_clean.loc[is_jute, "Production"] * self.JUTE_BALE_WEIGHT_MT
        )

        # 5. Derive Yield = Production / Area (t/ha)
        df_clean["Yield"] = df_clean["Production"] / df_clean["Area"]

        # 6. Filter extreme recording outliers (e.g. Yield > 150 t/ha except Sugarcane > 300 t/ha)
        normal_crops_mask = ~df_clean["Crop"].str.contains("Sugarcane", case=False, na=False)
        extreme_outliers = (normal_crops_mask & (df_clean["Yield"] > 150)) | (
            ~normal_crops_mask & (df_clean["Yield"] > 350)
        )
        df_clean = df_clean[~extreme_outliers].reset_index(drop=True)

        report = CleaningReport(
            initial_rows=initial_count,
            cleaned_rows=len(df_clean),
            missing_production_handled=missing_prod_count,
            invalid_area_dropped=invalid_area_count,
            coconut_rows_converted=coconut_converted,
            yield_mean=float(df_clean["Yield"].mean()),
            yield_std=float(df_clean["Yield"].std()),
            yield_max=float(df_clean["Yield"].max()),
        )

        return df_clean, report
