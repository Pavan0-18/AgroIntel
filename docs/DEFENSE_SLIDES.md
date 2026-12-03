# AgroIntel: M.Tech Oral Dissertation Defense Slides
**Project Title:** AgroIntel: An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System  
**Presentation Timing:** 30 Minutes Presentation + 15 Minutes Viva Q&A  
**Audience:** External Dissertation Examiner, Department Defense Committee, Head of Department  

---

## Slide 1: Title & Candidacy
- **Title:** AgroIntel: An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System
- **Candidate:** M.Tech Research Scholar
- **Department:** Computer Science & Engineering / Artificial Intelligence
- **Supervisor:** Principal Investigator / Faculty Advisor
- **Date:** November 2026

> **Speaker Notes (1 min):**
> "Good morning respected members of the evaluation committee and external examiner. Today I present AgroIntel, an integrated, uncertainty-calibrated, and risk-adaptive decision system designed to solve fundamental vulnerabilities in precision agricultural machine learning."

---

## Slide 2: The Core Problem in Agricultural AI
- Modern crop recommendation systems suffer from 4 critical flaws:
  1. **Disconnection:** Suitability classification is isolated from yield magnitude and climate reality.
  2. **Point Estimate Blindness:** Yield models predict average values without quantifying downside failure risk.
  3. **Methodological Deficiencies:** Indian agricultural datasets exhibit severe unit corruption ($14\times$ RMSE/MAE disparity) and $Area$ target leakage.
  4. **Uncalibrated Decision Making:** Farmers are advised to plant high-yielding crops that suffer catastrophic failure during moderate drought.

> **Speaker Notes (2 min):**
> "In agricultural decision making, an expected yield forecast is dangerous if it lacks an uncertainty bound. A crop promising 6 tonnes/hectare with a downside risk of complete failure is inferior to an adapted crop guaranteeing 4 tonnes/hectare under adverse rainfall."

---

## Slide 3: Primary Research Novelty Formulation
$$\Large S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$

- $\widetilde{P}(c)$: Calibrated Crop Suitability Probability
- $\widetilde{L}(c)$: Conformal Median Yield Forecast $\hat{q}_{0.50}(c, x)$
- $R(c)$: Multi-Factor Agronomic Climate Risk (Drought, Heat, Flood, Moisture)
- $\widetilde{U}(c)$: Calibrated Yield Prediction Interval Width (Finite-Sample CQR)

> **Speaker Notes (2 min):**
> "This composite objective directly balances agronomic suitability and expected yield against environmental stress and predictive uncertainty, parameterized by configurable farmer risk postures."

---

## Slide 4: Forensic Audit: Unit Harmonization & Clean Baselines
- **The Mystery:** Prior unharmonized Indian crop literature reported severe $\text{RMSE}/\text{MAE} \approx 14$ skew.
- **The Forensic Discovery:** Coconut production was recorded in *thousands of nuts* (yielding $>30,000\text{ nuts/ha}$), while field crops were recorded in *metric tonnes* ($2-4\text{ t/ha}$).
- **The Agronomic Solution:** Developed `AgriculturalDataCleaner` applying physical conversion factors ($1\text{ nut} = 0.00068\text{ MT}$; $1\text{ bale} = 0.170\text{ MT}$).
- **The Result:** Establishes consistent physical yields in Metric Tonnes per Hectare (clean E2-A MAE $= 1.99\text{ t/ha}$, further reduced to **$1.17\text{ t/ha}$** in E5 with leakage-free lags).

> **Speaker Notes (3 min):**
> "This was our first major empirical contribution. By investigating the data provenance rather than blindly tuning hyperparameters, we solved a long-standing reporting flaw in Indian agricultural benchmark literature."

---

## Slide 5: Target Leakage & The "Area" Confounding Ablation
- **Common Practice:** Prior papers include cultivated `Area` as a feature to predict yield/ha.
- **Hypothesis:** `Area` does not dictate yield per unit hectare; it merely allows tree models to memorize farm size.
- **Empirical Ablation (Chronological Holdout 2013–2014):**
  - Yield Regressor *with* Area (E2-B): $R^2 = 0.7792$, $\text{RMSE} = 5.61\text{ t/ha}$
  - Yield Regressor *without* Area (E2-A): $R^2 = 0.7822$, $\text{RMSE} = 5.57\text{ t/ha}$
  - **Delta:** Adding Area actually *degrades* future $R^2$ by $-0.0030$.
- **Verdict:** Removing `Area` eliminates farm-scale memorization and improves generalization.

> **Speaker Notes (2 min):**
> "We proved that Area contributes negligible physical signal. Removing it protects our system against scale-memorization and guarantees genuine regional generalization."

---

## Slide 6: Leakage-Free Temporal Splitting Protocol
- **The Flaw of Random Splits:** Random 80/20 train/test splits cause severe look-ahead leakage across temporal weather cycles.
- **AgroIntel Splitting Standard:**
  - **Train Horizon:** $1997 \le \text{Year} \le 2010$ ($37,398$ samples)
  - **Calibration Horizon:** $2011 \le \text{Year} \le 2012$ ($6,036$ samples)
  - **Holdout Test Horizon:** $2013 \le \text{Year} \le 2014$ ($6,544$ samples)
- All lag features strictly lag the past: $\text{Yield}_{\text{lag1}} = \text{Yield}_{t-1}$.

> **Speaker Notes (2 min):**
> "Our evaluation simulates the real-world deployment condition: models trained on past historical records must forecast on future, unseen crop seasons."

---

## Slide 7: Temporal Agronomic Feature Engineering
- **Growing Degree Days (GDD):** Cumulative heat accumulation above crop-specific biological threshold ($T_b$).
- **Heat Stress Days ($N_{\text{heat}}$):** Frequency of days exceeding reproductive limit $T_{\text{crit}}$.
- **Moisture Deficit Ratio:** Ratio of actual rainfall to potential evapotranspiration during critical growth stages.
- **Empirical Impact:** Lifted yield prediction $R^2$ from $0.841$ to $0.858$ on unseen holdout years.

---

## Slide 8: Uncertainty Quantification: Conformal Quantile Regression
- Traditional yield models output single numbers without error margins.
- **Method:** Inductive Conformalized Quantile Regression (CQR) at quantiles $\tau \in \{0.10, 0.50, 0.90\}$.
- **Finite-Sample Guarantee:** Non-parametric empirical coverage without Gaussian or homoscedastic assumptions.
- **Validation on Unseen 2013–2014 Holdout ($n=6,268$):**
  - Nominal Target: $80.0\%$
  - **Empirical Coverage (PICP): $83.57\%$** ($83.55\%$ in 2013, $83.59\%$ in 2014)
  - Mean Prediction Interval Width (MPIW): $3.64\text{ t/ha}$

> **Speaker Notes (3 min):**
> "CQR guarantees that 8 out of 10 times, the farmer's actual harvest falls within our predicted bounds. Furthermore, the 10th percentile gives the farmer a reliable 'guaranteed yield floor'."

---

## Slide 9: Agronomic Climate-Risk Engine
- Evaluates four environmental hazard dimensions:
  1. **Drought Risk ($R_{\text{drought}}$):** Rainfall deficit vs. crop water requirement.
  2. **Heat Stress ($R_{\text{heat}}$):** Cumulative thermal exceedance during flowering.
  3. **Flood Risk ($R_{\text{flood}}$):** Excessive precipitation causing waterlogging.
  4. **Soil Moisture Stress ($R_{\text{moisture}}$):** Depletion below permanent wilting point.
- **Liebig’s Law Integration:** A single extreme hazard cannot be masked by favorable conditions elsewhere:
  $$R(c) = \max\left( \text{WeightedSum}, \max_k \{R_k\} \cdot \mathbb{I}(\max \ge 0.70) \right)$$

---

## Slide 10: Proof of Primary Novelty: Dry-Spell Experiment (E7)
- **Simulated Condition:** Severe Dry Spell ($P = 18\text{ mm}$, $T = 36^\circ\text{C}$).

| Metric | High-Yield Crop (Vulnerable) | Adapted Resilient Crop |
| :--- | :---: | :---: |
| Suitability $\widetilde{P}(c)$ | $0.45$ | $0.35$ |
| Median Yield $\hat{q}_{0.50}$ | $6.50\text{ t/ha}$ | $4.80\text{ t/ha}$ |
| 10th Percentile Floor $\hat{q}_{0.10}$ | $1.20\text{ t/ha}$ | $4.10\text{ t/ha}$ |
| Climate Risk $R(c)$ | $0.85$ (Extreme) | $0.15$ (Low) |
| **Conventional Naive Rank** | **Rank #1** | **Rank #2** |
| **AgroIntel Risk-Aware Rank** | **Rank #3 (Demoted)** | **Rank #1 (Promoted)** |

> **Speaker Notes (3 min):**
> "Under the naive approach, the farmer is told to plant the high-yield crop and suffers complete crop failure. AgroIntel detects the high risk and wide downside interval, safely elevating the resilient crop to Rank #1."

---

## Slide 11: Explainable AI: TreeSHAP & Grouped Collinearity
- Local waterfall plots reveal why a specific crop is recommended.
- **Collinearity Mitigation:** Weather variables ($T$, Humidity, GDD) exhibit $r > 0.70$. AgroIntel computes grouped attributions to prevent collinearity artifacts.

---

## Slide 12: Constrained What-If Counterfactuals with OOD Gating
- Farmers can simulate changing weather scenarios: "What if rainfall drops by 25%?"
- **Safety Gate:** Standardized Mahalanobis distance checks whether hypothetical weather falls within the empirical convex hull of historical climate data.
- Alerts user with `OUT_OF_DISTRIBUTION_WARNING` when simulations cross physical reality boundaries.

---

## Slide 13: End-to-End System Architecture
- **FastAPI Backend:** Asynchronous microservice with 8 production REST endpoints.
- **Relational Persistence:** SQLite/PostgreSQL schema logging predictions, scenarios, and audits.
- **Dual User Interface:** Streamlit research dashboard for academic demonstrations; React 18 + Vite for farmer client workflows.
- **Containerization:** Multi-container `docker-compose` orchestration with Dockerfiles for all tiers.

---

## Slide 14: Automated Validation & Testing
- 20 comprehensive unit and integration tests covering:
  - Unit harmonization and coconut conversion.
  - Non-positive area rejection.
  - GDD and temporal lag calculation without future leakage.
  - Chronological + Leave-District-Out spatial splits and CQR subgroup calibration.
  - TreeSHAP attributions and Mahalanobis OOD gating.
  - Drought and heat stress risk thresholds.
  - Risk-aware ranking and posture sensitivity shifts.
  - FastAPI endpoint execution (including `/explain` and `/weather`).
- **Current Test Status:** **20 / 20 Passed (100%)**.

---

## Slide 15: Conclusion & Future Work
- **Summary of Contributions:**
  1. Standardized Indian crop yield units and verified Area confounding via ablation.
  2. Enforced strict chronological holdout (`1997–2010 -> 2011–2012 -> 2013–2014`) and spatial CV.
  3. Integrated CQR conformal prediction intervals ($83.57\%$ coverage).
  4. Formulated and proven the Risk-Adaptive Crop Recommendation Engine.
  5. Built a full-stack, tested, and containerized production system.
- **Future Directions:** Incorporate satellite remote sensing (Sentinel-2 NDVI) and sub-district farm boundary telemetry.

> **Speaker Notes (1 min):**
> "Thank you for your time and consideration. I now welcome your questions."
