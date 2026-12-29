import { FileText, Pause, Play, RefreshCw, Square, Sparkles } from 'lucide-react';
import { useState } from 'react';
import StatusBadge from '../StatusBadge';

export default function ResearchControls({
  status,
  busy,
  onStartResearch,
  onPause,
  onResume,
  onCancel,
  onAnalyze,
  onGenerateReport,
}) {
  const [mode, setMode] = useState('RESEARCH');
  const [timeframes, setTimeframes] = useState(['15m', '1h', '4h']);
  const [maxExperiments, setMaxExperiments] = useState(30);

  const running = Boolean(status?.running);
  const paused = Boolean(status?.paused);

  const toggleTf = (tf) => {
    setTimeframes((prev) =>
      prev.includes(tf) ? prev.filter((item) => item !== tf) : [...prev, tf]
    );
  };

  const handleStart = () => {
    if (timeframes.length === 0) return;
    onStartResearch({
      mode,
      timeframes,
      max_experiments: Number(maxExperiments) || 30,
      fee_rate: 0.001,
      slippage_bps: 5.0,
      research_capital: 1000.0,
      random_seed: 42,
      skip_duplicates: true,
    });
  };

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">
          <Sparkles size={15} className="text-accent" />
          Research &amp; Control Panel
        </h3>
        <StatusBadge
          label={running ? status?.job_status || 'RUNNING' : 'Manual Trigger Only'}
          tone={running ? (paused ? 'warning' : 'accent') : 'neutral'}
          dot={running}
        />
      </div>
      <div className="card-body">
        <div className="form-row" style={{ marginBottom: 10 }}>
          <label className="form-field">
            <span className="form-label">Agent Run Mode</span>
            <select
              className="select select-sm"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              disabled={running}
            >
              <option value="RESEARCH">RESEARCH (default parameters)</option>
              <option value="OPTIMIZATION">OPTIMIZATION (bounded seeded search)</option>
            </select>
          </label>
          <label className="form-field">
            <span className="form-label">Max Experiments (1–60)</span>
            <input
              type="number"
              className="input input-sm mono"
              min={1}
              max={60}
              value={maxExperiments}
              onChange={(e) => setMaxExperiments(e.target.value)}
              disabled={running}
            />
          </label>
        </div>

        <div className="form-field" style={{ marginBottom: 12 }}>
          <span className="form-label">Completed-Candle Timeframes</span>
          <div className="toolbar">
            {['15m', '1h', '4h'].map((tf) => (
              <button
                key={tf}
                type="button"
                className={`btn btn-sm ${timeframes.includes(tf) ? 'btn-primary' : ''}`}
                onClick={() => toggleTf(tf)}
                disabled={running}
              >
                {tf}
              </button>
            ))}
          </div>
        </div>

        {running && (
          <div style={{ marginBottom: 12 }}>
            <div className="kv-row" style={{ borderBottom: 'none', paddingBottom: 4 }}>
              <span className="text-secondary">{status?.current_step || 'Processing...'}</span>
              <span className="mono text-accent">{Number(status?.progress_pct ?? 0).toFixed(0)}%</span>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${Math.min(100, Math.max(0, Number(status?.progress_pct ?? 0)))}%`,
                  background: paused ? 'var(--warning)' : 'var(--accent)',
                }}
              />
            </div>
          </div>
        )}

        <div className="toolbar">
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={handleStart}
            disabled={busy || running || timeframes.length === 0}
          >
            <Play size={13} />
            Start Research
          </button>

          {running && !paused && (
            <button type="button" className="btn btn-sm" onClick={onPause} disabled={busy}>
              <Pause size={13} />
              Pause
            </button>
          )}
          {running && paused && (
            <button type="button" className="btn btn-sm" onClick={onResume} disabled={busy}>
              <Play size={13} />
              Resume
            </button>
          )}
          {running && (
            <button type="button" className="btn btn-danger btn-sm" onClick={onCancel} disabled={busy}>
              <Square size={13} />
              Stop
            </button>
          )}

          <button type="button" className="btn btn-sm" onClick={onAnalyze} disabled={busy}>
            <RefreshCw size={13} />
            Run Market Analysis
          </button>
          <button type="button" className="btn btn-sm" onClick={onGenerateReport} disabled={busy}>
            <FileText size={13} />
            Generate Report
          </button>
        </div>
        <div className="card-meta" style={{ marginTop: 10 }}>
          Research uses separate virtual capital (1,000 USDT/symbol) with 0.1% fee/side and 5 bps slippage/side.
          Jobs never auto-start on refresh and never place paper or real orders.
        </div>
      </div>
    </div>
  );
}
