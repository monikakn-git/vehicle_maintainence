import React, { useState, useEffect } from 'react';
import { api } from '../api';
import DashboardPhoto from '../components/DashboardPhoto';
import {
  Calendar,
  Clock,
  AlertTriangle,
  CheckCircle2,
  Plus,
  RotateCw,
  Truck,
  Wrench,
  ChevronRight,
  Filter,
} from 'lucide-react';

export default function MaintenanceView({ onSelectView }) {
  const [schedules, setSchedules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [vehicles, setVehicles] = useState([]);
  const [components, setComponents] = useState([]);
  const [serviceCenters, setServiceCenters] = useState([]);
  const [mechanics, setMechanics] = useState([]);

  // Modal
  const [showScheduleModal, setShowScheduleModal] = useState(false);
  const [form, setForm] = useState({
    vehicle_id: '',
    component_id: '',
    service_center_id: '',
    mechanic_id: '',
    task_name: '',
    description: '',
    due_date: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
    due_km: 90000,
    priority: 'HIGH',
    recurrence_interval_km: 25000,
    recurrence_interval_days: 180,
  });

  useEffect(() => {
    loadSchedules();
    loadMeta();
  }, [statusFilter, priorityFilter]);

  const loadSchedules = async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      if (priorityFilter) params.priority = priorityFilter;
      const res = await api.getMaintenanceSchedules(params);
      setSchedules(res.items || res.maintenance_schedules || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadMeta = async () => {
    try {
      const [vRes, cRes, scRes, mRes] = await Promise.all([
        api.getVehicles({ per_page: 50 }).catch(() => ({ vehicles: [] })),
        api.getComponents().catch(() => ({ components: [] })),
        api.getServiceCenters().catch(() => ({ service_centers: [] })),
        api.getMechanics().catch(() => ({ mechanics: [] })),
      ]);
      const vehicleList = vRes.vehicles || vRes.items || [];
      const componentList = cRes.components || cRes.items || [];
      const centerList = scRes.service_centers || scRes.centers || scRes.items || [];
      const mechanicList = mRes.mechanics || mRes.items || [];

      setVehicles(vehicleList);
      setComponents(componentList);
      setServiceCenters(centerList);
      setMechanics(mechanicList);

      if (vehicleList.length > 0) setForm(f => ({ ...f, vehicle_id: vehicleList[0].id }));
      if (componentList.length > 0) setForm(f => ({ ...f, component_id: componentList[0].id }));
      if (centerList.length > 0) setForm(f => ({ ...f, service_center_id: centerList[0].id }));
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateSchedule = async (e) => {
    e.preventDefault();
    try {
      await api.createMaintenanceSchedule(form);
      setShowScheduleModal(false);
      loadSchedules();
    } catch (err) {
      alert(err.message || 'Failed to create schedule');
    }
  };

  const handleCompleteSchedule = async (id) => {
    if (!window.confirm('Mark this maintenance schedule as COMPLETED?')) return;
    try {
      await api.completeMaintenanceSchedule(id, { completion_notes: 'Completed standard maintenance service.' });
      loadSchedules();
    } catch (err) {
      alert(err.message || 'Failed to update schedule');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header dashboard-photo-header">
        <DashboardPhoto dashboard="schedule" />
        <div className="view-title-group">
          <h1>
            <Calendar size={28} color="var(--amber)" /> Preventive Maintenance Schedules
          </h1>
          <p>Odometer-driven and time-interval recurring servicing routines for fleet uptime</p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button onClick={() => setShowScheduleModal(true)} className="btn btn-primary btn-sm">
            <Plus size={14} /> Schedule Preventive Task
          </button>
        </div>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '22px', flexWrap: 'wrap' }}>
        {[
          { label: 'All Schedules', val: '' },
          { label: 'Overdue (Urgent)', val: 'OVERDUE', color: 'var(--crimson)' },
          { label: 'Scheduled', val: 'SCHEDULED' },
          { label: 'Pending', val: 'PENDING' },
          { label: 'Completed', val: 'COMPLETED' },
        ].map((tab) => (
          <button
            key={tab.label}
            onClick={() => setStatusFilter(tab.val)}
            style={{
              padding: '8px 16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid',
              borderColor: statusFilter === tab.val ? (tab.color || 'var(--cyan)') : 'var(--border-subtle)',
              background: statusFilter === tab.val ? 'rgba(0, 229, 255, 0.1)' : 'transparent',
              color: statusFilter === tab.val ? (tab.color || 'var(--cyan)') : 'var(--text-muted)',
              fontSize: '0.825rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Schedule Items Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(420px, 1fr))', gap: '20px' }}>
        {schedules.map((s) => {
          const isOverdue = s.status === 'OVERDUE';
          const isCompleted = s.status === 'COMPLETED';
          const isScheduled = s.status === 'SCHEDULED';

          const priorityClass = s.priority === 'URGENT' ? 'badge-crimson' : s.priority === 'HIGH' ? 'badge-amber' : 'badge-cyan';

          return (
            <div
              key={s.id}
              className="glass-panel"
              style={{
                padding: '24px',
                borderRadius: 'var(--radius-lg)',
                borderTop: isOverdue ? '3px solid var(--crimson)' : isCompleted ? '3px solid var(--emerald)' : '3px solid var(--amber)',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                  <div>
                    <span className={`badge ${priorityClass}`} style={{ marginBottom: '6px' }}>
                      {s.priority} PRIORITY
                    </span>
                    <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-main)' }}>
                      {s.task_name}
                    </h3>
                    <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                      Target: <span className="font-mono" style={{ color: 'var(--text-main)', fontWeight: 700 }}>{s.vehicle_reg}</span> ({s.vehicle_name})
                    </div>
                  </div>

                  <span className={`badge ${isOverdue ? 'badge-crimson' : isCompleted ? 'badge-emerald' : 'badge-amber'}`}>
                    {s.status}
                  </span>
                </div>

                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)', marginBottom: '16px', lineHeight: 1.4 }}>
                  {s.description || 'Routine scheduled inspection and component maintenance protocol.'}
                </p>

                <div style={{
                  background: 'var(--bg-surface-elevated)',
                  borderRadius: 'var(--radius-md)',
                  padding: '12px',
                  display: 'grid',
                  gridTemplateColumns: '1fr 1fr',
                  gap: '10px',
                  fontSize: '0.8rem',
                  marginBottom: '16px',
                }}>
                  <div>
                    <span style={{ color: 'var(--text-dim)' }}>DUE DATE:</span>
                    <div style={{ fontWeight: 700, color: isOverdue ? 'var(--crimson)' : 'var(--text-main)' }}>
                      {s.due_date || 'N/A'}
                    </div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-dim)' }}>DUE ODOMETER:</span>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>
                      {s.due_km ? `${s.due_km.toLocaleString()} km` : 'Interval Based'}
                    </div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-dim)' }}>SERVICE HUB:</span>
                    <div style={{ fontWeight: 600, color: 'var(--text-muted)' }}>
                      {s.service_center_name || 'Central Hub'}
                    </div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-dim)' }}>RECURRENCE:</span>
                    <div style={{ fontWeight: 600, color: 'var(--cyan)' }}>
                      Every {s.recurrence_interval_km ? `${s.recurrence_interval_km / 1000}k km` : `${s.recurrence_interval_days} days`}
                    </div>
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                {!isCompleted && (
                  <button
                    onClick={() => handleCompleteSchedule(s.id)}
                    className="btn btn-secondary btn-sm"
                    style={{ background: 'rgba(16, 185, 129, 0.1)', color: 'var(--emerald)', borderColor: 'rgba(16, 185, 129, 0.3)' }}
                  >
                    <CheckCircle2 size={14} /> Sign Off & Complete
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Schedule Modal */}
      {showScheduleModal && (
        <div className="modal-overlay" onClick={() => setShowScheduleModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <Calendar size={20} color="var(--amber)" />
                <span>Schedule Preventive Maintenance</span>
              </div>
              <button onClick={() => setShowScheduleModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateSchedule} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Target Vehicle *</label>
                <select
                  value={form.vehicle_id}
                  onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })}
                  className="select-field"
                >
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.registration_number} — {v.make} {v.model}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Task Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 50,000 km Transmission Fluid Flush"
                  value={form.task_name}
                  onChange={(e) => setForm({ ...form, task_name: e.target.value })}
                  className="input-field"
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Due Date</label>
                  <input
                    type="date"
                    value={form.due_date}
                    onChange={(e) => setForm({ ...form, due_date: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Due Odometer (km)</label>
                  <input
                    type="number"
                    value={form.due_km}
                    onChange={(e) => setForm({ ...form, due_km: parseInt(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Priority</label>
                  <select
                    value={form.priority}
                    onChange={(e) => setForm({ ...form, priority: e.target.value })}
                    className="select-field"
                  >
                    <option value="LOW">LOW</option>
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="HIGH">HIGH</option>
                    <option value="URGENT">URGENT</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Recurrence (km interval)</label>
                  <input
                    type="number"
                    value={form.recurrence_interval_km}
                    onChange={(e) => setForm({ ...form, recurrence_interval_km: parseInt(e.target.value) || 0 })}
                    className="input-field"
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowScheduleModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Schedule
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
