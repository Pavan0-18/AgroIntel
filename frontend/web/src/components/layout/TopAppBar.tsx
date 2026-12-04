import React from 'react';
import { History, SlidersHorizontal } from 'lucide-react';
import { HealthResponse, SoilTestInput } from '../../api';
import { POSTURE_CONFIGS, PostureId } from '../../types/agronomy';
import { Badge } from '../ui/Badge';

interface TopAppBarProps {
  healthStatus: HealthResponse | null;
  apiError: string | null;
  historyCount: number;
  onOpenHistory: () => void;
  soil: SoilTestInput;
  posture: PostureId;
  onOpenMobileDrawer: () => void;
}

export function TopAppBar({
  healthStatus,
  apiError,
  historyCount,
  onOpenHistory,
  soil,
  posture,
  onOpenMobileDrawer,
}: TopAppBarProps) {
  const isOnline = !apiError && healthStatus?.status === 'healthy';

  return (
    <>
      <header className="top-app-bar">
        <div className="top-app-bar-inner">
          <div className="brand-cluster">
            <div className="brand-mark" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                <circle
                  cx="12"
                  cy="12"
                  r="9.5"
                  stroke="rgba(255,255,255,0.45)"
                  strokeWidth="1.4"
                  strokeDasharray="3 2.5"
                />
                <path
                  d="M12 2V5M12 19V22M2 12H5M19 12H22"
                  stroke="#A7F3D0"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                />
                <path
                  d="M7.5 16C7.5 10.5 11.5 7 17 7C17 12.5 13.5 16.5 8 16.5"
                  stroke="#FFFFFF"
                  strokeWidth="1.9"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <path
                  d="M8 16.5L13.8 10.7"
                  stroke="#A7F3D0"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                />
              </svg>
            </div>
            <div className="brand-title-group">
              <div className="brand-title-row">
                <span className="brand-title">AgroIntel</span>
                <Badge variant="brand">Precision DSS v2.0</Badge>
              </div>
              <p className="brand-subtitle">
                Explainable, Climate-Aware &amp; Risk-Adaptive Crop Decision Support
              </p>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="engine-tech-strip" title="Active statistical engines">
              <span>CQR Conformal</span>
              <span>&bull;</span>
              <span>TreeSHAP</span>
              <span>&bull;</span>
              <span>Mahalanobis OOD</span>
            </div>

            <Badge variant={apiError ? 'danger' : isOnline ? 'ok' : 'neutral'} dot>
              {apiError
                ? 'Backend Offline'
                : isOnline
                ? `API v${healthStatus?.version || '1.0.0'}`
                : 'Connecting...'}
            </Badge>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onOpenHistory}
              aria-label="Open prediction audit log"
            >
              <History size={14} strokeWidth={1.75} />
              <span>Audit Log</span>
              {historyCount > 0 && (
                <span
                  className="mono-num"
                  style={{
                    background: 'var(--brand-primary-soft)',
                    color: 'var(--brand-primary)',
                    padding: '1px 6px',
                    borderRadius: 999,
                    fontSize: 10,
                    fontWeight: 700,
                  }}
                >
                  {historyCount}
                </span>
              )}
            </button>
          </div>
        </div>
      </header>

      {/* Active Context Bar for < 1024px viewports */}
      <div className="mobile-context-bar">
        <div className="mobile-context-summary">
          <strong style={{ color: 'var(--text-primary)' }}>
            {soil.district}, {soil.state}
          </strong>
          <span>&bull;</span>
          <span>{soil.season}</span>
          <span>&bull;</span>
          <span className="mono-num">
            NPK {soil.nitrogen}/{soil.phosphorus}/{soil.potassium}
          </span>
          <span>&bull;</span>
          <Badge variant="brand">{POSTURE_CONFIGS[posture].shortLabel}</Badge>
        </div>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          onClick={onOpenMobileDrawer}
          aria-label="Open farm and soil parameters drawer"
        >
          <SlidersHorizontal size={14} strokeWidth={1.75} />
          <span>Parameters</span>
        </button>
      </div>
    </>
  );
}
