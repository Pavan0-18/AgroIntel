import React from 'react';

export function KpiStripSkeleton() {
  return (
    <div className="kpi-strip" aria-label="Loading summary metrics">
      {[0, 1, 2, 3].map((idx) => (
        <div key={idx} className="kpi-tile">
          <div className="skeleton-box" style={{ height: 12, width: '55%' }} />
          <div className="skeleton-box" style={{ height: 26, width: '75%', marginTop: 4 }} />
          <div className="skeleton-box" style={{ height: 11, width: '65%', marginTop: 2 }} />
        </div>
      ))}
    </div>
  );
}

export function RankingCardsSkeleton() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div className="surface-card">
        <div className="skeleton-box" style={{ height: 16, width: '40%', marginBottom: 10 }} />
        <div className="skeleton-box" style={{ height: 12, width: '75%' }} />
      </div>
      <div className="ranked-crops-grid">
        {[0, 1, 2, 3].map((idx) => (
          <div key={idx} className="surface-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div className="skeleton-box" style={{ height: 20, width: '60%' }} />
            <div className="skeleton-box" style={{ height: 64, width: '100%' }} />
            <div className="skeleton-box" style={{ height: 34, width: '100%' }} />
          </div>
        ))}
      </div>
      <div className="surface-card">
        <div className="skeleton-box" style={{ height: 18, width: '45%', marginBottom: 14 }} />
        <div className="skeleton-box" style={{ height: 160, width: '100%' }} />
      </div>
    </div>
  );
}

export function PanelSkeleton({ height = 220 }: { height?: number }) {
  return (
    <div className="surface-card">
      <div className="skeleton-box" style={{ height: 18, width: '38%', marginBottom: 10 }} />
      <div className="skeleton-box" style={{ height: 12, width: '68%', marginBottom: 18 }} />
      <div className="skeleton-box" style={{ height, width: '100%' }} />
    </div>
  );
}
