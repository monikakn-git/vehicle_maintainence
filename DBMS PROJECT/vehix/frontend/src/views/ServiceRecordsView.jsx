import React, { useState, useEffect } from 'react';
import { api } from '../api';
import DashboardPhoto from '../components/DashboardPhoto';
import {
  Wrench,
  Search,
  Plus,
  Clock,
  CheckCircle2,
  User,
  MapPin,
  Calendar,
  AlertCircle,
  FileCheck,
  ChevronRight,
  X,
} from 'lucide-react';

const cleanDisplayText = (value, fallback = '') => {
  if (typeof value !== 'string') return fallback;
  const cleaned = value
    .replace(/\[SYNTHETIC(?: DEMO)?\]\s*/gi, '')
    .replace(/\bsynthetic\b/gi, '')
    .replace(/\s+/g, ' ')
    .trim();
  return cleaned || fallback;
};

export default function ServiceRecordsView({ onSelectView }) {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [vehicles, setVehicles] = useState([]);
  const [mechanics, setMechanics] = useState([]);
  const [serviceCenters, setServiceCenters] = useState([]);
  const [createError, setCreateError] = useState('');
  const [creating, setCreating] = useState(false);

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showCompleteModal, setShowCompleteModal] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState(null);

  // Form states
  const [createForm, setCreateForm] = useState({
    vehicle_id: '',
    service_center_id: '',
    mechanic_id: '',
    service_type: 'PREVENTIVE',
    reported_problem: '',
    odometer_reading: 0,
    start_date: new Date().toISOString().slice(0, 10),
  });

  const [completeForm, setCompleteForm] = useState({
    work_performed: '',
    inspection_findings: '',
    labor_cost: 1500,
    parts_cost: 3200,
    other_charges: 200,
  });

  useEffect(() => {
    loadRecords();
    loadMeta();
  }, [statusFilter]);

  const loadRecords = async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      const res = await api.getServiceRecords(params);
      setRecords(res.items || res.service_records || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadMeta = async () => {
    try {
      const [vRes, mRes, scRes] = await Promise.all([
        api.getVehicles({ per_page: 50 }).catch(() => ({ vehicles: [] })),
        api.getMechanics().catch(() => ({ mechanics: [] })),
        api.getServiceCenters().catch(() => ({ service_centers: [] })),
      ]);
      setVehicles(vRes.vehicles || []);
      setMechanics(mRes.mechanics || []);
      setServiceCenters(scRes.service_centers || []);
      if (vRes.vehicles?.length > 0) setCreateForm(f => ({
        ...f,
        vehicle_id: vRes.vehicles[0].id,
        odometer_reading: Number(vRes.vehicles[0].current_odometer) || 0,
      }));
      if (scRes.service_centers?.length > 0) setCreateForm(f => ({ ...f, service_center_id: scRes.service_centers[0].id }));
      if (mRes.mechanics?.length > 0) setCreateForm(f => ({ ...f, mechanic_id: mRes.mechanics[0].id }));
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!createForm.vehicle_id) {
      setCreateError('Add a vehicle before opening a work order.');
      return;
    }
    setCreating(true);
    setCreateError('');
    try {
      await api.createServiceRecord({
        ...createForm,
        vehicle_id: Number(createForm.vehicle_id),
        service_center_id: createForm.service_center_id ? Number(createForm.service_center_id) : null,
        mechanic_id: createForm.mechanic_id ? Number(createForm.mechanic_id) : null,
        odometer_reading: Number(createForm.odometer_reading),
        start_date: `${createForm.start_date}T09:00:00`,
        status: 'SCHEDULED',
      });
      setShowCreateModal(false);
      setCreateForm((form) => ({ ...form, reported_problem: '' }));
      await loadRecords();
    } catch (err) {
      setCreateError(err.message || 'Failed to create work order.');
    } finally {
      setCreating(false);
    }
  };

  const handleComplete = async (e) => {
    e.preventDefault();
    if (!selectedRecord) return;
    try {
      await api.completeServiceRecord(selectedRecord.id, completeForm);
      setShowCompleteModal(false);
      setSelectedRecord(null);
      loadRecords();
    } catch (err) {
      alert(err.message || 'Failed to complete work order');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header dashboard-photo-header">
        <DashboardPhoto dashboard="workOrders" />
        <div className="view-title-group">
          <h1>
            <Wrench size={28} color="var(--emerald)" /> Service & Work Orders
          </h1>
          <p>Maintenance lifecycle tracking, labor cost computation, parts issuance and sign-off</p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button onClick={() => setShowCreateModal(true)} className="btn btn-primary btn-sm">
            <Plus size={14} /> Open Work Order
          </button>
        </div>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '22px' }}>
        {[
          { label: 'All Orders', val: '' },
          { label: 'In Progress', val: 'IN_PROGRESS' },
          { label: 'Scheduled', val: 'SCHEDULED' },
          { label: 'Waiting Parts', val: 'WAITING_PARTS' },
          { label: 'Completed', val: 'COMPLETED' },
        ].map((tab) => (
          <button
            key={tab.label}
            onClick={() => setStatusFilter(tab.val)}
            style={{
              padding: '8px 16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid',
              borderColor: statusFilter === tab.val ? 'var(--cyan)' : 'var(--border-subtle)',
              background: statusFilter === tab.val ? 'rgba(0, 229, 255, 0.1)' : 'transparent',
              color: statusFilter === tab.val ? 'var(--cyan)' : 'var(--text-muted)',
              fontSize: '0.825rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Service Order List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {!loading && records.length === 0 && (
          <div className="glass-panel empty-state" role="status" style={{ padding: '28px' }}>
            No work orders match this filter. Open a work order to schedule the next service.
          </div>
        )}
        {records.map((rec) => {
          const isCompleted = rec.status === 'COMPLETED';
          const isInProgress = rec.status === 'IN_PROGRESS';
          const isWaitingParts = rec.status === 'WAITING_PARTS';

          return (
            <div
              key={rec.id}
              className="glass-panel"
              style={{
                padding: '22px',
                borderRadius: 'var(--radius-lg)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '18px',
              }}
            >
              {/* Left Details */}
              <div style={{ display: 'flex', gap: '16px', alignItems: 'center', minWidth: '320px', flex: 2 }}>
                <div style={{
                  width: '44px',
                  height: '44px',
                  borderRadius: 'var(--radius-md)',
                  background: isCompleted ? 'rgba(16, 185, 129, 0.12)' : isInProgress ? 'rgba(0, 229, 255, 0.12)' : 'rgba(245, 158, 11, 0.12)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: isCompleted ? 'var(--emerald)' : isInProgress ? 'var(--cyan)' : 'var(--amber)',
                }}>
                  <Wrench size={20} />
                </div>

                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '3px' }}>
                    <span className="font-mono" style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--text-main)' }}>
                      {rec.vehicle_reg}
                    </span>
                    <span className="badge badge-muted" style={{ fontSize: '0.7rem' }}>
                      {rec.service_type}
                    </span>
                    <span className={`badge ${isCompleted ? 'badge-emerald' : isInProgress ? 'badge-cyan' : isWaitingParts ? 'badge-crimson' : 'badge-amber'}`}>
                      {rec.status.replace('_', ' ')}
                    </span>
                  </div>

                  <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                    {cleanDisplayText(rec.reported_problem || rec.work_performed, 'Routine inspection & servicing')}
                  </div>

                  <div style={{ display: 'flex', gap: '16px', marginTop: '6px', fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                    <span>Bay: <strong style={{ color: 'var(--text-main)' }}>{cleanDisplayText(rec.service_center_name, 'Main Hub')}</strong></span>
                    <span>Mechanic: <strong style={{ color: 'var(--text-main)' }}>{cleanDisplayText(rec.mechanic_name, 'Assigned')}</strong></span>
                    <span>Odometer: <strong style={{ color: 'var(--text-main)' }}>{rec.odometer_reading?.toLocaleString()} km</strong></span>
                  </div>
                </div>
              </div>

              {/* Middle Financials */}
              <div style={{ textAlign: 'right', minWidth: '160px' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Total Invoiced</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 800, color: 'var(--text-main)' }}>
                  ₹{(rec.total_cost || (rec.labor_cost + rec.parts_cost) || 0).toLocaleString('en-IN')}
                </div>
                <div style={{ fontSize: '0.725rem', color: 'var(--text-dim)' }}>
                  Labor: ₹{Number(rec.labor_cost || 0).toLocaleString('en-IN')} · Parts: ₹{Number(rec.parts_cost || 0).toLocaleString('en-IN')}
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', gap: '8px' }}>
                {!isCompleted && (
                  <button
                    onClick={() => {
                      setSelectedRecord(rec);
                      setShowCompleteModal(true);
                    }}
                    className="btn btn-primary btn-sm"
                  >
                    <CheckCircle2 size={14} /> Complete Work
                  </button>
                )}
                {rec.invoice_number && (
                  <span className="badge badge-muted" style={{ padding: '6px 10px' }}>
                    {rec.invoice_number}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Create Service Ticket Modal */}
      {showCreateModal && (
        <div className="modal-overlay" onClick={() => setShowCreateModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <Plus size={20} color="var(--cyan)" />
                <span>Open Commercial Work Order</span>
              </div>
              <button onClick={() => setShowCreateModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleCreate} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {createError && <div className="form-error" role="alert">{createError}</div>}
              <p className="form-hint">You can save a work order as unassigned and choose a service center or mechanic later.</p>
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Vehicle</label>
                <select
                  value={createForm.vehicle_id}
                  onChange={(e) => {
                    const vehicle = vehicles.find((item) => String(item.id) === e.target.value);
                    setCreateForm({
                      ...createForm,
                      vehicle_id: e.target.value,
                      odometer_reading: Number(vehicle?.current_odometer) || 0,
                    });
                  }}
                  className="select-field"
                  required
                >
                  {!vehicles.length && <option value="">No vehicles available</option>}
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.registration_number} — {v.make} {v.model} ({v.current_odometer?.toLocaleString()} km)
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Service Center</label>
                  <select
                    value={createForm.service_center_id}
                    onChange={(e) => setCreateForm({ ...createForm, service_center_id: e.target.value })}
                    className="select-field"
                  >
                    <option value="">Unassigned</option>
                    {serviceCenters.map((sc) => (
                      <option key={sc.id} value={sc.id}>
                        {cleanDisplayText(sc.name, 'Service Center')} ({sc.city})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Assigned Mechanic</label>
                  <select
                    value={createForm.mechanic_id}
                    onChange={(e) => setCreateForm({ ...createForm, mechanic_id: e.target.value })}
                    className="select-field"
                  >
                    <option value="">Unassigned</option>
                    {mechanics.map((m) => (
                      <option key={m.id} value={m.id}>
                        {cleanDisplayText(m.name, `Mechanic ${m.employee_id}`)} — {cleanDisplayText(m.specialization, 'General maintenance')} ({m.status})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Scheduled Date</label>
                  <input type="date" required value={createForm.start_date} onChange={(e) => setCreateForm({ ...createForm, start_date: e.target.value })} className="input-field" />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Service Type</label>
                  <select
                    value={createForm.service_type}
                    onChange={(e) => setCreateForm({ ...createForm, service_type: e.target.value })}
                    className="select-field"
                  >
                    <option value="PREVENTIVE">PREVENTIVE</option>
                    <option value="ROUTINE">ROUTINE</option>
                    <option value="REPAIR">REPAIR</option>
                    <option value="EMERGENCY">EMERGENCY</option>
                    <option value="INSPECTION">INSPECTION</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Odometer at Intake (km)</label>
                  <input
                    type="number"
                    value={createForm.odometer_reading}
                    onChange={(e) => setCreateForm({ ...createForm, odometer_reading: parseInt(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Reported Problem / Job Scope</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Describe driver complaint, inspection requirement, or scheduled service task..."
                  value={createForm.reported_problem}
                  onChange={(e) => setCreateForm({ ...createForm, reported_problem: e.target.value })}
                  className="input-field"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowCreateModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={!vehicles.length || creating}
                >
                  {creating ? 'Saving…' : 'Create Work Order'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Complete Work Order Modal */}
      {showCompleteModal && selectedRecord && (
        <div className="modal-overlay" onClick={() => setShowCompleteModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <CheckCircle2 size={20} color="var(--emerald)" />
                <span>Complete Work Order #{selectedRecord.id}</span>
              </div>
              <button onClick={() => setShowCompleteModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleComplete} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Work Performed Summary</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Summary of actions taken, parts replaced, adjustments made..."
                  value={completeForm.work_performed}
                  onChange={(e) => setCompleteForm({ ...completeForm, work_performed: e.target.value })}
                  className="input-field"
                />
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Inspection Post-Run Findings</label>
                <input
                  type="text"
                  placeholder="Inspection findings or work summary"
                  value={completeForm.inspection_findings}
                  onChange={(e) => setCompleteForm({ ...completeForm, inspection_findings: e.target.value })}
                  className="input-field"
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Labor Cost (₹)</label>
                  <input
                    type="number"
                    value={completeForm.labor_cost}
                    onChange={(e) => setCompleteForm({ ...completeForm, labor_cost: parseFloat(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Parts Cost (₹)</label>
                  <input
                    type="number"
                    value={completeForm.parts_cost}
                    onChange={(e) => setCompleteForm({ ...completeForm, parts_cost: parseFloat(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Other (₹)</label>
                  <input
                    type="number"
                    value={completeForm.other_charges}
                    onChange={(e) => setCompleteForm({ ...completeForm, other_charges: parseFloat(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
              </div>

              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: 'var(--radius-md)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontWeight: 600 }}>Total Calculated Invoice:</span>
                <span style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--emerald)' }}>
                  ₹{(completeForm.labor_cost + completeForm.parts_cost + completeForm.other_charges).toLocaleString('en-IN')}
                </span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowCompleteModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Generate Invoice & Close Ticket
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
