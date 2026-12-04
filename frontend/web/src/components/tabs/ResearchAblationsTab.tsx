import React from 'react';
import { BarChart3, CheckCircle2, Cpu, Database } from 'lucide-react';
import { ModelRegistryResponse } from '../../api';
import { Badge } from '../ui/Badge';
import { PanelSkeleton } from '../ui/Skeletons';
import { SubgroupCoverageBars } from '../viz/SubgroupCoverageBars';

interface ResearchAblationsTabProps {
  modelRegistry: ModelRegistryResponse | null;
  loading: boolean;
}

export function ResearchAblationsTab({
  modelRegistry,
  loading,
}: ResearchAblationsTabProps) {
  if (loading && !modelRegistry) {
    return <PanelSkeleton height={340} />;
  }

  if (!modelRegistry) {
    return (
      <div className="surface-card" style={{ textAlign: 'center', padding: 32, color: 'var(--text-muted)' }}>
        Model registry and experiment benchmarks from <code>/api/v1/models</code> are not currently loaded.
      </div>
    );
  }

  const expSuite = modelRegistry.experiments;
  const splitMeta = expSuite?.Split_Metadata;
  const e1Models = expSuite?.E1_Crop_Recommendation
    ? Object.entries(expSuite.E1_Crop_Recommendation)
    : [];

  const ablationRows = expSuite
    ? [
        {
          name: 'E2-Raw (Unharmonized Bronze)',
          data: expSuite.E2_Raw_Unharmonized_Audit?.Random_Forest,
          status: 'Corrupted Units',
          variant: 'warn' as const,
        },
        {
          name: 'E2-A (Silver Baseline, No Area)',
          data: expSuite.E2_Yield_Prediction_Without_Area?.Random_Forest,
          status: 'Unit-Harmonized',
          variant: 'neutral' as const,
        },
        {
          name: 'E2-B (Area Confounding Ablation)',
          data: expSuite.E2_Yield_Prediction_With_Area?.Random_Forest,
          status: 'Redundant Area Check',
          variant: 'neutral' as const,
        },
        {
          name: 'E3 (WeatherClient Context)',
          data: expSuite.E3_Weather_Integrated?.Random_Forest,
          status: 'Geocoded Climate',
          variant: 'info' as const,
        },
        {
          name: 'E4 (Temporal GDD & Stress)',
          data: expSuite.E4_Temporal_Features?.Random_Forest,
          status: 'Agronomic Features',
          variant: 'info' as const,
        },
        {
          name: 'E5 (Lag History, Leakage-Free)',
          data: expSuite.E5_Lag_History?.Random_Forest,
          status: 'Primary Temporal Model',
          variant: 'ok' as const,
        },
      ].filter((r) => r.data)
    : [];

  const e6 = expSuite?.E6_Conformal_Calibration;
  const e7 = expSuite?.E7_Risk_Aware_Ranking;
  const spatialCv = expSuite?.E5_Spatial_CV_Random_Forest;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Production Model Registry Summary */}
      <div className="grid-2-col">
        <section className="surface-card">
          <div className="card-header" style={{ marginBottom: 10 }}>
            <h3 className="card-title">
              <Cpu size={16} strokeWidth={1.75} color="var(--brand-primary)" />
              <span>{modelRegistry.crop_classifier.name}</span>
            </h3>
            <Badge variant="brand">v{modelRegistry.crop_classifier.version}</Badge>
          </div>
          <div className="grid-3-col" style={{ gap: 10 }}>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Accuracy</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800 }}>
                {(modelRegistry.crop_classifier.benchmark_accuracy * 100).toFixed(2)}%
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Macro F1</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800 }}>
                {modelRegistry.crop_classifier.macro_f1.toFixed(4)}
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">XGB ECE</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800 }}>
                {modelRegistry.crop_classifier.ece.toFixed(4)}
              </div>
            </div>
          </div>
        </section>

        <section className="surface-card">
          <div className="card-header" style={{ marginBottom: 10 }}>
            <h3 className="card-title">
              <Database size={16} strokeWidth={1.75} color="var(--brand-accent)" />
              <span>{modelRegistry.yield_regressor.name}</span>
            </h3>
            <Badge variant="info">v{modelRegistry.yield_regressor.version}</Badge>
          </div>
          <div className="grid-3-col" style={{ gap: 10 }}>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Empirical PICP</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800, color: 'var(--status-ok)' }}>
                {modelRegistry.yield_regressor.empirical_picp}
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Nominal Target</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800 }}>
                {modelRegistry.yield_regressor.nominal_coverage}
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">MPIW</span>
              <div className="mono-num" style={{ fontSize: 17, fontWeight: 800 }}>
                {modelRegistry.yield_regressor.mpiw_t_ha} t/ha
              </div>
            </div>
          </div>
        </section>
      </div>

      {/* E2-E5 Ablation Progression */}
      <section className="surface-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <BarChart3 size={16} strokeWidth={1.75} color="var(--brand-primary)" />
              <span>Live Empirical Benchmarks (E2&ndash;E5 Yield Ablation Suite)</span>
            </h3>
            <p className="card-subtitle">
              Loaded directly from <code>results_e1_e7.json</code>
              {splitMeta
                ? ` • Train ${splitMeta.train_years[0]}–${splitMeta.train_years[1]} (${splitMeta.train.toLocaleString()} rows) | Calib ${splitMeta.calib_years[0]}–${splitMeta.calib_years[1]} (${splitMeta.calibration.toLocaleString()}) | Test ${splitMeta.test_years[0]}–${splitMeta.test_years[1]} (${splitMeta.test.toLocaleString()})`
                : ''}
            </p>
          </div>
        </div>

        {ablationRows.length > 0 && (
          <div className="data-table-wrap" style={{ marginBottom: 14 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Experiment Stage</th>
                  <th>MAE (t/ha)</th>
                  <th>RMSE (t/ha)</th>
                  <th>R&sup2; Score</th>
                  <th>RMSE/MAE</th>
                  <th>Audit Status</th>
                </tr>
              </thead>
              <tbody>
                {ablationRows.map((row) => (
                  <tr key={row.name}>
                    <td style={{ fontWeight: 600 }}>{row.name}</td>
                    <td className="mono-num">{Number(row.data.mae).toFixed(4)}</td>
                    <td className="mono-num">{Number(row.data.rmse).toFixed(4)}</td>
                    <td className="mono-num" style={{ fontWeight: 700 }}>
                      {Number(row.data.r2).toFixed(4)}
                    </td>
                    <td className="mono-num">{Number(row.data.rmse_mae_ratio).toFixed(2)}</td>
                    <td>
                      <Badge variant={row.variant}>{row.status}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {spatialCv && (
          <div className="surface-card-muted" style={{ display: 'flex', flexWrap: 'wrap', gap: 14, fontSize: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700 }}>
              <CheckCircle2 size={15} strokeWidth={1.75} color="var(--status-ok)" />
              <span>E5 GroupKFold Spatial CV (RF):</span>
            </div>
            <span className="mono-num">
              MAE = {spatialCv.mae_mean.toFixed(4)} &plusmn; {spatialCv.mae_std.toFixed(4)} t/ha
            </span>
            <span className="mono-num">RMSE = {spatialCv.rmse_mean.toFixed(4)} t/ha</span>
            <span className="mono-num">R&sup2; = {spatialCv.r2_mean.toFixed(4)}</span>
          </div>
        )}
      </section>

      {/* E6 Conformal Calibration & Subgroup Audit */}
      {e6 && (
        <section className="surface-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h3 className="card-title">
                E6 Holdout Conformal Calibration Verification (2013&ndash;2014)
              </h3>
              <p className="card-subtitle">
                Inductive CQR holdout empirical coverage, sharpness, and subgroup fairness audit.
              </p>
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
              gap: 10,
            }}
          >
            <div className="surface-card-muted">
              <span className="crop-metric-k">Empirical PICP</span>
              <div className="mono-num" style={{ fontSize: 16, fontWeight: 800, color: 'var(--status-ok)' }}>
                {(e6.empirical_picp * 100).toFixed(2)}%
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Nominal Coverage</span>
              <div className="mono-num" style={{ fontSize: 16, fontWeight: 800 }}>
                {(e6.nominal_coverage * 100).toFixed(0)}%
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Mean Width (MPIW)</span>
              <div className="mono-num" style={{ fontSize: 16, fontWeight: 800 }}>
                {e6.mpiw.toFixed(2)} t/ha
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Winkler Score</span>
              <div className="mono-num" style={{ fontSize: 16, fontWeight: 800 }}>
                {e6.winkler_score.toFixed(2)}
              </div>
            </div>
            <div className="surface-card-muted">
              <span className="crop-metric-k">Conformal Margin q</span>
              <div className="mono-num" style={{ fontSize: 16, fontWeight: 800 }}>
                {e6.q_margin.toFixed(4)}
              </div>
            </div>
          </div>

          {expSuite?.E6_Subgroup_Coverage && (
            <SubgroupCoverageBars
              coverageData={expSuite.E6_Subgroup_Coverage}
              nominalCoverage={e6.nominal_coverage}
            />
          )}
        </section>
      )}

      {/* E1 Classifier Comparison & E7 Stress Evaluation */}
      <div className="grid-2-col">
        {e1Models.length > 0 && (
          <section className="surface-card">
            <h4 className="card-title" style={{ fontSize: 14, marginBottom: 12 }}>
              E1 Crop Suitability Classifier Benchmarks
            </h4>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Accuracy</th>
                    <th>Macro F1</th>
                    <th>Top-3 Recall</th>
                    <th>ECE</th>
                  </tr>
                </thead>
                <tbody>
                  {e1Models.map(([modelName, m]) => (
                    <tr key={modelName}>
                      <td style={{ fontWeight: 600 }}>{modelName.replace('_', ' ')}</td>
                      <td className="mono-num">{(m.accuracy_mean * 100).toFixed(2)}%</td>
                      <td className="mono-num">{m.macro_f1_mean.toFixed(4)}</td>
                      <td className="mono-num">{(m.top3_recall_mean * 100).toFixed(2)}%</td>
                      <td className="mono-num">{m.ece_mean.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {e7 && (
          <section className="surface-card">
            <h4 className="card-title" style={{ fontSize: 14, marginBottom: 12 }}>
              E7 Risk-Aware Stress Regime Evaluation
            </h4>
            <p style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 12 }}>
              Evaluated across {e7.profiles_evaluated} soil profiles under heat/drought stress (
              <span className="mono-num">
                {e7.stress_regime.temperature}&deg;C, {e7.stress_regime.rainfall} mm,{' '}
                {e7.stress_regime.soil_moisture}% moisture
              </span>
              ).
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div className="surface-card-muted" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontSize: 12.5 }}>Top-Crop Re-Selection Rate</span>
                <strong className="mono-num">
                  {(e7.top_crop_reselection_rate * 100).toFixed(1)}%
                </strong>
              </div>
              <div className="surface-card-muted" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontSize: 12.5 }}>Mean Risk Reduction (When Re-Selected)</span>
                <strong className="mono-num" style={{ color: 'var(--status-ok)' }}>
                  {e7.mean_risk_reduction_when_reselected.toFixed(4)}
                </strong>
              </div>
              <div className="surface-card-muted" style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontSize: 12.5 }}>Mean Conservative Floor Gain</span>
                <strong className="mono-num" style={{ color: 'var(--brand-primary)' }}>
                  +{e7.mean_conservative_floor_gain_t_ha.toFixed(2)} t/ha
                </strong>
              </div>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
