// API Client for AgroIntel FastAPI Backend

export interface SoilTestInput {
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  ph: number;
  state: string;
  district: string;
  season: string;
  soil_moisture?: number;
  temperature?: number;
  rainfall?: number;
  humidity?: number;
  plot_area_ha?: number;
}

export interface HealthResponse {
  status: string;
  timestamp: string;
  model_engine_loaded: boolean;
  conformal_calibrator_loaded: boolean;
  database_connected: boolean;
  version: string;
}

export interface SeasonalWeatherSummary {
  latitude: number;
  longitude: number;
  start_date: string;
  end_date: string;
  mean_temperature: number;
  min_temperature: number;
  max_temperature: number;
  total_rainfall: number;
  mean_humidity: number;
  heat_days_above_35: number;
  dry_spell_max_days: number;
  /** Root-zone soil moisture as % of field capacity (null when unavailable) */
  mean_soil_moisture: number | null;
  /** open_meteo_archive (live) | cache | offline_estimate */
  source: string;
}

export interface DistrictWeatherResponse {
  district: string;
  state: string | null;
  season: string;
  geocoded: boolean;
  /** verified_table | reference_list | geocoded | state_centroid | india_centroid */
  location_source: string;
  weather: SeasonalWeatherSummary;
}

export interface SoilEstimateResponse {
  district: string;
  state: string | null;
  location_source: string;
  /** Estimated topsoil pH (0-15 cm), null when unavailable */
  ph: number | null;
  /** soilgrids | cache | unavailable | rate_limited | offline | location_unknown */
  ph_source: string;
  depth: string;
  note: string;
}

export interface DistrictOption {
  /** Value to send to the API (matches the yield model's spelling) */
  name: string;
  /** Human-friendly display name */
  label: string;
  has_yield_history: boolean;
}

export interface StateOption {
  state: string;
  districts: DistrictOption[];
}

export interface LocationsResponse {
  states: StateOption[];
}

export interface RankedCropResult {
  rank: number;
  crop: string;
  decision_score: number;
  suitability_prob: number;
  expected_yield: number;
  conservative_yield: number;
  interval_width: number;
  climate_risk_score: number;
  risk_category: string;
  prob_rank: number;
  yield_rank: number;
  rank_change_vs_prob: number;
  explanation: string;
}

export interface DecisionRankResponse {
  posture: string;
  weights_used: Record<string, number>;
  ranked_crops: RankedCropResult[];
  sensitivity_overview: Record<string, string>;
  weather_context?: {
    temperature: number;
    rainfall: number;
    humidity: number;
    soil_moisture: number;
    source: string;
  };
}

export interface ClimateRiskReport {
  crop: string;
  composite_risk_score: number;
  risk_category: string;
  drought_score: number;
  heat_score: number;
  excess_rain_score: number;
  moisture_deficit_score: number;
  primary_risk_factor: string;
  triggering_indicators: string[];
  threshold_reference: string;
  limitations: string;
}

export interface ShapFeatureContribution {
  feature: string;
  feature_value: number;
  shap_value: number;
  direction: string;
}

export interface ExplainResponse {
  model_type: string;
  target_crop: string;
  predicted_value: number;
  base_value: number;
  top_positive_features: ShapFeatureContribution[];
  top_negative_features: ShapFeatureContribution[];
  grouped_contributions: Record<string, number>;
  collinearity_notes: string;
}

export interface ScenarioOutcome {
  scenario_name: string;
  is_out_of_distribution: boolean;
  ood_warning: string | null;
  mahalanobis_distance: number;
  ood_threshold: number;
  input_temperature: number;
  input_rainfall: number;
  input_soil_moisture: number;
  top_recommended_crop: string;
  top_crop_score: number;
  top_crop_expected_yield: number;
  top_crop_interval: [number, number];
  top_crop_risk_category: string;
  rank_shifts: Record<string, number>;
}

export interface PredictionAuditEntry {
  id: number;
  timestamp: string;
  state: string;
  district: string;
  season: string;
  n_content: number;
  p_content: number;
  k_content: number;
  ph_level: number;
  recommended_crop: string;
  suitability_probability: number;
  expected_yield: number;
  conservative_yield: number;
  optimistic_yield: number;
  climate_risk_score: number;
  risk_category: string;
  decision_score: number;
  model_version: string;
}

export interface SubgroupCoverageItem {
  n: number;
  picp: number;
  mpiw: number;
}

export interface ModelRegistryResponse {
  crop_classifier: {
    name: string;
    version: string;
    benchmark_accuracy: number;
    macro_f1: number;
    ece: number;
    classes: number;
  };
  yield_regressor: {
    name: string;
    version: string;
    target_unit: string;
    primary_mae: number;
    primary_rmse: number;
    primary_r2: number;
    nominal_coverage: string;
    empirical_picp: string;
    mpiw_t_ha: number;
  };
  experiments: {
    timestamp?: string;
    execution_time_seconds?: number;
    Split_Metadata?: {
      train: number;
      calibration: number;
      test: number;
      train_years: [number, number];
      calib_years: [number, number];
      test_years: [number, number];
    };
    E1_Crop_Recommendation?: Record<string, Record<string, number>>;
    E2_Raw_Unharmonized_Audit?: Record<string, any>;
    E2_Yield_Prediction_Without_Area?: Record<string, any>;
    E2_Yield_Prediction_With_Area?: Record<string, any>;
    E3_Weather_Integrated?: Record<string, any>;
    E4_Temporal_Features?: Record<string, any>;
    E5_Lag_History?: Record<string, any>;
    E5_Spatial_CV_Random_Forest?: {
      mae_mean: number;
      mae_std: number;
      rmse_mean: number;
      r2_mean: number;
    };
    E6_Conformal_Calibration?: {
      nominal_coverage: number;
      empirical_picp: number;
      mpiw: number;
      winkler_score: number;
      q_margin: number;
    };
    E6_Subgroup_Coverage?: {
      by_year?: Record<string, SubgroupCoverageItem>;
      by_crop?: Record<string, SubgroupCoverageItem>;
      by_district?: Record<string, SubgroupCoverageItem>;
    };
    E7_Risk_Aware_Ranking?: {
      profiles_evaluated: number;
      stress_regime: {
        temperature: number;
        rainfall: number;
        soil_moisture: number;
      };
      top_crop_reselection_rate: number;
      mean_risk_reduction_when_reselected: number;
      mean_conservative_floor_gain_t_ha: number;
    };
  } | null;
}

export const API_BASE = (
  (import.meta as unknown as { env?: { VITE_API_BASE_URL?: string } }).env?.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1'
).replace(/\/+$/, '');

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json();
}

export async function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>(`${API_BASE}/health`);
}

export async function fetchModelRegistry(): Promise<ModelRegistryResponse> {
  return requestJson<ModelRegistryResponse>(`${API_BASE}/models`);
}

export async function fetchLocations(): Promise<LocationsResponse> {
  return requestJson<LocationsResponse>(`${API_BASE}/locations`);
}

export async function fetchSoilEstimate(
  district: string,
  state?: string
): Promise<SoilEstimateResponse> {
  const qs = state ? `?${new URLSearchParams({ state }).toString()}` : '';
  return requestJson<SoilEstimateResponse>(
    `${API_BASE}/soil/${encodeURIComponent(district)}${qs}`
  );
}

export async function fetchDistrictWeather(
  district: string,
  state?: string,
  season?: string
): Promise<DistrictWeatherResponse> {
  const params = new URLSearchParams();
  if (state) params.set('state', state);
  if (season) params.set('season', season);
  const qs = params.toString();
  return requestJson<DistrictWeatherResponse>(
    `${API_BASE}/weather/${encodeURIComponent(district)}${qs ? `?${qs}` : ''}`
  );
}

export async function rankCrops(
  input: SoilTestInput,
  posture: string = 'Balanced'
): Promise<DecisionRankResponse> {
  return requestJson<DecisionRankResponse>(`${API_BASE}/decision/rank`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ soil: input, posture }),
  });
}

export async function assessCropRisk(payload: {
  crop: string;
  temperature: number;
  rainfall: number;
  soil_moisture: number;
}): Promise<ClimateRiskReport> {
  return requestJson<ClimateRiskReport>(`${API_BASE}/risk/assess`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function explainCrop(
  soil: SoilTestInput,
  target_crop?: string
): Promise<ExplainResponse> {
  return requestJson<ExplainResponse>(`${API_BASE}/explain`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ soil, target_crop }),
  });
}

export async function analyzeScenarios(
  soil: SoilTestInput,
  customScenario?: {
    scenario_name: string;
    rainfall_delta_pct: number;
    temp_delta_c: number;
    soil_moisture_delta_pct: number;
    description: string;
  }
): Promise<{ baseline_crop: string; scenarios_analyzed: ScenarioOutcome[] }> {
  return requestJson(`${API_BASE}/scenarios/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      soil,
      scenarios: customScenario ? [customScenario] : undefined,
    }),
  });
}

export async function fetchPredictionHistory(
  limit: number = 10
): Promise<PredictionAuditEntry[]> {
  return requestJson<PredictionAuditEntry[]>(
    `${API_BASE}/predictions/history?limit=${limit}`
  );
}
