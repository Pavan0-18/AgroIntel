import React, { useCallback, useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import {
  API_BASE,
  analyzeScenarios,
  assessCropRisk,
  ClimateRiskReport,
  DecisionRankResponse,
  DistrictWeatherResponse,
  explainCrop,
  ExplainResponse,
  fetchDistrictWeather,
  fetchHealth,
  fetchLocations,
  fetchModelRegistry,
  fetchPredictionHistory,
  fetchSoilEstimate,
  HealthResponse,
  ModelRegistryResponse,
  PredictionAuditEntry,
  rankCrops,
  ScenarioOutcome,
  SoilEstimateResponse,
  SoilTestInput,
  StateOption,
} from './api';
import { FarmContextPanel } from './components/inputs/FarmContextPanel';
import { ApiErrorBanner } from './components/layout/ApiErrorBanner';
import { KpiSummaryStrip } from './components/layout/KpiSummaryStrip';
import { TabNavigation } from './components/layout/TabNavigation';
import { TopAppBar } from './components/layout/TopAppBar';
import { ClimateRiskTab } from './components/tabs/ClimateRiskTab';
import { ConformalIntervalsTab } from './components/tabs/ConformalIntervalsTab';
import { DecisionRankingTab } from './components/tabs/DecisionRankingTab';
import { ResearchAblationsTab } from './components/tabs/ResearchAblationsTab';
import { WhatIfSimulatorTab } from './components/tabs/WhatIfSimulatorTab';
import { AuditHistoryDrawer } from './components/ui/AuditHistoryDrawer';
import { PostureId, TabId } from './types/agronomy';

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('ranking');
  const [posture, setPosture] = useState<PostureId>('Balanced');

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
  const [selectedExplainCrop, setSelectedExplainCrop] = useState<string>('');
  const [explainLoading, setExplainLoading] = useState(false);

  const [riskReport, setRiskReport] = useState<ClimateRiskReport | null>(null);
  const [selectedRiskCrop, setSelectedRiskCrop] = useState<string>('');

  const [scenarioResults, setScenarioResults] = useState<ScenarioOutcome[]>([]);
  const [baselineCrop, setBaselineCrop] = useState<string>('');
  const [whatIfLoading, setWhatIfLoading] = useState(false);

  const [modelRegistry, setModelRegistry] = useState<ModelRegistryResponse | null>(null);
  const [registryLoading, setRegistryLoading] = useState(false);

  const [historyLogs, setHistoryLogs] = useState<PredictionAuditEntry[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyDrawerOpen, setHistoryDrawerOpen] = useState(false);

  const [locations, setLocations] = useState<StateOption[] | null>(null);
  const [weatherSync, setWeatherSync] = useState<DistrictWeatherResponse | null>(null);
  const [soilEstimate, setSoilEstimate] = useState<SoilEstimateResponse | null>(null);
  const [weatherSyncing, setWeatherSyncing] = useState(false);
  const [weatherSyncError, setWeatherSyncError] = useState<string | null>(null);

  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<HealthResponse | null>(null);

  // What-If simulator sliders
  const [tempShift, setTempShift] = useState(1.5);
  const [rainShift, setRainShift] = useState(-25);
  const [moistureShift, setMoistureShift] = useState(-10);

  const loadHealthAndRegistry = useCallback(async () => {
    setRegistryLoading(true);
    try {
      const h = await fetchHealth();
      setHealthStatus(h);
      setApiError(null);
    } catch {
      setApiError(`FastAPI backend offline at ${API_BASE}. Ensure the API service is running.`);
    }

    try {
      const reg = await fetchModelRegistry();
      setModelRegistry(reg);
    } catch {
      // Handled by main health/apiError indicator
    } finally {
      setRegistryLoading(false);
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const logs = await fetchPredictionHistory(15);
      setHistoryLogs(logs);
    } catch {
      // Non-fatal if history endpoint is temporarily unreachable
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const loadRecommendations = useCallback(
    async (soilInput: SoilTestInput = soil, activePosture: PostureId = posture) => {
      setLoading(true);
      setApiError(null);
      try {
        const data = await rankCrops(soilInput, activePosture);
        setDecisionData(data);
        const topCrop = data.ranked_crops[0]?.crop;
        if (topCrop) {
          setSelectedRiskCrop(topCrop);
          setSelectedExplainCrop(topCrop);
          const [exp, rRep, hist] = await Promise.all([
            explainCrop(soilInput, topCrop),
            assessCropRisk({
              crop: topCrop,
              temperature: soilInput.temperature ?? 28.5,
              rainfall: soilInput.rainfall ?? 750,
              soil_moisture: soilInput.soil_moisture ?? 48,
            }),
            fetchPredictionHistory(15),
          ]);
          setExplainData(exp);
          setRiskReport(rRep);
          setHistoryLogs(hist);
        }
        setMobileDrawerOpen(false);
      } catch (err: unknown) {
        const msg =
          err instanceof Error ? err.message : 'Failed to connect to AgroIntel FastAPI backend.';
        setApiError(msg);
      } finally {
        setLoading(false);
      }
    },
    [posture, soil]
  );

  useEffect(() => {
    loadHealthAndRegistry();
  }, [loadHealthAndRegistry]);

  useEffect(() => {
    // Full India state/district list; the panel keeps its built-in list if this fails
    fetchLocations()
      .then((res) => setLocations(res.states))
      .catch(() => setLocations(null));
  }, []);

  // --- Online defaults: weather + soil moisture (Open-Meteo) and topsoil pH (SoilGrids) ---
  const soilRef = useRef(soil);
  soilRef.current = soil;
  const defaultsRequestId = useRef(0);
  const initialRankingDone = useRef(false);
  // pH depends on location only, so a season change must not overwrite the user's pH
  const phDefaultLocation = useRef<string | null>(null);

  /** Fetches online defaults for a location/season and returns the form fields to fill.
   *  Returns null if a newer request superseded this one. */
  const fetchOnlineDefaults = useCallback(
    async (state: string, district: string, season: string): Promise<Partial<SoilTestInput> | null> => {
      const id = ++defaultsRequestId.current;
      setWeatherSyncing(true);
      setWeatherSyncError(null);
      const [weatherRes, soilRes] = await Promise.allSettled([
        fetchDistrictWeather(district, state, season),
        fetchSoilEstimate(district, state),
      ]);
      if (id !== defaultsRequestId.current) return null; // user moved on to another location

      const patch: Partial<SoilTestInput> = {};
      if (weatherRes.status === 'fulfilled') {
        const res = weatherRes.value;
        setWeatherSync(res);
        // The offline estimate is a generic constant, so it never overrides the form
        if (res.weather.source !== 'offline_estimate') {
          patch.temperature = Number(res.weather.mean_temperature.toFixed(1));
          patch.rainfall = Math.round(res.weather.total_rainfall);
          patch.humidity = Math.round(res.weather.mean_humidity);
          if (res.weather.mean_soil_moisture != null) {
            patch.soil_moisture = Math.round(res.weather.mean_soil_moisture);
          }
        }
      } else {
        setWeatherSync(null);
        const err = weatherRes.reason;
        setWeatherSyncError(err instanceof Error ? err.message : 'Failed to fetch district weather.');
      }
      if (soilRes.status === 'fulfilled') {
        setSoilEstimate(soilRes.value);
        if (soilRes.value.ph != null) patch.ph = soilRes.value.ph;
      } else {
        setSoilEstimate(null);
      }
      setWeatherSyncing(false);
      return patch;
    },
    []
  );

  const applyOnlineDefaults = useCallback(
    async (rankAfter: boolean, resetAll: boolean = false) => {
      const { state, district, season } = soilRef.current;
      const patch = await fetchOnlineDefaults(state, district, season);
      if (patch === null) return;
      const locationKey = `${state}|${district}`;
      if (!resetAll && phDefaultLocation.current === locationKey) delete patch.ph;
      if (patch.ph !== undefined) phDefaultLocation.current = locationKey;
      const next = { ...soilRef.current, ...patch };
      setSoil(next);
      if (rankAfter) await loadRecommendations(next, posture);
    },
    [fetchOnlineDefaults, loadRecommendations, posture]
  );

  useEffect(() => {
    // New location or season: load fresh online defaults (debounced). The first run also
    // produces the initial ranking, so it uses real data instead of placeholder values.
    setWeatherSync(null);
    setSoilEstimate(null);
    const timer = window.setTimeout(() => {
      const first = !initialRankingDone.current;
      initialRankingDone.current = true;
      applyOnlineDefaults(first);
    }, initialRankingDone.current ? 500 : 0);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [soil.state, soil.district, soil.season]);

  const postureMounted = useRef(false);
  useEffect(() => {
    // Re-run ranking when posture changes (the initial ranking comes from the defaults effect)
    if (!postureMounted.current) {
      postureMounted.current = true;
      return;
    }
    loadRecommendations(soil, posture);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [posture]);

  useEffect(() => {
    if (!mobileDrawerOpen) return;
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMobileDrawerOpen(false);
    };
    window.addEventListener('keydown', handleEsc);
    return () => window.removeEventListener('keydown', handleEsc);
  }, [mobileDrawerOpen]);

  const handleSelectExplainCrop = async (crop: string) => {
    setSelectedExplainCrop(crop);
    setExplainLoading(true);
    try {
      const exp = await explainCrop(soil, crop);
      setExplainData(exp);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Explainability call failed.';
      setApiError(msg);
    } finally {
      setExplainLoading(false);
    }
  };

  const handleRiskCropChange = async (crop: string) => {
    setSelectedRiskCrop(crop);
    try {
      const rep = await assessCropRisk({
        crop,
        temperature: soil.temperature ?? 28.5,
        rainfall: soil.rainfall ?? 750,
        soil_moisture: soil.soil_moisture ?? 48,
      });
      setRiskReport(rep);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Risk assessment call failed.';
      setApiError(msg);
    }
  };

  // "Reset to online defaults": discards manual edits of the auto-filled fields
  const handleSyncWeather = () => applyOnlineDefaults(false, true);

  const handleRunWhatIf = async (includeCustom: boolean = true) => {
    setWhatIfLoading(true);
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
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Scenario simulation call failed.';
      setApiError(msg);
    } finally {
      setWhatIfLoading(false);
    }
  };

  const handleRetryConnection = async () => {
    await loadHealthAndRegistry();
    // Backend may have just woken up: fetch online defaults, then rank with them
    await applyOnlineDefaults(true);
  };

  const farmPanelElement = (
    <FarmContextPanel
      soil={soil}
      onChangeSoil={setSoil}
      posture={posture}
      onChangePosture={setPosture}
      onRunInference={() => loadRecommendations(soil, posture)}
      loading={loading}
      weatherSync={weatherSync}
      weatherSyncing={weatherSyncing}
      weatherSyncError={weatherSyncError}
      onSyncWeather={handleSyncWeather}
      locations={locations}
      soilEstimate={soilEstimate}
    />
  );

  return (
    <div>
      <TopAppBar
        healthStatus={healthStatus}
        apiError={apiError}
        historyCount={historyLogs.length}
        onOpenHistory={() => {
          setHistoryDrawerOpen(true);
          refreshHistory();
        }}
        soil={soil}
        posture={posture}
        onOpenMobileDrawer={() => setMobileDrawerOpen(true)}
      />

      {/* Mobile / Tablet Slide-over Parameters Drawer (< 1024px) */}
      {mobileDrawerOpen && (
        <div
          className="mobile-drawer-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Farm and Soil Parameters"
          onClick={() => setMobileDrawerOpen(false)}
        >
          <div className="mobile-drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div className="mobile-drawer-header">
              <strong style={{ fontSize: 15 }}>Plot &amp; Climate Configuration</strong>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setMobileDrawerOpen(false)}
                aria-label="Close parameters drawer"
              >
                <X size={16} strokeWidth={1.75} />
              </button>
            </div>
            {farmPanelElement}
          </div>
        </div>
      )}

      {/* Slide-over Audit History Drawer */}
      <AuditHistoryDrawer
        isOpen={historyDrawerOpen}
        onClose={() => setHistoryDrawerOpen(false)}
        entries={historyLogs}
        loading={historyLoading}
        onRefresh={refreshHistory}
      />

      <div className="app-shell">
        {apiError && (
          <ApiErrorBanner
            error={apiError}
            onRetry={handleRetryConnection}
            retrying={loading || registryLoading}
          />
        )}

        <div className="command-center-grid">
          {/* Sticky Desktop Input Rail (>= 1024px) */}
          <aside className="desktop-sidebar-rail" aria-label="Farm Context Controls">
            {farmPanelElement}
          </aside>

          {/* Main Analytical Workspace */}
          <main style={{ minWidth: 0 }}>
            <KpiSummaryStrip decisionData={decisionData} soil={soil} loading={loading} />

            <TabNavigation activeTab={activeTab} onChange={setActiveTab} />

            {activeTab === 'ranking' && (
              <DecisionRankingTab
                decisionData={decisionData}
                explainData={explainData}
                selectedExplainCrop={selectedExplainCrop}
                onSelectExplainCrop={handleSelectExplainCrop}
                explainLoading={explainLoading}
                posture={posture}
                loading={loading}
                historyLogs={historyLogs}
                onOpenHistory={() => {
                  setHistoryDrawerOpen(true);
                  refreshHistory();
                }}
              />
            )}

            {activeTab === 'yield' && (
              <ConformalIntervalsTab
                decisionData={decisionData}
                plotAreaHa={soil.plot_area_ha || 1}
                modelRegistry={modelRegistry}
                loading={loading}
              />
            )}

            {activeTab === 'risk' && (
              <ClimateRiskTab
                decisionData={decisionData}
                riskReport={riskReport}
                selectedRiskCrop={selectedRiskCrop}
                onSelectRiskCrop={handleRiskCropChange}
                loading={loading}
              />
            )}

            {activeTab === 'whatif' && (
              <WhatIfSimulatorTab
                soil={soil}
                tempShift={tempShift}
                rainShift={rainShift}
                moistureShift={moistureShift}
                onChangeTempShift={setTempShift}
                onChangeRainShift={setRainShift}
                onChangeMoistureShift={setMoistureShift}
                onRunSimulation={handleRunWhatIf}
                scenarioResults={scenarioResults}
                baselineCrop={baselineCrop}
                loading={whatIfLoading}
              />
            )}

            {activeTab === 'research' && (
              <ResearchAblationsTab
                modelRegistry={modelRegistry}
                loading={registryLoading}
              />
            )}
          </main>
        </div>
      </div>
    </div>
  );
}
