"""Agronomic Climate-Risk Assessment Engine for AgroIntel.

Evaluates crop-specific risk profiles:
- Drought Risk (Rainfall deficit, dry spells, low soil moisture)
- Heat Stress Risk (Accumulated days > Tcrit)
- Excess Rainfall / Waterlogging Risk (Heavy rainfall events)
- Moisture Stress Risk (Soil moisture vs crop transpiration demand)

Outputs:
- Numerical composite risk score R(c) in [0, 1]
- Categorical risk rating: Low / Moderate / High
- Specific triggering indicators, affected period, and limitations.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import numpy as np


@dataclass
class CropClimateRiskReport:
    crop: str
    composite_risk_score: float  # [0, 1]
    risk_category: str  # Low, Moderate, High
    drought_score: float
    heat_score: float
    excess_rain_score: float
    moisture_deficit_score: float
    primary_risk_factor: str
    triggering_indicators: List[str]
    threshold_reference: str
    limitations: str


# Agronomic optimal rainfall ranges (mm) and critical heat limits
# Sources: FAO Crop Water Information, ICAR Handbooks
CROP_AGRONOMIC_PROFILES: Dict[str, dict] = {
    "Rice": {"min_rain": 900, "max_rain": 2500, "t_crit": 35.0, "soil_moisture_min": 60.0},
    "Wheat": {"min_rain": 350, "max_rain": 750, "t_crit": 32.0, "soil_moisture_min": 35.0},
    "Maize": {"min_rain": 500, "max_rain": 900, "t_crit": 35.0, "soil_moisture_min": 40.0},
    "Cotton": {"min_rain": 500, "max_rain": 1000, "t_crit": 38.0, "soil_moisture_min": 35.0},
    "Sugarcane": {"min_rain": 1100, "max_rain": 2000, "t_crit": 38.0, "soil_moisture_min": 55.0},
    "Chickpea": {"min_rain": 300, "max_rain": 600, "t_crit": 32.0, "soil_moisture_min": 25.0},
    "Gram": {"min_rain": 300, "max_rain": 600, "t_crit": 32.0, "soil_moisture_min": 25.0},
    "Arhar/Tur": {"min_rain": 550, "max_rain": 950, "t_crit": 36.0, "soil_moisture_min": 30.0},
    "Moong": {"min_rain": 400, "max_rain": 750, "t_crit": 36.0, "soil_moisture_min": 30.0},
    "Soyabean": {"min_rain": 600, "max_rain": 1000, "t_crit": 35.0, "soil_moisture_min": 40.0},
    "Groundnut": {"min_rain": 500, "max_rain": 850, "t_crit": 35.0, "soil_moisture_min": 35.0},
    "Default": {"min_rain": 500, "max_rain": 1100, "t_crit": 35.0, "soil_moisture_min": 35.0},
}


class ClimateRiskEngine:
    """Evaluates multi-dimensional climate risk for candidate crops."""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or {
            "drought": 0.35,
            "heat": 0.30,
            "excess_rain": 0.20,
            "moisture": 0.15,
        }

    def assess_crop_risk(
        self,
        crop_name: str,
        temperature: float,
        rainfall: float,
        soil_moisture: float,
        dry_spell_days: int = 10,
        heat_days: int = 5,
    ) -> CropClimateRiskReport:
        """Computes continuous and categorical risk scores for a candidate crop."""
        clean_name = crop_name.strip().title()
        profile = CROP_AGRONOMIC_PROFILES.get("Default")
        for key in CROP_AGRONOMIC_PROFILES:
            if key.lower() in clean_name.lower():
                profile = CROP_AGRONOMIC_PROFILES[key]
                break

        triggers = []

        # 1. Drought Risk
        # Evaluates rainfall deficit below crop minimum and prolonged dry spells
        rain_deficit = max(0.0, profile["min_rain"] - rainfall) / profile["min_rain"]
        dry_spell_factor = min(1.0, max(0.0, (dry_spell_days - 10) / 25.0))
        drought_score = min(1.0, 0.6 * rain_deficit + 0.4 * dry_spell_factor)
        if rain_deficit > 0.30:
            triggers.append(f"Seasonal rainfall deficit of {round(rain_deficit*100, 1)}% below minimum requirement.")
        if dry_spell_days > 15:
            triggers.append(f"Extended dry spell of {dry_spell_days} consecutive days detected.")

        # 2. Heat Stress Risk
        # Evaluates temperature proximity to Tcrit and heat wave days
        temp_excess = max(0.0, temperature - (profile["t_crit"] - 2.0)) / 6.0
        heat_days_factor = min(1.0, heat_days / 15.0)
        heat_score = min(1.0, 0.5 * temp_excess + 0.5 * heat_days_factor)
        if temperature > profile["t_crit"]:
            triggers.append(f"Mean temperature ({temperature}°C) exceeds physiological critical limit ({profile['t_crit']}°C).")
        if heat_days > 10:
            triggers.append(f"{heat_days} days exceeding thermal tolerance thresholds.")

        # 3. Excess Rainfall / Waterlogging Risk
        rain_excess = max(0.0, rainfall - profile["max_rain"]) / (profile["max_rain"] + 1e-4)
        excess_rain_score = min(1.0, rain_excess * 1.5)
        if rain_excess > 0.20:
            triggers.append(f"Excess seasonal rainfall ({round(rainfall, 1)} mm) risks root waterlogging.")

        # 4. Soil Moisture Deficit
        moisture_deficit = max(0.0, profile["soil_moisture_min"] - soil_moisture) / profile["soil_moisture_min"]
        moisture_score = min(1.0, moisture_deficit)
        if moisture_deficit > 0.25:
            triggers.append(f"Root-zone soil moisture ({round(soil_moisture, 1)}%) below minimum threshold ({profile['soil_moisture_min']}%).")

        # Composite Weighted Risk Score in [0, 1]
        composite = (
            self.weights["drought"] * drought_score
            + self.weights["heat"] * heat_score
            + self.weights["excess_rain"] * excess_rain_score
            + self.weights["moisture"] * moisture_score
        )
        composite = float(np.clip(composite, 0.0, 1.0))

        # Categorical classification using Liebig's law of the minimum (limiting factor)
        max_single_risk = max(drought_score, heat_score, excess_rain_score, moisture_score)
        if composite >= 0.60 or max_single_risk >= 0.70:
            category = "High"
        elif composite >= 0.30 or max_single_risk >= 0.45:
            category = "Moderate"
        else:
            category = "Low"

        # Determine primary driver
        factor_scores = {
            "Drought": drought_score,
            "Heat Stress": heat_score,
            "Excess Rainfall": excess_rain_score,
            "Moisture Deficit": moisture_score,
        }
        primary_driver = max(factor_scores, key=factor_scores.get)

        if not triggers:
            triggers.append("Environmental variables fall within favorable physiological boundaries.")

        return CropClimateRiskReport(
            crop=clean_name,
            composite_risk_score=round(composite, 3),
            risk_category=category,
            drought_score=round(float(drought_score), 3),
            heat_score=round(float(heat_score), 3),
            excess_rain_score=round(float(excess_rain_score), 3),
            moisture_deficit_score=round(float(moisture_score), 3),
            primary_risk_factor=primary_driver,
            triggering_indicators=triggers,
            threshold_reference="FAO Irrigation and Drainage Paper 56; ICAR Agronomic Compendium",
            limitations="Assesses seasonal aggregate indicators; does not account for acute sub-daily hail or extreme pest outbreaks.",
        )
