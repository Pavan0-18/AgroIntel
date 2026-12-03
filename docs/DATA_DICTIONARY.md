# AgroIntel: Comprehensive Data Dictionary & Schema Specification
**Version:** 1.0.0  
**Status:** Approved  

---

## 1. Bronze Layer (Raw Source Schemas)

### 1.1 Crop Recommendation Dataset (`bronze_crop_recommendation.csv`)
* **Source:** Agricultural Research / Kaggle Crop Recommendation
* **Volume:** 2,200 rows, 8 columns
* **Description:** Multivariate agricultural suitability observations across 22 crops.

| Field Name | Data Type | Units / Range | Agronomic Meaning | Integrity Rules |
| :--- | :---: | :---: | :--- | :--- |
| `N` | Float | $0 - 140$ kg/ha | Soil available Nitrogen content | Mandatory positive numeric |
| `P` | Float | $5 - 145$ kg/ha | Soil available Phosphorus content | Mandatory positive numeric |
| `K` | Float | $5 - 205$ kg/ha | Soil available Potassium content | Mandatory positive numeric |
| `temperature` | Float | $8 - 45$ °C | Ambient growing temperature | Range check $[0, 55]$ |
| `humidity` | Float | $10 - 100$ % | Relative ambient air humidity | Range check $[0, 100]$ |
| `ph` | Float | $3.5 - 9.9$ | Soil acidity/alkalinity index | Range check $[3.0, 10.0]$ |
| `rainfall` | Float | $20 - 300$ mm | Seasonal precipitation amount | Mandatory positive numeric |
| `label` | String | 22 unique strings | Target crop suitability class | 100 rows per class; exact match |

---

### 1.2 Historical Agricultural Production Dataset (`bronze_crop_prediction.csv`)
* **Source:** Directorate of Economics and Statistics (DES), Ministry of Agriculture, India
* **Volume:** ~49,999 records, 10 columns
* **Historical Period:** 1997 – 2014

| Field Name | Data Type | Original Unit / Description | Silver Standardized Unit |
| :--- | :---: | :--- | :--- |
| `State_Name` | String | Indian State name | Standardized Title Case |
| `District_Name` | String | Administrative district | Standardized Title Case |
| `Crop_Year` | Integer | Agricultural year (1997–2014) | Integer Year (YYYY) |
| `Season` | String | Kharif, Rabi, Summer, Whole Year, etc. | Standardized Season Code |
| `Crop` | String | Agricultural crop name | Standardized English name |
| `Temperature` | Float | Mean seasonal temperature (°C) | Degrees Celsius (°C) |
| `Humidity` | Float | Mean relative humidity (%) | Percentage ($0-100\%$) |
| `Soil_Moisture` | Float | Volumetric soil moisture (%) | Percentage ($0-100\%$) |
| `Area` | Float | Cultivated plot/district area (Hectares) | Valid positive Hectares ($>0$) |
| `Production` | Float | Crop output (Tonnes / Bales / Nuts) | **Standardized Metric Tonnes** |

---

## 2. Silver Layer (Cleaned & Standardized Schemas)

### 2.1 Unit Normalization Rules for Production & Yield
In the raw Indian agricultural statistics, crops use different reporting units. The Silver pipeline standardizes all production to **Metric Tonnes (MT)** before computing yield:

| Crop Category | Raw Reporting Unit | Conversion Factor to Metric Tonnes | Standardized Yield Unit |
| :--- | :--- | :---: | :--- |
| **Cereals, Pulses, Oilseeds** | Metric Tonnes | $1.0$ | Tonnes per Hectare ($\text{t/ha}$) |
| **Cotton** | Bales of 170 kg (or 180 kg) | $\times 0.170$ MT per Bale | Tonnes per Hectare ($\text{t/ha}$) |
| **Jute / Mesta** | Bales of 180 kg | $\times 0.180$ MT per Bale | Tonnes per Hectare ($\text{t/ha}$) |
| **Sugarcane** | Metric Tonnes | $1.0$ | Tonnes per Hectare ($\text{t/ha}$) |
| **Coconut** | Thousands of Nuts | $\times 0.001 \times 0.68$ MT (or isolated as Nuts/ha) | Isolated or converted ($1000 \text{ nuts} \approx 0.68 \text{ MT}$) |

### 2.2 Yield Definition
$$\text{Yield (t/ha)} = \frac{\text{Standardized Production (MT)}}{\text{Cultivated Area (ha)}}$$

Integrity constraints:
* $\text{Area} > 0$ (Records with $\text{Area} \le 0$ are rejected).
* $\text{Production} \ge 0$ (Missing production treated via agronomic district imputation or discarded with audit log).
* Extreme physical yield cutoffs: Yield $> 120\,\text{t/ha}$ (except sugarcane $> 250\,\text{t/ha}$) flagged as recording corruptions.

---

## 3. Gold Layer (Feature Store & Model-Ready Features)

| Feature Name | Type | Derivation Formula | Description |
| :--- | :---: | :--- | :--- |
| `gdd` | Float | $\sum \max(0, \frac{T_{\max} + T_{\min}}{2} - T_b)$ | Growing Degree Days using crop base $T_b$ |
| `heat_stress_days` | Integer | $\sum \mathbb{I}(T_{\max} > T_{\text{crit}})$ | Days exceeding physiological threshold |
| `dry_spell_max` | Integer | $\max(\text{consecutive days with rain} < 2.5\,\text{mm})$ | Maximum dry spell length in days |
| `rainfall_seasonal` | Float | $\sum \text{Rainfall}_d$ | Total cumulative seasonal precipitation |
| `rainfall_anomaly` | Float | $\frac{\text{Seasonal Rainfall} - \mu_{\text{dist}}}{\sigma_{\text{dist}}}$ | Z-score anomaly against 10-year normal |
| `soil_moisture_mean`| Float | Mean soil moisture across season | Average root-zone water content |
| `yield_lag1` | Float | $\text{Yield}_{t-1}$ for same district & crop | Previous year actual yield |
| `yield_roll3` | Float | $\text{Mean}(\text{Yield}_{t-1}, \text{Yield}_{t-2}, \text{Yield}_{t-3})$ | 3-year rolling average yield |
| `yield_trend` | Float | Linear slope of past 5 years | Regional productivity trajectory |

---

## 4. Decision & Output Schemas

| Field Name | Type | Description |
| :--- | :---: | :--- |
| `candidate_crop` | String | Recommended crop name |
| `p_suitability` | Float | Calibrated class probability from classifier |
| `y_expected` | Float | Point predicted yield ($\text{t/ha}$) from median regressor |
| `y_lower_conf` | Float | Calibrated 10th percentile lower bound from conformal CQR |
| `y_upper_conf` | Float | Calibrated 90th percentile upper bound from conformal CQR |
| `interval_width`| Float | $y_{\text{upper\_conf}} - y_{\text{lower\_conf}}$ (uncertainty measure) |
| `risk_drought` | Float | Drought risk index $[0, 1]$ |
| `risk_heat` | Float | Heat stress risk index $[0, 1]$ |
| `risk_flood` | Float | Heavy precipitation risk index $[0, 1]$ |
| `risk_composite`| Float | Weighted composite climate risk $[0, 1]$ |
| `decision_score`| Float | Risk-adjusted rank score $S(c)$ |
| `final_rank` | Integer | Ranked order position ($1 = \text{Optimal}$) |
