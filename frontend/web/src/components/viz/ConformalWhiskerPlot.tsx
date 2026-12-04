import React, { useState } from 'react';
import { RankedCropResult } from '../../api';

interface ConformalWhiskerPlotProps {
  crops: RankedCropResult[];
  plotAreaHa: number;
}

export function ConformalWhiskerPlot({ crops, plotAreaHa }: ConformalWhiskerPlotProps) {
  const [hoveredCrop, setHoveredCrop] = useState<RankedCropResult | null>(null);

  if (crops.length === 0) {
    return null;
  }

  const rows = crops.map((c) => {
    const upper = Number((c.conservative_yield + c.interval_width).toFixed(2));
    return {
      ...c,
      upper,
    };
  });

  const maxYield = Math.max(5, ...rows.map((r) => Math.max(r.upper, r.expected_yield))) * 1.1;
  const svgWidth = 720;
  const rowHeight = 46;
  const padLeft = 135;
  const padRight = 36;
  const padTop = 20;
  const padBottom = 34;
  const plotWidth = svgWidth - padLeft - padRight;
  const svgHeight = padTop + rows.length * rowHeight + padBottom;

  const toX = (val: number) => padLeft + (Math.max(0, val) / maxYield) * plotWidth;

  const tickCount = 5;
  const ticks = Array.from({ length: tickCount + 1 }, (_, i) => (maxYield / tickCount) * i);

  return (
    <div style={{ position: 'relative' }}>
      <div style={{ overflowX: 'auto' }}>
        <svg
          viewBox={`0 0 ${svgWidth} ${svgHeight}`}
          style={{ width: '100%', minWidth: 520, height: 'auto', display: 'block' }}
          role="img"
          aria-label="80% Conformalized Quantile Prediction Intervals Whisker Plot"
        >
          {/* Vertical Gridlines & X-Axis Labels */}
          {ticks.map((tickVal, idx) => {
            const x = toX(tickVal);
            return (
              <g key={idx}>
                <line
                  x1={x}
                  y1={padTop}
                  x2={x}
                  y2={svgHeight - padBottom}
                  stroke="#E3E9E0"
                  strokeDasharray={idx === 0 ? undefined : '3 3'}
                />
                <text
                  x={x}
                  y={svgHeight - 10}
                  textAnchor="middle"
                  fontSize="11"
                  fontFamily="var(--font-mono)"
                  fill="#65756A"
                >
                  {tickVal.toFixed(1)}
                </text>
              </g>
            );
          })}

          <text
            x={padLeft + plotWidth / 2}
            y={svgHeight - 0}
            textAnchor="middle"
            fontSize="10"
            fill="#65756A"
          >
            Yield Forecast (t/ha)
          </text>

          {/* Crop Whisker Rows */}
          {rows.map((row, idx) => {
            const cy = padTop + idx * rowHeight + rowHeight / 2;
            const xLow = toX(row.conservative_yield);
            const xMed = toX(row.expected_yield);
            const xHigh = toX(row.upper);
            const isTop = row.rank === 1;
            const isHovered = hoveredCrop?.crop === row.crop;

            return (
              <g
                key={row.crop}
                style={{ cursor: 'pointer' }}
                onMouseEnter={() => setHoveredCrop(row)}
                onMouseLeave={() => setHoveredCrop(null)}
              >
                {/* Hover Row Highlight */}
                <rect
                  x={4}
                  y={cy - rowHeight / 2 + 3}
                  width={svgWidth - 8}
                  height={rowHeight - 6}
                  rx={6}
                  fill={isHovered ? '#F0F5F1' : isTop ? '#F6FBF8' : 'transparent'}
                />

                {/* Crop Name & Rank */}
                <text
                  x={14}
                  y={cy + 4}
                  fontSize="12.5"
                  fontWeight={isTop ? '700' : '600'}
                  fill={isTop ? '#136F47' : '#141B16'}
                >
                  #{row.rank} {row.crop}
                </text>

                {/* Conformal Interval Span Line */}
                <line
                  x1={xLow}
                  y1={cy}
                  x2={xHigh}
                  y2={cy}
                  stroke={isTop ? '#136F47' : '#0E7490'}
                  strokeWidth={isHovered ? 4.5 : 3.5}
                  strokeLinecap="round"
                  opacity={0.35}
                />

                {/* Lower Cap (q10) */}
                <line
                  x1={xLow}
                  y1={cy - 7}
                  x2={xLow}
                  y2={cy + 7}
                  stroke="#0369A1"
                  strokeWidth={2.2}
                  strokeLinecap="round"
                />

                {/* Upper Cap (q90) */}
                <line
                  x1={xHigh}
                  y1={cy - 7}
                  x2={xHigh}
                  y2={cy + 7}
                  stroke="#15803D"
                  strokeWidth={2.2}
                  strokeLinecap="round"
                />

                {/* Median Expected Forecast Marker (q50) */}
                <circle
                  cx={xMed}
                  cy={cy}
                  r={isHovered ? 6.5 : 5.5}
                  fill={isTop ? '#136F47' : '#141B16'}
                  stroke="#FFFFFF"
                  strokeWidth={2}
                />

                {/* Right-hand value readout */}
                <text
                  x={Math.min(svgWidth - 10, xHigh + 8)}
                  y={cy + 4}
                  fontSize="10.5"
                  fontFamily="var(--font-mono)"
                  fill="#435247"
                >
                  {row.expected_yield.toFixed(1)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Legend + Active Hover Readout */}
      <div
        style={{
          marginTop: 10,
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 12,
          padding: '10px 12px',
          background: 'var(--bg-elevated)',
          borderRadius: 'var(--radius-sm)',
          border: '1px solid var(--border-subtle)',
          fontSize: 12,
        }}
      >
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, color: 'var(--text-secondary)' }}>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <span style={{ width: 3, height: 12, background: '#0369A1', display: 'inline-block' }} />
            q10 Conservative Floor
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <span
              style={{
                width: 9,
                height: 9,
                borderRadius: '50%',
                background: 'var(--brand-primary)',
                display: 'inline-block',
              }}
            />
            q50 Expected Median
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <span style={{ width: 3, height: 12, background: '#15803D', display: 'inline-block' }} />
            q90 Optimistic Bound
          </span>
        </div>

        <div className="mono-num" style={{ fontSize: 11.5, color: 'var(--text-primary)' }}>
          {hoveredCrop ? (
            <span>
              <strong>{hoveredCrop.crop}:</strong> [{hoveredCrop.conservative_yield.toFixed(2)},{' '}
              {(hoveredCrop.conservative_yield + hoveredCrop.interval_width).toFixed(2)}] t/ha &bull;
              Expected {(hoveredCrop.expected_yield * plotAreaHa).toFixed(1)} MT on {plotAreaHa} ha
            </span>
          ) : (
            <span style={{ color: 'var(--text-muted)' }}>
              Hover a whisker row to inspect exact bounds
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
