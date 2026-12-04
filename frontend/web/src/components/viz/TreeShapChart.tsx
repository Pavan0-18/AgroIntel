import React from 'react';
import { Info, Layers } from 'lucide-react';
import { ExplainResponse } from '../../api';
import { Badge } from '../ui/Badge';

interface TreeShapChartProps {
  explainData: ExplainResponse;
}

export function TreeShapChart({ explainData }: TreeShapChartProps) {
  const combinedFeatures = [
    ...explainData.top_positive_features,
    ...explainData.top_negative_features,
  ].sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value));

  const maxAbsShap = Math.max(
    0.001,
    ...combinedFeatures.map((f) => Math.abs(f.shap_value))
  );

  const groupedEntries = Object.entries(explainData.grouped_contributions || {});
  const maxAbsGroup = Math.max(
    0.001,
    ...groupedEntries.map(([, val]) => Math.abs(val))
  );

  return (
    <section className="surface-card" aria-label="Local TreeSHAP Explainability">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Layers size={16} strokeWidth={1.75} color="var(--brand-primary)" />
            <span>Local TreeSHAP Attribution &mdash; {explainData.target_crop}</span>
          </h3>
          <p className="card-subtitle">
            {explainData.model_type} &bull; Base E[f(x)] ={' '}
            <span className="mono-num">{(explainData.base_value * 100).toFixed(1)}%</span> &rarr;
            Predicted P(c) ={' '}
            <span className="mono-num" style={{ fontWeight: 700, color: 'var(--brand-primary)' }}>
              {(explainData.predicted_value * 100).toFixed(1)}%
            </span>
          </p>
        </div>
        <Badge variant="brand">Explaining {explainData.target_crop}</Badge>
      </div>

      <div className="grid-2-col" style={{ gap: 20 }}>
        {/* Left: Bidirectional Diverging Feature Drivers */}
        <div>
          <div className="section-label">Feature-Level SHAP Contributions</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {combinedFeatures.length === 0 ? (
              <p style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                No dominant feature attributions returned.
              </p>
            ) : (
              combinedFeatures.map((item) => {
                const isPositive = item.shap_value >= 0;
                const widthPct = Math.min(
                  100,
                  Math.max(4, (Math.abs(item.shap_value) / maxAbsShap) * 100)
                );

                return (
                  <div
                    key={`${item.feature}-${item.direction}`}
                    style={{ display: 'flex', flexDirection: 'column', gap: 4 }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: 12,
                        alignItems: 'center',
                      }}
                    >
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                        {item.feature}{' '}
                        <span
                          className="mono-num"
                          style={{ fontWeight: 400, color: 'var(--text-muted)', fontSize: 11 }}
                        >
                          ({Number(item.feature_value).toFixed(1)})
                        </span>
                      </span>
                      <span
                        className="mono-num"
                        style={{
                          fontWeight: 700,
                          fontSize: 12,
                          color: isPositive ? 'var(--status-ok)' : 'var(--status-danger)',
                        }}
                      >
                        {isPositive ? `+${item.shap_value.toFixed(4)}` : item.shap_value.toFixed(4)}
                      </span>
                    </div>

                    {/* Bidirectional center-axis bar */}
                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: '1fr 2px 1fr',
                        alignItems: 'center',
                        height: 12,
                        background: 'var(--bg-surface-muted)',
                        borderRadius: 6,
                        overflow: 'hidden',
                      }}
                    >
                      {/* Negative Half */}
                      <div style={{ display: 'flex', justifyContent: 'flex-end', height: '100%' }}>
                        {!isPositive && (
                          <div
                            style={{
                              width: `${widthPct}%`,
                              height: '100%',
                              background: '#DC2626',
                              borderRadius: '4px 0 0 4px',
                            }}
                          />
                        )}
                      </div>

                      {/* Zero Baseline */}
                      <div style={{ width: 2, height: '100%', background: 'var(--border-strong)' }} />

                      {/* Positive Half */}
                      <div style={{ display: 'flex', justifyContent: 'flex-start', height: '100%' }}>
                        {isPositive && (
                          <div
                            style={{
                              width: `${widthPct}%`,
                              height: '100%',
                              background: 'var(--brand-primary)',
                              borderRadius: '0 4px 4px 0',
                            }}
                          />
                        )}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right: Collinearity-Grouped Contributions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="section-label">Collinearity-Grouped Agronomic Drivers</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {groupedEntries.map(([groupName, value]) => {
              const isPositive = value >= 0;
              const widthPct = Math.min(
                100,
                Math.max(4, (Math.abs(value) / maxAbsGroup) * 100)
              );

              return (
                <div
                  key={groupName}
                  className="surface-card-muted"
                  style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: 6 }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                    <span style={{ fontWeight: 600 }}>{groupName}</span>
                    <span
                      className="mono-num"
                      style={{
                        fontWeight: 700,
                        color: isPositive ? 'var(--status-ok)' : 'var(--status-danger)',
                      }}
                    >
                      {isPositive ? `+${value.toFixed(4)}` : value.toFixed(4)}
                    </span>
                  </div>

                  <div
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '1fr 2px 1fr',
                      alignItems: 'center',
                      height: 8,
                      background: '#E2E8DF',
                      borderRadius: 4,
                      overflow: 'hidden',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'flex-end', height: '100%' }}>
                      {!isPositive && (
                        <div style={{ width: `${widthPct}%`, height: '100%', background: '#DC2626' }} />
                      )}
                    </div>
                    <div style={{ width: 2, height: '100%', background: 'var(--text-muted)' }} />
                    <div style={{ display: 'flex', justifyContent: 'flex-start', height: '100%' }}>
                      {isPositive && (
                        <div
                          style={{
                            width: `${widthPct}%`,
                            height: '100%',
                            background: 'var(--brand-primary)',
                          }}
                        />
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {explainData.collinearity_notes && (
            <div
              style={{
                display: 'flex',
                gap: 8,
                alignItems: 'flex-start',
                fontSize: 11,
                color: 'var(--text-muted)',
                background: 'var(--bg-elevated)',
                padding: '9px 11px',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <Info size={14} strokeWidth={1.75} style={{ flexShrink: 0, marginTop: 1 }} />
              <span>{explainData.collinearity_notes}</span>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
