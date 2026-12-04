import React from 'react';
import { ArrowRight, FlaskConical, Play, Sparkles } from 'lucide-react';
import { ScenarioOutcome, SoilTestInput } from '../../api';
import { STANDARD_WHATIF_PRESETS } from '../../types/agronomy';
import { Badge, getRiskBadgeVariant } from '../ui/Badge';
import { PanelSkeleton } from '../ui/Skeletons';
import { OodMeterBar } from '../viz/OodMeterBar';

interface WhatIfSimulatorTabProps {
  soil: SoilTestInput;
  tempShift: number;
  rainShift: number;
  moistureShift: number;
  onChangeTempShift: (val: number) => void;
  onChangeRainShift: (val: number) => void;
  onChangeMoistureShift: (val: number) => void;
  onRunSimulation: (includeCustom: boolean) => void;
  scenarioResults: ScenarioOutcome[];
  baselineCrop: string;
  loading: boolean;
}

export function WhatIfSimulatorTab({
  soil,
  tempShift,
  rainShift,
  moistureShift,
  onChangeTempShift,
  onChangeRainShift,
  onChangeMoistureShift,
  onRunSimulation,
  scenarioResults,
  baselineCrop,
  loading,
}: WhatIfSimulatorTabProps) {
  const baseTemp = soil.temperature ?? 28.5;
  const baseRain = soil.rainfall ?? 750;
  const baseMoisture = soil.soil_moisture ?? 48;

  const projTemp = baseTemp + tempShift;
  const projRain = Math.max(0, baseRain * (1 + rainShift / 100));
  const projMoisture = Math.min(100, Math.max(0, baseMoisture * (1 + moistureShift / 100)));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <section className="surface-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <FlaskConical size={16} strokeWidth={1.75} color="var(--brand-primary)" />
              <span>Constrained Counterfactual What-If Simulator</span>
            </h3>
            <p className="card-subtitle">
              Perturbs seasonal weather and soil moisture via <code>/api/v1/scenarios/analyze</code>{' '}
              with live CQR yield inference and Mahalanobis 99% OOD envelope validation.
            </p>
          </div>
        </div>

        {/* Preset Scenario Chips */}
        <div style={{ marginBottom: 16 }}>
          <div className="section-label">Quick Climate Stress Presets</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {STANDARD_WHATIF_PRESETS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                className="btn btn-secondary btn-sm"
                title={preset.description}
                onClick={() => {
                  onChangeTempShift(preset.tempDeltaC);
                  onChangeRainShift(preset.rainDeltaPct);
                  onChangeMoistureShift(preset.moistureDeltaPct);
                }}
              >
                {preset.name}
              </button>
            ))}
          </div>
        </div>

        {/* Interactive Perturbation Sliders */}
        <div className="grid-3-col" style={{ marginBottom: 16 }}>
          <div className="surface-card-muted">
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 6 }}>
              <label htmlFor="slider-temp" style={{ fontWeight: 700 }}>
                Temperature Delta
              </label>
              <span className="mono-num" style={{ fontWeight: 700, color: 'var(--brand-primary)' }}>
                {tempShift > 0 ? `+${tempShift}` : tempShift}&deg;C
              </span>
            </div>
            <input
              id="slider-temp"
              type="range"
              min={-5}
              max={8}
              step={0.5}
              value={tempShift}
              onChange={(e) => onChangeTempShift(parseFloat(e.target.value))}
              className="agro-range"
            />
            <div className="mono-num" style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
              {baseTemp.toFixed(1)}&deg;C &rarr; <strong>{projTemp.toFixed(1)}&deg;C</strong>
            </div>
          </div>

          <div className="surface-card-muted">
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 6 }}>
              <label htmlFor="slider-rain" style={{ fontWeight: 700 }}>
                Rainfall Delta
              </label>
              <span className="mono-num" style={{ fontWeight: 700, color: 'var(--brand-accent)' }}>
                {rainShift > 0 ? `+${rainShift}` : rainShift}%
              </span>
            </div>
            <input
              id="slider-rain"
              type="range"
              min={-60}
              max={60}
              step={5}
              value={rainShift}
              onChange={(e) => onChangeRainShift(parseFloat(e.target.value))}
              className="agro-range"
            />
            <div className="mono-num" style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
              {baseRain.toFixed(0)} mm &rarr; <strong>{projRain.toFixed(0)} mm</strong>
            </div>
          </div>

          <div className="surface-card-muted">
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 6 }}>
              <label htmlFor="slider-moisture" style={{ fontWeight: 700 }}>
                Soil Moisture Delta
              </label>
              <span className="mono-num" style={{ fontWeight: 700, color: 'var(--status-info)' }}>
                {moistureShift > 0 ? `+${moistureShift}` : moistureShift}%
              </span>
            </div>
            <input
              id="slider-moisture"
              type="range"
              min={-40}
              max={40}
              step={5}
              value={moistureShift}
              onChange={(e) => onChangeMoistureShift(parseFloat(e.target.value))}
              className="agro-range"
            />
            <div className="mono-num" style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
              {baseMoisture.toFixed(0)}% &rarr; <strong>{projMoisture.toFixed(1)}%</strong>
            </div>
          </div>
        </div>

        {/* Simulation Actions */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onRunSimulation(true)}
            disabled={loading}
          >
            <Play size={14} strokeWidth={2} />
            <span>{loading ? 'Simulating...' : 'Simulate Custom Perturbation'}</span>
          </button>
          <button
            type="button"
            className="btn btn-dark"
            onClick={() => onRunSimulation(false)}
            disabled={loading}
          >
            <Sparkles size={14} strokeWidth={1.75} />
            <span>Run Standard Stress Suite (5 Scenarios)</span>
          </button>
        </div>
      </section>

      {/* Scenario Results */}
      {loading && scenarioResults.length === 0 ? (
        <PanelSkeleton height={220} />
      ) : scenarioResults.length > 0 ? (
        <section className="surface-card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <h4 className="card-title" style={{ fontSize: 14.5 }}>
              Simulation Outcomes &amp; OOD Envelope Verification
            </h4>
            <Badge variant="neutral">
              Baseline Top Crop: <strong style={{ marginLeft: 4 }}>{baselineCrop}</strong>
            </Badge>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {scenarioResults.map((sc) => {
              const shiftedCrop =
                baselineCrop &&
                sc.top_recommended_crop.toLowerCase() !== baselineCrop.toLowerCase();

              return (
                <article
                  key={sc.scenario_name}
                  style={{
                    padding: 14,
                    borderRadius: 'var(--radius-md)',
                    border: `1px solid ${
                      sc.is_out_of_distribution
                        ? 'var(--status-danger-border)'
                        : 'var(--border-subtle)'
                    }`,
                    background: sc.is_out_of_distribution
                      ? 'var(--status-danger-bg)'
                      : 'var(--bg-elevated)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 10,
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 10,
                    }}
                  >
                    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
                      <strong style={{ fontSize: 14 }}>{sc.scenario_name}</strong>
                      <ArrowRight size={14} strokeWidth={1.75} color="var(--text-muted)" />
                      <span
                        style={{
                          fontSize: 14,
                          fontWeight: 800,
                          color: 'var(--brand-primary)',
                        }}
                      >
                        {sc.top_recommended_crop}
                      </span>
                      {shiftedCrop && <Badge variant="info">Crop Re-Selected</Badge>}
                    </div>

                    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
                      <Badge variant={getRiskBadgeVariant(sc.top_crop_risk_category)}>
                        {sc.top_crop_risk_category} Risk
                      </Badge>
                      <span className="mono-num" style={{ fontSize: 12, fontWeight: 700 }}>
                        {sc.top_crop_expected_yield.toFixed(2)} t/ha
                      </span>
                      <span className="mono-num" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                        [{sc.top_crop_interval[0].toFixed(2)}, {sc.top_crop_interval[1].toFixed(2)}]
                      </span>
                    </div>
                  </div>

                  <div
                    className="mono-num"
                    style={{
                      fontSize: 11.5,
                      color: 'var(--text-secondary)',
                      display: 'flex',
                      flexWrap: 'wrap',
                      gap: 14,
                    }}
                  >
                    <span>Temp: {sc.input_temperature.toFixed(1)}&deg;C</span>
                    <span>Rain: {sc.input_rainfall.toFixed(0)} mm</span>
                    <span>Moisture: {sc.input_soil_moisture.toFixed(1)}%</span>
                    <span>Score S(c): {sc.top_crop_score.toFixed(4)}</span>
                  </div>

                  <OodMeterBar
                    distance={sc.mahalanobis_distance}
                    threshold={sc.ood_threshold}
                    isOod={sc.is_out_of_distribution}
                    warning={sc.ood_warning}
                  />
                </article>
              );
            })}
          </div>
        </section>
      ) : (
        <div className="surface-card" style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)' }}>
          Adjust the perturbation sliders or click <strong>Run Standard Stress Suite</strong> to evaluate counterfactual shifts.
        </div>
      )}
    </div>
  );
}
