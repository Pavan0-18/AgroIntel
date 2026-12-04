import React from 'react';
import { ClimateRiskReport } from '../../api';
import { Badge, getRiskBadgeVariant } from '../ui/Badge';

interface RiskGaugeCardProps {
  report: ClimateRiskReport;
}

function getScoreStroke(score: number): string {
  if (score < 0.3) return '#15803D';
  if (score < 0.6) return '#D97706';
  return '#B91C1C';
}

export function RiskGaugeCard({ report }: RiskGaugeCardProps) {
  const score = Math.max(0, Math.min(1, report.composite_risk_score));
  const strokeColor = getScoreStroke(score);

  // 240-degree arc gauge geometry
  const cx = 100;
  const cy = 96;
  const r = 72;
  const startAngleDeg = 150; // bottom-left
  const totalSweepDeg = 240;
  const endAngleDeg = startAngleDeg + totalSweepDeg;
  const activeSweepDeg = totalSweepDeg * score;

  const polarToCartesian = (angleDeg: number) => {
    const rad = (angleDeg * Math.PI) / 180;
    return {
      x: cx + r * Math.cos(rad),
      y: cy + r * Math.sin(rad),
    };
  };

  const describeArc = (startDeg: number, sweepDeg: number) => {
    if (sweepDeg <= 0.1) return '';
    const start = polarToCartesian(startDeg);
    const end = polarToCartesian(startDeg + sweepDeg);
    const largeArc = sweepDeg > 180 ? 1 : 0;
    return `M ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${r} ${r} 0 ${largeArc} 1 ${end.x.toFixed(
      2
    )} ${end.y.toFixed(2)}`;
  };

  const trackPath = describeArc(startAngleDeg, totalSweepDeg);
  const valuePath = describeArc(startAngleDeg, activeSweepDeg);
  const pointerPos = polarToCartesian(startAngleDeg + activeSweepDeg);

  const subScores = [
    {
      label: 'Drought Stress',
      value: report.drought_score,
      color: '#DC2626',
    },
    {
      label: 'Heat Stress',
      value: report.heat_score,
      color: '#D97706',
    },
    {
      label: 'Waterlogging / Excess Rain',
      value: report.excess_rain_score,
      color: '#0E7490',
    },
    {
      label: 'Soil Moisture Deficit',
      value: report.moisture_deficit_score,
      color: '#4F46E5',
    },
  ];

  // Unused helper reference guard
  void endAngleDeg;

  return (
    <div className="grid-2-col" style={{ alignItems: 'center' }}>
      {/* Left: 240-deg SVG Radial Arc Gauge */}
      <div
        className="surface-card-muted"
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          padding: '18px 14px',
        }}
      >
        <svg
          viewBox="0 0 200 175"
          style={{ width: 210, height: 175 }}
          role="img"
          aria-label={`Composite climate risk score ${score.toFixed(3)} (${report.risk_category})`}
        >
          {/* Background Track */}
          <path
            d={trackPath}
            fill="none"
            stroke="#DCE3D7"
            strokeWidth={14}
            strokeLinecap="round"
          />

          {/* Active Risk Arc */}
          {valuePath && (
            <path
              d={valuePath}
              fill="none"
              stroke={strokeColor}
              strokeWidth={14}
              strokeLinecap="round"
            />
          )}

          {/* Indicator Dot */}
          <circle
            cx={pointerPos.x}
            cy={pointerPos.y}
            r={6}
            fill="#FFFFFF"
            stroke={strokeColor}
            strokeWidth={3}
          />

          {/* Center Score Text */}
          <text
            x={cx}
            y={cy - 4}
            textAnchor="middle"
            fontSize="28"
            fontWeight="800"
            fontFamily="var(--font-mono)"
            fill="#141B16"
          >
            {score.toFixed(3)}
          </text>
          <text x={cx} y={cy + 16} textAnchor="middle" fontSize="11" fill="#65756A">
            Composite R(c)
          </text>
          <text x={32} y={162} fontSize="10" fontFamily="var(--font-mono)" fill="#65756A">
            0.00
          </text>
          <text
            x={168}
            y={162}
            textAnchor="end"
            fontSize="10"
            fontFamily="var(--font-mono)"
            fill="#65756A"
          >
            1.00
          </text>
        </svg>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
          <Badge variant={getRiskBadgeVariant(report.risk_category)} dot>
            {report.risk_category} Risk
          </Badge>
          <span style={{ fontSize: 12, color: 'var(--text-secondary)', fontWeight: 600 }}>
            Primary: {report.primary_risk_factor}
          </span>
        </div>
      </div>

      {/* Right: 4 Stress Component Bars */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div className="section-label" style={{ marginBottom: 2 }}>
          Stress Dimension Breakdown
        </div>
        {subScores.map((item) => {
          const pct = Math.min(100, Math.max(0, item.value * 100));
          return (
            <div key={item.label} style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>
                  {item.label}
                </span>
                <span className="mono-num" style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
                  {item.value.toFixed(3)}
                </span>
              </div>
              <div
                style={{
                  height: 9,
                  background: 'var(--bg-surface-muted)',
                  borderRadius: 999,
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: '100%',
                    background: item.color,
                    borderRadius: 999,
                    transition: 'width 0.25s ease',
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
