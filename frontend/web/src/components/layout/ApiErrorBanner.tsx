import React, { useState } from 'react';
import { AlertTriangle, Check, Copy, RefreshCw } from 'lucide-react';

interface ApiErrorBannerProps {
  error: string;
  onRetry: () => void;
  retrying?: boolean;
}

const UVICORN_CMD = 'python -m uvicorn AgroIntel.src.api.main:app --port 8000';

export function ApiErrorBanner({ error, onRetry, retrying = false }: ApiErrorBannerProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(UVICORN_CMD);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  };

  return (
    <div className="api-error-banner" role="alert">
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
        <AlertTriangle size={18} strokeWidth={1.75} style={{ flexShrink: 0, marginTop: 2 }} />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <div style={{ fontSize: 13, fontWeight: 700 }}>
            FastAPI Inference Backend Unavailable
          </div>
          <div style={{ fontSize: 12 }}>{error}</div>
          <div className="api-cmd-box">
            <code>{UVICORN_CMD}</code>
            <button
              type="button"
              onClick={handleCopy}
              className="btn btn-ghost btn-sm"
              style={{ padding: '2px 6px', fontSize: 11, color: '#7F1D1D' }}
              aria-label="Copy uvicorn start command"
            >
              {copied ? <Check size={12} strokeWidth={1.75} /> : <Copy size={12} strokeWidth={1.75} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        </div>
      </div>

      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={onRetry}
        disabled={retrying}
        style={{ alignSelf: 'flex-start', borderColor: 'var(--status-danger-border)', color: '#7F1D1D' }}
      >
        <RefreshCw size={13} strokeWidth={1.75} />
        <span>{retrying ? 'Retrying...' : 'Retry Connection'}</span>
      </button>
    </div>
  );
}
