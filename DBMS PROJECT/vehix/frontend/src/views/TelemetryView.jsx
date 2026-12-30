import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Gauge,
  Plus,
  TrendingUp,
  Fuel,
  Clock,
  Truck,
  CheckCircle2,
  Calendar,
} from 'lucide-react';

export default function TelemetryView({ onSelectView }) {
  const [usageRecords, setUsageRecords] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState('');
  const [trends, setTrends] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dataError, setDataError] = useState('');
  const [trendError, setTrendError] = useState('');

  // Modal
  const [showLogModal, setShowLogModal] = useState(false);
  const [logForm, setLogForm] = useState({
    vehicle_id: '',
    odometer_reading: '',
    recorded_date: new Date().toISOString().split('T')[0],
    distance_traveled: '',
    engine_hours: '',
    fuel_consumed: '',
    usage_category: '',
    notes: '',
  });

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (selectedVehicleId) {
      loadVehicleTrends(selectedVehicleId);
    }
  }, [selectedVehicleId]);

  const loadData = async () => {
    setLoading(true);
    setDataError('');
    try {
      const [uRes, vRes] = await Promise.all([
        api.getUsage({ per_page: 30 }),
        api.getVehicles({ per_page: 50 }),
      ]);
      setUsageRecords(uRes.usage_records || []);
      setVehicles(vRes.vehicles || []);

      if (vRes.vehicles?.length > 0) {
        setSelectedVehicleId(vRes.vehicles[0].id);
        setLogForm((form) => ({
          ...form,
          vehicle_id: String(vRes.vehicles[0].id),
          odometer_reading: String(vRes.vehicles[0].current_odometer ?? ''),
        }));
      } else {
        setSelectedVehicleId('');
        setLogForm((form) => ({ ...form, vehicle_id: '', odometer_reading: '' }));
      }
    } catch (err) {
      setDataError(err.message || 'Could not load telemetry data.');
    } finally {
      setLoading(false);
    }
  };

  const loadVehicleTrends = async (vehId) => {
    if (!vehId) {
      setTrends(null);
      setTrendError('');
      return;
    }
    try {
      const res = await api.getUsageTrends(vehId);
      setTrends(res);
      setTrendError('');
    } catch (err) {
      setTrends(null);
      setTrendError(err.message || 'Could not load vehicle telemetry.');
    }
  };

  const handleLogUsage = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...logForm,
        vehicle_id: Number(logForm.vehicle_id),
        odometer_reading: Number(logForm.odometer_reading),
      };
      ['distance_traveled', 'engine_hours', 'fuel_consumed'].forEach((field) => {
        payload[field] = logForm[field] === '' ? null : Number(logForm[field]);
      });
      if (!payload.usage_category) delete payload.usage_category;
      if (!payload.notes) delete payload.notes;
      await api.recordUsage(payload);
      setShowLogModal(false);
      loadData();
      if (logForm.vehicle_id) loadVehicleTrends(logForm.vehicle_id);
    } catch (err) {
      alert(err.message || 'Failed to log usage');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Gauge size={28} color="var(--cyan)" /> Vehicle Telemetry & Usage Logs
          </h1>
          <p>Real-time odometer readings, daily transit distances, fuel consumption, and engine hour metrics</p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button onClick={() => setShowLogModal(true)} className="btn btn-primary btn-sm" disabled={!vehicles.length}>
            <Plus size={14} /> Log Odometer Reading
          </button>
        </div>
      </div>
      {dataError && <p className="login-error" role="alert">{dataError}</p>}

      {/* Selected Vehicle Telemetry Ribbon */}
      <div className="glass-panel" style={{ padding: '20px 24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px', marginBottom: '16px' }}>
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-dim)', textTransform: 'uppercase' }}>Select Telemetry Stream</div>
            <select
              value={selectedVehicleId}
              onChange={(e) => setSelectedVehicleId(e.target.value)}
              className="select-field"
              style={{ width: 'auto', minWidth: '320px', marginTop: '4px' }}
            >
              <option value="" disabled>{vehicles.length ? 'Select a vehicle' : 'No vehicles registered'}</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.registration_number} — {v.make} {v.model} (Odo: {v.current_odometer?.toLocaleString()} km)
                </option>
              ))}
            </select>
          </div>

          {trends?.summary && (
            <div style={{ display: 'flex', gap: '20px' }}>
              <div>
                <span style={{ fontSize: '0.725rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Current Odometer</span>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-main)' }}>
                  {trends.summary.current_odometer?.toLocaleString()} km
                </div>
              </div>
              <div>
                <span style={{ fontSize: '0.725rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>30-Day Distance</span>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--accent)' }}>
                  {trends.summary.total_distance?.toLocaleString()} km
                </div>
              </div>
              <div>
                <span style={{ fontSize: '0.725rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>30-Day Fuel</span>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--amber)' }}>
                  {Math.round(trends.summary.total_fuel)} L
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Mini Daily Distance Bars */}
        {trends?.readings?.length > 0 && (
          <div style={{ display: 'flex', gap: '6px', alignItems: 'flex-end', height: '90px', paddingTop: '10px', borderTop: '1px solid var(--border-subtle)' }}>
            {trends.readings.map((r, i) => {
              const maxDist = Math.max(...trends.readings.map((reading) => reading.distance_traveled || 0), 1);
              const heightPct = Math.min(100, ((r.distance_traveled || 0) / maxDist) * 100);
              return (
                <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
                  <div
                    style={{
                      width: '100%',
                      height: `${heightPct}%`,
                      background: 'linear-gradient(180deg, #3b82f6 0%, #1d4ed8 100%)',
                      borderRadius: '4px',
                      opacity: 0.85,
                    }}
                    title={`${r.recorded_date}: ${r.distance_traveled} km`}
                  />
                  <span style={{ fontSize: '0.625rem', color: 'var(--text-dim)' }}>
                    {r.recorded_date.slice(8)}
                  </span>
                </div>
              );
            })}
          </div>
        )}
        {trendError && <p className="login-error" role="alert">{trendError}</p>}
        {!loading && selectedVehicleId && trends?.readings?.length === 0 && (
          <p className="empty-state">No telemetry readings recorded for this vehicle.</p>
        )}
        {!loading && !vehicles.length && (
          <div className="empty-state">
            No vehicles registered yet.
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => onSelectView('vehicles')}>
              Register a vehicle
            </button>
          </div>
        )}
      </div>

      {/* Usage Logs Table */}
      <div className="glass-panel table-responsive">
        <table className="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Vehicle ID</th>
              <th>Odometer</th>
              <th>Distance</th>
              <th>Fuel</th>
              <th>Engine Hours</th>
              <th>Terrain / Category</th>
              <th>Sync Notes</th>
            </tr>
          </thead>
          <tbody>
            {usageRecords.length === 0 ? (
              <tr><td colSpan="8" className="empty-state">No telemetry readings recorded.</td></tr>
            ) : usageRecords.map((u) => (
              <tr key={u.id}>
                <td style={{ color: 'var(--text-main)', fontWeight: 600 }}>{u.recorded_date}</td>
                <td className="font-mono" style={{ color: 'var(--accent)' }}>#{u.vehicle_id}</td>
                <td className="font-mono" style={{ fontWeight: 700, color: 'var(--text-main)' }}>
                  {u.odometer_reading?.toLocaleString()} km
                </td>
                <td style={{ fontWeight: 700, color: 'var(--green)' }}>
                  +{u.distance_traveled || 0} km
                </td>
                <td>{u.fuel_consumed ? `${u.fuel_consumed} L` : 'N/A'}</td>
                <td>{u.engine_hours ? `${u.engine_hours} hrs` : 'N/A'}</td>
                <td>
                  <span className="badge badge-muted">{u.usage_category}</span>
                </td>
                <td style={{ fontSize: '0.775rem', color: 'var(--text-dim)' }}>
                  {u.notes ? u.notes.replace(/^\[SYNTHETIC DEMO\]\s*/i, 'DEMO: ') : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Log Reading Modal */}
      {showLogModal && (
        <div className="modal-overlay" onClick={() => setShowLogModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <Gauge size={20} color="var(--cyan)" />
                <span>Log Daily Telemetry / Odometer</span>
              </div>
              <button onClick={() => setShowLogModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleLogUsage} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Fleet Vehicle</label>
                <select
                  value={logForm.vehicle_id}
                  onChange={(e) => {
                    const vid = e.target.value;
                    const v = vehicles.find(veh => String(veh.id) === String(vid));
                    setLogForm({
                      ...logForm,
                      vehicle_id: vid,
                      odometer_reading: v ? String(v.current_odometer ?? '') : '',
                    });
                  }}
                  className="select-field"
                  required
                >
                  <option value="" disabled>Select a vehicle</option>
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.registration_number} — {v.make} {v.model} (Current: {v.current_odometer?.toLocaleString()} km)
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>New Odometer (km) *</label>
                  <input
                    type="number"
                    required
                    min="0"
                    value={logForm.odometer_reading}
                    onChange={(e) => setLogForm({ ...logForm, odometer_reading: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Date</label>
                  <input
                    type="date"
                    value={logForm.recorded_date}
                    onChange={(e) => setLogForm({ ...logForm, recorded_date: e.target.value })}
                    className="input-field"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Distance (km)</label>
                  <input
                    type="number"
                    value={logForm.distance_traveled}
                    onChange={(e) => setLogForm({ ...logForm, distance_traveled: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Fuel (L)</label>
                  <input
                    type="number"
                    value={logForm.fuel_consumed}
                    onChange={(e) => setLogForm({ ...logForm, fuel_consumed: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Engine Hours</label>
                  <input
                    type="number"
                    step="0.1"
                    value={logForm.engine_hours}
                    onChange={(e) => setLogForm({ ...logForm, engine_hours: e.target.value })}
                    className="input-field"
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowLogModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Commit Telemetry
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
