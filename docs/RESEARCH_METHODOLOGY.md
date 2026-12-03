# AgroIntel: Formal Research Methodology & Experimental Protocol
**Document Version:** 1.0.0  
**Research Level:** M.Tech Thesis Standard  
**Subject Domain:** Machine Learning, Applied Agronomy, Uncertainty Quantification, Decision Theory  

---

## 1. Problem Formulation & Academic Objectives

Smallholder and commercial farmers face high production volatility driven by erratic rainfall, heat waves, and soil degradation. Conventional crop recommendation systems in machine learning literature suffer from three critical defects:
1. **Unilateral Focus on Classification Accuracy:** Existing models classify crop suitability based on static soil/climate variables without forecasting crop-specific economic or physical yield.
2. **Point-Estimate Delusion:** Standard yield prediction models output a single scalar value without quantifying epistemic or aleatoric uncertainty, misleading risk-averse farmers.
3. **Climate Risk Ignorance in Decision Ranking:** A crop with the highest average expected yield often possesses catastrophic downside sensitivity to drought or heat stress.

AgroIntel introduces an end-to-end framework integrating multi-class suitability classification, quantile yield forecasting, conformal prediction intervals, crop-specific climate-risk indices, and a risk-aware multi-criteria decision engine.

---

## 2. Mathematical Framework

### 2.1 Crop Suitability Classification
Let $\mathbf{x}_{\text{soil}} \in \mathbb{R}^d$ denote the pedological feature vector ($N, P, K, \text{pH}$, etc.) and $\mathbf{x}_{\text{clim}} \in \mathbb{R}^k$ denote the seasonal climate vector. The classifier models:
$$P(c \mid \mathbf{x}) = \text{Softmax}(f_{\theta}(\mathbf{x}))_c, \quad c \in \{1, \dots, C\}$$
where $C = 22$ crop classes. 

Probability calibration is evaluated using Expected Calibration Error (ECE):
$$\text{ECE} = \sum_{m=1}^M \frac{|B_m|}{N} \left| \text{acc}(B_m) - \text{conf}(B_m) \right|$$

---

### 2.2 Crop-Specific Yield Prediction & Quantile Regression
For each candidate crop $c$ that meets minimum suitability thresholds, conditional yield $Y^{(c)}$ is modeled as:
$$Y^{(c)} = g_{\phi}^{(c)}(\mathbf{x}) + \epsilon$$
To capture predictive uncertainty, we train quantile regressors for pinball loss at quantile levels $\tau \in \{0.10, 0.50, 0.90\}$:
$$\mathcal{L}_{\tau}(y, \hat{y}) = \max(\tau(y - \hat{y}), (1 - \tau)(\hat{y} - y))$$
yielding conditional quantiles $\hat{q}_{\tau}(\mathbf{x})$.

---

### 2.3 Inductive Conformal Prediction & Interval Calibration
To guarantee finite-sample distribution-free coverage at nominal confidence level $1 - \alpha$ (e.g. 80% coverage with $\alpha = 0.20$):
1. **Calibration Set:** Reserve an independent calibration set $\mathcal{D}_{\text{cal}} = \{(\mathbf{x}_i, y_i)\}_{i=1}^n$.
2. **Non-Conformity Score:** Compute the Conformalized Quantile Regression (CQR) score:
   $$E_i = \max(\hat{q}_{\alpha/2}(\mathbf{x}_i) - y_i, \, y_i - \hat{q}_{1-\alpha/2}(\mathbf{x}_i))$$
3. **Conformal Quantile:** Compute the $(1 - \alpha)(1 + 1/n)$-th empirical quantile of $\{E_i\}_{i=1}^n$, denoted $\hat{Q}_{1-\alpha}(E)$.
4. **Calibrated Prediction Interval:**
   $$\mathcal{C}(\mathbf{x}) = \left[ \hat{q}_{\alpha/2}(\mathbf{x}) - \hat{Q}_{1-\alpha}(E), \; \hat{q}_{1-\alpha/2}(\mathbf{x}) + \hat{Q}_{1-\alpha}(E) \right]$$

Evaluation Metrics:
* **Prediction Interval Coverage Probability (PICP):**
  $$\text{PICP} = \frac{1}{m} \sum_{j=1}^m \mathbb{I}(y_j \in \mathcal{C}(\mathbf{x}_j))$$
* **Mean Prediction Interval Width (MPIW):**
  $$\text{MPIW} = \frac{1}{m} \sum_{j=1}^m (\hat{y}_{\text{upper}, j} - \hat{y}_{\text{lower}, j})$$
* **Winkler Interval Score:**
  $$\text{Score}(y, l, u) = (u - l) + \frac{2}{\alpha}(l - y)\mathbb{I}(y < l) + \frac{2}{\alpha}(y - u)\mathbb{I}(y > u)$$

---

### 2.4 Agronomic Climate-Risk Indicators
We define four specific climate-risk dimensions with defensible agronomic thresholds:
1. **Drought Risk ($R_{\text{drought}}$):** Computed from standard precipitation index / rainfall deficit and consecutive dry days ($CDD$):
   $$CDD = \max \{k \mid \text{Rainfall}_{t+i} < 2.5\,\text{mm}, \, \forall i \in [1, k]\}$$
2. **Heat Stress Risk ($R_{\text{heat}}$):** Accumulated days where $T_{\max} > T_{\text{crit}}(c)$, where $T_{\text{crit}}$ is the crop-specific physiological threshold.
3. **Excess Rainfall / Flood Risk ($R_{\text{flood}}$):** Days with precipitation exceeding the 95th historical percentile.
4. **Moisture Deficit Risk ($R_{\text{moisture}}$):** Divergence between required crop water demand and available soil moisture.

Composite Normalized Risk:
$$R(c) = w_1 R_{\text{drought}} + w_2 R_{\text{heat}} + w_3 R_{\text{flood}} + w_4 R_{\text{moisture}} \in [0, 1]$$

---

### 2.5 Primary Contribution: Risk-Aware Decision Ranking
Given top candidate crops $\mathcal{C}_{\text{cand}}$ passing hard agronomic filters (soil pH compatibility, season alignment):
$$S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$
where:
* $\widetilde{P}(c) \in [0, 1]$: Min-max normalized suitability probability among candidates.
* $\widetilde{L}(c) \in [0, 1]$: Min-max normalized conservative yield ($\hat{y}_{\text{lower}} = \hat{q}_{0.10} - \text{conformal margin}$).
* $R(c) \in [0, 1]$: Composite climate risk score.
* $\widetilde{U}(c) \in [0, 1]$: Normalized prediction interval width ($\text{Width} = \hat{y}_{\text{upper}} - \hat{y}_{\text{lower}}$).
* $\alpha + \beta + \gamma + \delta = 1$: Validated weight vector.

Decision Postures Evaluated:
1. **Balanced Posture (Default):** $\alpha = 0.30, \beta = 0.35, \gamma = 0.20, \delta = 0.15$
2. **Risk-Averse Posture (Smallholder):** $\alpha = 0.20, \beta = 0.25, \gamma = 0.35, \delta = 0.20$
3. **Yield-Maximizing Posture (Commercial):** $\alpha = 0.25, \beta = 0.55, \gamma = 0.10, \delta = 0.10$

---

## 3. Leakage Control & Experimental Validation Protocol

### 3.1 Strict Chronological Splitting
Random 80/20 train/test splitting leaks seasonal trends, district microclimates, and regional management practices. AgroIntel enforces:
* **Training Set:** Crop Years $1997 \le \text{Year} \le 2010$ (14 years historical baseline)
* **Calibration & Validation Set:** Crop Years $2011 \le \text{Year} \le 2012$ (conformal calibration + hyperparameter tuning)
* **Out-of-Time Test Set:** Crop Years $2013 \le \text{Year} \le 2014$ (held-out evaluation)

### 3.2 Spatial (Leave-District-Out) Cross-Validation
To evaluate geographical generalization to unseen districts, a secondary 5-fold grouped spatial CV is executed by grouping observations on `District_Name`.

### 3.3 Data Leakage Safeguards
* All encoders, standardizers, and imputers must be fitted **exclusively** on the training partition.
* Multi-year rolling averages ($\text{Yield}_{\text{roll3}}$) and yield trend indicators must be strictly lagged:
  $$\text{RollMean}(t) = \frac{1}{k} \sum_{i=1}^k \text{Yield}_{t-i}$$
* The `Area` feature must be excluded from the feature matrix $X$ when evaluating intrinsic yield relationships to eliminate scale confounding.

---

## 4. Controlled Experimental Matrix (E1 to E7)

| Exp ID | Model Pipeline | Input Features | Validation Strategy | Primary Objective |
| :--- | :--- | :--- | :--- | :--- |
| **E1** | Crop Classifier Baseline | $N, P, K$, Temp, Humidity, pH, Rainfall | Stratified 5-Fold + Noise Perturbation | Replicate 99.55% baseline & test calibration/robustness |
| **E2** | Yield Regressor Baseline | Crop, Season, District, Soil Moisture, Temp, Humidity | Chronological Split ($1997-2010 \to 2013-2014$) | Evaluate baseline without unit distortion; compare w/ and w/o Area |
| **E3** | Weather-Augmented Yield | E2 + Open-Meteo Daily Weather Aggregations | Chronological Split | Measure empirical gain from real meteorological history |
| **E4** | Temporal Feature-Augmented | E3 + GDD, CDD, Heat Stress Days, Rainfall Anomalies | Chronological Split | Quantify contribution of temporal agronomic features |
| **E5** | Spatio-Temporal History | E4 + Lagged District Yield Trends & Rolling Averages | Chronological Split + Spatial CV | Test regional context integration |
| **E6** | Conformal Calibration | E5 + CQR Quantile Regressors ($\tau = 0.1, 0.5, 0.9$) | Independent Calibration Split ($2011-2012$) | Verify empirical coverage PICP $\ge 80\%$ and interval score |
| **E7** | Risk-Aware Decision Selection | Full Pipeline: Classifier + Regressor + Risk + Ranking | Scenario Testing & Downside Evaluation | Compare against probability-only and yield-only ranking |
