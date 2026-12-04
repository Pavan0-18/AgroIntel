import React from 'react';
import { Award, ShieldAlert, Sprout, TrendingUp } from 'lucide-react';
import { DecisionRankResponse, SoilTestInput } from '../../api';
import { Badge, getRiskBadgeVariant } from '../ui/Badge';
import { KpiStripSkeleton } from '../ui/Skeletons';

interface KpiSummaryStripProps {
  decisionData: DecisionRankResponse | null;
  soil: SoilTestInput;
  loading: boolean;
}

export function KpiSummaryStrip({ decisionData, soil, loading }: KpiSummaryStripProps) {
  if (loading && !decisionData) {
    return <KpiStripSkeleton />;
  }

  const topCrop = decisionData?.ranked_crops?.[0] ?? null;
  const plotArea = soil.plot_area_ha || 1;
  const optimisticBound = topCrop
    ? (topCrop.conservative_yield + topCrop.interval_width).toFixed(2)
    : null;
  const totalHarvestMt = topCrop ? (topCrop.expected_yield * plotArea).toFixed(1) : null;

  return (
    <section className="kpi-strip" aria-label="Decision Summary Metrics">
      {/* Tile 1: Top Recommendation */}
      <div className="kpi-tile kpi-tile-highlight">
        <div className="kpi-label">
          <span>Top Recommended Crop</span>
          <Award size={14} strokeWidth={1.75} color="var(--brand-primary)" />
        </div>
        <div className="kpi-value">
          {topCrop ? topCrop.crop : '--'}
        </div>
        <div className="kpi-meta">
          {topCrop ? (
            <>
              <span className="mono-num" style={{ fontWeight: 700, color: 'var(--brand-primary)' }}>
                S(c) = {topCrop.decision_score.toFixed(4)}
              </span>
              <span>&bull;</span>
              <span>Suitability {Math.round(topCrop.suitability_prob * 100)}%</span>
            </>
          ) : (
            <span>Awaiting decision ranking run</span>
          )}
        </div>
      </div>

      {/* Tile 2: Calibrated Yield Forecast */}
      <div className="kpi-tile">
        <div className="kpi-label">
          <span>CQR Yield Forecast</span>
          <TrendingUp size={14} strokeWidth={1.75} color="var(--brand-accent)" />
        </div>
        <div className="kpi-value mono-num">
          {topCrop ? `${topCrop.expected_yield.toFixed(2)} t/ha` : '--'}
        </div>
        <div className="kpi-meta">
          {topCrop ? (
            <>
              <span className="mono-num">
                80% Band: [{topCrop.conservative_yield.toFixed(2)}, {optimisticBound}]
              </span>
            </>
          ) : (
            <span>Inductive conformal median (q50)</span>
          )}
        </div>
      </div>

      {/* Tile 3: Climate Risk & Uncertainty */}
      <div className="kpi-tile">
        <div className="kpi-label">
          <span>Climate Risk Profile</span>
          <ShieldAlert size={14} strokeWidth={1.75} color="var(--status-warn)" />
        </div>
        <div className="kpi-value" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span className="mono-num">
            {topCrop ? topCrop.climate_risk_score.toFixed(3) : '--'}
          </span>
          {topCrop && (
            <Badge variant={getRiskBadgeVariant(topCrop.risk_category)}>
              {topCrop.risk_category}
            </Badge>
          )}
        </div>
        <div className="kpi-meta">
          {topCrop ? (
            <span className="mono-num">
              Interval Width U(c): {topCrop.interval_width.toFixed(2)} t/ha
            </span>
          ) : (
            <span>FAO/ICAR composite risk R(c)</span>
          )}
        </div>
      </div>

      {/* Tile 4: Plot Harvest Potential */}
      <div className="kpi-tile">
        <div className="kpi-label">
          <span>Est. Farm Harvest</span>
          <Sprout size={14} strokeWidth={1.75} color="var(--status-ok)" />
        </div>
        <div className="kpi-value mono-num">
          {totalHarvestMt ? `${totalHarvestMt} MT` : '--'}
        </div>
        <div className="kpi-meta">
          <span className="mono-num">
            {plotArea.toFixed(1)} ha &bull; {soil.district} ({soil.season})
          </span>
        </div>
      </div>
    </section>
  );
}
