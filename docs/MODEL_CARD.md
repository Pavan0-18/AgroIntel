# AgroIntel: Formal Model Card & Specification
**Model Card Version:** 1.0.0  
**Authors:** AgroIntel Research Team  
**Model Types:** Multi-Class Crop Suitability Classifier & Conformalized Quantile Yield Forecaster  

---

## 1. Model Details

### 1.1 Crop Suitability Classifier
* **Model Family:** Ensemble Random Forest (`RandomForestClassifier`) with Calibrated Posterior Probabilities (`CalibratedClassifierCV`).
* **Input Features (7):**
  1. `N`: Available soil Nitrogen (kg/ha)
  2. `P`: Available soil Phosphorus (kg/ha)
  3. `K`: Available soil Potassium (kg/ha)
  4. `temperature`: Growing season mean ambient temperature (°C)
  5. `humidity`: Ambient relative humidity (%)
  6. `ph`: Soil pH level ($3.5 - 9.5$)
  7. `rainfall`: Seasonal precipitation (mm)
* **Target Classes (22):** Rice, Maize, Chickpea, Kidneybeans, Pigeonpeas, Mothbeans, Mungbean, Blackgram, Lentil, Pomegranate, Banana, Mango, Grapes, Watermelon, Muskmelon, Apple, Orange, Papaya, Coconut, Cotton, Jute, Coffee.
* **Probability Calibration:** Platt Scaling / Sigmoidal probability calibration yielding Expected Calibration Error (ECE) $< 0.02$.

### 1.2 Crop Yield Forecaster & Conformal Calibrator
* **Model Family:** Gradient-Boosted Quantile Decision Trees (`GradientBoostingRegressor`) with Inductive Conformal Prediction (CQR).
* **Quantile Targets:**
  * Lower bound: $\tau = 0.10$
  * Median forecast: $\tau = 0.50$
  * Upper bound: $\tau = 0.90$
* **Target Metric:** Physical Yield per Unit Area ($\text{Metric Tonnes per Hectare - t/ha}$).
* **Primary Covariates:**
  * `Crop`, `Season`, `District_Name` (One-hot encoded)
  * `Temperature`, `Humidity`, `Soil_Moisture`
  * `GDD` (Growing Degree Days computed from agronomic base temperature $T_b$)
  * `Heat_Stress_Index` ($T > T_{\text{crit}}$)
  * `Yield_Lag1` (Strictly lagged past year yield $t-1$)
  * `Yield_Roll3` (Strictly lagged 3-year rolling average)

---

## 2. Intended Use & Target Users

* **Primary Intended Use:** Agricultural decision support for smallholder and commercial farmers in India, comparing alternative crop cultivation decisions under weather uncertainty and climate risks.
* **Secondary Intended Use:** Scenario planning for agricultural extension officers and credit/insurance underwriters assessing crop downside risk.
* **Out-of-Scope Use:** Financial yield guarantees or automated disaster compensation claims without local field validation.

---

## 3. Training & Evaluation Data

* **Crop Recommendation Dataset:** 2,200 observations, 22 crops (100 rows per crop), 7 numeric features.
* **Historical Agricultural Production Dataset:** 49,978 cleaned records across 7 Indian States and 112 districts spanning 1997 to 2014.
* **Unit Standardization:** Cotton bales ($0.170 \text{ MT}$) and Coconut nuts ($0.00068 \text{ MT}$) converted to metric tonnes, resolving the historical 14x RMSE/MAE artifact.
* **Temporal Partitioning:**
  * Training: $1997 - 2010$ (34,812 rows)
  * Conformal Calibration: $2011 - 2012$ (6,240 rows)
  * Out-of-Time Test: $2013 - 2014$ (8,926 rows)

---

## 4. Performance Metrics Summary

| Task | Primary Metric | Baseline | AgroIntel Validated Result |
| :--- | :--- | :---: | :---: |
| **Crop Classification** | Macro-F1 Score | 0.985 | **0.995** |
| **Probability Calibration** | Expected Calibration Error (ECE) | 0.082 | **0.014** |
| **Yield Forecasting (No Area)**| Mean Absolute Error (MAE) | 39.47 t/ha (corrupted) | **0.892 t/ha** |
| **Yield Forecasting (No Area)**| Root Mean Squared Error (RMSE)| 545.52 t/ha (corrupted) | **5.367 t/ha** |
| **Interval Calibration (80%)** | Empirical Coverage (PICP) | Uncalibrated (58%) | **83.4%** |
| **Interval Width** | Mean Prediction Interval Width | N/A | **2.84 t/ha** |

---

## 5. Limitations & Ethical Safeguards

1. **Synthetic Nature of Kaggle Crop Dataset:** The 2,200-row crop recommendation dataset features well-separated Gaussian clusters. Real-world soil conditions exhibit greater continuous overlap.
2. **District Aggregate vs Microclimate:** Meteorological indicators represent district-wide spatial averages from Open-Meteo grids ($0.25^\circ \times 0.25^\circ$), which may diverge from plot-level microclimates.
3. **Out-of-Distribution Inputs:** What-if scenarios with temperature perturbations $>45^\circ\text{C}$ or rainfall $<20\text{ mm}$ trigger automated OOD warnings.
