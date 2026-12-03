# AgroIntel: Research Limitations, Assumptions, and Boundary Conditions
**Version:** 1.0.0  
**Academic Document Type:** M.Tech Thesis Chapter / Research Safeguards  

---

## 1. Data-Level Limitations & Assumptions

### 1.1 Synthetic Structure of the Benchmark Crop Recommendation Dataset
* **Limitation:** The 2,200-row crop recommendation dataset (22 crop classes, 100 observations per class) exhibits near-zero intra-class variance and well-separated multivariate Gaussian centroids.
* **Academic Consequence:** Achieving $\sim 99.55\%$ accuracy on this benchmark is technically reproducible but academically unrepresentative of real-world agricultural conditions. In actual field settings, continuous chemical gradients, micronutrient deficiencies (Zinc, Boron, Iron), and salinity gradients create overlapping suitability manifolds.
* **Safeguard:** AgroIntel treats the classification output not as a definitive choice, but merely as a soft candidate generator providing posterior probabilities $P(c)$ for downstream multi-attribute ranking.

---

### 1.2 Historical Production Reporting Granularity
* **Spatial Resolution:** Historical agricultural production data from the Directorate of Economics and Statistics (DES) is aggregated at the **administrative district level**.
* **Microclimate Masking:** A single administrative district (e.g., Pune or Belgaum) can span diverse agro-climatic sub-zones with elevation gradients from 300m to 1,200m. District averages smooth out localized microclimatic precipitation anomalies.
* **Administrative Boundary Drift:** Over the 1997–2014 period, several Indian districts underwent administrative bifurcation (e.g., creation of Yadgir from Gulbarga in Karnataka). Standardizing historic district time-series requires geospatial boundary reconciliations.

---

### 1.3 Crop Unit Harmonization Constraints
* **Coconut Copra Conversion:** Converting Coconut nuts to Metric Tonnes ($1000 \text{ nuts} \approx 0.68 \text{ MT}$) resolves the catastrophic $14\times$ RMSE/MAE anomaly. However, this assumes an average copra moisture content and husking weight that varies across coastal varieties.
* **Cotton Bale Mass:** Standard Indian cotton bales are $170\text{ kg}$ lint equivalent. Variations between seed cotton (Kapas) and ginned lint are not fully distinguished in historical DES tables.

---

## 2. Modeling & Methodological Assumptions

### 2.1 Exchangeability in Conformal Prediction
* **Theoretical Assumption:** Inductive Conformal Prediction mathematically guarantees marginal coverage:
  $$P(Y_{n+1} \in \mathcal{C}(X_{n+1})) \ge 1 - \alpha$$
  under the foundational assumption of **exchangeability** (i.i.d. observations).
* **Agronomic Reality:** Spatio-temporal crop yields violate exchangeability due to non-stationary monsoon cycles, decadal warming trends, and localized spatial autocorrelation.
* **Mitigation:** AgroIntel employs **Conformalized Quantile Regression (CQR)** with independent temporal holdout calibration sets ($2011-2012$) and reports empirical coverage across out-of-time test years ($2013-2014$).

---

### 2.2 Heuristic Climate-Risk Scoring
* **Absence of Ground-Truth Disaster Labels:** Historical DES records do not contain empirical labels for declared drought or flood events.
* **Methodological Positioning:** Climate risk indicators ($R_{\text{drought}}, R_{\text{heat}}, R_{\text{flood}}$) must be recognized as **expert-rule agronomic proxies** grounded in FAO-56 crop water requirements and ICAR thermal limits, rather than empirically supervised machine learning models.

---

### 2.3 Non-Causal Nature of TreeSHAP
* **Attribution vs Causality:** TreeSHAP calculates cooperative game-theoretic feature reliance for model predictions. It does **not** prove that perturbing a feature causally increases farm yield.
* **Multicollinearity:** Correlated weather features (Temperature, GDD, Relative Humidity) share attributions, which must be interpreted jointly rather than in isolation.

---

## 3. Deployment & Operational Safeguards

* **Out-of-Distribution (OOD) Extrapolation Warning:** Tree-based models (Random Forest, XGBoost) fail unpredictably when queried on input points outside their training convex hull. AgroIntel enforces hard boundary filters on all counterfactual what-if scenarios.
* **No Financial Guarantees:** Model predictions are decision-support aids for risk comparison, not guaranteed harvest yields or financial contracts.
