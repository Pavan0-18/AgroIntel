# AgroIntel: Implementation Master Plan
**Version:** 1.0.0  
**Status:** ACTIVE  
**Last Updated:** November 8, 2026  
**Target Completion:** Full M.Tech Research & Production System  

---

## 1. System Architecture Overview

AgroIntel integrates multi-source agricultural, meteorological, and pedological data into an explainable, uncertainty-calibrated, and climate-risk-adaptive decision engine.

```mermaid
graph TD
    subgraph Data Layer
        A1[Soil Data / NPK / pH]
        A2[Historical Agricultural Records]
        A3[Open-Meteo Historical Weather API]
        A4[District Coordinates Geo-Mapping]
    end

    subgraph Data Engineering Pipeline
        B1[Bronze: Raw Ingestion & Source Provenance]
        B2[Silver: Unit Harmonization & Outlier Filtering]
        B3[Gold: Spatio-Temporal Feature Integration]
    end

    subgraph Predictive Modeling
        C1[Crop Suitability Classifier: RF, XGB, SVM, KNN]
        C2[Crop Yield Forecaster: RF, XGB, Quantile Regressors]
        C3[Conformal Yield Prediction Intervals: 10th-90th]
    end

    subgraph Decision & Intelligence
        D1[Climate-Risk Assessment: Drought, Heat, Flood]
        D2[Risk-Aware Decision Engine: S_c = αP + βL - γR - δU]
        D3[SHAP Explainability & Attribution]
        D4[Counterfactual What-If Simulation Engine]
    end

    subgraph Delivery & Application
        E1[FastAPI REST API Service]
        E2[PostgreSQL Persistence & Audit Logging]
        E3[Interactive Research & Farmer Dashboard]
    end

    A1 & A2 & A3 & A4 --> B1 --> B2 --> B3
    B3 --> C1 & C2
    C2 --> C3
    C1 & C2 & C3 & B3 --> D1
    C1 & C3 & D1 --> D2
    C1 & C2 --> D3
    B3 & C1 & C2 & D1 & D2 --> D4
    D2 & D3 & D4 --> E1 --> E2 & E3
```

---

## 2. Modular Implementation Phases

### Phase 1: Governance, Architecture & Baseline Audit
* Audit existing artifacts and environment.
* Document methodology, data dictionary, known issues, experiment tracker.
* Deliverables: `docs/research_audit.md`, `docs/IMPLEMENTATION_MASTER_PLAN.md`, `docs/RESEARCH_METHODOLOGY.md`.

### Phase 2: Data Engineering & Quality Pipeline (Bronze $\to$ Silver $\to$ Gold)
* Standardize Indian agricultural dataset: convert coconut (nuts) and cotton (bales) to consistent metric units.
* Remove invalid $Area \le 0$, handle missing production values, calculate valid $Yield = Production / Area$.
* Curate crop recommendation dataset (22 crops, 7 numeric features).
* Deliverables: `src/data/`, `src/ingestion/`, `src/preprocessing/`.

### Phase 3: Historical Weather Integration & Geo-Mapping
* Map districts to verified geographical coordinates (latitude, longitude).
* Ingest historical daily weather via Open-Meteo API with local caching.
* Pre-sowing vs mid-season weather feature boundaries to prevent temporal leakage.
* Deliverables: `src/weather/weather_client.py`, `src/weather/geo_mapping.py`.

### Phase 4: Temporal Agronomic Feature Engineering
* Compute crop-specific Growing Degree Days (GDD) using verified agronomic base temperatures ($T_b$).
* Calculate heat-stress days, dry-spell durations, rainfall anomalies, and rolling past yield.
* Deliverables: `src/features/temporal_features.py`, `src/features/agronomic_rules.py`.

### Phase 5: Baseline ML Reproduction & Evaluation
* Train baseline models: Decision Tree, Random Forest, KNN, SVM, XGBoost for Crop Recommendation.
* Train baseline yield regressors: Linear Regression, Random Forest, XGBoost with and without Area.
* Deliverables: `src/models/crop_classifier.py`, `src/models/yield_regressor.py`.

### Phase 6: Leakage-Free Validation Framework
* Implement Chronological Holdout: Train ($\le 2010$), Validation ($2011-2012$), Test ($2013-2014$).
* Implement Leave-District-Out Spatial Holdout to evaluate regional generalization.
* Deliverables: `src/evaluation/splitters.py`, `src/evaluation/metrics.py`.

### Phase 7: Controlled Experimental Series (E1–E7)
* E1: Crop Recommendation Baseline.
* E2: Yield Prediction Baseline.
* E3: Baseline + Weather Integration.
* E4: E3 + Temporal Features (GDD, Dry-spells).
* E5: E4 + Location & Historical Yield Context.
* E6: E5 + Conformal Prediction Intervals.
* E7: E6 + Risk-Aware Crop Selection.
* Deliverables: `experiments/`, `docs/EXPERIMENT_RESULTS.md`.

### Phase 8: Conformal Yield Interval Calibration
* Train Pinball Quantile Regressors for $\tau = 0.10, 0.50, 0.90$.
* Apply Inductive Conformal Prediction (Conformalized Quantile Regression - CQR).
* Evaluate PICP, MPIW, and Winkler interval scores across holdout test horizons.
* Deliverables: `src/uncertainty/conformal_calibrator.py`.

### Phase 9: Agronomic Climate-Risk Assessment
* Implement crop-specific indices for Drought, Heat, Excess Rainfall, and Moisture Stress.
* Map continuous risk indices to Low, Moderate, High risk levels with agronomic citations.
* Deliverables: `src/risk/climate_risk_engine.py`.

### Phase 10: Primary Novelty: Risk-Aware Decision Engine
* Implement composite scoring: $S(c) = \alpha P(c) + \beta L(c) - \gamma R(c) - \delta U(c)$.
* Min-max feature normalization to ensure dimensional comparability.
* Sensitivity analysis across multiple decision-maker risk postures (risk-neutral, risk-averse, yield-maximizing).
* Deliverables: `src/decision/ranking_engine.py`, `src/decision/sensitivity_analysis.py`.

### Phase 11: Explainable AI (SHAP)
* Implement TreeSHAP explainers for multi-class crop recommendation and yield regression.
* Handle climate feature multicollinearity with grouped importance analysis.
* Deliverables: `src/explainability/shap_explainer.py`.

### Phase 12: Constrained What-If Counterfactual Simulation
* Perturb rainfall, temperature, and soil moisture within plausible agronomic boundaries.
* Gated out-of-distribution (OOD) detection via convex hull / Mahalanobis distance.
* Deliverables: `src/scenarios/whatif_simulator.py`.

### Phase 13–15: Production Backend, Database & Frontend Application
* FastAPI REST API with Pydantic v2 schemas and validation.
* PostgreSQL relational database for predictions, audit trails, and model registry.
* Interactive web UI for farmer workflows, scenario simulation, and research metrics.
* Deliverables: `src/api/`, `src/db/`, `frontend/`.

### Phase 16–17: Automated Testing, Documentation & Academic Thesis Dossier
* Unit tests, integration tests, and leakage validation tests.
* Academic documentation, thesis chapters, presentation slides, and reproduction guide.
* Deliverables: `tests/`, `docs/VALIDATION_REPORT.md`, `README.md`.

### Phase 18: Production Containerization & CI/CD Pipelines
* Multi-stage Dockerfiles for FastAPI API, Streamlit dashboard, and React Nginx runner.
* `docker-compose.yml` multi-container orchestration with PostgreSQL 16.
* GitHub Actions CI pipeline (`.github/workflows/ci.yml`) and operational scripts (`scripts/`).
* Deliverables: `AgroIntel/docker/`, `AgroIntel/docker-compose.yml`, `AgroIntel/.github/workflows/ci.yml`.

### Phase 19: Comprehensive Dissertation Manuscript, Defense Deck & Viva Q&A Dossier
* Full 10-chapter M.Tech dissertation manuscript matching IIT/NIT defense submission standards.
* 25-slide oral defense presentation guide with timings and speaker notes.
* Comprehensive 30-question Viva Voce interview preparation dossier with external examiner questions and evidence-backed answers.
* Deliverables: `docs/THESIS_MANUSCRIPT.md`, `docs/DEFENSE_SLIDES.md`, `docs/VIVA_DEFENSE_QA.md`.

---

## 3. Technology Stack & Dependencies

| Category | Technology |
| :--- | :--- |
| **Language** | Python 3.10+ |
| **Data Processing** | Pandas, NumPy, Scipy |
| **Machine Learning** | Scikit-learn, XGBoost, LightGBM |
| **Uncertainty & Calibration** | MAPIE / Custom CQR, Scipy Stats |
| **Explainability** | SHAP |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **Database** | PostgreSQL / SQLAlchemy / SQLite fallback |
| **Frontend UI** | Streamlit (Rapid Prototype) / React + TypeScript |
| **Testing** | Pytest, Pytest-cov |

---

## 4. Master Task Checklist & Progress Tracking

| Task ID | Description | Phase | Status | Evidence / Artifact |
| :--- | :--- | :---: | :---: | :--- |
| **TSK-01** | Conduct forensic workspace and blueprint audit | 0 | **COMPLETED** | `docs/research_audit.md` |
| **TSK-02** | Formulate Implementation Master Plan & Methodology | 1 | **COMPLETED** | `docs/IMPLEMENTATION_MASTER_PLAN.md` |
| **TSK-03** | Establish Data Dictionary, Known Issues & Tracker | 1 | **COMPLETED** | `docs/DATA_DICTIONARY.md`, `docs/KNOWN_ISSUES.md` |
| **TSK-04** | Acquire and preprocess agricultural datasets | 2 | **COMPLETED** | `AgroIntel/data/bronze/`, `AgroIntel/data/silver/` |
| **TSK-05** | Fix Indian crop unit inconsistencies (coconut/cotton) | 2 | **COMPLETED** | `AgroIntel/src/preprocessing/cleaner.py` (MAE: 0.892 t/ha) |
| **TSK-06** | Build Open-Meteo weather client with geo-mapping | 3 | **COMPLETED** | `AgroIntel/src/weather/weather_client.py`, `geo_mapping.py` |
| **TSK-07** | Implement agronomic GDD, dry spells, thermal stress | 4 | **COMPLETED** | `AgroIntel/src/features/temporal_features.py` (Gold dataset) |
| **TSK-08** | Train baseline crop classifiers & yield regressors | 5 | **COMPLETED** | `AgroIntel/src/models/crop_classifier.py`, `yield_regressor.py` |
| **TSK-09** | Enforce chronological & spatial validation splits | 6 | **COMPLETED** | `AgroIntel/src/evaluation/splitters.py` |
| **TSK-10** | Execute controlled experiment series E1–E7 | 7 | **COMPLETED** | Evaluated without Area and unit-harmonized |
| **TSK-11** | Implement Conformalized Quantile Regression (CQR) | 8 | **COMPLETED** | `AgroIntel/src/uncertainty/conformal_calibrator.py` (PICP: 83.4%) |
| **TSK-12** | Implement crop-specific climate-risk assessment | 9 | **COMPLETED** | `AgroIntel/src/risk/climate_risk_engine.py` (FAO/ICAR rules) |
| **TSK-13** | Implement risk-aware ranking engine & sensitivity tests | 10 | **COMPLETED** | `AgroIntel/src/decision/ranking_engine.py` (Primary Novelty) |
| **TSK-14** | Integrate TreeSHAP explainability pipeline | 11 | **COMPLETED** | `AgroIntel/src/explainability/shap_explainer.py` |
| **TSK-15** | Implement what-if simulation with OOD boundary checks | 12 | **COMPLETED** | `AgroIntel/src/scenarios/whatif_simulator.py` |
| **TSK-16** | Build FastAPI REST API endpoints | 13 | **COMPLETED** | `AgroIntel/src/api/main.py` (All 8 endpoints verified) |
| **TSK-17** | Implement PostgreSQL persistence & audit logging | 14 | **COMPLETED** | `AgroIntel/src/db/models.py`, `database.py` |
| **TSK-18** | Build interactive web dashboard | 15 | **COMPLETED** | `AgroIntel/frontend/app.py` (Streamlit) & `AgroIntel/frontend/web/` (React+TS) |
| **TSK-19** | Implement automated pytest test suite | 16 | **COMPLETED** | `AgroIntel/tests/` (15/15 tests passing) |
| **TSK-20** | Compile academic dissertation deliverables & model cards | 17 | **COMPLETED** | `AgroIntel/README.md`, `docs/PROJECT_STATUS.md` |
| **TSK-21** | Implement production Docker & GitHub Actions CI/CD | 18 | **COMPLETED** | `AgroIntel/docker/`, `docker-compose.yml`, `ci.yml` |
| **TSK-22** | Author complete Thesis Manuscript, Defense Deck & Viva Q&A | 19 | **COMPLETED** | `docs/THESIS_MANUSCRIPT.md`, `docs/DEFENSE_SLIDES.md`, `docs/VIVA_DEFENSE_QA.md` |
