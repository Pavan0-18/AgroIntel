import React from 'react';
import { AlertCircle, BookOpen, CloudLightning, ShieldCheck } from 'lucide-react';
import { ClimateRiskReport, DecisionRankResponse } from '../../api';
import { PanelSkeleton } from '../ui/Skeletons';
import { RiskGaugeCard } from '../viz/RiskGaugeCard';

interface ClimateRiskTabProps {
  decisionData: DecisionRankResponse | null;
  riskReport: ClimateRiskReport | null;
  selectedRiskCrop: string;
  onSelectRiskCrop: (crop: string) => void;
  loading: boolean;
}

export function ClimateRiskTab({
  decisionData,
  riskReport,
  selectedRiskCrop,
  onSelectRiskCrop,
  loading,
}: ClimateRiskTabProps) {
  if (loading && !riskReport) {
    return <PanelSkeleton height={280} />;
  }

  const candidateCrops = decisionData?.ranked_crops || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <section className="surface-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <CloudLightning size={16} strokeWidth={1.75} color="var(--status-warn)" />
              <span>Live Agronomic Climate-Risk Assessment</span>
            </h3>
            <p className="card-subtitle">
              Evaluates drought, heat stress, waterlogging, and soil moisture deficit against FAO/ICAR thresholds.
            </p>
          </div>

          {candidateCrops.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <label htmlFor="risk-crop-select" style={{ fontSize: 12, fontWeight: 600 }}>
                Inspect Crop:
              </label>
              <select
                id="risk-crop-select"
                className="input-control"
                style={{ width: 'auto', minWidth: 150 }}
                value={selectedRiskCrop}
                onChange={(e) => onSelectRiskCrop(e.target.value)}
              >
                {candidateCrops.map((c) => (
                  <option key={c.crop} value={c.crop}>
                    #{c.rank} {c.crop}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {riskReport ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <RiskGaugeCard report={riskReport} />

            {/* Triggering Indicators & Reference Bounds */}
            <div className="grid-2-col">
              <div className="surface-card-muted">
                <div className="section-label">
                  <AlertCircle size={13} strokeWidth={1.75} />
                  <span>Triggering Physiological Indicators</span>
                </div>
                {riskReport.triggering_indicators.length > 0 ? (
                  <ul
                    style={{
                      paddingLeft: 18,
                      fontSize: 12.5,
                      color: 'var(--text-primary)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 6,
                    }}
                  >
                    {riskReport.triggering_indicators.map((ind, idx) => (
                      <li key={idx}>{ind}</li>
                    ))}
                  </ul>
                ) : (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 8,
                      fontSize: 12.5,
                      color: 'var(--status-ok)',
                    }}
                  >
                    <ShieldCheck size={16} strokeWidth={1.75} />
                    <span>
                      All climate parameters remain within FAO/ICAR physiological tolerance bounds.
                    </span>
                  </div>
                )}
              </div>

              <div className="surface-card-muted" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div className="section-label" style={{ marginBottom: 0 }}>
                  <BookOpen size={13} strokeWidth={1.75} />
                  <span>Agronomic Threshold Reference &amp; Scope</span>
                </div>
                <p style={{ fontSize: 12, color: 'var(--text-primary)' }}>
                  <strong>Thresholds:</strong> {riskReport.threshold_reference}
                </p>
                <p style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                  <strong>Limitations:</strong> {riskReport.limitations}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
            Click <strong>Calculate Decision Rank</strong> to load crop-specific climate risk diagnostics.
          </p>
        )}
      </section>
    </div>
  );
}
