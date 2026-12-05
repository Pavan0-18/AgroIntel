import React from 'react';
import { Download, MapPin, RefreshCw } from 'lucide-react';
import { DistrictWeatherResponse } from '../../api';
import { Badge } from '../ui/Badge';

interface GeoWeatherSyncCardProps {
  district: string;
  weatherSync: DistrictWeatherResponse | null;
  syncing: boolean;
  syncError: string | null;
  onSyncWeather: () => void;
}

export function GeoWeatherSyncCard({
  district,
  weatherSync,
  syncing,
  syncError,
  onSyncWeather,
}: GeoWeatherSyncCardProps) {
  const w = weatherSync?.weather;
  const weatherBadge =
    w?.source === 'open_meteo_archive'
      ? { variant: 'ok' as const, text: 'Live: Open-Meteo' }
      : w?.source === 'cache'
        ? { variant: 'info' as const, text: 'Open-Meteo (cached)' }
        : { variant: 'warn' as const, text: 'Offline estimate' };

  return (
    <div className="surface-card-muted" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700 }}>
          <MapPin size={14} strokeWidth={1.75} color="var(--brand-accent)" />
          <span>Geo-Weather Context</span>
        </div>
        {weatherSync && (
          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
            <Badge variant={weatherBadge.variant}>{weatherBadge.text}</Badge>
            <Badge variant={weatherSync.geocoded ? 'info' : 'warn'}>
              {weatherSync.geocoded ? 'District located' : 'Approx. location'}
            </Badge>
          </div>
        )}
      </div>

      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={onSyncWeather}
        disabled={syncing}
        style={{ width: '100%' }}
      >
        {syncing ? (
          <RefreshCw size={13} strokeWidth={1.75} />
        ) : (
          <Download size={13} strokeWidth={1.75} />
        )}
        <span>{syncing ? `Fetching ${district} data...` : `Reset to online defaults (${district})`}</span>
      </button>

      {syncError && (
        <div style={{ fontSize: 11, color: 'var(--status-danger)' }}>{syncError}</div>
      )}

      {w && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: 6,
            paddingTop: 6,
            borderTop: '1px solid var(--border-subtle)',
            fontSize: 11,
          }}
        >
          <div>
            <span style={{ color: 'var(--text-muted)', display: 'block' }}>Coordinates</span>
            <span className="mono-num" style={{ fontWeight: 600 }}>
              {w.latitude.toFixed(2)}N, {w.longitude.toFixed(2)}E
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--text-muted)', display: 'block' }}>Window</span>
            <span className="mono-num" style={{ fontWeight: 600 }}>
              {w.start_date.slice(0, 7)} → {w.end_date.slice(0, 7)}
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--text-muted)', display: 'block' }}>Heat Days (&gt;35&deg;C)</span>
            <span className="mono-num" style={{ fontWeight: 600 }}>
              {w.heat_days_above_35} d
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--text-muted)', display: 'block' }}>Max Dry Spell</span>
            <span className="mono-num" style={{ fontWeight: 600 }}>
              {w.dry_spell_max_days} d
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
