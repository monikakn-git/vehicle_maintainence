import React, { useState, useEffect } from 'react';
import { api } from '../api';
import DashboardPhoto from '../components/DashboardPhoto';
import { useAuth } from '../context/AuthContext';
import MaintenanceAssistant from '../components/MaintenanceAssistant';
import {
  Activity,
  Clock,
  ChevronRight,
  ArrowRight,
  ClipboardCheck,
} from 'lucide-react';

export default function PredictionsView({ onSelectView }) {
  const { user } = useAuth();
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterRisk, setFilterRisk] = useState('');
  const [vehicles, setVehicles] = useState([]);
  const [components, setComponents] = useState([]);
  const [predictionError, setPredictionError] = useState('');
  const [formError, setFormError] = useState('');
  const [modelStatus, setModelStatus] = useState(null);
  const [modelError, setModelError] = useState('');
  const [training, setTraining] = useState(false);
  const [demoResults, setDemoResults] = useState(null);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoError, setDemoError] = useState('');
  const [recordingInspection, setRecordingInspection] = useState(false);
  const [inspectionError, setInspectionError] = useState('');
  const [showInspectionModal, setShowInspectionModal] = useState(false);
  const [inspectionForm, setInspectionForm] = useState({
    vehicle_id: '',
    component_id: '',
    odometer: '',
    inspection_date: new Date().toISOString().split('T')[0],
    condition: '',
    finding: '',
  });

  const [showAssessModal, setShowAssessModal] = useState(false);
  const [selectedVehicleId, setSelectedVehicleId] = useState('');
  const [selectedComponentId, setSelectedComponentId] = useState('');
  const [assessing, setAssessing] = useState(false);
  const [assessmentResult, setAssessmentResult] = useState(null);
  const [assessmentInput, setAssessmentInput] = useState({
    odometer: '',
    last_service_km: '',
    last_service_date: '',
    previous_failures: '',
    average_daily_km: '',
  });

  useEffect(() => {
    loadPredictions();
    loadMeta();
  }, [filterRisk]);

  useEffect(() => {
    loadModelStatus();
  }, []);

  const loadPredictions = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterRisk) params.risk = filterRisk;
      const res = await api.getPredictions(params);
      setPredictions(res.predictions || []);
      setPredictionError('');
    } catch (err) {
      setPredictionError(err.message || 'Could not load saved assessments.');
    } finally {
      setLoading(false);
    }
  };

  const loadModelStatus = async () => {
    try {
      setModelStatus(await api.getPredictionModelStatus());
      setModelError('');
    } catch (err) {
      setModelError(err.message || 'Could not load model status.');
    }
  };

  const handleTrainModel = async (source = 'recorded') => {
    setTraining(true);
    setModelError('');
    try {
      setModelStatus(await api.trainPredictionModel(source));
      await loadPredictions();
    } catch (err) {
      setModelError(err.message || 'Could not train the failure model.');
    } finally {
      setTraining(false);
    }
  };

  const handleRunDemoTest = async () => {
    setDemoLoading(true);
    setDemoError('');
    try {
      setDemoResults(await api.runPredictionDemoTest());
    } catch (err) {
      setDemoResults(null);
      setDemoError(err.message || 'Could not run the demo test set.');
    } finally {
      setDemoLoading(false);
    }
  };

  const loadMeta = async () => {
    try {
      const [vRes, cRes] = await Promise.all([
        api.getVehicles({ per_page: 50 }),
        api.getComponents(),
      ]);
      const vehicleList = vRes.vehicles || vRes.items || [];
      const componentList = cRes.components || cRes.items || [];
      setVehicles(vehicleList);
      setComponents(componentList);
      if (vehicleList.length > 0) {
        setSelectedVehicleId((prev) => prev || String(vehicleList[0].id));
        setInspectionForm((prev) => ({
          ...prev,
          vehicle_id: prev.vehicle_id || String(vehicleList[0].id),
          odometer: prev.odometer || String(vehicleList[0].current_odometer ?? ''),
        }));
        setAssessmentInput((prev) => ({
          ...prev,
          odometer: prev.odometer || String(vehicleList[0].current_odometer || ''),
        }));
      }
      if (componentList.length > 0) {
        setSelectedComponentId((prev) => prev || componentList[0].id);
        setInspectionForm((prev) => ({
          ...prev,
          component_id: prev.component_id || String(componentList[0].id),
        }));
      }
    } catch (err) {
      setFormError(err.message || 'Could not load vehicles and components.');
    }
  };

  useEffect(() => {
    if (vehicles.length > 0 && !selectedVehicleId) {
      setSelectedVehicleId(String(vehicles[0].id));
    }
  }, [vehicles, selectedVehicleId]);

  useEffect(() => {
    if (activeVehicle?.current_odometer != null) {
      setAssessmentInput((prev) => ({
        ...prev,
        odometer: String(activeVehicle.current_odometer),
      }));
    }
  }, [selectedVehicleId]);

  useEffect(() => {
    if (components.length > 0 && !selectedComponentId) {
      setSelectedComponentId(components[0].id);
    }
  }, [components, selectedComponentId]);

  const handleRecordInspection = async (event) => {
    event.preventDefault();
    setInspectionError('');
    setRecordingInspection(true);
    try {
      await api.recordInspectionOutcome({
        ...inspectionForm,
        vehicle_id: Number(inspectionForm.vehicle_id),
        component_id: Number(inspectionForm.component_id),
        odometer: Number(inspectionForm.odometer),
      });
      setModelStatus(await api.getPredictionModelStatus());
      setInspectionForm((prev) => ({ ...prev, condition: '', finding: '' }));
      setShowInspectionModal(false);
    } catch (err) {
      setInspectionError(err.message || 'Could not save the inspection outcome.');
    } finally {
      setRecordingInspection(false);
    }
  };

  const handleRunAssessment = async (event) => {
    event.preventDefault();
    setFormError('');
    if (!selectedVehicleId || !selectedComponentId) {
      setFormError('Choose a vehicle and component before running the assessment.');
      return;
    }

    setAssessing(true);
    try {
      const payload = {
        vehicle_id: Number(selectedVehicleId),
        component_id: Number(selectedComponentId),
        odometer: Number(assessmentInput.odometer),
      };

      if (assessmentInput.previous_failures !== '') {
        payload.previous_failures = Number(assessmentInput.previous_failures);
      }
      if (assessmentInput.last_service_km !== '') {
        payload.last_service_km = Number(assessmentInput.last_service_km);
      }
      if (assessmentInput.last_service_date) {
        payload.last_service_date = assessmentInput.last_service_date;
      }
      if (assessmentInput.average_daily_km !== '') {
        payload.average_daily_km = Number(assessmentInput.average_daily_km);
      }
      const res = await api.inferVehicleRisk(payload);
      setAssessmentResult(res);
      await loadPredictions();
    } catch (err) {
      setFormError(err.message || 'Could not assess the submitted vehicle data.');
    } finally {
      setAssessing(false);
    }
  };

  const activeVehicle = vehicles.find((v) => String(v.id) === String(selectedVehicleId)) || vehicles[0];
  const activeComponent = components.find((c) => String(c.id) === String(selectedComponentId)) || components[0];

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header dashboard-photo-header">
        <DashboardPhoto dashboard="maintenanceAI" />
        <div className="view-title-group">
          <h1>
            <Activity size={26} color="var(--accent)" />
            Maintenance AI
          </h1>
          <p>
            Forecast likely issues and service timing, and ask questions grounded in each vehicle’s history.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button onClick={loadPredictions} className="btn btn-secondary">
            Refresh
          </button>
          {modelStatus?.trained && (
            <button
              onClick={() => {
                setAssessmentResult(null);
                setFormError('');
                setShowAssessModal(true);
              }}
              className="btn btn-primary"
            >
              Run trained model
            </button>
          )}
        </div>
      </div>

      <MaintenanceAssistant vehicles={vehicles} />

      <details className="inspection-tools-panel">
        <summary>
          <span>Inspection model tools</span>
          <span className={`badge ${modelStatus?.trained ? 'badge-emerald' : 'badge-muted'}`}>
            {modelStatus?.trained ? 'Model ready' : 'Optional'}
          </span>
        </summary>
        <div className="inspection-tools-content">
          <p>
            {modelStatus?.trained
              ? `${modelStatus.algorithm} · ${Number(modelStatus.sample_count || 0).toLocaleString()} ${modelStatus.synthetic ? 'sample records' : 'inspections'}`
              : modelStatus
                ? `${Number(modelStatus.sample_count || 0).toLocaleString()} inspections recorded. The forecast above works without model training.`
                : 'Loading model status…'}
          </p>
          {modelError && <p className="login-error" role="alert">{modelError}</p>}
          <div className="inspection-tools-actions">
            {modelStatus?.trained && (
              <button type="button" onClick={handleRunDemoTest} disabled={demoLoading} className="btn btn-secondary btn-sm">
                {demoLoading ? 'Running sample…' : 'Run sample assessment'}
              </button>
            )}
            {['ADMIN', 'SERVICE_MANAGER', 'MECHANIC'].includes(user?.role) && (
              <button
                type="button"
                onClick={() => {
                  setInspectionError('');
                  setShowInspectionModal(true);
                }}
                disabled={!vehicles.length || !components.length}
                className="btn btn-secondary btn-sm"
              >
                <ClipboardCheck size={15} /> Record inspection
              </button>
            )}
            {['ADMIN', 'SERVICE_MANAGER'].includes(user?.role) && (
              <>
                <button type="button" onClick={() => handleTrainModel('synthetic')} disabled={training} className="btn btn-secondary btn-sm">
                  {training ? 'Training…' : 'Train sample model'}
                </button>
                <button type="button" onClick={() => handleTrainModel('recorded')} disabled={training || !modelStatus?.real_training_ready} className="btn btn-secondary btn-sm">
                  {training ? 'Training…' : 'Train with inspections'}
                </button>
              </>
            )}
          </div>
        </div>
      </details>

      {demoError && <p className="login-error" role="alert">{demoError}</p>}
      {demoResults && (
        <section className="glass-panel" style={{ marginBottom: '20px', padding: '18px' }} aria-live="polite">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px', flexWrap: 'wrap', marginBottom: '14px' }}>
            <div>
              <h2 style={{ color: 'var(--text-main)', fontSize: '1rem', marginBottom: '5px' }}>
                Demo test predictions
              </h2>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                {demoResults.results.length} generated test cases · Model {demoResults.model_version}
              </p>
            </div>
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleRunDemoTest} disabled={demoLoading}>
              {demoLoading ? 'Calculating…' : 'Recalculate'}
            </button>
          </div>
          <p style={{ color: 'var(--amber)', fontSize: '0.78rem', marginBottom: '14px' }}>
            Test inputs and labels are for demonstration only. They are not saved to the vehicle database or validated against real outcomes.
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 300px), 1fr))', gap: '12px' }}>
            {demoResults.results.map((result) => {
              const input = result.input_data;
              return (
                <article key={result.sample_id} style={{ background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '14px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '10px', alignItems: 'center', marginBottom: '8px' }}>
                    <strong style={{ color: 'var(--text-main)' }}>
                      {result.simulated_vehicle} · Case {result.sample_id}
                    </strong>
                    <span className={`badge ${result.risk_category === 'CRITICAL' ? 'badge-crimson' : result.risk_category === 'HIGH' ? 'badge-amber' : result.risk_category === 'LOW' ? 'badge-success' : 'badge-cyan'}`}>
                      {result.risk_category}
                    </span>
                  </div>
                  <div style={{ color: 'var(--text-main)', fontSize: '1.1rem', fontWeight: 700, marginBottom: '8px' }}>
                    {result.risk_score.toFixed(1)}% repair-needed estimate
                  </div>
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.78rem', lineHeight: 1.6 }}>
                    Odometer: {Number(input.odometer_km).toLocaleString()} km · Previous failures: {input.previous_failures}<br />
                    Since replacement: {Number(input.km_since_last_replacement).toLocaleString()} km / {Number(input.days_since_last_replacement).toLocaleString()} days<br />
                    Target: {result.simulated_target === 'REPAIR_NEEDED' ? 'Repair needed' : 'Acceptable'}
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      )}

      {/* Filter Tabs */}
      {(predictions.length > 0 || filterRisk) && <div style={{ display: 'flex', gap: '8px', marginBottom: '22px', flexWrap: 'wrap' }}>
        {[
          { label: 'All Predictions', val: '' },
          { label: 'Critical Risk', val: 'CRITICAL', color: 'var(--crimson)' },
          { label: 'High Risk', val: 'HIGH', color: 'var(--amber)' },
          { label: 'Moderate Risk', val: 'MODERATE', color: 'var(--accent)' },
          { label: 'Low Risk', val: 'LOW', color: 'var(--green)' },
        ].map((tab) => (
          <button
            key={tab.label}
            onClick={() => setFilterRisk(tab.val)}
            style={{
              padding: '8px 16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid',
              borderColor: filterRisk === tab.val ? (tab.color || 'var(--accent)') : 'var(--border-subtle)',
              background: filterRisk === tab.val ? 'var(--accent-soft)' : 'var(--bg-surface-elevated)',
              color: filterRisk === tab.val ? (tab.color || 'var(--text-main)') : 'var(--text-muted)',
              fontSize: '0.825rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.15s ease',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>}

      {/* Prediction Cards Grid */}
      {predictionError && <p className="login-error" role="alert">{predictionError}</p>}
      {loading ? (
        <p className="empty-state">Loading assessments…</p>
      ) : predictions.length === 0 ? (
        <div className="glass-panel empty-state">
          <h2>{filterRisk ? 'No matching assessments' : 'No assessments yet'}</h2>
          <p>{filterRisk ? 'Choose another risk level to see more results.' : 'Completed vehicle assessments will appear here.'}</p>
        </div>
      ) : (
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 360px), 1fr))', gap: '22px' }}>
        {predictions.map((p) => {
          const isCritical = p.risk_category === 'CRITICAL';
          const isHigh = p.risk_category === 'HIGH';
          const isMod = p.risk_category === 'MODERATE';

          const badgeClass = isCritical ? 'badge-crimson' : isHigh ? 'badge-amber' : isMod ? 'badge-cyan' : 'badge-emerald';
          const riskColor = isCritical ? 'var(--crimson)' : isHigh ? 'var(--amber)' : isMod ? 'var(--cyan)' : 'var(--emerald)';

          return (
            <div
              key={p.id}
              className="glass-panel"
              style={{
                padding: '24px',
                borderRadius: 'var(--radius-lg)',
                borderLeft: `4px solid ${riskColor}`,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                {/* Header row */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '14px' }}>
                  <div>
                    <span className={`badge ${badgeClass}`} style={{ marginBottom: '8px' }}>
                      {p.risk_score != null ? `${Math.round(p.risk_score)} / 100` : p.risk_category} · {p.risk_category}
                    </span>
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-main)', marginTop: '2px' }}>
                      {p.component_name || 'Component'}
                    </h3>
                    <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                      Vehicle: <span style={{ color: 'var(--text-main)', fontWeight: 600 }}>{p.vehicle_reg}</span> ({p.vehicle_name})
                    </div>
                  </div>

                  <div style={{
                    width: '56px',
                    height: '56px',
                    borderRadius: '50%',
                    background: 'var(--bg-surface-elevated)',
                    border: `2px solid ${riskColor}`,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}>
                    <span style={{ fontSize: '1.05rem', fontWeight: 800, color: riskColor, lineHeight: 1 }}>
                      {Math.round(p.risk_score || 0)}
                    </span>
                    <span style={{ fontSize: '0.55rem', color: 'var(--text-dim)', fontWeight: 700 }}>SCORE</span>
                  </div>
                </div>

                {/* Contributing Telemetry Factors */}
                {p.contributing_factors && (
                  <div style={{
                    background: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 'var(--radius-md)',
                    padding: '12px',
                    margin: '14px 0',
                  }}>
                    <div style={{ fontSize: '0.725rem', fontWeight: 700, color: 'var(--text-dim)', textTransform: 'uppercase', marginBottom: '6px' }}>
                      Factors
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                      {typeof p.contributing_factors === 'object' ? (
                        Object.entries(p.contributing_factors).map(([k, v]) => (
                          <span
                            key={k}
                            className="font-mono"
                            style={{
                              background: 'var(--bg-surface)',
                              border: '1px solid var(--border-subtle)',
                              padding: '3px 8px',
                              borderRadius: '4px',
                              fontSize: '0.75rem',
                              color: 'var(--text-main)',
                            }}
                          >
                            <strong style={{ color: 'var(--accent)' }}>{k.replace(/_/g, ' ')}:</strong> {String(v)}
                          </span>
                        ))
                      ) : (
                        <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{String(p.contributing_factors)}</span>
                      )}
                    </div>
                  </div>
                )}

                {/* Recommended Service Action */}
                <div style={{ marginBottom: '16px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-dim)', textTransform: 'uppercase' }}>
                    Recommended Action
                  </div>
                  <p style={{ fontSize: '0.875rem', color: 'var(--text-main)', marginTop: '4px', lineHeight: 1.4 }}>
                    {p.recommended_action || 'Inspect component during next routine fleet maintenance schedule.'}
                  </p>
                </div>
              </div>

              {/* Service Window & CTA */}
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                paddingTop: '14px',
                borderTop: '1px solid var(--border-subtle)',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', color: 'var(--text-dim)' }}>
                  <Clock size={14} color="var(--accent)" />
                  <span>Window: <strong style={{ color: 'var(--text-main)' }}>{p.suggested_service_window || 'Not specified'}</strong></span>
                </div>

                <button
                  onClick={() => onSelectView('maintenance')}
                  className="btn btn-secondary btn-sm"
                  style={{ fontSize: '0.75rem', padding: '5px 12px' }}
                >
                  Open maintenance <ChevronRight size={13} />
                </button>
              </div>
            </div>
          );
        })}
      </div>
      )}

      {/* Assessment form */}
      {showAssessModal && (
        <div className="modal-overlay" onClick={() => setShowAssessModal(false)}>
          <div
            className="modal-content"
            onClick={(e) => e.stopPropagation()}
            style={{ width: 'min(100%, 680px)', padding: 0, overflow: 'hidden' }}
          >
            {/* Modal Header */}
            <div className="modal-header" style={{ padding: '20px 24px', background: 'var(--bg-surface-elevated)' }}>
                <div className="modal-title">
                  <div style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--text-main)', lineHeight: 1.2 }}>
                    Assess maintenance risk
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-dim)', marginTop: '4px' }}>
                    Enter the latest vehicle and service information.
                  </div>
              </div>
              <button
                onClick={() => setShowAssessModal(false)}
                  aria-label="Close assessment"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-dim)',
                  cursor: 'pointer',
                  fontSize: '1.25rem',
                  lineHeight: 1,
                  padding: '4px 8px',
                }}
              >
                ✕
              </button>
            </div>

            {/* Modal Body */}
            <form onSubmit={handleRunAssessment} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
              {/* Target Vehicle Select */}
              <div>
                <label style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', display: 'block', marginBottom: '6px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  Target Fleet Vehicle
                </label>
                <select
                  value={selectedVehicleId}
                  onChange={(e) => setSelectedVehicleId(e.target.value)}
                  className="select-field"
                  style={{ width: '100%', padding: '10px 14px', background: 'var(--bg-input)', color: 'var(--text-main)', border: '1px solid var(--border-medium)', borderRadius: 'var(--radius-sm)' }}
                >
                  {vehicles.length === 0 ? (
                    <option value="" disabled>Loading vehicles...</option>
                  ) : (
                    vehicles.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.registration_number} — {v.make} {v.model} ({v.current_odometer?.toLocaleString()} km)
                      </option>
                    ))
                  )}
                </select>

                {activeVehicle && (
                  <div style={{
                    marginTop: '8px',
                    padding: '8px 12px',
                    background: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 'var(--radius-sm)',
                    fontSize: '0.775rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    color: 'var(--text-dim)',
                  }}>
                    <span>{activeVehicle.make} {activeVehicle.model}</span>
                    <span>Reg: <strong className="font-mono" style={{ color: 'var(--text-main)' }}>{activeVehicle.registration_number}</strong></span>
                    <span>Saved odometer: <strong className="font-mono" style={{ color: 'var(--text-main)' }}>{Number(activeVehicle.current_odometer || 0).toLocaleString()} km</strong></span>
                  </div>
                )}
              </div>

              {/* Subsystem Component Select */}
              <div>
                <label style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', display: 'block', marginBottom: '6px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  Subsystem Component
                </label>
                <select
                  value={selectedComponentId}
                  onChange={(e) => setSelectedComponentId(e.target.value)}
                  className="select-field"
                  style={{ width: '100%', padding: '10px 14px', background: 'var(--bg-input)', color: 'var(--text-main)', border: '1px solid var(--border-medium)', borderRadius: 'var(--radius-sm)' }}
                >
                  {components.length === 0 ? (
                    <option value="" disabled>Loading subsystem components...</option>
                  ) : (
                    components.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.category}) — Criticality: {c.criticality}
                      </option>
                    ))
                  )}
                </select>

                {activeComponent && (
                  <div style={{
                    marginTop: '8px',
                    padding: '8px 12px',
                    background: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 'var(--radius-sm)',
                    fontSize: '0.775rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    color: 'var(--text-dim)',
                  }}>
                    <span>Category: <strong style={{ color: 'var(--text-main)' }}>{activeComponent.category}</strong></span>
                    <span>Criticality: <strong style={{ color: activeComponent.criticality === 'CRITICAL' ? 'var(--crimson)' : 'var(--amber)' }}>{activeComponent.criticality}</strong></span>
                    <span>Service interval: <strong className="font-mono" style={{ color: 'var(--text-main)' }}>{activeComponent.service_interval_km ? `${Number(activeComponent.service_interval_km).toLocaleString()} km` : 'Not set'}</strong></span>
                  </div>
                )}
              </div>

              <div className="assessment-input-grid">
                <label>
                  Current odometer (km)
                  <input
                    className="input-field"
                    type="number"
                    min="0"
                    step="1"
                    required
                    value={assessmentInput.odometer}
                    onChange={(event) => setAssessmentInput({ ...assessmentInput, odometer: event.target.value })}
                  />
                </label>
                <label>
                  Odometer at last service (km)
                  <input
                    className="input-field"
                    type="number"
                    min="0"
                    step="1"
                    value={assessmentInput.last_service_km}
                    onChange={(event) => setAssessmentInput({ ...assessmentInput, last_service_km: event.target.value })}
                  />
                </label>
                <label>
                  Last service date
                  <input
                    className="input-field"
                    type="date"
                    value={assessmentInput.last_service_date}
                    onChange={(event) => setAssessmentInput({ ...assessmentInput, last_service_date: event.target.value })}
                  />
                </label>
                <label>
                  Previous component failures
                  <input
                    className="input-field"
                    type="number"
                    min="0"
                    max="100"
                    step="1"
                    value={assessmentInput.previous_failures}
                    onChange={(event) => setAssessmentInput({ ...assessmentInput, previous_failures: event.target.value })}
                  />
                </label>
                <label>
                  Average distance per day (km)
                  <input
                    className="input-field"
                    type="number"
                    min="0"
                    max="5000"
                    step="0.1"
                    value={assessmentInput.average_daily_km}
                    onChange={(event) => setAssessmentInput({ ...assessmentInput, average_daily_km: event.target.value })}
                  />
                </label>
              </div>

              <div style={{
                background: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                padding: '12px 14px',
                borderRadius: 'var(--radius-md)',
              }}>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  The model estimates the chance of a repair-needed inspection from recorded history and the values entered here. It is not a guaranteed future-breakdown prediction.
                </p>
              </div>

              {/* Calculated Diagnostic Result Card */}
              {assessmentResult && (
                <div style={{
                  background: 'var(--bg-surface-elevated)',
                  border: `1px solid ${assessmentResult.risk_category === 'CRITICAL' ? 'var(--crimson)' : assessmentResult.risk_category === 'HIGH' ? 'var(--amber)' : 'var(--accent)'}`,
                  padding: '16px',
                  borderRadius: 'var(--radius-md)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px',
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-dim)', textTransform: 'uppercase' }}>
                        Assessment result
                      </div>
                      <div style={{ fontSize: '1.05rem', fontWeight: 750, color: 'var(--text-main)' }}>
                        {assessmentResult.component_name} · {assessmentResult.vehicle_reg}
                      </div>
                    </div>
                    <span className={`badge ${assessmentResult.risk_category === 'CRITICAL' ? 'badge-crimson' : assessmentResult.risk_category === 'HIGH' ? 'badge-amber' : assessmentResult.risk_category === 'LOW' ? 'badge-success' : 'badge-cyan'}`} style={{ fontSize: '0.85rem', padding: '4px 10px' }}>
                      {(assessmentResult.repair_needed_probability * 100).toFixed(1)}% repair-needed estimate · {assessmentResult.risk_category}
                    </span>
                  </div>

                  <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    Assessment saved to the database · Model {assessmentResult.model_version}
                  </p>

                  <div>
                    <strong style={{ color: 'var(--text-main)' }}>Assessment factors</strong>
                    <ul style={{ margin: '6px 0 0 18px', color: 'var(--text-muted)', fontSize: '0.825rem' }}>
                      {(assessmentResult.contributing_factors || []).map((factor) => <li key={factor}>{factor}</li>)}
                    </ul>
                  </div>

                  {assessmentResult.recommended_action && (
                    <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                      <strong style={{ color: 'var(--text-main)' }}>Recommended action:</strong> {assessmentResult.recommended_action}
                    </div>
                  )}

                  <p style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                    {assessmentResult.score_note}
                    {!assessmentResult.data_sufficient && ' More service or inspection history is needed for a stronger assessment.'}
                  </p>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', paddingTop: '8px', borderTop: '1px solid var(--border-subtle)' }}>
                    <button
                      type="button"
                      onClick={() => {
                        setShowAssessModal(false);
                        onSelectView('maintenance');
                      }}
                      className="btn btn-secondary btn-sm"
                      style={{ fontSize: '0.775rem' }}
                    >
                      Open maintenance planner <ArrowRight size={13} />
                    </button>
                  </div>
                </div>
              )}

              {formError && <p className="login-error" role="alert">{formError}</p>}

              {/* Action Buttons */}
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '6px' }}>
                <button
                  type="button"
                  onClick={() => setShowAssessModal(false)}
                  className="btn btn-secondary"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={assessing || !modelStatus?.trained || !selectedVehicleId || !selectedComponentId || !assessmentInput.odometer || vehicles.length === 0 || components.length === 0}
                  className="btn btn-primary"
                  style={{ minWidth: '150px' }}
                >
                  {assessing ? 'Assessing…' : 'Run prediction'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {showInspectionModal && (
        <div className="modal-overlay" onClick={() => setShowInspectionModal(false)}>
          <div className="modal-content" onClick={(event) => event.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">Record an inspection outcome</div>
              <button type="button" onClick={() => setShowInspectionModal(false)} aria-label="Close inspection form">✕</button>
            </div>
            <form onSubmit={handleRecordInspection} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <label>
                Vehicle
                <select
                  className="select-field"
                  value={inspectionForm.vehicle_id}
                  onChange={(event) => {
                    const vehicle = vehicles.find((item) => String(item.id) === event.target.value);
                    setInspectionForm({
                      ...inspectionForm,
                      vehicle_id: event.target.value,
                      odometer: String(vehicle?.current_odometer ?? ''),
                    });
                  }}
                  required
                >
                  <option value="" disabled>Select a vehicle</option>
                  {vehicles.map((vehicle) => (
                    <option key={vehicle.id} value={vehicle.id}>
                      {vehicle.registration_number} — {vehicle.make} {vehicle.model}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Component
                <select
                  className="select-field"
                  value={inspectionForm.component_id}
                  onChange={(event) => setInspectionForm({ ...inspectionForm, component_id: event.target.value })}
                  required
                >
                  <option value="" disabled>Select a component</option>
                  {components.map((component) => (
                    <option key={component.id} value={component.id}>{component.name}</option>
                  ))}
                </select>
              </label>
              <label>
                Odometer (km)
                <input
                  className="input-field"
                  type="number"
                  min="0"
                  step="1"
                  value={inspectionForm.odometer}
                  onChange={(event) => setInspectionForm({ ...inspectionForm, odometer: event.target.value })}
                  required
                />
              </label>
              <label>
                Inspection date
                <input
                  className="input-field"
                  type="date"
                  value={inspectionForm.inspection_date}
                  onChange={(event) => setInspectionForm({ ...inspectionForm, inspection_date: event.target.value })}
                  required
                />
              </label>
              <label>
                Observed condition
                <select
                  className="select-field"
                  value={inspectionForm.condition}
                  onChange={(event) => setInspectionForm({ ...inspectionForm, condition: event.target.value })}
                  required
                >
                  <option value="" disabled>Select observed condition</option>
                  <option value="GOOD">Good</option>
                  <option value="FAIR">Fair</option>
                  <option value="POOR">Poor</option>
                  <option value="CRITICAL">Critical</option>
                  <option value="REPLACED">Replaced</option>
                </select>
              </label>
              <label>
                Findings (optional)
                <textarea
                  className="input-field"
                  value={inspectionForm.finding}
                  onChange={(event) => setInspectionForm({ ...inspectionForm, finding: event.target.value })}
                  rows="3"
                />
              </label>
              {inspectionError && <p className="login-error" role="alert">{inspectionError}</p>}
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowInspectionModal(false)}>Cancel</button>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={recordingInspection || !inspectionForm.vehicle_id || !inspectionForm.component_id || !inspectionForm.odometer || !inspectionForm.condition}
                >
                  {recordingInspection ? 'Saving…' : 'Save actual outcome'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
