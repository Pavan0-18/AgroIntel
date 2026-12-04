import React from 'react';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { Badge } from '../ui/Badge';

interface OodMeterBarProps {
  distance: number;
  threshold: number;
  isOod: boolean;
  warning: string | null;
}

export function OodMeterBar({ distance, threshold, isOod, warning }: OodMeterBarProps) {
  const safeThreshold = Math.max(0.1, threshold);
  // Scale the meter so threshold sits at 65% of track width
  const maxScale = safeThreshold / 0.65;
  const fillPct = Math.min(100, Math.max(2, (distance / maxScale) * 100));
  const thresholdPct = 65;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 8,
          fontSize: 11.5,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          {isOod ? (
            <AlertTriangle size={14} strokeWidth={1.75} color="var(--status-danger)" />
          ) : (
            <CheckCircle2 size={14} strokeWidth={1.75} color="var(--status-ok)" />
          )}
          <span className="mono-num" style={{ fontWeight: 600 }}>
            Mahalanobis D<sub>M</sub> = {distance.toFixed(3)}
          </span>
          <span className="mono-num" style={{ color: 'var(--text-muted)' }}>
            (99% Envelope &tau; = {threshold.toFixed(3)})
          </span>
        </div>
        <Badge variant={isOod ? 'danger' : 'ok'}>
          {isOod ? 'Out-of-Distribution' : 'In-Distribution'}
        </Badge>
      </div>

      {/* Threshold Meter Track */}
      <div
        style={{
          position: 'relative',
          height: 10,
          borderRadius: 999,
          background: 'linear-gradient(90deg, #DCFCE7 0%, #DCFCE7 65%, #FEE2E2 65%, #FEE2E2 100%)',
          border: '1px solid var(--border-subtle)',
          overflow: 'visible',
        }}
        role="progressbar"
        aria-valuenow={Number(distance.toFixed(3))}
        aria-valuemin={0}
        aria-valuemax={Number(maxScale.toFixed(3))}
        aria-label="Mahalanobis out-of-distribution distance meter"
      >
        {/* Active Bar */}
        <div
          style={{
            width: `${fillPct}%`,
            height: '100%',
            borderRadius: 999,
            background: isOod ? '#DC2626' : '#136F47',
            transition: 'width 0.25s ease',
          }}
        />

        {/* Vertical 99% Threshold Marker */}
        <div
          title={`OOD Threshold (${threshold.toFixed(3)})`}
          style={{
            position: 'absolute',
            left: `${thresholdPct}%`,
            top: -3,
            bottom: -3,
            width: 2,
            background: '#141B16',
          }}
        />
      </div>

      {isOod && warning && (
        <div
          style={{
            fontSize: 11,
            color: 'var(--status-danger)',
            background: 'rgba(255, 255, 255, 0.72)',
            border: '1px solid var(--status-danger-border)',
            padding: '5px 8px',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          {warning}
        </div>
      )}
    </div>
  );
}
