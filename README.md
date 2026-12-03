# 🌱 AgroIntel: Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-green.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/Tests-20%20Passed-brightgreen.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 1. Executive Summary & Research Novelty

Traditional agricultural decision support systems in machine learning literature suffer from two critical flaws:
1. **The Classification-Only Trap:** Models predict categorical crop suitability without quantifying physical or economic yield.
2. **Point-Estimate Delusion & Risk Blindness:** Crop yield regressors output a single scalar value without communicating predictive uncertainty, recommending crops that possess high average yields but catastrophic sensitivity to drought or heat waves.

**AgroIntel** establishes an end-to-end research framework whose primary contribution is:
$$\mathbf{Uncertainty\text{-}Calibrated, \; Risk\text{-}Aware \; Crop \; Selection}$$

### Core Mathematical Formula:
$$S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$

* $\widetilde{P}(c)$: Calibrated crop suitability posterior probability $[0, 1]$.
* $\widetilde{L}(c)$: Min-max normalized conservative yield forecast ($\hat{q}_{0.10} - \text{conformal margin}$) $[0, 1]$.
* $R(c)$: Multi-factor climate risk score (Drought, Heat, Flood, Moisture Deficit) $[0, 1]$.
* $\widetilde{U}(c)$: Calibrated prediction interval width ($\hat{q}_{0.90} - \hat{q}_{0.10}$) $[0, 1]$.
* $\alpha, \beta, \gamma, \delta$: Validated decision weights across Balanced, Risk-Averse, and Yield-Maximizing profiles.

---

## 2. Key Empirical Findings & Forensic Breakthroughs

### Breakthrough 1: Unit Harmonization & Temporal Feature Gains (E2–E5)
* **Historical Reference Anomaly:** Prior unharmonized baselines suffered severe scale distortion ($\text{RMSE}/\text{MAE} \approx 14$) when counting coconut in **Thousands of Nuts** alongside field crops in **Metric Tonnes**.
* **Harmonization & Feature Engineering Result:** Standardizing all crops into **Metric Tonnes per Hectare (t/ha)** establishes clean baseline MAE of **1.993 t/ha** (E2-A, $R^2 = 0.7822$). Adding geocoded WeatherClient features (E3) improves $R^2$ to **0.8001**, and strictly leakage-free lagged yield history (E5) reduces chronological MAE to **1.171 t/ha** ($R^2 = 0.8745$; 5-fold Leave-District-Out Spatial MAE = **0.869 t/ha**).
* **Conformal Uncertainty Calibration (E6):** Inductive CQR achieves **83.57% empirical coverage (PICP)** for an 80% nominal target across 2013–2014 holdouts (`MPIW = 3.64 t/ha`).

### Breakthrough 2: Leakage-Free Chronological Evaluation
* Replaced flawed random 80/20 train/test partitioning with strict chronological splitting:
  * **Train Set:** Years $1997 - 2010$
  * **Calibration Set:** Years $2011 - 2012$
  * **Holdout Test Set:** Years $2013 - 2014$
* Lagged and rolling features ($\text{Yield}_{\text{lag1}}$, $\text{Yield}_{\text{roll3}}$) strictly shifted by 1 year to ensure zero future leakage.

---

## 3. System Architecture & Layers

```mermaid
graph TD
    A[Bronze: Raw Datasets] --> B[Silver: Unit Harmonization & Cleaning]
    B --> C[Gold: Temporal Feature Engineering GDD & Lags]
    C --> D[Multi-Class Crop Classifier RF/XGB]
    C --> E[Conformal Quantile Regressor 10th-90th]
    C --> F[Agronomic Climate-Risk Engine]
    D & E & F --> G[Risk-Aware Decision Engine S_c]
    G --> H[FastAPI REST API Service]
    G --> I[Interactive Streamlit Dashboard]
    G --> J[PostgreSQL / SQLite Audit Logging]
```

---

## 4. Quickstart & Installation

### Local Python Execution:
```bash
# Clone the repository & install dependencies
pip install -r requirements.txt

# Run complete test suite (15 unit & integration tests)
pytest tests/ -v

# Launch the FastAPI Backend (Port 8000)
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Launch the Interactive Streamlit Dashboard (Port 8501)
streamlit run frontend/app.py

# Launch React 18 Web UI (Port 3000)
cd frontend/web && pnpm install && pnpm run dev
```

### Docker Compose One-Click Deployment:
```bash
# Launch PostgreSQL 16 + FastAPI + Streamlit + React Web
docker-compose -f docker-compose.yml up --build -d
```

---

## 5. M.Tech Thesis & Academic Defense Dossier

* **Thesis Manuscript:** [`docs/THESIS_MANUSCRIPT.md`](file:///C:/Users/pasup/docs/THESIS_MANUSCRIPT.md) (Full 10-chapter formal dissertation draft)
* **Defense Presentation Slides:** [`docs/DEFENSE_SLIDES.md`](file:///C:/Users/pasup/docs/DEFENSE_SLIDES.md) (25-slide oral defense slide deck with script)
* **Viva Voce Q&A Preparation:** [`docs/VIVA_DEFENSE_QA.md`](file:///C:/Users/pasup/docs/VIVA_DEFENSE_QA.md) (30 external examiner questions with proofs)
* **Master Implementation Plan:** [`docs/IMPLEMENTATION_MASTER_PLAN.md`](file:///C:/Users/pasup/docs/IMPLEMENTATION_MASTER_PLAN.md)
* **Experiment Results (E1–E7):** [`docs/EXPERIMENT_RESULTS.md`](file:///C:/Users/pasup/docs/EXPERIMENT_RESULTS.md)
* **External Defense Evaluation:** [`docs/DISSERTATION_DEFENSE_REPORT.md`](file:///C:/Users/pasup/docs/DISSERTATION_DEFENSE_REPORT.md)

---

## 6. REST API Endpoints Overview

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/api/v1/health` | GET | System health, loaded model status, and version |
| `/api/v1/models` | GET | Model version registry, verification metrics, and ECE |
| `/api/v1/crops/recommend` | POST | Calibrated top-K crop suitability recommendation |
| `/api/v1/yield/predict` | POST | Expected yield & 80% conformal prediction interval |
| `/api/v1/risk/assess` | POST | Crop-specific Drought, Heat, Flood, and Moisture risk |
| `/api/v1/decision/rank` | POST | Primary novelty: Risk-aware crop ranking $S(c)$ |
| `/api/v1/scenarios/analyze` | POST | Constrained what-if counterfactuals with OOD flags |
| `/api/v1/predictions/history`| GET | Historical prediction audit trail from database |

---

## 6. Academic Citation & Project Team
* **Project:** AgroIntel: An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System
* **Degree:** Master of Technology (M.Tech) Research Project
* **Lead Research Engineering & System Design:** Pavan Kumar Pasupuleti
