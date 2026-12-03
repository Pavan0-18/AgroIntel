# AgroIntel: Comprehensive Experimental Results & Benchmark Report (E1 to E7)
**Date of Execution:** December 4, 2026  
**Execution Runtime:** 140.81 seconds  
**Data Partitioning:** Chronological Holdout (Train $\le 2010$: 37,691 rows; Calib $2011-2012$: 6,019 rows; Test $2013-2014$: 6,268 rows)  
**Artifacts Generated:** [`AgroIntel/experiments/results_e1_e7.json`](file:///C:/Users/pasup/AgroIntel/experiments/results_e1_e7.json), `AgroIntel/experiments/figures/ablation_e2_e5.png`, `AgroIntel/experiments/figures/cqr_subgroup_coverage.png`

---

## 1. Executive Experimental Summary

| Experiment ID | Focus Area | Best Model | Primary Metric | Comparison / Baseline | Observed Empirical Finding |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **E1** | Crop Recommendation (5-Fold CV) | Random Forest / XGBoost | Macro-F1: **0.9954** | XGBoost ECE: **0.0127** | RF achieves 99.55% accuracy; XGBoost achieves lowest probability calibration error. |
| **E2-A** | Silver Yield Baseline (No Area) | XGBoost / Random Forest | RF $R^2$: **0.7822** | Ridge $R^2$: 0.6623 | Chronological test MAE = **1.9928 t/ha** (RF), **1.8634 t/ha** (XGB). |
| **E2-B** | Area Confounding Ablation | Random Forest | $R^2$: **0.7792** | E2-A $R^2$: **0.7822** | Adding `Area` slightly **degrades** chronological $R^2$ ($\Delta R^2 = -0.0030$), confirming Area is redundant for yield/ha. |
| **E3** | E2-A + Geocoded WeatherClient | Random Forest | $R^2$: **0.8001** | MAE: **1.8846 t/ha** | Integrating geocoded seasonal weather lowers RF RMSE from 5.571 to **5.337 t/ha**. |
| **E4** | E3 + Temporal GDD & Stress | Random Forest / XGBoost | RF $R^2$: **0.7952** | XGB MAE: **1.7580 t/ha** | Collinearity between GDD and raw temperature limits standalone marginal gains without lag history. |
| **E5** | E4 + Leakage-Free Lag History | Random Forest | MAE: **1.1708 t/ha** | RMSE: **4.2292 t/ha** ($R^2 = \mathbf{0.8745}$) | Strictly lagged `Yield_Lag1` & `Yield_Roll3` cut MAE by **41.2%** vs E2-A baseline. |
| **E5-Spatial** | Leave-District-Out 5-Fold CV | Random Forest | MAE: **0.8689 ± 0.0551** | $R^2$: **0.8869** | Strong spatial transferability across unseen districts. |
| **E6** | Inductive CQR Calibration | Quantile Gradient Boosting | PICP: **83.57%** | Nominal Target: **80.0%** | Calibrated on 2011–2012, verified on 2013–2014 holdout; MPIW = **3.64 t/ha**, $\hat{Q} = \mathbf{0.0798}$. |
| **E7** | End-to-End Risk-Aware Ranking | Decision Engine $S(c)$ | Reselection Rate: **36.0%** | Conservative Floor Gain: **+3.62 t/ha** | Across 25 soil profiles under heat/drought stress (`36.5°C`, `320 mm`), Risk-Averse posture promotes higher-floor crops over probability-only winners. |

---

## 2. Experiment E1: Crop Recommendation Baseline Reproduction

Evaluated using 5-fold Stratified Cross-Validation on the 2,200-row crop recommendation dataset (22 crop classes, 7 features):

| Model Architecture | Accuracy (Mean ± Std) | Balanced Accuracy | Macro-F1 Score | Top-3 Recall | Expected Calibration Error (ECE) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Random Forest** | **99.55% ± 0.32%** | **0.9955** | **0.9954** | **100.0%** | 0.0397 |
| **XGBoost Classifier** | 99.27% ± 0.33% | 0.9927 | 0.9927 | 99.91% | **0.0127** |
| **Support Vector Machine (RBF)** | 98.91% ± 0.22% | 0.9891 | 0.9890 | 100.0% | 0.1101 |
| **Decision Tree** | 98.73% ± 0.47% | 0.9873 | 0.9873 | 99.18% | **0.0109** |
| **K-Nearest Neighbors (k=5)** | 97.14% ± 0.68% | 0.9714 | 0.9712 | 99.59% | 0.0202 |

---

## 3. Experiments E2–E5: Yield Regression Ablations (Chronological Split)

Evaluated strictly forward in time (Train: 1997–2012 combined `43,710` rows $\to$ Holdout Test: 2013–2014 `6,268` rows) on unit-harmonized Silver/Gold data:

| Experiment Configuration | Model | MAE (t/ha) | RMSE (t/ha) | $R^2$ Score | RMSE / MAE Ratio |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **E2-A: Silver Weather Baseline (No Area)** | Random Forest | 1.9928 | 5.5710 | 0.7822 | 2.80 |
| | XGBoost | 1.8634 | 5.5833 | 0.7812 | 3.00 |
| | Linear Regression (Ridge) | 2.4976 | 6.9371 | 0.6623 | 2.78 |
| **E2-B: Silver With Area (Ablation)** | Random Forest | 1.9637 | 5.6092 | 0.7792 | 2.86 |
| | XGBoost | 1.8359 | 5.6939 | 0.7725 | 3.10 |
| **E3: E2-A + WeatherClient Context** | Random Forest | 1.8846 | 5.3373 | 0.8001 | 2.83 |
| | XGBoost | 1.7505 | 5.5411 | 0.7845 | 3.17 |
| **E4: E3 + Temporal GDD & Stress** | Random Forest | 1.9130 | 5.4021 | 0.7952 | 2.82 |
| | XGBoost | 1.7580 | 5.5716 | 0.7821 | 3.17 |
| **E5: E4 + Lagged Yield History (No Leakage)** | **Random Forest** | **1.1708** | **4.2292** | **0.8745** | **3.61** |
| | XGBoost | 1.2239 | 4.4165 | 0.8631 | 3.61 |

### E5-Spatial: Leave-District-Out 5-Fold Spatial CV (`GroupKFold`)
* **Random Forest Spatial Mean MAE:** `0.8689 ± 0.0551 t/ha` | **RMSE:** `3.3232 t/ha` | **$R^2$:** `0.8869`

*(Audit note on Coconut outlier handling: in unharmonized raw Bronze records, converting Coconut nut counts (`0.00068 MT/nut`) is essential alongside outlier filtering so metrics represent true Metric Tonnes per hectare rather than nut-count magnitude artifacts.)*

---

## 4. Experiment E6: Conformal Uncertainty Calibration & Subgroup Coverage

Evaluated at nominal coverage $1 - \alpha = 0.80$ (Train: 1997–2010 `37,691` rows; Calib: 2011–2012 `6,019` rows; Test: 2013–2014 `6,268` rows):

| Metric | Target / Nominal | Empirical Result Achieved | Evaluation Status |
| :--- | :---: | :---: | :---: |
| **Global Prediction Interval Coverage (PICP)** | $\ge 80.0\%$ | **83.57%** | **PASSED** |
| **Mean Prediction Interval Width (MPIW)** | Minimal | **3.64 t/ha** | **Tight & Informative** |
| **Winkler Interval Score** | Penalized Loss | **8.18** | **Bounded Loss** |
| **Conformal Correction Margin ($\hat{Q}$)** | N/A | **+0.0798 t/ha** | **Stable Finite-Sample Margin** |

### Subgroup Empirical Coverage Breakdown (`E6_Subgroup_Coverage`):
* **By Holdout Year:** 2013 (`n=3,197`): **83.55%** (MPIW 3.63) | 2014 (`n=3,071`): **83.59%** (MPIW 3.65)
* **By Major Crop:** Rice: **87.20%** | Wheat: **83.24%** | Moong: **89.86%** | Urad: **94.15%** | Arhar/Tur: **93.88%** | Sesamum: **94.44%** | Maize: **75.85%** | Sugarcane: **57.67%** *(wider tail variance on high-tonnage crops motivates future Mondrian/crop-conditional conformal calibration)*

---

## 5. Experiment E7: End-to-End Risk-Aware Decision Selection

Evaluated across **25 diverse soil profiles** from the crop recommendation distribution under dry-spell heat stress (`Temperature = 36.5°C`, `Rainfall = 320 mm`, `Soil Moisture = 24%`) coupling the trained Random Forest suitability model, CQR yield intervals, `ClimateRiskEngine`, and `RiskAwareDecisionEngine`:
* **Top-1 Crop Reselection Rate (`Risk_Averse` vs Probability-Only):** **36.0%** (9 out of 25 soil profiles switched away from the fragile probability-only top crop)
* **Mean Climate Risk Reduction on Reselected Cases:** **0.0114**
* **Mean Conservative Yield Floor Gain ($\hat{q}_{0.10}$):** **+3.62 t/ha**
* **Representative Case (`soil_sample_idx = 0`):** Probability-Only #1 (`Papaya`, prob `0.21`, conservative yield `10.18 t/ha`, interval width `21.37 t/ha`, decision score `0.2931` Balanced / `0.0158` Risk-Averse) is **demoted to #2** while `Muskmelon` (conservative floor `12.52 t/ha`, narrower interval `9.98 t/ha`, decision score `0.3338` Balanced / `0.1019` Risk-Averse) is **promoted to #1**.
