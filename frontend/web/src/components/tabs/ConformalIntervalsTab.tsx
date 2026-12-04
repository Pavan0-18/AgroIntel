import React from 'react';
import { Activity } from 'lucide-react';
import { DecisionRankResponse, ModelRegistryResponse } from '../../api';
import { Badge } from '../ui/Badge';
import { PanelSkeleton } from '../ui/Skeletons';
import { ConformalWhiskerPlot } from '../viz/ConformalWhiskerPlot';

interface ConformalIntervalsTabProps {
  decisionData: DecisionRankResponse | null;
  plotAreaHa: number;
  modelRegistry: ModelRegistryResponse | null;
  loading: boolean;
}

export function ConformalIntervalsTab({
  decisionData,
  plotAreaHa,
  modelRegistry,
  loading,
}: ConformalIntervalsTabProps) {
  if (loading && !decisionData) {
    return <PanelSkeleton height={300} />;
  }

  const crops = decisionData?.ranked_crops || [];
  const yieldMeta = modelRegistry?.yield_regressor;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <section className="surface-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <Activity size={16} strokeWidth={1.75} color="var(--brand-accent)" />
              <span>80% Conformalized Quantile Prediction Intervals (CQR)</span>
            </h3>
            <p className="card-subtitle">
              Finite-sample calibrated intervals computed via Inductive CQR on chronological holdout years (2011&ndash;2012).
            </p>
          </div>

          {yieldMeta && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              <Badge variant="ok">PICP {yieldMeta.empirical_picp}</Badge>
              <Badge variant="info">MPIW {yieldMeta.mpiw_t_ha} t/ha</Badge>
            </div>
          )}
        </div>

        {crops.length === 0 ? (
          <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
            Run <strong>Calculate Decision Rank</strong> to inspect calibrated yield intervals.
          </p>
        ) : (
          <ConformalWhiskerPlot crops={crops} plotAreaHa={plotAreaHa} />
        )}
      </section>

      {crops.length > 0 && (
        <section className="surface-card">
          <div className="card-header" style={{ marginBottom: 10 }}>
            <h4 className="card-title" style={{ fontSize: 14 }}>
              Quantile Forecast &amp; Plot Production Breakdown
            </h4>
            <span className="mono-num" style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Plot Area: {plotAreaHa.toFixed(1)} ha
            </span>
          </div>

          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rank &amp; Crop</th>
                  <th>Conservative Floor (q10)</th>
                  <th>Expected Forecast (q50)</th>
                  <th>Optimistic Bound (q90)</th>
                  <th>Interval Width U(c)</th>
                  <th>Est. Farm Harvest</th>
                </tr>
              </thead>
              <tbody>
                {crops.map((c) => {
                  const q90 = (c.conservative_yield + c.interval_width).toFixed(2);
                  const totalMt = (c.expected_yield * plotAreaHa).toFixed(1);
                  return (
                    <tr key={c.crop}>
                      <td>
                        <span className="mono-num" style={{ color: 'var(--text-muted)', marginRight: 6 }}>
                          #{c.rank}
                        </span>
                        <strong>{c.crop}</strong>
                      </td>
                      <td className="mono-num" style={{ color: 'var(--status-info)', fontWeight: 600 }}>
                        {c.conservative_yield.toFixed(2)} t/ha
                      </td>
                      <td className="mono-num" style={{ fontWeight: 800 }}>
                        {c.expected_yield.toFixed(2)} t/ha
                      </td>
                      <td className="mono-num" style={{ color: 'var(--status-ok)', fontWeight: 600 }}>
                        {q90} t/ha
                      </td>
                      <td className="mono-num" style={{ color: 'var(--text-secondary)' }}>
                        {c.interval_width.toFixed(2)} t/ha
                      </td>
                      <td className="mono-num" style={{ fontWeight: 700, color: 'var(--brand-primary)' }}>
                        {totalMt} MT
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
