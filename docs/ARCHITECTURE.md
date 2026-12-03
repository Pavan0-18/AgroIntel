# AgroIntel: System Architecture & Technical Specification
**Version:** 1.0.0  
**Research Domain:** AI, Machine Learning, Applied Agronomy, Uncertainty Quantification  

---

## 1. High-Level System Architecture

AgroIntel implements a 7-tier modular pipeline designed to eliminate data leakage, calibrate predictive uncertainty, and provide risk-adaptive crop recommendation:

```mermaid
graph TD
    subgraph 1. Multi-Source Agricultural Ingestion
        A1[Soil Health Cards: N, P, K, pH]
        A2[Indian Agricultural Production Records DES]
        A3[Open-Meteo Historical Weather API]
        A4[Geocoded District Coordinates Mapping]
    end

    subgraph 2. Data Engineering & Quality
        B1[Bronze: Raw Immutable Source Ingestion]
        B2[Silver: Unit Harmonization & Outlier Filtering]
        B3[Gold: Integrated Temporal Spatio-Temporal Store]
    end

    subgraph 3. Predictive Machine Learning
        C1[Calibrated Crop Classifier: RF, XGB, SVM, KNN]
        C2[Crop-Specific Yield Forecaster: RF, XGB Regressors]
        C3[Conformal Quantile Regressor: 10th-90th CQR]
    end

    subgraph 4. Risk & Intelligence Layer
        D1[Agronomic Climate-Risk Engine: Drought, Heat, Flood]
        D2[TreeSHAP Attribution & Multicollinearity Grouping]
        D3[Constrained What-If Counterfactual Simulator with OOD Bounds]
    end

    subgraph 5. Primary Research Novelty
        E1["Risk-Aware Decision Engine: S(c) = αP + βL - γR - δU"]
        E2[Decision Postures: Balanced, Risk-Averse, Yield-Maximizing]
        E3[Agronomic Hard Constraints Filtering]
    end

    subgraph 6. Delivery & Storage
        F1[FastAPI REST API Service]
        F2[Interactive Streamlit & React UI Dashboard]
        F3[SQLAlchemy Relational Database & Prediction Audit Log]
    end

    A1 & A2 & A3 & A4 --> B1 --> B2 --> B3
    B3 --> C1 & C2
    C2 --> C3
    C1 & C2 & C3 & B3 --> D1
    C1 & C2 --> D2
    B3 & C1 & C2 & D1 --> D3
    C1 & C3 & D1 --> E1 --> E2 & E3
    E1 & D2 & D3 --> F1 --> F2 & F3
```

---

## 2. Component Specifications

### 2.1 Ingestion & Cleaning (`src/preprocessing/`)
* **Unit Standardization:** Normalizes disparate Indian reporting units into standard Metric Tonnes (MT) and yields into $\text{t/ha}$. Converts Coconut from thousands of nuts to copra-equivalent MT ($0.00068 \text{ MT/nut}$) and Cotton from bales ($0.170 \text{ MT/bale}$).
* **Integrity Filters:** Drops non-positive cultivated area ($Area \le 0$) and imputes missing production using district-crop medians.

### 2.2 Temporal Feature Engineering (`src/features/`)
* **Growing Degree Days (GDD):**
  $$\text{GDD} = \sum_{d=1}^{D} \max\left(0, \frac{T_{\max, d} + T_{\min, d}}{2} - T_b\right)$$
  Calculated using agronomic reference base temperatures ($T_b$) per crop species.
* **Leakage-Free Shift:** Strictly lags past productivity features ($\text{Yield}_{\text{lag1}} = \text{Yield}_{t-1}$) and rolling averages ($\text{Yield}_{\text{roll3}}$) to prevent future information leakage into historical training sets.

### 2.3 Uncertainty Calibration Engine (`src/uncertainty/`)
* **Conformalized Quantile Regression (CQR):** Trains quantile regressors for pinball loss at $\tau \in \{0.10, 0.50, 0.90\}$.
* Calibrates interval margin $\hat{Q}_{1-\alpha}(E)$ on an independent holdout calibration set ($2011-2012$), guaranteeing valid finite-sample marginal coverage on unseen test sets ($2013-2014$).

### 2.4 Risk-Aware Decision Engine (`src/decision/`)
* Computes multi-attribute decision score:
  $$S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$
* Uses candidate min-max normalization to ensure dimensional comparability across posterior probability, conservative physical yield, ordinal climate risk, and interval width.
