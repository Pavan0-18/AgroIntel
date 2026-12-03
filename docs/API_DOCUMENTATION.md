# AgroIntel: REST API Specification & Integration Guide
**Base URL:** `http://localhost:8000/api/v1`  
**API Specification Standard:** OpenAPI 3.0 / FastAPI  
**Data Exchange Format:** JSON (`application/json`)  

---

## 1. System Endpoints

### 1.1 Health Check
* **Endpoint:** `GET /health`
* **Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-11-09T07:07:48.504084",
  "model_engine_loaded": true,
  "database_connected": true,
  "version": "1.0.0"
}
```

### 1.2 Model Registry
* **Endpoint:** `GET /models`
* **Response:**
```json
{
  "crop_classifier": {
    "name": "RandomForest_Calibrated",
    "version": "1.0.0",
    "benchmark_accuracy": 0.9955,
    "macro_f1": 0.9954,
    "ece": 0.0127,
    "classes": 22
  },
  "yield_regressor": {
    "name": "XGBoost_Quantile_CQR",
    "version": "1.0.0",
    "target_unit": "Metric Tonnes per Hectare (t/ha)",
    "primary_mae": 1.257,
    "primary_rmse": 4.589,
    "nominal_coverage": "80%",
    "empirical_picp": "83.85%"
  }
}
```

---

## 2. Prediction Endpoints

### 2.1 Crop Suitability Recommendation
* **Endpoint:** `POST /crops/recommend`
* **Request Payload:**
```json
{
  "nitrogen": 90.0,
  "phosphorus": 45.0,
  "potassium": 40.0,
  "ph": 6.5,
  "state": "Karnataka",
  "district": "Bagalkot",
  "season": "Kharif",
  "soil_moisture": 50.0,
  "temperature": 27.5,
  "rainfall": 800.0,
  "plot_area_ha": 2.5
}
```
* **Response:**
```json
{
  "district": "Bagalkot",
  "state": "Karnataka",
  "season": "Kharif",
  "recommendations": [
    { "crop": "Coffee", "probability": 0.46, "percentage": "46.0%" },
    { "crop": "Jute", "probability": 0.30, "percentage": "30.0%" },
    { "crop": "Rice", "probability": 0.15, "percentage": "15.0%" },
    { "crop": "Maize", "probability": 0.06, "percentage": "6.0%" },
    { "crop": "Cotton", "probability": 0.03, "percentage": "3.0%" }
  ]
}
```

---

### 2.2 Calibrated Yield Forecasting
* **Endpoint:** `POST /yield/predict`
* **Request Payload:**
```json
{
  "crop": "Rice",
  "state": "Karnataka",
  "district": "Bagalkot",
  "season": "Kharif",
  "temperature": 28.0,
  "humidity": 70.0,
  "soil_moisture": 55.0,
  "plot_area_ha": 3.0
}
```
* **Response:**
```json
{
  "crop": "Rice",
  "expected_yield_per_ha": 3.8,
  "total_production_tonnes": 11.4,
  "conformal_lower_bound": 2.74,
  "conformal_upper_bound": 4.86,
  "interval_width": 2.12,
  "confidence_level": "80% Inductive Conformal"
}
```

---

### 2.3 Primary Novelty: Risk-Aware Crop Ranking
* **Endpoint:** `POST /decision/rank`
* **Request Payload:**
```json
{
  "soil": {
    "nitrogen": 85.0,
    "phosphorus": 50.0,
    "potassium": 40.0,
    "ph": 6.8,
    "state": "Karnataka",
    "district": "Bagalkot",
    "season": "Kharif",
    "soil_moisture": 48.0,
    "plot_area_ha": 2.5
  },
  "posture": "Balanced"
}
```
* **Response:**
```json
{
  "posture": "Balanced",
  "weights_used": {
    "alpha": 0.30,
    "beta": 0.35,
    "gamma": 0.20,
    "delta": 0.15
  },
  "ranked_crops": [
    {
      "rank": 1,
      "crop": "Coffee",
      "decision_score": 0.29,
      "suitability_prob": 0.46,
      "expected_yield": 1.1,
      "conservative_yield": 0.87,
      "interval_width": 0.51,
      "climate_risk_score": 0.15,
      "risk_category": "Low",
      "prob_rank": 1,
      "yield_rank": 3,
      "rank_change_vs_prob": 0,
      "explanation": "Maintains top recommendation status balancing suitability and resilience."
    }
  ],
  "sensitivity_overview": {
    "Balanced": "Top Crop: Coffee (Score: 0.29)",
    "Risk_Averse": "Top Crop: Coffee (Score: 0.26)",
    "Yield_Maximizing": "Top Crop: Rice (Score: 0.34)"
  }
}
```

---

### 2.4 Counterfactual What-If Scenario Analysis
* **Endpoint:** `POST /scenarios/analyze`
* **Request Payload:**
```json
{
  "soil": {
    "nitrogen": 85.0,
    "phosphorus": 50.0,
    "potassium": 40.0,
    "ph": 6.8
  }
}
```
* **Response:**
```json
{
  "baseline_crop": "Coffee",
  "scenarios_analyzed": [
    {
      "scenario_name": "Normal Conditions",
      "is_out_of_distribution": false,
      "ood_warning": null,
      "input_temperature": 28.5,
      "input_rainfall": 750.0,
      "top_recommended_crop": "Coffee",
      "top_crop_score": 0.29
    },
    {
      "scenario_name": "Compound Climate Shock",
      "is_out_of_distribution": false,
      "ood_warning": null,
      "input_temperature": 31.5,
      "input_rainfall": 487.5,
      "top_recommended_crop": "Jute",
      "top_crop_score": 0.24
    }
  ]
}
```
