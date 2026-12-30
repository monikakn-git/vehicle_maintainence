import React, { useEffect, useState } from 'react';
import { Activity, Bot, CalendarClock, CircleAlert, LoaderCircle, MessageSquareText, Send, Sparkles, Wrench } from 'lucide-react';
import { api } from '../api';

const EMPTY_FORM = {
  odometer: '',
  last_service_km: '',
  last_service_date: '',
  previous_service_notes: '',
  service_interval_km: '',
  service_interval_days: '',
  average_daily_km: '',
  performance: 'NORMAL',
  performance_notes: '',
  reported_problem: '',
};

const SUGGESTED_QUESTIONS = [
  'When is the next service due?',
  'What was done at the last service?',
  'What maintenance is scheduled?',
];

function fieldValue(value) {
  return value === null || value === undefined ? '' : String(value);
}

function StructuredAnswer({ answer }) {
  const urgencyClass = answer.urgency === 'urgent'
    ? 'badge-danger'
    : answer.urgency === 'soon'
      ? 'badge-warning'
      : 'badge-success';

  return (
    <div className="maintenance-ai-structured-answer">
      <p className="maintenance-ai-answer-summary">{answer.summary}</p>
      <div className="maintenance-ai-answer-section">
        <strong>Next steps</strong>
        <ol>
          {answer.steps.map((step, index) => <li key={`${index}-${step}`}>{step}</li>)}
        </ol>
      </div>
      <div className="maintenance-ai-answer-section">
        <strong>Explanation</strong>
        <p>{answer.explanation}</p>
      </div>
      <span className={`badge ${urgencyClass} maintenance-ai-urgency`}>{answer.urgency} priority</span>
      {answer.note && <p className="maintenance-ai-answer-note">{answer.note}</p>}
    </div>
  );
}

export default function MaintenanceAssistant({ vehicles = [] }) {
  const [vehicleId, setVehicleId] = useState('');
  const [mode, setMode] = useState('forecast');
  const [form, setForm] = useState(EMPTY_FORM);
  const [context, setContext] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [forecastError, setForecastError] = useState('');
  const [loadingContext, setLoadingContext] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState(null);
  const [answerError, setAnswerError] = useState('');
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    if (vehicles.length && !vehicles.some((vehicle) => String(vehicle.id) === String(vehicleId))) {
      setVehicleId(String(vehicles[0].id));
    }
  }, [vehicles, vehicleId]);

  useEffect(() => {
    if (!vehicleId) return undefined;
    let current = true;
    setLoadingContext(true);
    api.getMaintenanceAssistantContext(vehicleId)
      .then((data) => {
        if (!current) return;
        setContext(data);
        setForm((previous) => ({
          ...EMPTY_FORM,
          ...previous,
          odometer: previous.odometer || fieldValue(data.current_odometer_km),
          last_service_km: previous.last_service_km || fieldValue(data.latest_service?.odometer_km),
          last_service_date: previous.last_service_date || fieldValue(data.latest_service?.date),
          previous_service_notes: previous.previous_service_notes || fieldValue(
            data.latest_service?.work_performed || data.latest_service?.inspection_findings || data.latest_service?.reported_problem
          ),
          average_daily_km: previous.average_daily_km || fieldValue(data.average_daily_km),
          service_interval_km: previous.service_interval_km || (
            data.latest_service?.next_service_km && data.latest_service?.odometer_km
              ? String(Math.max(0, data.latest_service.next_service_km - data.latest_service.odometer_km))
              : fieldValue(data.service_interval_km)
          ),
          service_interval_days: previous.service_interval_days || fieldValue(data.service_interval_days),
        }));
      })
      .catch((error) => {
        if (!current) return;
        setContext(null);
        setForecastError(error.message || 'Could not load this vehicle’s maintenance history.');
      })
      .finally(() => current && setLoadingContext(false));
    return () => { current = false; };
  }, [vehicleId]);

  const setField = (field, value) => setForm((previous) => ({ ...previous, [field]: value }));

  const runForecast = async (event) => {
    event.preventDefault();
    setAnalyzing(true);
    setForecastError('');
    setForecast(null);
    try {
      const payload = {
        vehicle_id: Number(vehicleId),
        performance: form.performance,
        performance_notes: form.performance_notes,
        reported_problem: form.reported_problem,
      };
      ['odometer', 'last_service_km', 'service_interval_km', 'service_interval_days', 'average_daily_km'].forEach((key) => {
        if (form[key] !== '') payload[key] = Number(form[key]);
      });
      if (form.last_service_date) payload.last_service_date = form.last_service_date;
      if (form.previous_service_notes.trim()) payload.previous_service_notes = form.previous_service_notes.trim();
      const result = await api.analyzeVehicleMaintenance(payload);
      setForecast(result);
    } catch (error) {
      setForecastError(error.message || 'The maintenance forecast could not be completed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const askQuestion = async (event) => {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    setAnswerError('');
    try {
      setAnswer(await api.askMaintenanceAssistant({ vehicle_id: Number(vehicleId), question: question.trim() }));
    } catch (error) {
      setAnswerError(error.message || 'The maintenance assistant could not answer.');
    } finally {
      setAsking(false);
    }
  };

  const updateVehicle = (value) => {
    setVehicleId(value);
    setContext(null);
    setForecast(null);
    setAnswer(null);
    setForm(EMPTY_FORM);
  };

  const primary = forecast?.predicted_problems?.[0];

  return (
    <section className="maintenance-ai glass-panel" aria-labelledby="maintenance-ai-title">
      <div className="maintenance-ai-heading">
        <div className="maintenance-ai-heading-icon"><Sparkles size={19} /></div>
        <div>
          <div className="maintenance-ai-eyebrow">VEHICLE HEALTH FORECAST</div>
          <h2 id="maintenance-ai-title">Predict issues and plan service</h2>
          <p>Uses saved service history and the symptoms you enter.</p>
        </div>
        <span className="maintenance-ai-local"><span />{mode === 'ask' ? 'OpenRouter AI · external provider' : 'Local screening · OpenRouter guidance when configured'}</span>
      </div>

      <div className="maintenance-ai-toolbar">
        <label className="maintenance-ai-vehicle">
          <span>Vehicle</span>
          <select className="select-field" value={vehicleId} onChange={(event) => updateVehicle(event.target.value)} disabled={!vehicles.length}>
            {vehicles.length === 0 && <option value="">No vehicles available</option>}
            {vehicles.map((vehicle) => (
              <option key={vehicle.id} value={vehicle.id}>
                {vehicle.registration_number} · {vehicle.make} {vehicle.model}
              </option>
            ))}
          </select>
        </label>
        {loadingContext && <span className="maintenance-ai-loading"><LoaderCircle size={15} className="spin" /> Loading vehicle history</span>}
      </div>

      <div className="maintenance-ai-tabs" role="tablist" aria-label="Maintenance assistant mode">
        <button type="button" role="tab" aria-selected={mode === 'forecast'} className={mode === 'forecast' ? 'is-active' : ''} onClick={() => setMode('forecast')}>
          <Activity size={15} /> Health forecast
        </button>
        <button type="button" role="tab" aria-selected={mode === 'ask'} className={mode === 'ask' ? 'is-active' : ''} onClick={() => setMode('ask')}>
          <MessageSquareText size={15} /> Ask maintenance AI
        </button>
      </div>

      {mode === 'forecast' ? (
        <div className="maintenance-ai-body">
          <form className="maintenance-ai-form" onSubmit={runForecast}>
            <div className="maintenance-ai-form-grid">
              <label>
                Current odometer (km)
                <input className="input-field" type="number" min="0" step="1" required value={form.odometer} onChange={(event) => setField('odometer', event.target.value)} />
              </label>
              <label>
                Current performance
                <select className="select-field" value={form.performance} onChange={(event) => setField('performance', event.target.value)}>
                  <option value="NORMAL">Normal</option>
                  <option value="GOOD">Good</option>
                  <option value="FAIR">Slight decline</option>
                  <option value="DECLINING">Declining</option>
                  <option value="POOR">Poor</option>
                </select>
              </label>
            </div>

            <label>
              What problem are you noticing?
              <textarea className="input-field maintenance-ai-textarea" rows="3" required value={form.reported_problem} onChange={(event) => setField('reported_problem', event.target.value)} placeholder="For example, brakes squeal when slowing down" />
            </label>
            <label>
              Other changes (optional)
              <textarea className="input-field maintenance-ai-textarea" rows="2" value={form.performance_notes} onChange={(event) => setField('performance_notes', event.target.value)} placeholder="Power loss, vibration, warning lights, or fuel use" />
            </label>

            <details className="maintenance-ai-history-details">
              <summary>Service history & intervals <span>Optional</span></summary>
              <div className="maintenance-ai-history-content">
                {context?.latest_service && (
                  <div className="maintenance-ai-history-note">
                    <Wrench size={15} />
                    <span><strong>Latest service:</strong> {context.latest_service.service_type.toLowerCase()} · {context.latest_service.date} · {Number(context.latest_service.odometer_km).toLocaleString()} km{context.latest_service.work_performed ? ` · ${context.latest_service.work_performed}` : ''}</span>
                  </div>
                )}
                <div className="maintenance-ai-form-grid">
                  <label>
                    Last service odometer (km)
                    <input className="input-field" type="number" min="0" step="1" placeholder="From service history" value={form.last_service_km} onChange={(event) => setField('last_service_km', event.target.value)} />
                  </label>
                  <label>
                    Last service date
                    <input className="input-field" type="date" value={form.last_service_date} onChange={(event) => setField('last_service_date', event.target.value)} />
                  </label>
                  <label>
                    Service interval (km)
                    <input className="input-field" type="number" min="0" step="1" placeholder="Workshop guidance" value={form.service_interval_km} onChange={(event) => setField('service_interval_km', event.target.value)} />
                  </label>
                  <label>
                    Service interval (days)
                    <input className="input-field" type="number" min="0" max="3650" step="1" placeholder="Workshop guidance" value={form.service_interval_days} onChange={(event) => setField('service_interval_days', event.target.value)} />
                  </label>
                  <label>
                    Average distance per day (km)
                    <input className="input-field" type="number" min="0" max="5000" step="0.1" placeholder="From usage history" value={form.average_daily_km} onChange={(event) => setField('average_daily_km', event.target.value)} />
                  </label>
                </div>
                <label className="maintenance-ai-history-notes">
                  Previous service notes
                  <textarea className="input-field maintenance-ai-textarea" rows="2" value={form.previous_service_notes} onChange={(event) => setField('previous_service_notes', event.target.value)} placeholder="Repairs, parts replaced, or inspection findings" />
                </label>
              </div>
            </details>
            {forecastError && <p className="maintenance-ai-error" role="alert">{forecastError}</p>}
            <button type="submit" className="btn btn-primary" disabled={!vehicleId || analyzing || loadingContext}>
              {analyzing ? <><LoaderCircle size={16} className="spin" /> Reviewing vehicle data…</> : <><Sparkles size={16} /> Forecast likely issues</>}
            </button>
          </form>

          <aside className="maintenance-ai-result" aria-live="polite">
            {forecast ? (
              <>
                <div className="maintenance-ai-result-top">
                  <span className="maintenance-ai-result-label"><Sparkles size={14} /> HEALTH FORECAST</span>
                  <span className="maintenance-ai-method">
                    {forecast.assistant_provider || (forecast.model_used ? 'Hybrid model' : 'History + symptom analysis')}
                  </span>
                </div>
                <h3>{primary?.likely_problem || 'No likely issue identified'}</h3>
                <p className="maintenance-ai-result-sub">{forecast.vehicle_name} · {Number(forecast.current_odometer_km).toLocaleString()} km</p>
                {forecast.assistant_response && (
                  <article className="maintenance-ai-issue">
                    <div className="maintenance-ai-issue-heading"><strong>OpenRouter guidance</strong></div>
                    <StructuredAnswer answer={forecast.assistant_response} />
                  </article>
                )}
                <div className="maintenance-ai-issues">
                  {(forecast.predicted_problems || []).map((issue) => (
                    <article className="maintenance-ai-issue" key={`${issue.component_id}-${issue.likely_problem}`}>
                      <div className="maintenance-ai-issue-heading">
                        <strong>{issue.component_name}</strong>
                        <span className={`badge ${issue.risk_category === 'CRITICAL' ? 'badge-danger' : issue.risk_category === 'HIGH' ? 'badge-warning' : issue.risk_category === 'LOW' ? 'badge-success' : 'badge-info'}`}>
                          {issue.risk_category} · {issue.risk_score}/100
                        </span>
                      </div>
                      <p>{issue.recommended_action}</p>
                      <small>{issue.evidence.join(' · ')}</small>
                    </article>
                  ))}
                </div>
                <div className="maintenance-ai-next-service">
                  <CalendarClock size={18} />
                  <div>
                    <strong>{forecast.next_service?.inspection_window ? `Inspection recommended ${forecast.next_service.inspection_window.toLowerCase()}` : forecast.next_service?.overdue ? 'Service target reached' : 'Next service estimate'}</strong>
                    {forecast.next_service ? (
                      <p>{forecast.next_service.due_date ? `By ${forecast.next_service.due_date}` : 'Date unavailable'}{forecast.next_service.due_odometer_km ? ` · ${Number(forecast.next_service.due_odometer_km).toLocaleString()} km` : ''}{forecast.next_service.km_remaining !== null && forecast.next_service.km_remaining !== undefined ? ` · ${Number(forecast.next_service.km_remaining).toLocaleString()} km remaining` : ''}</p>
                    ) : (
                      <p>Service date cannot be estimated yet. Add the manufacturer or workshop service interval.</p>
                    )}
                    {forecast.next_service?.source && <small>{forecast.next_service.source}</small>}
                  </div>
                </div>
                <p className="maintenance-ai-disclaimer"><CircleAlert size={14} /> {forecast.confidence_note} {forecast.safety_note}</p>
              </>
            ) : (
              <div className="maintenance-ai-empty">
                <div className="maintenance-ai-empty-icon"><Activity size={22} /></div>
                <h3>Your forecast will appear here</h3>
                <p>Describe the problem, then select <strong>Forecast likely issues</strong>.</p>
              </div>
            )}
          </aside>
        </div>
      ) : (
        <div className="maintenance-ai-qa">
          <div className="maintenance-ai-qa-intro">
            <div className="maintenance-ai-bot"><Bot size={20} /></div>
            <div>
              <h3>Ask anything</h3>
              <p>Get general answers or ask about the selected vehicle and its saved history.</p>
            </div>
          </div>
          <form className="maintenance-ai-ask-form" onSubmit={askQuestion}>
            <input className="input-field" value={question} onChange={(event) => setQuestion(event.target.value)} maxLength={500} placeholder="Ask any question…" aria-label="Ask the OpenRouter assistant a question" required />
            <button type="submit" className="btn btn-primary" disabled={!vehicleId || asking || !question.trim()}>
              {asking ? <LoaderCircle size={16} className="spin" /> : <Send size={15} />} <span>{asking ? 'Checking…' : 'Ask'}</span>
            </button>
          </form>
          <div className="maintenance-ai-question-chips">
            {SUGGESTED_QUESTIONS.map((suggestion) => (
              <button key={suggestion} type="button" onClick={() => setQuestion(suggestion)}>{suggestion}</button>
            ))}
          </div>
          {answerError && <p className="maintenance-ai-error" role="alert">{answerError}</p>}
          {answer && (
            <article className="maintenance-ai-answer" aria-live="polite">
              <div className="maintenance-ai-answer-title"><Bot size={17} /> OpenRouter assistant{answer.answer_model ? ` · ${answer.answer_model}` : ''}</div>
              <StructuredAnswer answer={answer.answer} />
              <div className="maintenance-ai-answer-sources">
                <strong>Vehicle context shared</strong>
                {answer.sources.length ? answer.sources.map((source, index) => <span key={`${source.type}-${index}`}>{source.type}{source.date ? ` · ${source.date}` : ''}</span>) : <span>None</span>}
              </div>
            </article>
          )}
          <p className="maintenance-ai-privacy-note"><CircleAlert size={14} /> Your question and selected vehicle context are sent to OpenRouter to generate the answer. Avoid including passwords or sensitive personal information.</p>
        </div>
      )}
    </section>
  );
}
