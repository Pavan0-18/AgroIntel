import React from 'react';
import { Scale } from 'lucide-react';
import { POSTURE_CONFIGS, PostureId } from '../../types/agronomy';

interface PostureSwitcherProps {
  posture: PostureId;
  onChange: (posture: PostureId) => void;
}

const POSTURE_ORDER: PostureId[] = ['Balanced', 'Risk_Averse', 'Yield_Maximizing'];

export function PostureSwitcher({ posture, onChange }: PostureSwitcherProps) {
  const activeConfig = POSTURE_CONFIGS[posture];

  return (
    <div>
      <div className="section-label">
        <Scale size={13} strokeWidth={1.75} />
        <span>Decision Posture</span>
      </div>

      <div className="posture-segmented" role="radiogroup" aria-label="Decision Posture">
        {POSTURE_ORDER.map((id) => {
          const cfg = POSTURE_CONFIGS[id];
          const isActive = posture === id;
          return (
            <button
              key={id}
              type="button"
              role="radio"
              aria-checked={isActive}
              className={`posture-option ${isActive ? 'active' : ''}`}
              onClick={() => onChange(id)}
            >
              {cfg.shortLabel}
            </button>
          );
        })}
      </div>

      <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 8 }}>
        <strong style={{ color: 'var(--text-secondary)' }}>{activeConfig.audience}:</strong>{' '}
        {activeConfig.description}
      </p>

      <div className="weight-pill-grid" aria-label="Posture objective weights">
        <div className="weight-pill" title="Suitability weight">
          <span className="weight-pill-label">&alpha; Prob</span>
          <span className="weight-pill-val">{activeConfig.weights.alpha.toFixed(2)}</span>
        </div>
        <div className="weight-pill" title="Conservative floor weight">
          <span className="weight-pill-label">&beta; Floor</span>
          <span className="weight-pill-val">{activeConfig.weights.beta.toFixed(2)}</span>
        </div>
        <div className="weight-pill" title="Climate risk penalty">
          <span className="weight-pill-label">&gamma; Risk</span>
          <span className="weight-pill-val">{activeConfig.weights.gamma.toFixed(2)}</span>
        </div>
        <div className="weight-pill" title="Interval width penalty">
          <span className="weight-pill-label">&delta; Unc</span>
          <span className="weight-pill-val">{activeConfig.weights.delta.toFixed(2)}</span>
        </div>
      </div>
    </div>
  );
}
