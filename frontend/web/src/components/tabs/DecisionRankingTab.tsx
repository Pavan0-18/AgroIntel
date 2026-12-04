import React from 'react';
import {
  ArrowDownRight,
  ArrowUpRight,
  History,
  Minus,
  Sparkles,
} from 'lucide-react';
import {
  DecisionRankResponse,
  ExplainResponse,
  PredictionAuditEntry,
} from '../../api';
import { PostureId } from '../../types/agronomy';
import { Badge, getRiskBadgeVariant } from '../ui/Badge';
import { RankingCardsSkeleton } from '../ui/Skeletons';
import { TreeShapChart } from '../viz/TreeShapChart';

interface DecisionRankingTabProps {
  decisionData: DecisionRankResponse | null;
  explainData: ExplainResponse | null;
  selectedExplainCrop: string;
  onSelectExplainCrop: (crop: string) => void;
  explainLoading: boolean;
  posture: PostureId;
  loading: boolean;
  historyLogs: PredictionAuditEntry[];
  onOpenHistory: () => void;
}

export function DecisionRankingTab({
  decisionData,
  explainData,
  selectedExplainCrop,
  onSelectExplainCrop,
  explainLoading,
  posture,
  loading,
  historyLogs,
  onOpenHistory,
}: DecisionRankingTabProps) {
  if (loading && !decisionData) {
    return <RankingCardsSkeleton />;
  }

  if (!decisionData) {
    return (
      <div className="surface-card" style={{ textAlign: 'center', padding: 36 }}>
        <p style={{ color: 'var(--text-muted)' }}>
          Click <strong>Calculate Decision Rank</strong> to compute multi-criteria crop rankings and TreeSHAP attributions.
        </p>
      </div>
    );
  }

  const weights = decisionData.weights_used;
  const sensitivityEntries = Object.entries(decisionData.sensitivity_overview || {});

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Primary Novelty Formula & Posture Sensitivity Banner */}
      <div className="formula-banner">
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 10,
          }}
        >
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
            <span style={{ fontWeight: 700, fontSize: 13, color: 'var(--brand-primary)' }}>
              Risk-Aware Multi-Criteria Score
            </span>
            <code className="formula-equation">
              S(c) = &alpha;&middot;P(c) + &beta;&middot;L(c) &minus; &gamma;&middot;R(c) &minus; &delta;&middot;U(c)
            </code>
          </div>
          {decisionData.weather_context && (
            <Badge variant="info">
              Climate: {decisionData.weather_context.temperature.toFixed(1)}&deg;C &bull;{' '}
              {decisionData.weather_context.rainfall.toFixed(0)} mm ({decisionData.weather_context.source})
            </Badge>
          )}
        </div>

        <div
          className="mono-num"
          style={{ fontSize: 11.5, color: 'var(--brand-primary)', display: 'flex', flexWrap: 'wrap', gap: 12 }}
        >
          <span>
            Active Posture: <strong>{decisionData.posture || posture}</strong>
          </span>
          <span>&alpha;={weights?.alpha ?? 0.3}</span>
          <span>&beta;={weights?.beta ?? 0.35}</span>
          <span>&gamma;={weights?.gamma ?? 0.2}</span>
          <span>&delta;={weights?.delta ?? 0.15}</span>
        </div>

        {sensitivityEntries.length > 0 && (
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: 8,
              paddingTop: 6,
              borderTop: '1px solid var(--brand-primary-border)',
            }}
          >
            {sensitivityEntries.map(([pName, summary]) => (
              <span
                key={pName}
                style={{
                  fontSize: 11,
                  background: 'rgba(255,255,255,0.75)',
                  border: '1px solid var(--brand-primary-border)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '3px 8px',
                  color: 'var(--text-secondary)',
                }}
              >
                <strong>{pName.replace('_', '-')}:</strong> {summary}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Top-K Ranked Crop Cards */}
      <div>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 10,
            flexWrap: 'wrap',
            gap: 8,
          }}
        >
          <span className="section-label" style={{ marginBottom: 0 }}>
            Candidate Crop Ranking (Click card to inspect TreeSHAP)
          </span>
          <span style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
            Showing {decisionData.ranked_crops.length} evaluated alternatives
          </span>
        </div>

        <div className="ranked-crops-grid">
          {decisionData.ranked_crops.map((c) => {
            const isWinner = c.rank === 1;
            const isSelected = selectedExplainCrop.toLowerCase() === c.crop.toLowerCase();
            const shift = c.rank_change_vs_prob;

            return (
              <button
                key={c.crop}
                type="button"
                onClick={() => onSelectExplainCrop(c.crop)}
                className={`crop-rank-card ${isWinner ? 'is-winner' : ''} ${
                  isSelected ? 'is-selected' : ''
                }`}
              >
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'flex-start',
                    gap: 8,
                    width: '100%',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span
                        className="mono-num"
                        style={{
                          fontSize: 12,
                          fontWeight: 800,
                          color: isWinner ? 'var(--brand-primary)' : 'var(--text-muted)',
                        }}
                      >
                        #{c.rank}
                      </span>
                      <h3 style={{ fontSize: 17, fontWeight: 800, color: 'var(--text-primary)' }}>
                        {c.crop}
                      </h3>
                    </div>
                    <span className="mono-num" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      Prob Rank #{c.prob_rank} &bull; Yield Rank #{c.yield_rank}
                    </span>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 4 }}>
                    {isWinner && (
                      <Badge variant="brand">
                        <Sparkles size={10} strokeWidth={2} />
                        RECOMMENDED
                      </Badge>
                    )}
                    {shift > 0 ? (
                      <Badge variant="ok">
                        <ArrowUpRight size={11} strokeWidth={2} />+{shift} vs Prob
                      </Badge>
                    ) : shift < 0 ? (
                      <Badge variant="warn">
                        <ArrowDownRight size={11} strokeWidth={2} />
                        {shift} vs Prob
                      </Badge>
                    ) : (
                      <Badge variant="neutral">
                        <Minus size={11} strokeWidth={2} />0 shift
                      </Badge>
                    )}
                  </div>
                </div>

                <div className="crop-metric-list" style={{ width: '100%' }}>
                  <div className="crop-metric-item">
                    <span className="crop-metric-k">Decision S(c)</span>
                    <span className="crop-metric-v" style={{ color: 'var(--brand-primary)' }}>
                      {c.decision_score.toFixed(4)}
                    </span>
                  </div>
                  <div className="crop-metric-item">
                    <span className="crop-metric-k">Suitability P(c)</span>
                    <span className="crop-metric-v">{Math.round(c.suitability_prob * 100)}%</span>
                  </div>
                  <div className="crop-metric-item">
                    <span className="crop-metric-k">Floor (q10)</span>
                    <span className="crop-metric-v">{c.conservative_yield.toFixed(2)} t/ha</span>
                  </div>
                  <div className="crop-metric-item">
                    <span className="crop-metric-k">Climate Risk</span>
                    <span className="crop-metric-v" style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                      <Badge variant={getRiskBadgeVariant(c.risk_category)}>
                        {c.risk_category} ({c.climate_risk_score.toFixed(2)})
                      </Badge>
                    </span>
                  </div>
                </div>

                <p
                  style={{
                    fontSize: 11.5,
                    color: 'var(--text-secondary)',
                    lineHeight: 1.45,
                    margin: 0,
                  }}
                >
                  {c.explanation}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* TreeSHAP Attribution Panel */}
      {explainLoading ? (
        <div className="surface-card">
          <div className="skeleton-box" style={{ height: 18, width: '40%', marginBottom: 12 }} />
          <div className="skeleton-box" style={{ height: 170, width: '100%' }} />
        </div>
      ) : (
        explainData && <TreeShapChart explainData={explainData} />
      )}

      {/* Compact Audit Log Strip */}
      {historyLogs.length > 0 && (
        <div
          className="surface-card-muted"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 10,
            fontSize: 12,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <History size={15} strokeWidth={1.75} color="var(--brand-primary)" />
            <strong>Recent Audit Trail:</strong>
            <span className="mono-num" style={{ color: 'var(--text-secondary)' }}>
              {historyLogs
                .slice(0, 3)
                .map((h) => `${h.district}:${h.recommended_crop}(${Number(h.decision_score).toFixed(3)})`)
                .join('  |  ')}
            </span>
          </div>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenHistory}>
            Inspect Full Ledger ({historyLogs.length})
          </button>
        </div>
      )}
    </div>
  );
}
