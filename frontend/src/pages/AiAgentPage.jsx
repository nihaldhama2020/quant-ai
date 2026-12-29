import { Bot, History, ShieldCheck, Sparkles } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import {
  cancelAgentResearch,
  getAgentAnalysis,
  getAgentChatHistory,
  getAgentHistory,
  getAgentMonitoring,
  getAgentReport,
  getAgentStatus,
  getAgentStrategies,
  pauseAgentResearch,
  resumeAgentResearch,
  sendAgentChat,
  startAgentResearch,
} from '../api/quantApi';
import AgentChatPanel from '../components/agent/AgentChatPanel';
import AgentStatusBar from '../components/agent/AgentStatusBar';
import MonitoringPanel from '../components/agent/MonitoringPanel';
import RegimePanel from '../components/agent/RegimePanel';
import ResearchControls from '../components/agent/ResearchControls';
import StrategyComparisonTable from '../components/agent/StrategyComparisonTable';
import ConfirmDialog from '../components/ConfirmDialog';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import InfoTooltip from '../components/InfoTooltip';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import SimpleDetailsToggle from '../components/SimpleDetailsToggle';
import StatusBadge from '../components/StatusBadge';
import TrendBadge from '../components/TrendBadge';
import { useApp } from '../context/AppContext';
import '../styles/agent.css';
import { formatTimestamp } from '../utils/formatters';
import { getCoinInfo, TERM_GLOSSARY, translateRegime, translateVolatility } from '../utils/plainLanguage';

export default function AiAgentPage() {
  const { isSimpleMode } = useApp();
  const location = useLocation();
  const forceAdvanced = location.pathname === '/ai-agent' && !isSimpleMode;
  const showAdvancedView = !isSimpleMode || (location.pathname === '/ai-agent' && forceAdvanced);

  const [status, setStatus] = useState(null);
  const [strategies, setStrategies] = useState([]);
  const [history, setHistory] = useState([]);
  const [monitoring, setMonitoring] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [analysisTf, setAnalysisTf] = useState('1h');
  const [chatMessages, setChatMessages] = useState([]);
  const [report, setReport] = useState(null);

  const [tfFilter, setTfFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [chatSending, setChatSending] = useState(false);
  const [notice, setNotice] = useState(null);
  const [pendingStartPayload, setPendingStartPayload] = useState(null);

  const loadAll = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    setError(null);
    try {
      const [st, strats, hist, mon, chat] = await Promise.all([
        getAgentStatus(),
        getAgentStrategies({ limit: 150 }),
        getAgentHistory({ limit: 20 }),
        getAgentMonitoring({ persist: false }),
        getAgentChatHistory({ limit: 50 }),
      ]);
      setStatus(st);
      setStrategies(strats?.strategies || []);
      setHistory(hist?.runs || []);
      setMonitoring(mon);
      setChatMessages(chat?.messages || []);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Unable to load AI Research Agent data');
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  const loadAnalysis = useCallback(async (tf) => {
    try {
      const res = await getAgentAnalysis({ timeframe: tf });
      setAnalysis(res);
    } catch (err) {
      setNotice({ type: 'error', text: err?.response?.data?.detail || err?.message || 'Market analysis failed' });
    }
  }, []);

  useEffect(() => {
    loadAll();
    loadAnalysis('1h');
  }, [loadAll, loadAnalysis]);

  useEffect(() => {
    if (!status?.running) return undefined;
    const timer = setInterval(() => {
      loadAll({ silent: true });
    }, 3000);
    return () => clearInterval(timer);
  }, [status?.running, loadAll]);

  const handleConfirmStart = async () => {
    if (!pendingStartPayload) return;
    const payload = pendingStartPayload;
    setPendingStartPayload(null);
    setBusy(true);
    setNotice(null);
    try {
      await startAgentResearch(payload);
      setNotice({ type: 'success', text: `Started ${payload.mode} job (manual trigger).` });
      await loadAll({ silent: true });
    } catch (err) {
      setNotice({ type: 'error', text: err?.response?.data?.detail || err?.message || 'Failed to start research job' });
    } finally {
      setBusy(false);
    }
  };

  const handleJobAction = async (fn, label) => {
    setBusy(true);
    try {
      await fn();
      setNotice({ type: 'info', text: label });
      await loadAll({ silent: true });
    } catch (err) {
      setNotice({ type: 'error', text: err?.response?.data?.detail || err?.message || 'Action failed' });
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateReport = async () => {
    setBusy(true);
    try {
      const rep = await getAgentReport();
      setReport(rep);
      setNotice({ type: 'success', text: 'Generated fresh research report from stored results.' });
    } catch (err) {
      setNotice({ type: 'error', text: err?.response?.data?.detail || err?.message || 'Failed to generate report' });
    } finally {
      setBusy(false);
    }
  };

  const handleSendChat = async (question) => {
    setChatSending(true);
    try {
      const res = await sendAgentChat({ question, session_id: 'default' });
      const nowIso = new Date().toISOString();
      setChatMessages((prev) => [
        ...prev,
        { id: `u-${nowIso}`, role: 'user', content: question, created_at: nowIso },
        res.message || {
          id: `a-${nowIso}`,
          role: 'assistant',
          mode: res.mode,
          tools_used: res.tools_used,
          content: res.reply,
          created_at: nowIso,
        },
      ]);
    } catch (err) {
      setNotice({ type: 'error', text: err?.response?.data?.detail || err?.message || 'Chat request failed' });
    } finally {
      setChatSending(false);
    }
  };

  const filteredStrategies = strategies.filter((s) => {
    if (tfFilter !== 'ALL' && s.timeframe !== tfFilter) return false;
    if (statusFilter !== 'ALL' && s.acceptance_status !== statusFilter) return false;
    return true;
  });

  if (loading) {
    return <LoadingSpinner label="Loading AI Insights…" />;
  }

  if (error) {
    return (
      <ErrorState
        title="AI Insights Unavailable"
        description={error}
        onRetry={() => loadAll()}
      />
    );
  }

  const mem = status?.memory_summary || {};
  const bestStrat = mem.best_strategy;
  const symbolRegimes = analysis?.symbols ? Object.entries(analysis.symbols) : [];

  /* ---------------- SIMPLE MODE: Friendly AI Insights ---------------- */
  if (!showAdvancedView && location.pathname !== '/ai-agent') {
    return (
      <div className="agent-section-stack">
        <PageHeader
          title="AI Insights"
          description="Ask plain-language questions about crypto markets, strategy research, and your simulated portfolio."
          actions={<StatusBadge label="Deterministic · Real Data Only" tone="accent" dot />}
        />

        <div className="agent-separation-bar">
          <ShieldCheck size={15} className="text-accent" />
          <span>
            <strong>Important:</strong> Answers are built from actual stored data and predefined checks — never guaranteed
            price predictions. <em>Historical backtests</em>, <em>current market conditions</em>, and{' '}
            <em>forward paper trades</em> are always clearly separated.
          </span>
        </div>

        {notice && (
          <div className={`alert alert-${notice.type}`} style={{ marginBottom: 0 }}>
            <span>{notice.text}</span>
          </div>
        )}

        <div className="agent-grid-main">
          <AgentChatPanel
            messages={chatMessages}
            chatMode={status?.llm?.chat_mode || 'deterministic'}
            sending={chatSending}
            onSend={handleSendChat}
          />

          <div className="agent-section-stack">
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">
                  <Sparkles size={15} className="text-accent" />
                  Current Market Mood (1h candles)
                </h2>
              </div>
              <div className="card-body">
                {symbolRegimes.length === 0 ? (
                  <EmptyState title="No market snapshot yet" />
                ) : (
                  <div className="kv-list">
                    {symbolRegimes.map(([sym, data]) => {
                      const info = getCoinInfo(sym);
                      const reg = translateRegime(data?.regime?.primary_regime);
                      const vol = translateVolatility(data?.indicators?.atr_pct);
                      return (
                        <div key={sym} className="kv-row">
                          <div>
                            <strong>{info.name}</strong>
                            <div className="card-meta">Volatility: {vol.label}</div>
                          </div>
                          <TrendBadge direction={reg.key} label={reg.label} />
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  Strategy Research Summary
                  <InfoTooltip title={TERM_GLOSSARY.profitFactor.term} text={TERM_GLOSSARY.profitFactor.short} />
                </h2>
              </div>
              <div className="card-body">
                <div className="kv-list">
                  <div className="kv-row">
                    <span className="text-secondary">Historical experiments tested</span>
                    <strong className="mono">{mem.total_experiments_stored ?? 0}</strong>
                  </div>
                  <div className="kv-row">
                    <span className="text-secondary">Fully validated strategies</span>
                    <StatusBadge label={`${mem.validated_count ?? 0} Validated`} tone={(mem.validated_count ?? 0) > 0 ? 'positive' : 'warning'} />
                  </div>
                  <div className="kv-row">
                    <span className="text-secondary">Promising research candidates</span>
                    <strong className="mono">{mem.candidate_count ?? 0}</strong>
                  </div>
                </div>
                <p className="card-meta" style={{ marginTop: 10, marginBottom: 0 }}>
                  {mem.validated_count > 0
                    ? 'At least one strategy passed all out-of-sample safety checks.'
                    : `No strategy has passed all strict out-of-sample safety checks yet.${bestStrat ? ` Closest research candidate: ${bestStrat.strategy_name} (${bestStrat.timeframe}).` : ''}`}
                </p>
              </div>
            </div>
          </div>
        </div>

        <SimpleDetailsToggle label="Technical details (Research controls, Strategy matrix & Paper monitor)">
          <div className="agent-section-stack">
            <AgentStatusBar status={status} />
            <StrategyComparisonTable
              strategies={filteredStrategies}
              tfFilter={tfFilter}
              statusFilter={statusFilter}
              onTfFilterChange={setTfFilter}
              onStatusFilterChange={setStatusFilter}
            />
          </div>
        </SimpleDetailsToggle>
      </div>
    );
  }

  /* ---------------- ADVANCED MODE / AI RESEARCH LAB ---------------- */
  return (
    <div className="agent-section-stack">
      <PageHeader
        title="AI Quant Research Agent"
        description="Deterministic, CPU-first research assistant for regime detection, chronological strategy validation, and forward paper-trading monitoring."
        actions={
          <StatusBadge label="Paper Research Only · Zero Auto-Orders" tone="accent" dot />
        }
      />

      <div className="agent-separation-bar">
        <Bot size={15} className="text-accent" />
        <span>
          <strong>Metric Separation Policy:</strong> (1) Historical In-Sample / Baseline backtests, (2) Untouched Out-of-Sample tests,
          and (3) Forward Paper-Trading results are reported separately and never blended into one number.
        </span>
      </div>

      {notice && (
        <div className={`alert alert-${notice.type}`} style={{ marginBottom: 0 }}>
          <span>{notice.text}</span>
        </div>
      )}

      <AgentStatusBar status={status} />

      <div className="agent-grid-main">
        <ResearchControls
          status={status}
          busy={busy}
          onStartResearch={(payload) => setPendingStartPayload(payload)}
          onPause={() => handleJobAction(pauseAgentResearch, 'Research job paused.')}
          onResume={() => handleJobAction(resumeAgentResearch, 'Research job resumed.')}
          onCancel={() => handleJobAction(cancelAgentResearch, 'Cancellation requested.')}
          onAnalyze={() => loadAnalysis(analysisTf)}
          onGenerateReport={handleGenerateReport}
        />
        <MonitoringPanel monitoring={monitoring} />
      </div>

      <RegimePanel
        analysis={analysis}
        timeframe={analysisTf}
        onTimeframeChange={(tf) => {
          setAnalysisTf(tf);
          loadAnalysis(tf);
        }}
      />

      <StrategyComparisonTable
        strategies={filteredStrategies}
        tfFilter={tfFilter}
        statusFilter={statusFilter}
        onTfFilterChange={setTfFilter}
        onStatusFilterChange={setStatusFilter}
      />

      <div className="agent-grid-main">
        <AgentChatPanel
          messages={chatMessages}
          chatMode={status?.llm?.chat_mode || 'deterministic'}
          sending={chatSending}
          onSend={handleSendChat}
        />

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <History size={15} className="text-accent" />
              Research Run History
            </h3>
            <span className="card-meta">{history.length} run(s)</span>
          </div>
          <div className="card-body">
            {history.length === 0 ? (
              <EmptyState
                title="No research runs stored"
                description="Start a bounded research job to record experiment history and deduplication hashes."
              />
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Run</th>
                      <th>Mode</th>
                      <th>Status</th>
                      <th className="right">Exps</th>
                      <th className="right">Val/Cand</th>
                      <th>Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((r) => (
                      <tr key={r.id}>
                        <td className="mono">{r.id.slice(0, 8)}</td>
                        <td>{r.mode}</td>
                        <td>
                          <StatusBadge
                            label={r.status}
                            tone={
                              r.status === 'COMPLETED'
                                ? 'positive'
                                : r.status === 'FAILED' || r.status === 'CANCELLED'
                                  ? 'negative'
                                  : 'accent'
                            }
                          />
                        </td>
                        <td className="right mono">
                          {r.total_experiments}
                          {r.skipped_duplicates > 0 ? ` (${r.skipped_duplicates} dup)` : ''}
                        </td>
                        <td className="right mono">
                          {r.validated_count}/{r.candidate_count}
                        </td>
                        <td className="card-meta">{formatTimestamp(r.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>

      {report && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Generated Research Report</h3>
            <span className="card-meta">{formatTimestamp(report.generated_at)}</span>
          </div>
          <div className="card-body agent-section-stack">
            <div className="card-meta">{report.data_separation_notice}</div>
            <div>
              <strong>Next Research Suggestions:</strong>
              <ul style={{ margin: '6px 0 0 18px', color: 'var(--text-secondary)' }}>
                {(report.next_research_suggestions || []).map((s, idx) => (
                  <li key={idx}>{s}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingStartPayload)}
        title="Start Bounded Research Job?"
        confirmLabel="Start Research"
        onCancel={() => setPendingStartPayload(null)}
        onConfirm={handleConfirmStart}
        details={
          pendingStartPayload
            ? [
                { label: 'Mode', value: pendingStartPayload.mode },
                { label: 'Timeframes', value: pendingStartPayload.timeframes.join(', ') },
                { label: 'Max Experiments', value: String(pendingStartPayload.max_experiments) },
                { label: 'Costs', value: '0.1% fee/side · 5 bps slippage/side' },
                { label: 'Paper Order Impact', value: 'None (Research Only)' },
              ]
            : []
        }
      >
        This launches a CPU-bounded historical backtest on completed SQLite candles using separate
        research capital. It will never place paper or real orders.
      </ConfirmDialog>
    </div>
  );
}
