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

export interface ExplainResponse {
  model_type: string;
  target_crop: string;
  predicted_value: number;
  base_value: number;
  top_positive_features: Array<{ feature: string; feature_value: number; shap_value: number; direction: string }>;
  top_negative_features: Array<{ feature: string; feature_value: number; shap_value: number; direction: string }>;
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

export const API_BASE = (
  (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
).replace(/\/+$/, '');

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json();
}

export async function fetchHealth() {
  return requestJson<any>(`${API_BASE}/health`);
}

export async function fetchModelRegistry() {
  return requestJson<any>(`${API_BASE}/models`);
}

export async function rankCrops(input: SoilTestInput, posture: string = 'Balanced'): Promise<DecisionRankResponse> {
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

export async function explainCrop(soil: SoilTestInput, target_crop?: string): Promise<ExplainResponse> {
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

export async function fetchPredictionHistory(limit: number = 10): Promise<any[]> {
  return requestJson<any[]>(`${API_BASE}/predictions/history?limit=${limit}`);
}
