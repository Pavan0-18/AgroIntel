# 🌱 AgroIntel: Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-green.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61dafb.svg)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Tests-33%20Passed-brightgreen.svg)]()

AgroIntel is a decision-support system for Indian farmers and agronomists. You give it a **soil test** (N, P, K, pH), a **location** (state, district) and a **season**. It returns a **ranked list of crops** that balances three things:

1. **How suitable** the crop is for that soil and climate (calibrated ML classifier).
2. **How much it is likely to yield**, with an honest **uncertainty range** (conformal prediction intervals).
3. **How exposed** it is to **climate risk**: drought, heat, excess rain and moisture deficit (agronomic rules engine).

Every recommendation is **explained** (TreeSHAP), can be **stress-tested** with what-if climate scenarios (with out-of-distribution warnings), and is **logged** to a database for auditing.

---

## 1. Research Novelty

Typical crop-recommendation systems have two flaws:

1. **Classification-only:** they say *which* crop fits, but not *how much* it will yield.
2. **Point estimates and blind to risk:** they predict a single yield number with no uncertainty, and may recommend a high-yield crop that collapses under drought or heat.

AgroIntel's main contribution is **Uncertainty-Calibrated, Risk-Aware Crop Selection**. Each candidate crop gets a decision score:

$$S(c) = \alpha \widetilde{P}(c) + \beta \widetilde{L}(c) - \gamma R(c) - \delta \widetilde{U}(c)$$

| Term | Meaning |
| :--- | :--- |
| $\widetilde{P}(c)$ | Calibrated suitability probability from the crop classifier, normalised to [0, 1] |
| $\widetilde{L}(c)$ | Normalised **conservative yield**: the lower bound of the conformal interval (a "bad-year floor") |
| $R(c)$ | Composite climate-risk score in [0, 1] |
| $\widetilde{U}(c)$ | Normalised interval width, which measures how uncertain the yield forecast is |

The weights depend on the farmer's **risk posture**:

| Posture | α (suitability) | β (yield floor) | γ (risk) | δ (uncertainty) |
| :--- | :---: | :---: | :---: | :---: |
| Balanced | 0.30 | 0.35 | 0.20 | 0.15 |
| Risk_Averse | 0.20 | 0.25 | 0.35 | 0.20 |
| Yield_Maximizing | 0.25 | 0.55 | 0.10 | 0.10 |

Custom weights can also be passed to the API and are normalised automatically.

---

## 2. How It Works (End to End)

### 2.1 Architecture

```mermaid
graph TD
    A[Bronze: raw CSV datasets] --> B[Silver: cleaning and unit harmonisation to t/ha]
    B --> C[Gold: temporal features, GDD, lagged yields]
    C --> D[Crop classifier: calibrated Random Forest]
    C --> E[Yield model: quantile GBM + conformal calibration]
    W[WeatherClient: cache, then Open-Meteo, then regional fallback] --> F
    F[Climate-risk engine: FAO / ICAR thresholds]
    D & E & F --> G[Risk-aware decision engine S c]
    G --> H[FastAPI REST API /api/v1]
    H --> R[React 18 web UI]
    G --> I[Streamlit research dashboard]
    H --> J[(SQLite / PostgreSQL audit log)]
```

### 2.2 Data pipeline (medallion layers)

| Layer | Location | What happens |
| :--- | :--- | :--- |
| **Bronze** | `data/bronze/` | Raw inputs: `crop_recommendation.csv` (22-class soil/climate to crop dataset) and `crop_prediction.csv` (historical Indian district-level yields, 1997–2014). |
| **Silver** | `data/silver/` | `src/preprocessing/cleaner.py` cleans data and converts every crop to **metric tonnes per hectare**. For example, coconut was originally counted in thousands of nuts, which badly distorted earlier baselines. |
| **Gold** | `data/gold/` | `src/features/temporal_features.py` adds growing-degree days and **leakage-free lag features** (`Yield_Lag1`, `Yield_Roll3`, each shifted by one year). |

The evaluation uses a **strict chronological split** (`src/evaluation/splitters.py`), so no information from future years leaks into training:

* **Train:** 1997–2010 (37,691 rows)
* **Calibration:** 2011–2012 (6,019 rows)
* **Test:** 2013–2014 (6,268 rows)

### 2.3 Models and engines

| Component | File | Role |
| :--- | :--- | :--- |
| Crop suitability engine | `src/models/crop_classifier.py` | Calibrated Random Forest (XGBoost is also benchmarked) over `N, P, K, temperature, humidity, ph, rainfall`. Returns the top-K crops with probabilities. |
| Conformal yield calibrator | `src/uncertainty/conformal_calibrator.py` | Gradient-boosting **quantile** models (10th, 50th and 90th percentiles) plus **inductive conformalized quantile regression (CQR)**. This produces 80% prediction intervals with a coverage guarantee. |
| Artifact manager | `src/models/artifact_manager.py` | Loads trained models from `models/*.joblib`. If they are missing, or incompatible with the installed scikit-learn version, it **retrains automatically** on first request. It also maps the 22 recommendation crops to the yield-dataset crops; crops that have no yield history use agronomic reference yields. |
| Climate-risk engine | `src/risk/climate_risk_engine.py` | Scores drought, heat, excess rain and moisture deficit against crop-specific FAO-56 / ICAR thresholds, then combines them into a composite score with a Low / Moderate / High category. |
| Decision engine | `src/decision/ranking_engine.py` | Computes S(c), ranks the candidates, explains rank changes against a probability-only ranking, and runs a sensitivity analysis across all three postures. |
| Explainer | `src/explainability/shap_explainer.py` | Local **TreeSHAP** attributions per feature, plus grouped soil and climate contributions with notes on collinearity. |
| What-if simulator | `src/scenarios/whatif_simulator.py` | Applies climate perturbations (Δtemperature, Δrainfall %, Δsoil moisture %), re-ranks the crops and flags **out-of-distribution** inputs using Mahalanobis distance against the 99% training envelope. |
| Weather client | `src/weather/weather_client.py` | Fetches **live** daily weather from the free Open-Meteo archive API (no key) for the **most recent completed season** you pick: Kharif (Jun–Oct), Rabi (Nov–Mar) or Summer (Mar–May). It summarises temperature, rainfall, humidity, heat days, the longest dry spell and **root-zone soil moisture** (0–28 cm, as % of field capacity). Results are cached; if the network is unavailable it falls back to an offline agronomic estimate. Each summary carries a `source` field (`open_meteo_archive`, `cache` or `offline_estimate`). |
| Soil estimates | `src/soil/soilgrids_client.py` | **Estimated topsoil pH** (0–15 cm) from ISRIC SoilGrids (free, 250 m global model). Masked pixels (urban, water) are retried at nearby points. Results are cached and calls are throttled to SoilGrids' fair-use limit of 5 per minute. |
| Locations | `src/weather/geo_mapping.py`, `data/reference/india_locations.json` | All **36 states/UTs and 725 districts** of India, with precomputed coordinates for 723 of them. A district is located from a verified table (looked up per state), then the bundled coordinates, then live Open-Meteo geocoding, then the state centre. 112 districts are flagged `has_yield_history` because they appear in the yield dataset. |
| Database | `src/db/` | SQLAlchemy models for prediction and scenario audit logs. Defaults to `data/agrointel.db` (SQLite); set `DATABASE_URL` to use PostgreSQL. |

### 2.4 What happens when you click "Rank crops"

1. The React UI sends `POST /api/v1/decision/rank` with the soil input and posture.
2. The API takes temperature, rainfall and humidity from the user's input. Any value left blank comes from live Open-Meteo weather for that district and season.
3. The crop classifier returns the **top 5** candidate crops with calibrated probabilities.
4. For each candidate:
   * the climate-risk engine computes the risk score and category;
   * the CQR calibrator computes the expected yield, the **conservative floor** and the interval width.
5. The decision engine computes S(c), ranks the crops and runs the sensitivity analysis across postures.
6. The top result is written to the **audit log**.
7. The UI then calls `/explain` (SHAP), `/risk/assess` and `/predictions/history` to fill the other tabs.

### 2.5 Online defaults in the form

When you pick a **state, district or season**, the web app fetches defaults and fills in the form. You can edit every value.

| Field | Default source | Refreshed when |
| :--- | :--- | :--- |
| Temperature, Rainfall, Humidity | Open-Meteo, latest completed season | location or season changes |
| Soil Moisture | Open-Meteo root-zone soil moisture (% of field capacity) | location or season changes |
| Soil pH | SoilGrids estimate, labelled *Estimated (SoilGrids)* | location changes (a season change keeps your pH) |
| Nitrogen, Phosphorus, Potassium | Not available from any free API; enter your soil-test values | — |

Your edits stay until you choose another location or season. **Reset to online defaults** restores every fetched value. If a service is unavailable, the form keeps its current values.

### 2.6 Frontends

* **React web app** (`frontend/web/`): the main user interface. Vite, React 18 and TypeScript, with tabs for Decision Ranking, Conformal Intervals, Climate Risk, the What-If Simulator and Research Ablations. It also has a district weather-sync card and an audit-history drawer. It reaches the backend **only through the REST API** (`src/api.ts`).
* **Streamlit dashboard** (`frontend/app.py`): a research dashboard that imports the Python engines **directly**. It does not call the API.

---

## 3. Key Results (`experiments/results_e1_e7.json`)

| Experiment | Result |
| :--- | :--- |
| **E1** Crop recommendation (RF, 5-fold) | Accuracy **99.55%**, macro-F1 **0.995**, top-3 recall **1.0** |
| **E2** Yield, harmonised baseline (RF) | MAE **1.993 t/ha**, R² **0.782** |
| **E3** + geocoded weather features | MAE 1.885 t/ha, R² **0.800** |
| **E5** + leakage-free lag history | MAE **1.171 t/ha**, R² **0.874**; leave-district-out spatial CV MAE **0.869 t/ha** |
| **E6** Conformal calibration (80% nominal) | Empirical coverage (PICP) **83.57%**, mean interval width (MPIW) **3.64 t/ha** |
| **E7** Risk-aware ranking under drought/heat stress | The top crop is re-selected in **36%** of profiles, and the conservative yield floor rises by **3.62 t/ha** on average |

To regenerate these results: `python AgroIntel/experiments/run_experiments.py` (run from the parent folder; see below).

---

## 4. Running Locally

> **Important: package layout.** The code imports itself as `AgroIntel.src...`.
> * **Tests and Streamlit** must be run from the **parent folder** of the repo (the folder that *contains* `AgroIntel/`).
> * **The API** can be started either from the parent folder (`AgroIntel.src.api.main:app`) or from inside the repo (`src.api.main:app`). In the second case `src/__init__.py` registers the `AgroIntel` alias automatically.

### 4.1 Backend (FastAPI, port 8000)

```bash
cd AgroIntel
pip install -r requirements.txt
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

* Swagger docs: <http://localhost:8000/docs>
* Health check: <http://localhost:8000/api/v1/health>

Models load lazily on the first request. If `models/*.joblib` cannot be loaded with your scikit-learn version, they are rebuilt automatically, which can take a minute or two the first time.

### 4.2 Web frontend (React, port 3000)

```bash
cd AgroIntel/frontend/web
pnpm install
pnpm run dev
```

The frontend reads the backend URL from **`VITE_API_BASE_URL`** and falls back to `http://localhost:8000/api/v1`. To point it somewhere else, create `frontend/web/.env`:

```env
VITE_API_BASE_URL=https://your-agrointel-api.onrender.com/api/v1
```

(Include the `/api/v1` suffix and no trailing slash.)

### 4.3 Streamlit dashboard (port 8501)

```bash
# from the folder that CONTAINS AgroIntel/
streamlit run AgroIntel/frontend/app.py
```

### 4.4 Tests

```bash
# from the folder that CONTAINS AgroIntel/
python -m pytest --rootdir=AgroIntel AgroIntel/tests/ -v -p no:django -p no:anyio
```

There are 33 tests covering data cleaning, feature engineering, conformal calibration and splitters, climate risk, decision ranking, explainability and OOD detection, locations and season windows, SoilGrids and soil-moisture handling, and the API routes.

### 4.5 One-command launch

* Windows: `AgroIntel/scripts/run_production.ps1` (add `-Docker` to use containers)
* Linux/macOS: `AgroIntel/scripts/run_production.sh` (add `--docker` to use containers)

Run both from the parent folder.

### 4.6 Docker Compose (PostgreSQL + API + Streamlit + Web)

```bash
# from the folder that CONTAINS AgroIntel/ (build context is "..")
docker-compose -f AgroIntel/docker-compose.yml up --build -d
```

| Service | URL |
| :--- | :--- |
| API | <http://localhost:8000/docs> |
| Streamlit | <http://localhost:8501> |
| React web (nginx) | <http://localhost:3000> |
| PostgreSQL | `localhost:5432` |

nginx proxies `/api/*` to the API container, so you can also build the web image with `VITE_API_BASE_URL=/api/v1`.

---

## 5. Cloud Deployment (Render + Vercel)

**Backend on Render (Web Service):**

* Root directory: the repo root
* Build command: `pip install -r requirements.txt && python scripts/build_models.py`
  (this checks that the saved models load with Render's library versions and retrains them **during the build** if they don't, so cold starts don't retrain)
* Start command: `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`
* Health check path: `/` or `/api/v1/health`
* Optional: set `DATABASE_URL` to a PostgreSQL URL. Without it, the API uses SQLite, which is **wiped on every redeploy** on Render.

**Frontend on Vercel:**

* Root directory: `frontend/web` (`vercel.json` already configures the Vite build and SPA rewrites)
* Environment variable: `VITE_API_BASE_URL=https://<your-render-app>.onrender.com/api/v1`
* **Redeploy after changing the variable.** Vite bakes it into the bundle at build time.

---

## 6. REST API Reference

Base path: `/api/v1`

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/` | GET | Lightweight probe for platform health checks |
| `/api/v1/health` | GET | Health, loaded-model status and version |
| `/api/v1/models` | GET | Model registry, benchmark metrics and the full E1–E7 results |
| `/api/v1/locations` | GET | All Indian states and districts (`name`, `label`, `has_yield_history`, coordinates) |
| `/api/v1/weather/{district}?state=&season=` | GET | Live Open-Meteo weather and soil moisture for the district's latest completed season |
| `/api/v1/soil/{district}?state=` | GET | Estimated topsoil pH from SoilGrids (`ph` is null when unavailable; `ph_source` says why) |
| `/api/v1/crops/recommend` | POST | Calibrated top-5 crop suitability |
| `/api/v1/yield/predict` | POST | Expected yield and 80% conformal interval for one crop |
| `/api/v1/risk/assess` | POST | Crop-specific drought, heat, excess-rain and moisture risk |
| `/api/v1/decision/rank` | POST | **Main feature:** risk-aware ranking by S(c) |
| `/api/v1/explain` | POST | TreeSHAP explanation for a crop |
| `/api/v1/scenarios/analyze` | POST | What-if climate scenarios with OOD flags |
| `/api/v1/predictions/history?limit=N` | GET | Recent prediction audit log |

**Example request:**

```bash
curl -X POST http://localhost:8000/api/v1/decision/rank \
  -H "Content-Type: application/json" \
  -d '{
        "soil": {"nitrogen": 85, "phosphorus": 48, "potassium": 42, "ph": 6.8,
                 "state": "Karnataka", "district": "Bagalkot", "season": "Kharif",
                 "soil_moisture": 48, "temperature": 28.5, "rainfall": 750, "humidity": 65},
        "posture": "Risk_Averse"
      }'
```

See `docs/API_DOCUMENTATION.md` for full request and response schemas.

---

## 7. Project Structure

```
AgroIntel/
├── src/
│   ├── api/main.py               # FastAPI app and all routes
│   ├── models/                   # crop classifier, yield regressor, artifact manager
│   ├── uncertainty/              # conformal (CQR) calibrator
│   ├── risk/                     # climate-risk engine
│   ├── decision/                 # risk-aware ranking engine S(c)
│   ├── explainability/           # TreeSHAP explainer
│   ├── scenarios/                # what-if simulator + Mahalanobis OOD
│   ├── weather/                  # WeatherClient + district geocoding
│   ├── preprocessing/, features/, evaluation/
│   └── db/                       # SQLAlchemy engine + audit-log models
├── frontend/
│   ├── web/                      # React 18 + Vite + TypeScript UI
│   └── app.py                    # Streamlit research dashboard
├── data/                         # bronze / silver / gold datasets
├── models/                       # trained artifacts (.joblib, .json)
├── experiments/                  # E1–E7 runner, results JSON, figures
├── tests/                        # pytest suite (33 tests)
├── docker/, docker-compose.yml   # container setup
├── scripts/                      # one-command launch scripts
└── docs/                         # thesis, methodology, model card, etc.
```

---

### Rebuilding the location list

`data/reference/india_locations.json` is generated once and committed. To regenerate it, download `states-and-districts.json` from <https://github.com/sab99r/Indian-States-And-Districts>, then run:

```bash
python scripts/build_locations.py states-and-districts.json geocode-cache.json
```

This takes about 15 minutes, because OpenStreetMap Nominatim allows 1 request per second. The cache file lets you resume an interrupted run.

Set `AGROINTEL_OFFLINE=1` to disable all online lookups. The test suite sets this automatically.

---

## 8. Troubleshooting

| Symptom | Likely cause and fix |
| :--- | :--- |
| UI shows **"FastAPI backend offline"** | The API isn't running, or `VITE_API_BASE_URL` points to the wrong place. Open `<base>/health` in a browser. On Vercel, set the variable and **redeploy**. |
| First request is very slow | Render's free tier sleeps when idle (about 50 s to wake). If it takes **minutes**, the models are being retrained at runtime. Look for `Could not load saved model artifacts` in the Render logs, and make sure the build command includes `python scripts/build_models.py`. |
| `ModuleNotFoundError: No module named 'AgroIntel'` | You ran pytest or Streamlit from inside the repo. Run them from the parent folder (see §4). |
| Weather card shows **Offline estimate** | The server couldn't reach `archive-api.open-meteo.com`. Check outbound internet access and that `AGROINTEL_OFFLINE` isn't set. |
| Audit history disappears on Render | SQLite on Render's ephemeral disk is reset on redeploy. Set `DATABASE_URL` to PostgreSQL. |
| Docker API can't reach PostgreSQL | Check that `psycopg2-binary` is installed (it is in `requirements.txt`) and that the `postgres` service is healthy. |

---

## 9. Documentation

* [Thesis manuscript](docs/THESIS_MANUSCRIPT.md)
* [Research methodology](docs/RESEARCH_METHODOLOGY.md)
* [Architecture](docs/ARCHITECTURE.md)
* [API documentation](docs/API_DOCUMENTATION.md)
* [Data dictionary](docs/DATA_DICTIONARY.md)
* [Model card](docs/MODEL_CARD.md)
* [Experiment results (E1–E7)](docs/EXPERIMENT_RESULTS.md)
* [Validation report](docs/VALIDATION_REPORT.md)
* [Limitations](docs/LIMITATIONS.md) and [Known issues](docs/KNOWN_ISSUES.md)
* [Defense slides](docs/DEFENSE_SLIDES.md) and [Viva Q&A](docs/VIVA_DEFENSE_QA.md)

---

## 10. Project

* **Project:** AgroIntel: An Explainable, Climate-Aware and Risk-Adaptive Crop Recommendation and Yield Forecasting System
* **Degree:** Master of Technology (M.Tech) Research Project
* **Lead Research Engineering & System Design:** Pavan Kumar Pasupuleti
