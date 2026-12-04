import React, { useState } from 'react';
import { SubgroupCoverageItem } from '../../api';

interface SubgroupCoverageBarsProps {
  coverageData: {
    by_year?: Record<string, SubgroupCoverageItem>;
    by_crop?: Record<string, SubgroupCoverageItem>;
    by_district?: Record<string, SubgroupCoverageItem>;
  };
  nominalCoverage?: number;
}

type SliceKey = 'by_crop' | 'by_district' | 'by_year';

export function SubgroupCoverageBars({
  coverageData,
  nominalCoverage = 0.8,
}: SubgroupCoverageBarsProps) {
  const [slice, setSlice] = useState<SliceKey>('by_crop');

  const rawMap = coverageData[slice] || {};
  const entries = Object.entries(rawMap);
  const nominalPct = nominalCoverage * 100;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 10,
        }}
      >
        <div>
          <h4 style={{ fontSize: 13.5, fontWeight: 700 }}>
            Conformal Subgroup Coverage Audit (PICP vs {nominalPct.toFixed(0)}% Nominal Target)
          </h4>
          <p style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
            Dashed vertical line denotes the finite-sample {nominalPct.toFixed(0)}% nominal coverage guarantee.
          </p>
        </div>

        <div className="posture-segmented" style={{ width: 'auto', minWidth: 230 }}>
          {(
            [
              { id: 'by_crop', label: 'By Crop' },
              { id: 'by_district', label: 'By District' },
              { id: 'by_year', label: 'By Year' },
            ] as const
          ).map((opt) => (
            <button
              key={opt.id}
              type="button"
              className={`posture-option ${slice === opt.id ? 'active' : ''}`}
              onClick={() => setSlice(opt.id)}
              style={{ padding: '5px 10px' }}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {entries.length === 0 ? (
        <p style={{ fontSize: 12, color: 'var(--text-muted)' }}>
          No subgroup records available for this slice.
        </p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
          {entries.map(([name, item]) => {
            const picpPct = Math.min(100, Math.max(0, item.picp * 100));
            const meetsTarget = item.picp >= nominalCoverage - 0.02;

            return (
              <div
                key={name}
                style={{
                  display: 'grid',
                  gridTemplateColumns: '150px minmax(0, 1fr) 130px',
                  alignItems: 'center',
                  gap: 12,
                  fontSize: 12,
                }}
              >
                <div
                  style={{
                    fontWeight: 600,
                    color: 'var(--text-primary)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}
                  title={name}
                >
                  {name}
                </div>

                {/* Bar Track with 80% vertical dashed line */}
                <div
                  style={{
                    position: 'relative',
                    height: 14,
                    background: 'var(--bg-surface-muted)',
                    borderRadius: 6,
                    border: '1px solid var(--border-subtle)',
                  }}
                >
                  <div
                    style={{
                      width: `${picpPct}%`,
                      height: '100%',
                      borderRadius: 5,
                      background: meetsTarget ? 'var(--brand-primary)' : '#D97706',
                      transition: 'width 0.25s ease',
                    }}
                  />
                  {/* Nominal 80% Dashed Line */}
                  <div
                    title={`Nominal ${nominalPct.toFixed(0)}% Coverage`}
                    style={{
                      position: 'absolute',
                      left: `${nominalPct}%`,
                      top: -3,
                      bottom: -3,
                      borderLeft: '2px dashed #141B16',
                      pointerEvents: 'none',
                    }}
                  />
                </div>

                <div
                  className="mono-num"
                  style={{
                    textAlign: 'right',
                    fontSize: 11.5,
                    color: 'var(--text-secondary)',
                  }}
                >
                  <strong>{picpPct.toFixed(1)}%</strong>{' '}
                  <span style={{ color: 'var(--text-muted)' }}>
                    (n={item.n})
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
