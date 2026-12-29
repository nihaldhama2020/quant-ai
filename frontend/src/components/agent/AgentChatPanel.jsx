import { MessageSquare, Send } from 'lucide-react';
import { useState } from 'react';
import StatusBadge from '../StatusBadge';

const QUICK_PROMPTS = [
  'Analyse the current BTC market',
  'Which strategy performed best out of sample?',
  'Why did the baseline strategy lose money?',
  'Show rejected strategies and reasons',
  'Compare EMA and RSI strategies',
  'What should we research next?',
];

export default function AgentChatPanel({ messages, chatMode, sending, onSend }) {
  const [input, setInput] = useState('');

  const submit = (text) => {
    const q = (text ?? input).trim();
    if (q.length < 2 || sending) return;
    setInput('');
    onSend(q);
  };

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">
          <MessageSquare size={15} className="text-accent" />
          QUANT AI Research Assistant
        </h3>
        <StatusBadge
          label={chatMode === 'llm' ? 'LLM Mode' : 'Deterministic Tools'}
          tone="accent"
        />
      </div>
      <div className="card-body agent-section-stack">
        <div className="agent-chip-row">
          {QUICK_PROMPTS.map((p) => (
            <button
              key={p}
              type="button"
              className="agent-chip"
              onClick={() => submit(p)}
              disabled={sending}
            >
              {p}
            </button>
          ))}
        </div>

        <div className="agent-chat-log" aria-label="Agent chat history">
          {messages.length === 0 ? (
            <div className="card-meta">
              Ask a research question above. Answers use predefined read-only SQLite tools only
              (no shell, SQL, or code execution).
            </div>
          ) : (
            messages.map((m) => (
              <div key={m.id || `${m.role}-${m.created_at}`} className={`agent-chat-msg ${m.role}`}>
                <div className="agent-chat-meta">
                  <strong>{m.role === 'user' ? 'You' : 'QUANT AI'}</strong>
                  {m.mode && m.role === 'assistant' && <span>· {m.mode}</span>}
                  {Array.isArray(m.tools_used) && m.tools_used.length > 0 && (
                    <span className="mono">· tools: {m.tools_used.join(', ')}</span>
                  )}
                </div>
                <div>{m.content}</div>
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
          style={{ display: 'flex', gap: 8 }}
        >
          <input
            type="text"
            className="input"
            style={{ flex: 1 }}
            placeholder="Ask about market regimes, baseline PF, rejected strategies..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            maxLength={600}
            disabled={sending}
          />
          <button type="submit" className="btn btn-primary" disabled={sending || input.trim().length < 2}>
            <Send size={14} />
            {sending ? 'Analyzing…' : 'Ask'}
          </button>
        </form>
      </div>
    </div>
  );
}
