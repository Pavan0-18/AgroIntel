import React from 'react';
import { CloudSun, Compass, FlaskConical, Play } from 'lucide-react';
import {
  DistrictOption,
  DistrictWeatherResponse,
  SoilEstimateResponse,
  SoilTestInput,
  StateOption,
} from '../../api';
import { PostureId, SEASONS, STATE_DISTRICT_MAP } from '../../types/agronomy';
import { GeoWeatherSyncCard } from './GeoWeatherSyncCard';
import { PostureSwitcher } from './PostureSwitcher';

interface FarmContextPanelProps {
  soil: SoilTestInput;
  onChangeSoil: (next: SoilTestInput) => void;
  posture: PostureId;
  onChangePosture: (next: PostureId) => void;
  onRunInference: () => void;
  loading: boolean;
  weatherSync: DistrictWeatherResponse | null;
  weatherSyncing: boolean;
  weatherSyncError: string | null;
  onSyncWeather: () => void;
  /** Full state/district list from the API; falls back to the built-in list while loading/offline */
  locations: StateOption[] | null;
  /** SoilGrids topsoil pH estimate used as the pH default */
  soilEstimate: SoilEstimateResponse | null;
}

const autoHintStyle: React.CSSProperties = { fontSize: 10.5, color: 'var(--brand-accent)' };

const FALLBACK_LOCATIONS: StateOption[] = Object.entries(STATE_DISTRICT_MAP).map(
  ([state, districts]) => ({
    state,
    districts: districts.map((d) => ({ name: d, label: d, has_yield_history: false })),
  })
);

export function FarmContextPanel({
  soil,
  onChangeSoil,
  posture,
  onChangePosture,
  onRunInference,
  loading,
  weatherSync,
  weatherSyncing,
  weatherSyncError,
  onSyncWeather,
  locations,
  soilEstimate,
}: FarmContextPanelProps) {
  const liveWeather =
    weatherSync && weatherSync.weather.source !== 'offline_estimate' ? weatherSync.weather : null;
  const estPh = soilEstimate?.ph ?? null;
  const allStates = locations && locations.length > 0 ? locations : FALLBACK_LOCATIONS;
  const districtsFor = (state: string): DistrictOption[] =>
    allStates.find((s) => s.state === state)?.districts ?? [];
  const districts = districtsFor(soil.state);
  const withHistory = districts.filter((d) => d.has_yield_history);
  const withoutHistory = districts.filter((d) => !d.has_yield_history);
  const selectedDistrict = districts.find((d) => d.name === soil.district);

  const handleStateChange = (nextState: string) => {
    const nextDistricts = districtsFor(nextState);
    const keep = nextDistricts.some((d) => d.name === soil.district);
    const nextDistrict = keep
      ? soil.district
      : (nextDistricts.find((d) => d.has_yield_history) ?? nextDistricts[0])?.name ?? soil.district;
    onChangeSoil({ ...soil, state: nextState, district: nextDistrict });
  };

  const renderOption = (d: DistrictOption) => (
    <option key={d.name} value={d.name}>
      {d.label}
    </option>
  );

  const handleNumChange = (field: keyof SoilTestInput, raw: string, fallback: number) => {
    const parsed = parseFloat(raw);
    onChangeSoil({
      ...soil,
      [field]: Number.isFinite(parsed) ? parsed : fallback,
    });
  };

  return (
    <div className="surface-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ borderBottom: '1px solid var(--border-subtle)', paddingBottom: 10 }}>
        <h2 className="card-title">
          <Compass size={16} strokeWidth={1.75} color="var(--brand-primary)" />
          <span>Farm, Soil &amp; Climate Inputs</span>
        </h2>
        <p className="card-subtitle">
          Configure plot location, NPK assay, and seasonal weather parameters.
        </p>
      </div>

      {/* Location & Season */}
      <div>
        <div className="section-label">Location &amp; Cropping Window</div>
        <div className="form-grid-2" style={{ marginBottom: 10 }}>
          <div className="field-group">
            <label className="field-label" htmlFor="input-state">
              State
            </label>
            <select
              id="input-state"
              className="input-control"
              value={soil.state}
              onChange={(e) => handleStateChange(e.target.value)}
            >
              {!allStates.some((s) => s.state === soil.state) && (
                <option value={soil.state}>{soil.state}</option>
              )}
              {allStates.map((st) => (
                <option key={st.state} value={st.state}>
                  {st.state}
                </option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-district">
              District
            </label>
            <select
              id="input-district"
              className="input-control"
              value={soil.district}
              onChange={(e) => onChangeSoil({ ...soil, district: e.target.value })}
            >
              {!selectedDistrict && <option value={soil.district}>{soil.district}</option>}
              {withHistory.length > 0 && withoutHistory.length > 0 ? (
                <>
                  <optgroup label="With local yield history">{withHistory.map(renderOption)}</optgroup>
                  <optgroup label="Other districts">{withoutHistory.map(renderOption)}</optgroup>
                </>
              ) : (
                districts.map(renderOption)
              )}
            </select>
            {locations && (
              <span className="field-hint" style={{ fontSize: 10.5 }}>
                {selectedDistrict?.has_yield_history
                  ? "Yield forecast uses this district's historical records."
                  : 'No local yield records: forecast uses national crop baselines.'}
              </span>
            )}
          </div>
        </div>

        <div className="form-grid-2">
          <div className="field-group">
            <label className="field-label" htmlFor="input-season">
              Season
            </label>
            <select
              id="input-season"
              className="input-control"
              value={soil.season}
              onChange={(e) => onChangeSoil({ ...soil, season: e.target.value })}
            >
              {SEASONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-area">
              <span>Plot Area</span>
              <span className="field-hint">ha</span>
            </label>
            <input
              id="input-area"
              type="number"
              min={0.1}
              step={0.5}
              className="input-control mono-num"
              value={soil.plot_area_ha ?? 2.5}
              onChange={(e) => handleNumChange('plot_area_ha', e.target.value, 1)}
            />
          </div>
        </div>
      </div>

      {/* Soil Nutrients */}
      <div>
        <div className="section-label">
          <FlaskConical size={13} strokeWidth={1.75} />
          <span>Soil Nutrients &amp; Acidity</span>
        </div>
        <div className="form-grid-2">
          <div className="field-group">
            <label className="field-label" htmlFor="input-n">
              <span>Nitrogen (N)</span>
              <span className="field-hint">kg/ha</span>
            </label>
            <input
              id="input-n"
              type="number"
              min={0}
              max={250}
              className="input-control mono-num"
              value={soil.nitrogen}
              onChange={(e) => handleNumChange('nitrogen', e.target.value, 0)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-p">
              <span>Phosphorus (P)</span>
              <span className="field-hint">kg/ha</span>
            </label>
            <input
              id="input-p"
              type="number"
              min={0}
              max={250}
              className="input-control mono-num"
              value={soil.phosphorus}
              onChange={(e) => handleNumChange('phosphorus', e.target.value, 0)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-k">
              <span>Potassium (K)</span>
              <span className="field-hint">kg/ha</span>
            </label>
            <input
              id="input-k"
              type="number"
              min={0}
              max={300}
              className="input-control mono-num"
              value={soil.potassium}
              onChange={(e) => handleNumChange('potassium', e.target.value, 0)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-ph">
              <span>Soil pH</span>
              <span className="field-hint">3.0–10.0</span>
            </label>
            <input
              id="input-ph"
              type="number"
              min={3}
              max={10}
              step={0.1}
              className="input-control mono-num"
              value={soil.ph}
              onChange={(e) => handleNumChange('ph', e.target.value, 7)}
            />
            {estPh != null && (
              <span className="field-hint" style={autoHintStyle}>
                {soil.ph === estPh
                  ? 'Estimated (SoilGrids). Edit with your soil test value.'
                  : `Your value. SoilGrids estimate: ${estPh}`}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Climate Conditions + Weather Sync */}
      <div>
        <div className="section-label">
          <CloudSun size={13} strokeWidth={1.75} />
          <span>Seasonal Climate Parameters</span>
        </div>
        {liveWeather && (
          <p className="field-hint" style={{ ...autoHintStyle, margin: '-4px 0 8px' }}>
            Defaults from Open-Meteo ({soil.season} {liveWeather.start_date.slice(0, 7)} to{' '}
            {liveWeather.end_date.slice(0, 7)}). Edit any value.
          </p>
        )}
        <div className="form-grid-2" style={{ marginBottom: 10 }}>
          <div className="field-group">
            <label className="field-label" htmlFor="input-temp">
              <span>Temperature</span>
              <span className="field-hint">&deg;C</span>
            </label>
            <input
              id="input-temp"
              type="number"
              step={0.5}
              className="input-control mono-num"
              value={soil.temperature ?? 28.5}
              onChange={(e) => handleNumChange('temperature', e.target.value, 25)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-rain">
              <span>Rainfall</span>
              <span className="field-hint">mm</span>
            </label>
            <input
              id="input-rain"
              type="number"
              step={25}
              className="input-control mono-num"
              value={soil.rainfall ?? 750}
              onChange={(e) => handleNumChange('rainfall', e.target.value, 600)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-humidity">
              <span>Humidity</span>
              <span className="field-hint">%</span>
            </label>
            <input
              id="input-humidity"
              type="number"
              min={0}
              max={100}
              className="input-control mono-num"
              value={soil.humidity ?? 65}
              onChange={(e) => handleNumChange('humidity', e.target.value, 65)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="input-moisture">
              <span>Soil Moisture</span>
              <span className="field-hint">%</span>
            </label>
            <input
              id="input-moisture"
              type="number"
              min={0}
              max={100}
              className="input-control mono-num"
              value={soil.soil_moisture ?? 48}
              onChange={(e) => handleNumChange('soil_moisture', e.target.value, 45)}
            />
            {liveWeather?.mean_soil_moisture != null && (
              <span className="field-hint" style={autoHintStyle}>
                % of field capacity (0-28 cm)
              </span>
            )}
          </div>
        </div>

        <GeoWeatherSyncCard
          district={soil.district}
          weatherSync={weatherSync}
          syncing={weatherSyncing}
          syncError={weatherSyncError}
          onSyncWeather={onSyncWeather}
        />
      </div>

      {/* Decision Posture Switcher */}
      <PostureSwitcher posture={posture} onChange={onChangePosture} />

      {/* Primary Action */}
      <button
        type="button"
        className="btn btn-primary btn-full"
        onClick={onRunInference}
        disabled={loading}
      >
        <Play size={15} strokeWidth={2} />
        <span>{loading ? 'Running ML Inference...' : 'Calculate Decision Rank'}</span>
      </button>
    </div>
  );
}
