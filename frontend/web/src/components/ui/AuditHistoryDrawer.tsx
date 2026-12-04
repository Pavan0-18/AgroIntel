import React, { useEffect } from 'react';
import { History, RefreshCw, X } from 'lucide-react';
import { PredictionAuditEntry } from '../../api';
import { Badge, getRiskBadgeVariant } from './Badge';

interface AuditHistoryDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  entries: PredictionAuditEntry[];
  loading: boolean;
  onRefresh: () => void;
}

function formatTimestamp(ts: string): string {
  const date = new Date(ts);
  if (Number.isNaN(date.getTime())) return ts;
  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function AuditHistoryDrawer({
  isOpen,
  onClose,
  entries,
  loading,
  onRefresh,
}: AuditHistoryDrawerProps) {
  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="audit-drawer-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Prediction Audit Log"
      onClick={onClose}
    >
      <div className="audit-drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="audit-drawer-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <History size={18} strokeWidth={1.75} color="var(--brand-primary)" />
            <div>
              <h2 style={{ fontSize: 15, fontWeight: 700 }}>Prediction Audit Log</h2>
              <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                Persisted inference ledger from SQLite/PostgreSQL
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onRefresh}
              disabled={loading}
              aria-label="Refresh audit log"
            >
              <RefreshCw size={13} strokeWidth={1.75} />
              Refresh
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={onClose}
              aria-label="Close audit log"
            >
              <X size={16} strokeWidth={1.75} />
            </button>
          </div>
        </div>

        <div className="audit-drawer-body">
          {entries.length === 0 ? (
            <div
              className="surface-card-muted"
              style={{ textAlign: 'center', padding: 28, color: 'var(--text-muted)' }}
            >
              No persisted inference entries yet. Run a decision ranking calculation to record an audit log entry.
            </div>
          ) : (
            entries.map((entry) => (
              <article
                key={entry.id}
                className="surface-card-muted"
                style={{ display: 'flex', flexDirection: 'column', gap: 8 }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span className="mono-num" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      #{entry.id}
                    </span>
                    <strong style={{ fontSize: 14 }}>{entry.recommended_crop}</strong>
                  </div>
                  <Badge variant={getRiskBadgeVariant(entry.risk_category)}>
                    {entry.risk_category} Risk
                  </Badge>
                </div>

                <div style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between' }}>
                  <span>
                    {entry.district}, {entry.state} ({entry.season})
                  </span>
                  <span className="mono-num" style={{ color: 'var(--text-muted)', fontSize: 11 }}>
                    {formatTimestamp(entry.timestamp)}
                  </span>
                </div>

                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(3, 1fr)',
                    gap: 8,
                    paddingTop: 6,
                    borderTop: '1px solid var(--border-subtle)',
                    fontSize: 11,
                  }}
                >
                  <div>
                    <span style={{ color: 'var(--text-muted)', display: 'block' }}>Decision S(c)</span>
                    <span className="mono-num" style={{ fontWeight: 700 }}>
                      {Number(entry.decision_score).toFixed(4)}
                    </span>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)', display: 'block' }}>CQR Forecast</span>
                    <span className="mono-num" style={{ fontWeight: 700 }}>
                      {Number(entry.expected_yield).toFixed(2)} t/ha
                    </span>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)', display: 'block' }}>80% Band</span>
                    <span className="mono-num" style={{ fontWeight: 600 }}>
                      [{Number(entry.conservative_yield).toFixed(1)}, {Number(entry.optimistic_yield).toFixed(1)}]
                    </span>
                  </div>
                </div>

                <div style={{ fontSize: 11, color: 'var(--text-muted)' }} className="mono-num">
                  N:{entry.n_content} P:{entry.p_content} K:{entry.k_content} pH:{entry.ph_level} &bull; v{entry.model_version}
                </div>
              </article>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
