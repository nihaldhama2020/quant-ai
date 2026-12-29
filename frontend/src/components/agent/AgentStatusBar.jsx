import { Bot, Cpu, FlaskConical, ShieldCheck, Target } from 'lucide-react';
import StatCard from '../StatCard';
import StatusBadge from '../StatusBadge';

export default function AgentStatusBar({ status }) {
  const mem = status?.memory_summary || {};
  const best = mem.best_strategy;
  const isRunning = Boolean(status?.running);
  const pfValue =
    best?.oos_profit_factor !== null && best?.oos_profit_factor !== undefined
      ? Number(best.oos_profit_factor).toFixed(2)
      : '—';

  const bestTone =
    best?.oos_profit_factor > 1.0
      ? 'positive'
      : best?.oos_profit_factor !== undefined && best?.oos_profit_factor !== null
        ? 'negative'
        : 'neutral';

  return (
    <div className="agent-stats-row">
      <StatCard
        label="Agent Mode"
        value={status?.mode || 'ANALYSIS'}
        icon={Bot}
        sub={
          <StatusBadge
            label={isRunning ? status?.job_status || 'RUNNING' : 'IDLE · SAFE'}
            tone={isRunning ? 'accent' : 'neutral'}
            dot={isRunning}
          />
        }
      />
      <StatCard
        label="Historical Baseline PF"
        value="0.356"
        icon={FlaskConical}
        sub="Preserved 15m CSV · -3,266.74"
        valueClass="text-negative"
      />
      <StatCard
        label="Best Eligible OOS PF"
        value={pfValue}
        icon={Target}
        sub={
          best
            ? `${best.strategy_family} (${best.timeframe}) · ${best.oos_trade_count} trades`
            : 'No >=15-trade OOS runs yet'
        }
        valueClass={bestTone === 'positive' ? 'text-positive' : bestTone === 'negative' ? 'text-negative' : ''}
      />
      <StatCard
        label="Experiments Stored"
        value={String(mem.total_experiments_stored ?? 0)}
        icon={Cpu}
        sub={`Validated: ${mem.validated_count ?? 0} · Cand: ${mem.candidate_count ?? 0} · Rej: ${mem.rejected_count ?? 0}`}
      />
      <StatCard
        label="Execution Safety"
        value="Read-Only"
        icon={ShieldCheck}
        sub={
          <StatusBadge
            label={status?.llm?.chat_mode === 'llm' ? 'LLM Mode' : 'Deterministic'}
            tone="accent"
          />
        }
      />
    </div>
  );
}
