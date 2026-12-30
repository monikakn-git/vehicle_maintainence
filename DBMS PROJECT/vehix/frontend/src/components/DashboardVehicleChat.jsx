import React, { useEffect, useRef, useState } from 'react';
import { ArrowUp, Bot, CarFront, RotateCcw, Sparkles, UserRound } from 'lucide-react';
import { api } from '../api';

const STARTER_QUESTIONS = [
  'When is the next service due?',
  'What was done at the last service?',
  'Show scheduled maintenance',
];

function getVehicles(response) {
  if (Array.isArray(response)) return response;
  return response?.vehicles || response?.items || response?.data || [];
}

function formatAnswer(answer) {
  if (typeof answer === 'string') return answer;
  if (!answer || typeof answer !== 'object') return 'I could not find an answer in the available vehicle records.';
  return [
    answer.summary,
    ...(Array.isArray(answer.steps) ? answer.steps : []),
    answer.explanation,
    answer.note,
  ].filter((part) => typeof part === 'string' && part.trim()).join(' ');
}

function needsServiceTrend(question) {
  return /\b(service history|service records|mileage|odometer|distance|usage trend|service trend|over time)\b/i.test(question);
}

function ServiceHistoryChart({ context }) {
  const readings = (Array.isArray(context?.service_history) ? context.service_history : [])
    .filter((record) => record.odometer_km !== null && record.odometer_km !== '' && Number.isFinite(Number(record.odometer_km)) && typeof record.date === 'string')
    .sort((left, right) => left.date.localeCompare(right.date) || Number(left.odometer_km) - Number(right.odometer_km))
    .slice(-8);
  const distinctReadings = new Set(readings.map((record) => Number(record.odometer_km)));

  if (distinctReadings.size < 2) {
    return (
      <div className="dashboard-chat-visualization-note">
        Not enough distinct recorded odometer readings to chart this vehicle’s service trend.
      </div>
    );
  }

  const width = 560;
  const height = 190;
  const padding = { top: 16, right: 18, bottom: 42, left: 58 };
  const values = readings.map((record) => Number(record.odometer_km));
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const range = maximum - minimum;
  const points = readings.map((record, index) => {
    const x = padding.left + (index / (readings.length - 1)) * (width - padding.left - padding.right);
    const y = padding.top + ((maximum - Number(record.odometer_km)) / range) * (height - padding.top - padding.bottom);
    return { x, y, record };
  });
  const chartPoints = points.map(({ x, y }) => `${x},${y}`).join(' ');
  const formatOdometer = (value) => `${Math.round(value).toLocaleString()} km`;

  return (
    <figure className="dashboard-chat-chart">
      <figcaption>
        <strong>Recorded service odometer trend</strong>
        <span>From saved service records</span>
      </figcaption>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Recorded service odometer readings range from ${formatOdometer(minimum)} to ${formatOdometer(maximum)}.`}
      >
        <line x1={padding.left} y1={padding.top} x2={padding.left} y2={height - padding.bottom} className="dashboard-chat-chart-axis" />
        <line x1={padding.left} y1={height - padding.bottom} x2={width - padding.right} y2={height - padding.bottom} className="dashboard-chat-chart-axis" />
        <text x={padding.left - 7} y={padding.top + 4} textAnchor="end" className="dashboard-chat-chart-label">{formatOdometer(maximum)}</text>
        <text x={padding.left - 7} y={height - padding.bottom} textAnchor="end" className="dashboard-chat-chart-label">{formatOdometer(minimum)}</text>
        <polyline points={chartPoints} className="dashboard-chat-chart-line" />
        {points.map(({ x, y, record }, index) => (
          <g key={`${record.id || record.date}-${index}`}>
            <circle cx={x} cy={y} r="4" className="dashboard-chat-chart-point" />
            {(index === 0 || index === points.length - 1 || points.length <= 5) && (
              <text x={x} y={height - padding.bottom + 18} textAnchor="middle" className="dashboard-chat-chart-label">
                {record.date}
              </text>
            )}
          </g>
        ))}
      </svg>
    </figure>
  );
}

function StructuredAnswer({ answer, sources }) {
  if (!answer || typeof answer !== 'object' || typeof answer.summary !== 'string') return null;

  const steps = Array.isArray(answer.steps)
    ? answer.steps.filter((step) => typeof step === 'string' && step.trim())
    : [];
  const sourceTypes = (Array.isArray(sources) ? sources : [])
    .map((source) => typeof source === 'string' ? source : source?.type)
    .filter(Boolean);
  const isDocumentAnswer = sourceTypes.includes('vehicle documents') || sourceTypes.includes('vehicle registration');
  const urgency = ['routine', 'soon', 'urgent'].includes(answer.urgency) ? answer.urgency : null;

  return (
    <div className="dashboard-chat-structured-answer">
      <div className="dashboard-chat-answer-heading">
        <strong>{answer.summary}</strong>
        {urgency && <span className={`dashboard-chat-urgency ${urgency}`}>{urgency}</span>}
      </div>
      {steps.length > 0 && (
        <section className="dashboard-chat-step-flow" aria-label={isDocumentAnswer ? 'Saved details' : 'Suggested next steps'}>
          <span className="dashboard-chat-visual-title">{isDocumentAnswer ? 'Saved details' : 'Suggested next steps'}</span>
          <ol>
            {steps.map((step, index) => <li key={`${index}-${step}`}>{step}</li>)}
          </ol>
        </section>
      )}
      {answer.explanation && <p className="dashboard-chat-answer-explanation">{answer.explanation}</p>}
      {answer.note && <p className="dashboard-chat-answer-note">{answer.note}</p>}
    </div>
  );
}

export default function DashboardVehicleChat() {
  const [vehicles, setVehicles] = useState([]);
  const [vehicleId, setVehicleId] = useState('');
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState('');
  const [loadingVehicles, setLoadingVehicles] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const endRef = useRef(null);

  useEffect(() => {
    let active = true;
    api.getVehicles({ per_page: 100 }).then((response) => {
      if (!active) return;
      const list = getVehicles(response);
      setVehicles(list);
      if (list.length) setVehicleId(String(list[0].id));
    }).catch((err) => {
      if (active) setError(err.message || 'Could not load vehicles.');
    }).finally(() => active && setLoadingVehicles(false));
    return () => { active = false; };
  }, []);

  useEffect(() => {
    setMessages([]);
    setError('');
    if (!vehicleId) return undefined;
    let active = true;
    setLoadingHistory(true);
    api.getMaintenanceAssistantHistory(Number(vehicleId)).then((response) => {
      if (!active) return;
      const restored = (Array.isArray(response.turns) ? response.turns : []).flatMap((turn) => {
        const messagesForTurn = [{ role: 'user', content: turn.question }];
        if (turn.answer) {
          messagesForTurn.push({
            role: 'assistant',
            content: formatAnswer(turn.answer),
            answer: typeof turn.answer === 'object' ? turn.answer : null,
            sources: Array.isArray(turn.sources) ? turn.sources : [],
          });
        }
        return messagesForTurn;
      });
      setMessages(restored);
    }).catch((err) => {
      if (active) setError(err.message || 'Could not load saved chat history.');
    }).finally(() => {
      if (active) setLoadingHistory(false);
    });
    return () => { active = false; };
  }, [vehicleId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, sending]);

  const selectedVehicle = vehicles.find((vehicle) => String(vehicle.id) === vehicleId);

  const ask = async (value = question) => {
    const cleanQuestion = value.trim();
    if (!cleanQuestion || !vehicleId || sending || loadingHistory) return;
    setQuestion('');
    setError('');
    setMessages((current) => [...current, { role: 'user', content: cleanQuestion }]);
    setSending(true);
    try {
      const result = await api.askMaintenanceAssistant({ vehicle_id: Number(vehicleId), question: cleanQuestion });
      let serviceTrend = null;
      let visualizationError = '';
      if (needsServiceTrend(cleanQuestion)) {
        try {
          serviceTrend = await api.getMaintenanceAssistantContext(Number(vehicleId));
        } catch (visualizationFailure) {
          visualizationError = visualizationFailure.message || 'Service trend visualization is unavailable.';
        }
      }
      setMessages((current) => [...current, {
        role: 'assistant',
        content: formatAnswer(result.answer),
        answer: typeof result.answer === 'object' ? result.answer : null,
        sources: Array.isArray(result.sources) ? result.sources : [],
        serviceTrend,
        visualizationError,
      }]);
    } catch (err) {
      setError(err.message || 'I couldn’t answer that just now. Please try again.');
    } finally {
      setSending(false);
    }
  };

  const resetChat = () => {
    setMessages([]);
    setError('');
  };

  return (
    <section className="dashboard-chat" aria-label="Vehicle assistant">
      <header className="dashboard-chat-header">
        <div className="dashboard-chat-heading">
          <div className="dashboard-chat-mark"><Sparkles size={19} /></div>
          <div>
            <h2>Ask about your vehicles</h2>
            <p>Get clear answers from your service records and maintenance guidance.</p>
          </div>
        </div>
        <div className="dashboard-chat-controls">
          <label className="sr-only" htmlFor="dashboard-chat-vehicle">Choose a vehicle</label>
          <div className="dashboard-chat-vehicle"><CarFront size={16} />
            <select id="dashboard-chat-vehicle" value={vehicleId} onChange={(event) => setVehicleId(event.target.value)} disabled={loadingVehicles || loadingHistory || sending || !vehicles.length}>
              {loadingVehicles && <option value="">Loading vehicles…</option>}
              {!loadingVehicles && !vehicles.length && <option value="">No vehicles available</option>}
              {vehicles.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.registration_number || vehicle.registration || vehicle.license_plate || vehicle.vehicle_reg || `Vehicle ${vehicle.id}`} · {vehicle.make} {vehicle.model}</option>)}
            </select>
          </div>
          <button type="button" className="dashboard-chat-reset" onClick={resetChat} disabled={!messages.length || sending} aria-label="Clear chat view" title="Clear chat view"><RotateCcw size={16} /></button>
        </div>
      </header>

      <div className="dashboard-chat-thread" aria-live="polite">
        {!messages.length && (
          <div className="dashboard-chat-welcome">
            <div className="dashboard-chat-bot-icon"><Bot size={19} /></div>
            <div>
              <strong>{selectedVehicle ? `I’m ready to help with ${selectedVehicle.make || ''} ${selectedVehicle.model || 'this vehicle'}.` : 'I’m ready to help.'}</strong>
              <p>Ask about its service history, mileage, upcoming work, or a maintenance concern.</p>
              {vehicles.length > 0 && <div className="dashboard-chat-suggestions">
                {STARTER_QUESTIONS.map((prompt) => <button type="button" key={prompt} disabled={sending || loadingHistory} onClick={() => ask(prompt)}>{prompt}</button>)}
              </div>}
            </div>
          </div>
        )}
        {messages.map((message, index) => (
          <article className={`dashboard-chat-message ${message.role}`} key={`${message.role}-${index}`}>
            <span className="dashboard-chat-avatar" aria-hidden="true">{message.role === 'assistant' ? <Bot size={16} /> : <UserRound size={16} />}</span>
            <div className="dashboard-chat-bubble">
              {message.role === 'assistant' && message.answer
                ? <StructuredAnswer answer={message.answer} sources={message.sources} />
                : <p>{message.content}</p>}
              {message.role === 'assistant' && message.serviceTrend && <ServiceHistoryChart context={message.serviceTrend} />}
              {message.role === 'assistant' && message.visualizationError && (
                <p className="dashboard-chat-visualization-note" role="status">{message.visualizationError}</p>
              )}
              {message.sources?.length > 0 && <div className="dashboard-chat-sources">Based on {Array.from(new Set(message.sources.map((source) => typeof source === 'string' ? source : source.label || source.type || source.name).filter(Boolean))).slice(0, 3).join(' · ')}</div>}
            </div>
          </article>
        ))}
        {sending && <div className="dashboard-chat-message assistant"><span className="dashboard-chat-avatar"><Bot size={16} /></span><div className="dashboard-chat-bubble dashboard-chat-thinking">Checking vehicle records<span>•••</span></div></div>}
        <div ref={endRef} />
      </div>

      {error && <p className="dashboard-chat-error" role="alert">{error}</p>}
      <form className="dashboard-chat-compose" onSubmit={(event) => { event.preventDefault(); ask(); }}>
        <label className="sr-only" htmlFor="dashboard-chat-question">Ask a vehicle question</label>
        <input id="dashboard-chat-question" value={question} onChange={(event) => setQuestion(event.target.value)} placeholder={vehicles.length ? (loadingHistory ? 'Loading saved chat…' : 'Ask anything about this vehicle…') : 'Add a vehicle to start a chat'} disabled={!vehicles.length || loadingVehicles || loadingHistory || sending} maxLength={500} />
        <button type="submit" disabled={!question.trim() || !vehicleId || loadingHistory || sending} aria-label="Send question"><ArrowUp size={18} /></button>
      </form>
      <div className="dashboard-chat-footnote">Questions and answers are saved for this vehicle and used to understand follow-up questions.</div>
    </section>
  );
}
