# AgroIntel: Formal Experiment Tracker & Replication Log
**Standard:** Open Science / M.Tech Dissertation Replication  

---

## Controlled Experiment Registry (E1 to E7)

| Exp ID | Experiment Name | Model Family | Key Features | Split Strategy | Target Metric (Expected / Achieved) | Status | Log Directory |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **E1** | Baseline Crop Recommendation | RF, XGB, SVM, KNN | 7 Soil/Climate Features | Stratified 5-Fold & OOD Perturbation | Macro-F1 $\ge 0.98$, ECE $\le 0.05$ | PENDING | `experiments/e1_crop_baseline/` |
| **E2-A**| Baseline Yield Regressor (Without Area) | RF, XGB, Linear Reg | Crop, District, Season, Temp, Humidity, Soil Moisture | Chronological ($1997-2010 \to 2013-2014$) | True physical MAE & RMSE, $R^2 \ge 0.65$ | PENDING | `experiments/e2a_yield_no_area/` |
| **E2-B**| Baseline Yield Regressor (With Area) | RF, XGB, Linear Reg | E2-A + Area | Chronological | Test Area scale-confounding effect | PENDING | `experiments/e2b_yield_with_area/` |
| **E3** | Weather-Augmented Yield Model | XGBoost, LightGBM | E2-A + Open-Meteo seasonal weather stats | Chronological | Compare $\Delta \text{RMSE}$ vs E2-A | PENDING | `experiments/e3_weather_augmented/` |
| **E4** | Temporal Agronomic Feature Model | XGBoost | E3 + GDD, CDD, Heat Days, Rain Anomaly | Chronological | Compare feature importance of GDD vs Raw Temp | PENDING | `experiments/e4_temporal_features/` |
| **E5** | Spatio-Temporal History Model | XGBoost + Spatial Encoders | E4 + Lagged Yield, 3-Yr Rolling Mean, Regional Trend | Chronological + Leave-District-Out | Measure regional transferability | PENDING | `experiments/e5_spatial_temporal/` |
| **E6** | Conformal Uncertainty Calibration | Pinball Quantiles + Inductive CQR | E5 Features ($\tau \in \{0.1, 0.5, 0.9\}$) | Calib ($2011-2012$), Test ($2013-2014$) | $\text{PICP} \ge 80\%$, MPIW minimal, Winkler score | PENDING | `experiments/e6_conformal_calib/` |
| **E7** | Risk-Aware Decision Selection | Full End-to-End Pipeline | All Features + Risk Engine + Ranking $S(c)$ | Multi-Scenario Simulation & Sensitivity | Downside Risk Reduction vs Top-1 Accuracy | PENDING | `experiments/e7_risk_decision/` |

---

## Detailed Run Records

*(Individual run parameters, seed numbers, runtime execution logs, and loss curves will be recorded dynamically as each experiment executes).*
