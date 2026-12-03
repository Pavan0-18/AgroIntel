import React, { useState, useEffect } from 'react';
import {
  analyzeScenarios,
  assessCropRisk,
  ClimateRiskReport,
  DecisionRankResponse,
  explainCrop,
  ExplainResponse,
  fetchHealth,
  fetchModelRegistry,
  fetchPredictionHistory,
  rankCrops,
  ScenarioOutcome,
  SoilTestInput,
} from './api';

export default function App() {
  const [activeTab, setActiveTab] = useState<'ranking' | 'yield' | 'risk' | 'whatif' | 'research'>('ranking');
  const [posture, setPosture] = useState<'Balanced' | 'Risk_Averse' | 'Yield_Maximizing'>('Balanced');

  const [soil, setSoil] = useState<SoilTestInput>({
    nitrogen: 85,
    phosphorus: 48,
    potassium: 42,
    ph: 6.8,
    state: 'Karnataka',
    district: 'Bagalkot',
    season: 'Kharif',
    soil_moisture: 48,
    temperature: 28.5,
    rainfall: 750,
    humidity: 65,
    plot_area_ha: 2.5,
  });

  const [decisionData, setDecisionData] = useState<DecisionRankResponse | null>(null);
  const [explainData, setExplainData] = useState<ExplainResponse | null>(null);
  const [riskReport, setRiskReport] = useState<ClimateRiskReport | null>(null);
  const [selectedRiskCrop, setSelectedRiskCrop] = useState<string>('');
  const [scenarioResults, setScenarioResults] = useState<ScenarioOutcome[]>([]);
  const [baselineCrop, setBaselineCrop] = useState<string>('');
  const [modelRegistry, setModelRegistry] = useState<any>(null);
  const [historyLogs, setHistoryLogs] = useState<any[]>([]);

  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<any>(null);

  // What-if simulator sliders
  const [tempShift, setTempShift] = useState(1.5);
  const [rainShift, setRainShift] = useState(-25);
  const [moistureShift, setMoistureShift] = useState(-10);

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealthStatus(h);
        setApiError(null);
      })
      .catch(() => setApiError('FastAPI backend offline at http://localhost:8000. Start uvicorn to run live predictions.'));
    fetchModelRegistry().then(setModelRegistry).catch(() => {});
  }, []);

  useEffect(() => {
    loadRecommendations();
  }, [posture]);

  const loadRecommendations = async () => {
    setLoading(true);
    setApiError(null);
    try {
      const data = await rankCrops(soil, posture);
      setDecisionData(data);
      const topCrop = data.ranked_crops[0]?.crop;
      if (topCrop) {
        setSelectedRiskCrop(topCrop);
        const [exp, rRep, hist] = await Promise.all([
          explainCrop(soil, topCrop),
          assessCropRisk({
            crop: topCrop,
            temperature: soil.temperature || 28.5,
            rainfall: soil.rainfall || 750,
            soil_moisture: soil.soil_moisture || 48,
          }),
          fetchPredictionHistory(5),
        ]);
        setExplainData(exp);
        setRiskReport(rRep);
        setHistoryLogs(hist);
      }
    } catch (err: any) {
      setApiError(err?.message || 'Failed to connect to AgroIntel FastAPI backend.');
    } finally {
      setLoading(false);
    }
  };

  const handleRiskCropChange = async (crop: string) => {
    setSelectedRiskCrop(crop);
    try {
      const rep = await assessCropRisk({
        crop,
        temperature: soil.temperature || 28.5,
        rainfall: soil.rainfall || 750,
        soil_moisture: soil.soil_moisture || 48,
      });
      setRiskReport(rep);
    } catch (err: any) {
      setApiError(err?.message || 'Risk assessment call failed.');
    }
  };

  const runWhatIfSimulation = async (includeCustom: boolean = true) => {
    setLoading(true);
    setApiError(null);
    try {
      const custom = includeCustom
        ? {
            scenario_name: 'Interactive Perturbation',
            rainfall_delta_pct: rainShift / 100.0,
            temp_delta_c: tempShift,
            soil_moisture_delta_pct: moistureShift / 100.0,
            description: 'Custom interactive counterfactual test.',
          }
        : undefined;
      const res = await analyzeScenarios(soil, custom);
      setBaselineCrop(res.baseline_crop);
      setScenarioResults(res.scenarios_analyzed);
    } catch (err: any) {
      setApiError(err?.message || 'Scenario simulation call failed.');
    } finally {
      setLoading(false);
    }
  };

  const expSuite = modelRegistry?.experiments;
  const ablationRows = expSuite
    ? [
        { name: 'E2-Raw (Unharmonized Bronze)', data: expSuite.E2_Raw_Unharmonized_Audit?.Random_Forest, status: 'Corrupted Units' },
        { name: 'E2-A (Silver Baseline, No Area)', data: expSuite.E2_Yield_Prediction_Without_Area?.Random_Forest, status: 'Unit-Harmonized' },
        { name: 'E2-B (Area Confounding Ablation)', data: expSuite.E2_Yield_Prediction_With_Area?.Random_Forest, status: 'Redundant Area Check' },
        { name: 'E3 (WeatherClient Context)', data: expSuite.E3_Weather_Integrated?.Random_Forest, status: 'Geocoded Climate' },
        { name: 'E4 (Temporal GDD & Stress)', data: expSuite.E4_Temporal_Features?.Random_Forest, status: 'Agronomic Features' },
        { name: 'E5 (Lag History, Leakage-Free)', data: expSuite.E5_Lag_History?.Random_Forest, status: 'Primary Temporal Model' },
      ].filter((r) => r.data)
    : [];

  return (
    <div style={{ maxWidth: 1240, margin: '0 auto', padding: 24 }}>
      <header style={{ borderBottom: '1px solid var(--border)', paddingBottom: 16, marginBottom: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h1 style={{ fontSize: 26, color: 'var(--primary-dark)', display: 'flex', alignItems: 'center', gap: 8 }}>
              🌱 AgroIntel
            </h1>
            <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>
              Explainable, Climate-Aware &amp; Risk-Adaptive Crop Recommendation and Yield Forecasting System
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span
              style={{
                background: apiError ? '#fee2e2' : '#dcfce7',
                color: apiError ? '#991b1b' : '#15803d',
                padding: '4px 10px',
                borderRadius: 999,
                fontSize: 12,
                fontWeight: 600,
              }}
            >
              {apiError ? '● Backend Offline' : `● API Connected: ${healthStatus?.version || 'v1.0.0'}`}
            </span>
            <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
              Live CQR Conformal &bull; TreeSHAP &bull; Mahalanobis OOD
            </p>
          </div>
        </div>
      </header>

      {apiError && (
        <div style={{ background: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', padding: 12, borderRadius: 8, marginBottom: 16, fontSize: 13 }}>
          <strong>API Connection Error:</strong> {apiError} (<code>python -m uvicorn AgroIntel.src.api.main:app --port 8000</code>)
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: 24 }}>
        {/* Left Sidebar */}
        <aside style={{ background: 'var(--card-bg)', padding: 20, borderRadius: 12, border: '1px solid var(--border)', height: 'fit-content' }}>
          <h2 style={{ fontSize: 16, marginBottom: 14, borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
            📍 Farm, Soil &amp; Climate Inputs
          </h2>

          <div style={{ marginBottom: 10 }}>
            <label style={{ fontSize: 12, fontWeight: 600, display: 'block', marginBottom: 4 }}>State &amp; District</label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <select value={soil.state} onChange={(e) => setSoil({ ...soil, state: e.target.value })} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }}>
                <option>Karnataka</option>
                <option>Maharashtra</option>
                <option>Tamil Nadu</option>
                <option>Andhra Pradesh</option>
              </select>
              <select value={soil.district} onChange={(e) => setSoil({ ...soil, district: e.target.value })} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }}>
                <option>Bagalkot</option>
                <option>Belgaum</option>
                <option>Dharwad</option>
                <option>Pune</option>
                <option>Ahmednagar</option>
              </select>
            </div>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ fontSize: 12, fontWeight: 600, display: 'block', marginBottom: 4 }}>Season &amp; Plot Area (ha)</label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <select value={soil.season} onChange={(e) => setSoil({ ...soil, season: e.target.value })} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }}>
                <option>Kharif</option>
                <option>Rabi</option>
                <option>Summer</option>
              </select>
              <input type="number" step="0.5" value={soil.plot_area_ha} onChange={(e) => setSoil({ ...soil, plot_area_ha: parseFloat(e.target.value) || 1 })} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
          </div>

          <h3 style={{ fontSize: 12, marginTop: 12, marginBottom: 6, color: 'var(--text-muted)' }}>🧪 Soil Nutrients &amp; pH</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 10 }}>
            <div>
              <label style={{ fontSize: 11 }}>Nitrogen (N)</label>
              <input type="number" value={soil.nitrogen} onChange={(e) => setSoil({ ...soil, nitrogen: parseFloat(e.target.value) || 0 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Phosphorus (P)</label>
              <input type="number" value={soil.phosphorus} onChange={(e) => setSoil({ ...soil, phosphorus: parseFloat(e.target.value) || 0 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Potassium (K)</label>
              <input type="number" value={soil.potassium} onChange={(e) => setSoil({ ...soil, potassium: parseFloat(e.target.value) || 0 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Soil pH</label>
              <input type="number" step="0.1" value={soil.ph} onChange={(e) => setSoil({ ...soil, ph: parseFloat(e.target.value) || 7 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
          </div>

          <h3 style={{ fontSize: 12, marginTop: 12, marginBottom: 6, color: 'var(--text-muted)' }}>🌦️ Climate Conditions</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 12 }}>
            <div>
              <label style={{ fontSize: 11 }}>Temp (&deg;C)</label>
              <input type="number" step="0.5" value={soil.temperature} onChange={(e) => setSoil({ ...soil, temperature: parseFloat(e.target.value) || 25 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Rainfall (mm)</label>
              <input type="number" step="25" value={soil.rainfall} onChange={(e) => setSoil({ ...soil, rainfall: parseFloat(e.target.value) || 600 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Humidity (%)</label>
              <input type="number" value={soil.humidity} onChange={(e) => setSoil({ ...soil, humidity: parseFloat(e.target.value) || 65 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
            <div>
              <label style={{ fontSize: 11 }}>Soil Moisture (%)</label>
              <input type="number" value={soil.soil_moisture} onChange={(e) => setSoil({ ...soil, soil_moisture: parseFloat(e.target.value) || 45 })} style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }} />
            </div>
          </div>

          <h3 style={{ fontSize: 12, marginTop: 12, marginBottom: 6, color: 'var(--text-muted)' }}>⚖️ Decision Posture</h3>
          <select value={posture} onChange={(e) => setPosture(e.target.value as any)} style={{ width: '100%', padding: 8, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13, marginBottom: 14 }}>
            <option value="Balanced">Balanced Posture (Default)</option>
            <option value="Risk_Averse">Risk-Averse (Smallholder)</option>
            <option value="Yield_Maximizing">Yield-Maximizing (Commercial)</option>
          </select>

          <button onClick={loadRecommendations} disabled={loading} style={{ width: '100%', padding: 10, background: 'var(--primary)', color: '#fff', border: 'none', borderRadius: 6, fontSize: 14, fontWeight: 600, cursor: 'pointer' }}>
            {loading ? 'Running ML Inference...' : 'Calculate Decision Rank'}
          </button>
        </aside>

        {/* Right Panel */}
        <main>
          <div style={{ display: 'flex', gap: 8, borderBottom: '2px solid var(--border)', marginBottom: 20 }}>
            {[
              { id: 'ranking', label: '🏆 Decision Ranking & SHAP' },
              { id: 'yield', label: '🔮 Conformal Intervals' },
              { id: 'risk', label: '⛈️ Climate Risk' },
              { id: 'whatif', label: '🧪 What-If Simulator' },
              { id: 'research', label: '📊 Research Ablations' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                style={{
                  padding: '8px 14px',
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === tab.id ? '2px solid var(--primary)' : '2px solid transparent',
                  color: activeTab === tab.id ? 'var(--primary-dark)' : 'var(--text-muted)',
                  fontWeight: activeTab === tab.id ? 700 : 500,
                  cursor: 'pointer',
                  marginBottom: -2,
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* TAB 1: Decision Ranking & SHAP */}
          {activeTab === 'ranking' && (
            <div>
              <div style={{ background: '#f0fdf4', padding: 14, borderRadius: 8, border: '1px solid #bbf7d0', marginBottom: 18 }}>
                <strong style={{ color: '#166534' }}>Primary Novelty Formula:</strong>
                <span style={{ marginLeft: 8, fontFamily: 'monospace', fontSize: 13 }}>
                  S(c) = &alpha;&bull;P(c) + &beta;&bull;L(c) - &gamma;&bull;R(c) - &delta;&bull;U(c)
                </span>
                <p style={{ fontSize: 12, color: '#15803d', marginTop: 4 }}>
                  Weights ({decisionData?.posture || posture}): &alpha;={decisionData?.weights_used?.alpha ?? 0.3}, &beta;={decisionData?.weights_used?.beta ?? 0.35}, &gamma;={decisionData?.weights_used?.gamma ?? 0.2}, &delta;={decisionData?.weights_used?.delta ?? 0.15}
                </p>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: 16, marginBottom: 20 }}>
                {decisionData?.ranked_crops?.map((c) => (
                  <div key={c.crop} style={{ background: 'var(--card-bg)', padding: 16, borderRadius: 10, border: c.rank === 1 ? '2px solid var(--primary)' : '1px solid var(--border)', position: 'relative' }}>
                    {c.rank === 1 && (
                      <span style={{ position: 'absolute', top: 10, right: 10, background: 'var(--primary)', color: '#fff', fontSize: 10, padding: '2px 6px', borderRadius: 4, fontWeight: 700 }}>
                        RECOMMENDED #1
                      </span>
                    )}
                    <h3 style={{ fontSize: 18 }}>#{c.rank} {c.crop}</h3>
                    <div style={{ marginTop: 8, fontSize: 13 }}>
                      <p>Decision Score: <strong>{c.decision_score}</strong></p>
                      <p>Suitability: <strong>{Math.round(c.suitability_prob * 100)}%</strong> (Prob Rank #{c.prob_rank})</p>
                      <p>Conservative Floor (q10): <strong>{c.conservative_yield} t/ha</strong></p>
                      <p>Climate Risk: <span style={{ color: c.risk_category === 'High' ? 'var(--danger)' : c.risk_category === 'Moderate' ? 'var(--warning)' : 'var(--primary-dark)', fontWeight: 600 }}>{c.risk_category} ({c.climate_risk_score})</span></p>
                    </div>
                    <div style={{ marginTop: 10, padding: 8, background: '#f8fafc', borderRadius: 6, fontSize: 11, color: 'var(--text-muted)' }}>
                      {c.explanation}
                    </div>
                  </div>
                ))}
              </div>

              {explainData && (
                <div style={{ background: 'var(--card-bg)', padding: 16, borderRadius: 10, border: '1px solid var(--border)', marginBottom: 16 }}>
                  <h3 style={{ fontSize: 15, marginBottom: 8 }}>🔍 Local TreeSHAP Attribution ({explainData.target_crop})</h3>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, fontSize: 12 }}>
                    <div>
                      <strong>Top Feature Drivers:</strong>
                      <ul style={{ marginTop: 6, paddingLeft: 16 }}>
                        {explainData.top_positive_features.map((f) => (
                          <li key={f.feature} style={{ color: '#15803d' }}>+{f.shap_value} from <strong>{f.feature}</strong> ({f.feature_value})</li>
                        ))}
                        {explainData.top_negative_features.map((f) => (
                          <li key={f.feature} style={{ color: '#b91c1c' }}>{f.shap_value} from <strong>{f.feature}</strong> ({f.feature_value})</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <strong>Collinearity-Grouped Contributions:</strong>
                      <ul style={{ marginTop: 6, paddingLeft: 16 }}>
                        {Object.entries(explainData.grouped_contributions).map(([grp, val]) => (
                          <li key={grp}><strong>{grp}:</strong> {val > 0 ? `+${val}` : val}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              )}

              {historyLogs.length > 0 && (
                <div style={{ background: 'var(--card-bg)', padding: 14, borderRadius: 10, border: '1px solid var(--border)', fontSize: 12 }}>
                  <strong>Recent Prediction Audit Trail ({historyLogs.length} entries):</strong>{' '}
                  {historyLogs.slice(0, 3).map((h) => `${h.district}:${h.recommended_crop}(${h.decision_score})`).join(' | ')}
                </div>
              )}
            </div>
          )}

          {/* TAB 2: Conformal Intervals */}
          {activeTab === 'yield' && (
            <div style={{ background: 'var(--card-bg)', padding: 20, borderRadius: 10, border: '1px solid var(--border)' }}>
              <h3 style={{ fontSize: 16, marginBottom: 12 }}>🔮 80% Conformalized Quantile Prediction Intervals</h3>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 20 }}>
                Finite-sample intervals computed via Inductive Conformalized Quantile Regression calibrated on chronological holdout years (2011–2012).
              </p>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                <thead>
                  <tr style={{ background: '#f1f5f9', textAlign: 'left' }}>
                    <th style={{ padding: 10 }}>Crop</th>
                    <th style={{ padding: 10 }}>Conservative Floor (10th)</th>
                    <th style={{ padding: 10 }}>Expected Forecast (50th)</th>
                    <th style={{ padding: 10 }}>Optimistic Bound (90th)</th>
                    <th style={{ padding: 10 }}>Est. Farm Harvest ({soil.plot_area_ha} ha)</th>
                  </tr>
                </thead>
                <tbody>
                  {decisionData?.ranked_crops?.map((c) => (
                    <tr key={c.crop} style={{ borderBottom: '1px solid var(--border)' }}>
                      <td style={{ padding: 10, fontWeight: 600 }}>{c.crop}</td>
                      <td style={{ padding: 10, color: '#0369a1' }}>{c.conservative_yield} t/ha</td>
                      <td style={{ padding: 10, fontWeight: 700 }}>{c.expected_yield} t/ha</td>
                      <td style={{ padding: 10, color: '#15803d' }}>{(c.conservative_yield + c.interval_width).toFixed(2)} t/ha</td>
                      <td style={{ padding: 10, fontWeight: 600 }}>{(c.expected_yield * (soil.plot_area_ha || 1)).toFixed(1)} MT</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* TAB 3: Live Climate Risk */}
          {activeTab === 'risk' && (
            <div style={{ background: 'var(--card-bg)', padding: 20, borderRadius: 10, border: '1px solid var(--border)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
                <h3 style={{ fontSize: 16 }}>⛈️ Live Agronomic Climate-Risk Assessment</h3>
                <select value={selectedRiskCrop} onChange={(e) => handleRiskCropChange(e.target.value)} style={{ padding: 6, borderRadius: 6, border: '1px solid var(--border)', fontSize: 13 }}>
                  {(decisionData?.ranked_crops || []).map((c) => (
                    <option key={c.crop} value={c.crop}>{c.crop}</option>
                  ))}
                </select>
              </div>
              {riskReport ? (
                <>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 18 }}>
                    <div style={{ background: '#fef2f2', padding: 12, borderRadius: 8, border: '1px solid #fee2e2' }}>
                      <span style={{ fontSize: 11, color: '#991b1b', fontWeight: 600 }}>DROUGHT STRESS</span>
                      <p style={{ fontSize: 20, fontWeight: 700, color: '#b91c1c' }}>{riskReport.drought_score}</p>
                    </div>
                    <div style={{ background: '#fffbeb', padding: 12, borderRadius: 8, border: '1px solid #fef3c7' }}>
                      <span style={{ fontSize: 11, color: '#92400e', fontWeight: 600 }}>HEAT STRESS</span>
                      <p style={{ fontSize: 20, fontWeight: 700, color: '#d97706' }}>{riskReport.heat_score}</p>
                    </div>
                    <div style={{ background: '#f0fdf4', padding: 12, borderRadius: 8, border: '1px solid #dcfce7' }}>
                      <span style={{ fontSize: 11, color: '#166534', fontWeight: 600 }}>WATERLOGGING</span>
                      <p style={{ fontSize: 20, fontWeight: 700, color: '#15803d' }}>{riskReport.excess_rain_score}</p>
                    </div>
                    <div style={{ background: '#f8fafc', padding: 12, borderRadius: 8, border: '1px solid #e2e8f0' }}>
                      <span style={{ fontSize: 11, color: '#475569', fontWeight: 600 }}>MOISTURE DEFICIT</span>
                      <p style={{ fontSize: 20, fontWeight: 700, color: '#334155' }}>{riskReport.moisture_deficit_score}</p>
                    </div>
                  </div>
                  <p style={{ fontSize: 13, marginBottom: 8 }}>
                    <strong>Composite Risk:</strong> {riskReport.composite_risk_score} ({riskReport.risk_category}) &bull; <strong>Primary Driver:</strong> {riskReport.primary_risk_factor}
                  </p>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                    {riskReport.triggering_indicators.length > 0
                      ? riskReport.triggering_indicators.map((t, i) => <div key={i}>&bull; {t}</div>)
                      : 'All climate parameters remain within FAO/ICAR physiological tolerance bounds.'}
                  </div>
                </>
              ) : (
                <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>Click Calculate Decision Rank to load risk assessment.</p>
              )}
            </div>
          )}

          {/* TAB 4: Live What-If Simulator */}
          {activeTab === 'whatif' && (
            <div style={{ background: 'var(--card-bg)', padding: 20, borderRadius: 10, border: '1px solid var(--border)' }}>
              <h3 style={{ fontSize: 16, marginBottom: 8 }}>🧪 Live Constrained What-If Simulator (Mahalanobis OOD)</h3>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 16 }}>
                Sends perturbation deltas to <code>/api/v1/scenarios/analyze</code> using live CQR yield inference and Mahalanobis envelope validation.
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16, marginBottom: 16 }}>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>Temperature Shift: {tempShift > 0 ? `+${tempShift}` : tempShift}&deg;C</label>
                  <input type="range" min="-5" max="8" step="0.5" value={tempShift} onChange={(e) => setTempShift(parseFloat(e.target.value))} style={{ width: '100%' }} />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>Rainfall Shift: {rainShift}%</label>
                  <input type="range" min="-60" max="60" step="5" value={rainShift} onChange={(e) => setRainShift(parseFloat(e.target.value))} style={{ width: '100%' }} />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>Soil Moisture Shift: {moistureShift}%</label>
                  <input type="range" min="-40" max="40" step="5" value={moistureShift} onChange={(e) => setMoistureShift(parseFloat(e.target.value))} style={{ width: '100%' }} />
                </div>
              </div>

              <div style={{ display: 'flex', gap: 10, marginBottom: 18 }}>
                <button onClick={() => runWhatIfSimulation(true)} style={{ padding: '8px 14px', background: 'var(--primary)', color: '#fff', border: 'none', borderRadius: 6, fontWeight: 600, cursor: 'pointer' }}>
                  Simulate Custom Perturbation
                </button>
                <button onClick={() => runWhatIfSimulation(false)} style={{ padding: '8px 14px', background: '#0f172a', color: '#fff', border: 'none', borderRadius: 6, fontWeight: 600, cursor: 'pointer' }}>
                  Run Standard Stress Suite (5 Scenarios)
                </button>
              </div>

              {scenarioResults.length > 0 && (
                <div>
                  <p style={{ fontSize: 12, marginBottom: 8 }}>Baseline Top Crop: <strong>{baselineCrop}</strong></p>
                  {scenarioResults.map((sc) => (
                    <div key={sc.scenario_name} style={{ padding: 12, borderRadius: 8, border: `1px solid ${sc.is_out_of_distribution ? '#fecaca' : '#bbf7d0'}`, background: sc.is_out_of_distribution ? '#fef2f2' : '#f0fdf4', marginBottom: 10, fontSize: 13 }}>
                      <strong>{sc.scenario_name}</strong> &rarr; Recommended: <strong>{sc.top_recommended_crop}</strong> ({sc.top_crop_risk_category} Risk, Yield {sc.top_crop_expected_yield} t/ha [{sc.top_crop_interval[0]}, {sc.top_crop_interval[1]}])
                      <div style={{ fontSize: 11, marginTop: 4 }}>
                        Mahalanobis D<sub>M</sub> = {sc.mahalanobis_distance} (threshold {sc.ood_threshold}) {sc.is_out_of_distribution ? `| ⚠️ OOD WARNING: ${sc.ood_warning}` : '| ✅ In-Distribution'}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* TAB 5: Live Research Ablations */}
          {activeTab === 'research' && (
            <div style={{ background: 'var(--card-bg)', padding: 20, borderRadius: 10, border: '1px solid var(--border)' }}>
              <h3 style={{ fontSize: 16, marginBottom: 12 }}>📊 Live Empirical Benchmarks (from <code>results_e1_e7.json</code>)</h3>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13, marginBottom: 20 }}>
                <thead>
                  <tr style={{ background: '#f1f5f9', textAlign: 'left' }}>
                    <th style={{ padding: 10 }}>Experiment</th>
                    <th style={{ padding: 10 }}>MAE (t/ha)</th>
                    <th style={{ padding: 10 }}>RMSE (t/ha)</th>
                    <th style={{ padding: 10 }}>R&sup2; Score</th>
                    <th style={{ padding: 10 }}>RMSE/MAE</th>
                    <th style={{ padding: 10 }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {ablationRows.map((row) => (
                    <tr key={row.name} style={{ borderBottom: '1px solid var(--border)' }}>
                      <td style={{ padding: 10, fontWeight: 600 }}>{row.name}</td>
                      <td style={{ padding: 10 }}>{Number(row.data.mae).toFixed(4)}</td>
                      <td style={{ padding: 10 }}>{Number(row.data.rmse).toFixed(4)}</td>
                      <td style={{ padding: 10 }}>{Number(row.data.r2).toFixed(4)}</td>
                      <td style={{ padding: 10 }}>{Number(row.data.rmse_mae_ratio).toFixed(2)}</td>
                      <td style={{ padding: 10 }}>{row.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {expSuite?.E6_Conformal_Calibration && (
                <div style={{ background: '#f8fafc', padding: 14, borderRadius: 8, fontSize: 12 }}>
                  <strong>CQR Holdout Verification (2013–2014):</strong>{' '}
                  Empirical PICP = <strong>{(expSuite.E6_Conformal_Calibration.empirical_picp * 100).toFixed(2)}%</strong>{' '}
                  (Nominal {(expSuite.E6_Conformal_Calibration.nominal_coverage * 100).toFixed(0)}%) &bull;{' '}
                  MPIW = <strong>{Number(expSuite.E6_Conformal_Calibration.mpiw).toFixed(2)} t/ha</strong> &bull;{' '}
                  Winkler Score = <strong>{Number(expSuite.E6_Conformal_Calibration.winkler_score).toFixed(2)}</strong>
                </div>
              )}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
