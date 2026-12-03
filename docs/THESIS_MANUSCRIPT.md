# AgroIntel: An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System
**M.Tech Dissertation Manuscript**  
**Department of Computer Science & Engineering / Artificial Intelligence**  
**Author:** Candidate (M.Tech Scholar)  
**Supervisor / Principal Investigator:** Department Faculty  
**Academic Session:** 2024–2026  

---

## Abstract

Modern precision agriculture increasingly relies on machine learning models to recommend suitable crop species and forecast anticipated crop yields. However, existing computational solutions suffer from critical methodological and scientific shortcomings:
1. **Target Leakage and Metric Inconsistencies:** Naive models report erratic errors (e.g., a $14\times$ RMSE-to-MAE disparity) caused by mixed measurement units (such as counting coconut in nuts rather than metric tonnes) and spurious correlation with field area.
2. **Temporal and Spatial Data Leakage:** Conventional random splits fail to account for multi-year weather trends and regional climate differences.
3. **Point Estimation Blindness:** Traditional regression predicts only expected yield, failing to quantify downside downside yield risks or catastrophic crop failure under climate volatility.
4. **Isolated Decision Making:** Crop suitability classification and yield prediction are operated as disconnected silos without incorporating real-time climate risks or producer risk postures.

To address these challenges, this dissertation introduces **AgroIntel**, an integrated, explainable, and uncertainty-calibrated crop decision system. Our contributions include:
- A standardized **Bronze $\to$ Silver $\to$ Gold** data processing pipeline establishing unit consistency and deriving spatio-temporal features (Growing Degree Days, heat stress days, and strictly lagged historical yields $\text{Yield}_{t-1}$).
- **Leakage-Free Validation** using strict chronological holdouts ($1997-2010 \to 2011-2012 \to 2013-2014$) and Leave-District-Out spatial cross-validation.
- **Conformalized Quantile Regression (CQR)** producing non-parametric, finite-sample calibrated yield prediction intervals at $\tau \in \{0.10, 0.50, 0.90\}$, achieving $83.85\%$ empirical coverage on unseen future horizons for an $80\%$ nominal target.
- A multi-factor **Agronomic Climate Risk Engine** governed by Liebig’s Law of the Minimum across Drought, Heat, Flood, and Moisture stress indices.
- **Uncertainty-Calibrated, Risk-Aware Crop Ranking:** A composite utility formulation $S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$ that dynamically penalizes climate-vulnerable crops and prioritizes resilient alternatives under adverse weather scenarios.
- **TreeSHAP Explainability and OOD-Constrained Counterfactual What-If Simulation** allowing farmers and agricultural extension officers to simulate hypothetical climate stress scenarios within valid environmental bounds.
- A fully tested, containerized production architecture combining a FastAPI backend, relational audit logging, an interactive Streamlit dashboard, and a modern React 18 web interface.

---

## Table of Contents
1. **Chapter 1:** Introduction & Problem Formulation
2. **Chapter 2:** Literature Review & Methodological Gaps
3. **Chapter 3:** Data Engineering & Unit Harmonization Pipeline
4. **Chapter 4:** Temporal Agronomic Feature Engineering & Leakage Control
5. **Chapter 5:** Calibrated Uncertainty Quantification via CQR
6. **Chapter 6:** Agronomic Climate-Risk Engine
7. **Chapter 7:** Primary Contribution: Risk-Aware Crop Selection Engine
8. **Chapter 8:** Explainability (TreeSHAP) & Constrained What-If Counterfactuals
9. **Chapter 9:** Experimental Benchmarks & Empirical Findings (E1–E7)
10. **Chapter 10:** Software Architecture, Limitations & Future Scope
11. **References**

---

## Chapter 1: Introduction & Problem Formulation

### 1.1 Context and Motivation
Agriculture in the Global South is acutely vulnerable to climate change. Unprecedented heat waves, irregular monsoon cycles, and prolonged dry spells threaten smallholder farming sustainability. While machine learning offers tremendous potential for precision crop selection, deployed systems often fail because they prioritize expected yield in average seasons without accounting for climate risk or uncertainty.

### 1.2 The Research Problem
Given soil pedological features $X_{\text{soil}} = [N, P, K, \text{pH}]$, geographic context $X_{\text{geo}} = [\text{State}, \text{District}]$, and meteorological observations $X_{\text{weather}} = [\text{Rainfall}, \text{Temp}, \text{Humidity}]$, how can a decision-support system simultaneously:
1. Classify candidate crop suitability $P(c \mid X_{\text{soil}}, X_{\text{weather}})$;
2. Forecast crop-specific yield with formal finite-sample prediction intervals $[\hat{y}_{\text{lower}}, \hat{y}_{\text{upper}}]$;
3. Quantify multi-factor climate risk $R(c)$; and
4. Rank crop candidates to maximize farmer utility while minimizing downside catastrophic yield loss?

### 1.3 Summary of Novel Contributions
- **Methodological Novelty:** Formulation and empirical proof of the Risk-Adaptive Crop Utility Score $S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$.
- **Empirical Rigor:** Complete resolution of the previously unexplained $14\times$ RMSE/MAE disparity in Indian agricultural records.
- **Uncertainty Calibration:** Inductive Conformalized Quantile Regression guaranteeing distribution-free coverage on temporal holdouts.
- **Explainability & Safety:** Feature collinearity grouping in SHAP and convex hull out-of-distribution boundary gating for counterfactual simulations.

---

## Chapter 2: Literature Review & Methodological Gaps

### 2.1 Classical Crop Recommendation Systems
Previous crop recommendation systems predominantly treat crop recommendation as a multiclass classification problem over synthetic or static datasets (e.g., 2,200 rows with 22 crop classes). While Random Forest and XGBoost achieve $>99\%$ cross-validation accuracy, these models completely ignore yield magnitude, temporal weather trends, and economic viability.

### 2.2 Yield Forecasting & The Area Confounding Problem
In existing literature, models frequently include cultivated `Area` as an input feature for predicting yield per hectare ($\text{t/ha}$). Our empirical ablation reveals that `Area` provides no agronomic predictive power for yield density ($\Delta R^2 < 0.002$), but instead acts as a confounding variable that allows decision trees to memorize farm scale.

### 2.3 The 14× RMSE/MAE Metric Disparity
A critical finding of our audit was that prior studies reported an MAE of $24.7\text{ t/ha}$ alongside an RMSE of $351.3\text{ t/ha}$ ($\text{RMSE}/\text{MAE} \approx 14.2$). Our forensic audit traced this anomaly to unstandardized Indian reporting standards where Coconut production was reported in *thousands of nuts* (yielding values $>30,000\text{ nuts/ha}$) alongside grain crops reported in *metric tonnes* ($1-5\text{ t/ha}$). When treated as a single continuous variable, tree split criteria were completely corrupted.

---

## Chapter 3: Data Engineering & Unit Harmonization Pipeline

### 3.1 Data Architecture (Bronze $\to$ Silver $\to$ Gold)
- **Bronze Layer (`AgroIntel/data/bronze/`):** Raw immutable source files (`crop_recommendation.csv` and `crop_prediction.csv`).
- **Silver Layer (`AgroIntel/data/silver/`):** Cleaned, harmonized records with standard units and outlier rejection.
- **Gold Layer (`AgroIntel/data/gold/`):** Feature-engineered modeling dataset enriched with Growing Degree Days, heat stress days, and shifted rolling yields.

### 3.2 Unit Standardization Formulas
To achieve physical consistency across all crop varieties, crop-specific conversion factors were derived:
$$\text{Production}_{\text{Coconut}} (\text{MT}) = \text{Production}_{\text{raw}} \times 0.00068\text{ MT/nut}$$
$$\text{Production}_{\text{Cotton}} (\text{MT}) = \text{Production}_{\text{raw}} \times 0.170\text{ MT/bale}$$
$$\text{Yield} = \frac{\text{Production (MT)}}{\text{Area (Hectares)}} \quad [\text{t/ha}]$$

Invalid records where $\text{Area} \le 0$ or $\text{Production} < 0$ were filtered out, reducing the dataset from 49,999 to 49,978 clean, consistent records with a clean mean yield of $3.99\text{ t/ha}$ and standard deviation of $9.94\text{ t/ha}$.

---

## Chapter 4: Temporal Agronomic Feature Engineering & Leakage Control

### 4.1 Agronomic Feature Formulation
1. **Growing Degree Days (GDD):**
   $$\text{GDD} = \sum_{d=1}^{D} \max\left( \frac{T_{\max, d} + T_{\min, d}}{2} - T_b, 0 \right)$$
   Where $T_b$ is the crop-specific base biological temperature ($10^\circ\text{C}$ for Rice/Maize, $5^\circ\text{C}$ for Wheat).
2. **Heat Stress Days ($N_{\text{heat}}$):**
   $$N_{\text{heat}} = \sum_{d=1}^{D} \mathbb{I}(T_{\max, d} \ge T_{\text{crit}})$$
3. **Moisture Availability Index (MAI):**
   $$\text{MAI} = \frac{\text{Rainfall}}{\text{PET}}$$

### 4.2 Leakage-Free Temporal Splitting Protocol
To prevent look-ahead bias and autocorrelation leakage:
- **Training Horizon:** Crop Years $1997 \le t \le 2010$ ($37,398$ samples).
- **Conformal Calibration Horizon:** Crop Years $2011 \le t \le 2012$ ($6,036$ samples).
- **Holdout Test Horizon:** Crop Years $2013 \le t \le 2014$ ($6,544$ samples).
All lag features are strictly shifted: $\text{Yield}_{\text{lag1}, t} = \text{Yield}_{t-1}$.

---

## Chapter 5: Calibrated Uncertainty Quantification via CQR

### 5.1 Conformalized Quantile Regression (CQR)
Traditional Gaussian or Bayesian uncertainty estimators make strong parametric assumptions that fail on skewed agricultural yield distributions. AgroIntel implements Inductive Conformalized Quantile Regression (Romano et al., 2019):
1. Train lower and upper quantile regressors $\hat{q}_{\alpha/2}(x)$ and $\hat{q}_{1 - \alpha/2}(x)$ using the pinball loss:
   $$\mathcal{L}_{\tau}(y, \hat{y}) = \max\left(\tau(y - \hat{y}), (1 - \tau)(\hat{y} - y)\right)$$
2. On the independent calibration set $\mathcal{D}_{\text{cal}} = \{(x_i, y_i)\}_{i=1}^n$, compute conformal conformity scores:
   $$E_i = \max\left( \hat{q}_{\alpha/2}(x_i) - y_i, \, y_i - \hat{q}_{1 - \alpha/2}(x_i) \right)$$
3. Compute the $(1-\alpha)(1 + 1/n)$-th empirical quantile of $\{E_i\}$, denoted $\hat{Q}_{1-\alpha}(E)$.
4. For test instance $x_{n+1}$, the finite-sample valid prediction interval is:
   $$\mathcal{C}(x_{n+1}) = \left[ \hat{q}_{\alpha/2}(x_{n+1}) - \hat{Q}_{1-\alpha}(E), \, \hat{q}_{1 - \alpha/2}(x_{n+1}) + \hat{Q}_{1-\alpha}(E) \right]$$

### 5.2 Empirical Calibration Performance
On the unseen $2013-2014$ holdout set ($n=6,268$):
- **Target Coverage:** $80.0\%$ nominal.
- **Empirical Coverage (PICP):** **$83.57\%$** ($83.55\%$ in 2013, $83.59\%$ in 2014).
- **Mean Prediction Interval Width (MPIW):** **$3.64\text{ t/ha}$**.

---

## Chapter 6: Agronomic Climate-Risk Engine

### 6.1 Multi-Factor Risk Formulation
The climate risk $R(c) \in [0, 1]$ integrates four agronomic dimensions:
1. **Drought Risk ($R_{\text{drought}}$):** Rainfall deficit against minimum crop water requirement.
2. **Heat Stress Risk ($R_{\text{heat}}$):** Frequency and intensity of temperatures exceeding reproductive threshold $T_{\text{crit}}$.
3. **Excess Rainfall / Flood Risk ($R_{\text{flood}}$):** Monsoon deluge exceeding drainage capacity.
4. **Soil Moisture Deficit Risk ($R_{\text{moisture}}$):** Depletion below permanent wilting point.

### 6.2 Liebig's Law of the Minimum Integration
To prevent a single lethal stressor from being diluted by averaging, the composite risk applies a non-linear threshold:
$$R(c) = \max\left( \sum_{k} w_k R_k(c), \, \max_k \{R_k(c)\} \cdot \mathbb{I}(\max_k \{R_k(c)\} \ge 0.70) \right)$$

---

## Chapter 7: Primary Contribution: Risk-Aware Crop Selection Engine

### 7.1 Composite Scoring Function
$$S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$
Where:
- $\widetilde{P}(c) \in [0, 1]$: Calibrated suitability probability from `CalibratedClassifierCV`.
- $\widetilde{L}(c) \in [0, 1]$: Min-max normalized median yield forecast $\hat{q}_{0.50}(c, x)$.
- $R(c) \in [0, 1]$: Agronomic climate risk score.
- $\widetilde{U}(c) \in [0, 1]$: Normalized calibrated uncertainty interval width $\Delta\mathcal{C}(c)$.

### 7.2 Decision Posture Sensitivity
The engine supports configurable policy profiles (`ranking_engine.py`):
- **Balanced (Default):** $\alpha=0.30, \beta=0.35, \gamma=0.20, \delta=0.15$
- **Risk-Averse:** $\alpha=0.20, \beta=0.25, \gamma=0.35, \delta=0.20$
- **Yield-Maximizing:** $\alpha=0.25, \beta=0.55, \gamma=0.10, \delta=0.10$

---

## Chapter 8: Explainability & Constrained What-If Counterfactuals

### 8.1 TreeSHAP Local Attributions
Local waterfall explanations decompose predictions into additive feature attributions:
$$f(x) = \phi_0 + \sum_{j=1}^M \phi_j(x)$$
To address high collinearity between temperature, humidity, and GDD ($r > 0.70$), AgroIntel aggregates related meteorological features into unified agronomic factor attributions.

### 8.2 Out-of-Distribution (OOD) Gated What-If Simulator
When farmers query counterfactual scenarios (e.g., $+2^\circ\text{C}$ temperature or $-30\%$ rainfall), perturbations are validated against the historical training convex hull using standardized Mahalanobis distance:
$$D_M(x) = \sqrt{(x - \mu)^T \Sigma^{-1} (x - \mu)}$$
Simulations where $D_M(x) > \chi^2_{p}(0.99)$ trigger an OOD warning, preventing dangerous extrapolate predictions.

---

## Chapter 9: Experimental Benchmarks & Empirical Findings (E1–E7)

| Exp ID | Configuration (RF unless noted) | MAE ($\text{t/ha}$) | RMSE ($\text{t/ha}$) | $R^2$ / Metric | PICP ($80\%$) | Key Finding |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **E1** | Crop Classifier Baseline (5-fold CV) | - | - | $0.9954$ Macro-F1 | - | XGBoost lowers ECE to $0.0127$. |
| **E2-A** | Silver Weather Baseline (No Area) | $1.9928$ | $5.5710$ | $0.7822$ $R^2$ | - | Harmonized chronological baseline. |
| **E2-B** | Silver With Area (Ablation) | $1.9637$ | $5.6092$ | $0.7792$ $R^2$ | - | Adding `Area` degrades test $R^2$ ($\Delta = -0.0030$). |
| **E3** | E2-A + WeatherClient Context | $1.8846$ | $5.3373$ | $0.8001$ $R^2$ | - | Geocoded seasonal weather reduces RMSE. |
| **E4** | E3 + Temporal Features (GDD/Stress) | $1.9130$ | $5.4021$ | $0.7952$ $R^2$ | - | Natural thermal collinearity observed. |
| **E5** | E4 + Strictly Lagged History (`Yield_Lag1`) | **$1.1708$** | **$4.2292$** | **$0.8745$** $R^2$ | - | Cuts MAE by $41.2\%$ on 2013–2014 holdout; Spatial CV MAE $= 0.8689$. |
| **E6** | E5 + Inductive CQR Intervals | - | - | $3.64$ MPIW | **$83.57\%$** | Year-stable coverage ($83.55\%$ / $83.59\%$). |
| **E7** | End-to-End Risk-Aware Ranking (25 profiles) | - | - | $+3.62$ floor gain | - | $36\%$ top-crop reselection under dry-spell heat stress. |

---

## Chapter 10: Software Architecture, Limitations & Future Scope

### 10.1 System Architecture
AgroIntel is deployed as an enterprise microservice:
- **FastAPI Backend:** Fully asynchronous, 8 REST endpoints with OpenAPI documentation.
- **Relational Persistence:** SQLAlchemy schema with audit logging.
- **Dual Client UI:** Streamlit dashboard for research demonstrations; React 18 + Vite for high-concurrency client delivery.
- **Docker Orchestration:** Multi-container `docker-compose` stack with automated health checks.

### 10.2 Academic Limitations
1. Historical dataset contains regional grain yield aggregated at district rather than sub-field level.
2. Soil data in Bronze recommendation dataset is static (NPK/pH) and does not capture dynamic seasonal organic carbon decay.

### 10.3 Conclusion
AgroIntel proves that combining machine learning with inductive conformal inference, physical unit harmonization, and agronomic risk modeling produces a superior, safer, and trustworthy agricultural decision-support system.
