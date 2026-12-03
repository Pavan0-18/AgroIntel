# AgroIntel: Known Issues, Risk Registry & Technical Safeguards
**Version:** 1.0.0  
**Status:** Active  

---

## 1. Scientific & Methodological Risks

| Issue ID | Severity | Category | Description | Mitigation Strategy |
| :--- | :---: | :--- | :--- | :--- |
| **ISSUE-01** | CRITICAL | Data Quality | Unit inconsistency in Indian agricultural datasets (coconut nuts vs cereal tonnes) causing artificial $14\times$ RMSE/MAE disparity. | Implement crop-specific conversion factors in Silver layer; isolate or convert coconut and cotton to metric tonnes. |
| **ISSUE-02** | CRITICAL | ML Leakage | Random 80/20 train/test splitting leaks temporal weather trends and spatial district microclimates. | Enforce strict chronological split ($1997-2010$ train, $2011-2012$ calib, $2013-2014$ test) and leave-district-out spatial CV. |
| **ISSUE-03** | HIGH | Target Leakage | Including `Area` as a feature when predicting derived $\text{Yield} = \text{Production} / \text{Area}$. | Train model explicitly without `Area` as default; run explicit ablation comparing with/without `Area`. |
| **ISSUE-04** | HIGH | Research Validity | 99.55% crop recommendation accuracy is an artifact of synthetic Gaussian cluster dataset. | Perform noise perturbation testing; evaluate Expected Calibration Error (ECE); explicitly disclose dataset nature in thesis. |
| **ISSUE-05** | HIGH | Uncertainty | Standard conformal prediction assumes exchangeability, violated by non-stationary climate time-series. | Implement Conformalized Quantile Regression (CQR); evaluate subgroup coverage across individual years and districts. |
| **ISSUE-06** | MEDIUM | Decision Theory | Linear ranking formula $S(c) = \alpha P + \beta L - \gamma R - \delta U$ combines incommensurable units. | Apply min-max normalization to candidate crops; conduct sensitivity analysis across multiple risk postures. |
| **ISSUE-07** | MEDIUM | Explainability | Collinear weather features (mean temp, min temp, max temp, GDD) cause arbitrary attribution splits in TreeSHAP. | Group collinear weather features into aggregate blocks; report correlation matrix alongside SHAP summary. |
| **ISSUE-08** | MEDIUM | Counterfactuals | Extreme what-if scenarios (e.g. $+6^\circ\text{C}$, $-60\%$ rain) create out-of-distribution (OOD) feature vectors. | Implement convex hull / Mahalanobis distance OOD detection; flag extrapolation warnings in API and UI. |

---

## 2. Engineering & Operational Limitations

1. **Weather API Rate Limits:** Open-Meteo free tier imposes hourly/daily request throttling.
   * *Mitigation:* Implement a local SQLite/JSON weather cache with district coordinate hashing to ensure each location/season is downloaded at most once.
2. **Model Persistence Compatibility:** Pickled scikit-learn or XGBoost pipelines can break across minor library updates.
   * *Mitigation:* Freeze exact library versions in `requirements.txt` and store model metadata JSON sidecar files alongside `.joblib` artifacts.
3. **Hardware Constraints:** Development and evaluation executed in a local CPU environment.
   * *Mitigation:* Tree-based models (Random Forest, XGBoost) optimized for CPU multi-threading (`n_jobs=-1`); avoided unnecessary deep learning or heavy GPU dependencies.
