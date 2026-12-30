import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Bike,
  CarFront,
  Truck,
  Search,
  Layers,
  Plus,
  LayoutGrid,
  List,
  Fuel,
  Gauge,
  Calendar,
  X,
  Check,
  AlertCircle,
  FileText,
  Activity,
  Wrench,
  Package,
  Clock,
  TrendingUp,
  Download,
  ShieldAlert,
  ChevronRight
} from 'lucide-react';

export default function VehiclesView({ onSelectView }) {
  const [vehicles, setVehicles] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [vehicleCategory, setVehicleCategory] = useState('all');
  const [categoryCounts, setCategoryCounts] = useState({});
  const [page, setPage] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [viewMode, setViewMode] = useState('table'); // 'table' | 'grid'

  // Modals & Profile Drawer
  const [selectedVehicle, setSelectedVehicle] = useState(null);
  const [activeProfileTab, setActiveProfileTab] = useState('overview');
  const [profileHistory, setProfileHistory] = useState([]);
  const [profilePredictions, setProfilePredictions] = useState([]);
  const [profileSchedules, setProfileSchedules] = useState([]);
  const [profileReplacements, setProfileReplacements] = useState([]);
  const [profileUsage, setProfileUsage] = useState([]);
  const [profileDocs, setProfileDocs] = useState([]);
  const [loadingProfileTab, setLoadingProfileTab] = useState(false);

  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState({
    registration_number: '',
    vin: '',
    make: '',
    model: '',
    year: '',
    vehicle_type: '',
    fuel_type: '',
    current_odometer: '',
    status: 'ACTIVE',
    color: '',
  });
  const [formError, setFormError] = useState('');

  useEffect(() => {
    loadVehicles();
  }, [search, statusFilter, vehicleCategory, page]);

  const loadVehicles = async () => {
    setLoading(true);
    try {
      const params = { page, per_page: 20 };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      if (vehicleCategory !== 'all') params.category = vehicleCategory;
      const res = await api.getVehicles(params);
      setVehicles(res.vehicles || res.items || []);
      setTotal(res.total || 0);
      setPageCount(res.pages || 1);
      setCategoryCounts(res.category_counts || {});
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const openVehicleDetails = async (vehicle) => {
    setSelectedVehicle(vehicle);
    setActiveProfileTab('overview');
    loadProfileTabData('overview', vehicle.id);
  };

  const loadProfileTabData = async (tab, vehicleId) => {
    setLoadingProfileTab(true);
    try {
      if (tab === 'history') {
        const res = await api.getVehicleHistory(vehicleId);
        setProfileHistory(res.items || []);
      } else if (tab === 'health') {
        const res = await api.getPredictions({ vehicle_id: vehicleId });
        setProfilePredictions(res.items || res.predictions || []);
      } else if (tab === 'schedules') {
        const res = await api.getMaintenanceSchedules({ vehicle_id: vehicleId });
        setProfileSchedules(res.items || res.schedules || []);
      } else if (tab === 'replacements') {
        const res = await api.getVehicleComponents(vehicleId);
        setProfileReplacements(res || []);
      } else if (tab === 'usage') {
        const res = await api.getUsage({ vehicle_id: vehicleId, per_page: 30 });
        setProfileUsage(res.items || res.usage || []);
      } else if (tab === 'documents') {
        const res = await api.getDocuments({ vehicle_id: vehicleId });
        setProfileDocs(res.documents || res.items || []);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingProfileTab(false);
    }
  };

  const handleCreateVehicle = async (e) => {
    e.preventDefault();
    setFormError('');
    try {
      await api.createVehicle({
        ...addForm,
        year: Number(addForm.year),
        current_odometer: addForm.current_odometer === '' ? 0 : Number(addForm.current_odometer),
      });
      setShowAddModal(false);
      setAddForm({
        registration_number: '',
        vin: '',
        make: '',
        model: '',
        year: '',
        vehicle_type: '',
        fuel_type: '',
        current_odometer: '',
        status: 'ACTIVE',
        color: '',
      });
      loadVehicles();
    } catch (err) {
      setFormError(err.message || 'Failed to register vehicle');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Truck size={24} color="var(--acid-lime)" />
            Vehicles ({total})
          </h1>
          <p>
            Complete commercial vehicle registry, odometer tracking, multi-point health audits, and lifecycle history.
          </p>
        </div>

        <div className="vehicle-header-actions" style={{ display: 'flex', gap: '10px' }}>
          <button onClick={() => setShowAddModal(true)} className="btn btn-primary btn-sm">
            <Plus size={15} /> Add Vehicle
          </button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div
        className="glass-panel"
        style={{
          padding: '14px 18px',
          marginBottom: '20px',
          display: 'flex',
          gap: '12px',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', gap: '10px', flex: 1, minWidth: '300px' }}>
          <div style={{ position: 'relative', width: '100%', maxWidth: '380px' }}>
            <Search
              size={15}
              color="var(--titanium)"
              style={{ position: 'absolute', left: '10px', top: '10px' }}
            />
            <input
              type="text"
              className="search-input"
              style={{ width: '100%', paddingLeft: '32px' }}
              placeholder="Filter by plate, VIN, make or model..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>

          <select
            className="filter-select"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="IN_SERVICE">IN SERVICE</option>
            <option value="MAINTENANCE_DUE">MAINTENANCE DUE</option>
            <option value="OUT_OF_SERVICE">OUT OF SERVICE</option>
          </select>

        </div>

        <div style={{ display: 'flex', gap: '6px' }}>
          <button
            className={`btn btn-secondary btn-sm ${viewMode === 'table' ? 'btn-primary' : ''}`}
            onClick={() => setViewMode('table')}
            title="Table View"
          >
            <List size={15} />
          </button>
          <button
            className={`btn btn-secondary btn-sm ${viewMode === 'grid' ? 'btn-primary' : ''}`}
            onClick={() => setViewMode('grid')}
            title="Grid View"
          >
            <LayoutGrid size={15} />
          </button>
        </div>
      </div>

      <div
        role="group"
        aria-label="Vehicle categories"
        style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '20px' }}
      >
        {[
          { id: 'all', label: 'All Vehicles', icon: Truck },
          { id: 'bikes', label: 'Bikes', icon: Bike },
          { id: 'cars', label: 'Cars', icon: CarFront },
          { id: 'other', label: 'Other Vehicles', icon: Layers },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            className={`btn btn-secondary btn-sm ${vehicleCategory === id ? 'btn-primary' : ''}`}
            onClick={() => {
              setVehicleCategory(id);
              setPage(1);
            }}
            aria-pressed={vehicleCategory === id}
          >
            <Icon size={15} />
            {label}
            <span>{categoryCounts[id] || 0}</span>
          </button>
        ))}
      </div>

      {/* Main Vehicles Listing */}
      {viewMode === 'table' ? (
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Registration Plate</th>
                <th>Make & Model</th>
                <th>Type</th>
                <th>Powertrain</th>
                <th>Current Odometer</th>
                <th>Assigned Owner</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                    Loading vehicle registry...
                  </td>
                </tr>
              ) : vehicles.length === 0 ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                    No matching vehicles found.
                  </td>
                </tr>
              ) : (
                vehicles.map((v) => (
                  <tr key={v.id} onClick={() => openVehicleDetails(v)} style={{ cursor: 'pointer' }}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 750, color: 'var(--warm-ivory)' }}>
                      {v.registration_number}
                    </td>
                    <td>
                      <div style={{ fontWeight: 650, color: 'var(--warm-ivory)' }}>
                        {v.make} {v.model}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--titanium)' }}>
                        VIN: {v.vin || 'N/A'} ({v.year})
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-neutral">{v.vehicle_type}</span>
                    </td>
                    <td>
                      <span className="badge badge-neutral">{v.fuel_type}</span>
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 650 }}>
                      {v.current_odometer?.toLocaleString()} km
                    </td>
                    <td>
                      <span style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                        {v.owner_name || 'Not assigned'}
                      </span>
                    </td>
                    <td>
                      <span className={`badge badge-${v.status.toLowerCase().replace('_', '-')}`}>
                        {v.status}
                      </span>
                    </td>
                    <td>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          openVehicleDetails(v);
                        }}
                      >
                        Profile <ChevronRight size={13} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '16px' }}>
          {vehicles.map((v) => (
            <div
              key={v.id}
              className="glass-panel"
              style={{ padding: '18px', cursor: 'pointer', display: 'flex', flexDirection: 'column', gap: '12px' }}
              onClick={() => openVehicleDetails(v)}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div style={{ fontFamily: 'var(--font-mono)', fontSize: '1.05rem', fontWeight: 800, color: 'var(--warm-ivory)' }}>
                    {v.registration_number}
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                    {v.make} {v.model} ({v.year})
                  </div>
                </div>
                <span className={`badge badge-${v.status.toLowerCase().replace('_', '-')}`}>
                  {v.status}
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', background: 'var(--deep-graphite)', padding: '10px 12px', borderRadius: '4px' }}>
                <div>
                  <div style={{ fontSize: '0.65rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Odometer</div>
                  <div style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, fontSize: '0.95rem' }}>
                    {v.current_odometer?.toLocaleString()} km
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.65rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Powertrain</div>
                  <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{v.fuel_type}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {pageCount > 1 && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: '12px', marginTop: '16px' }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setPage((currentPage) => Math.max(1, currentPage - 1))}
            disabled={page === 1 || loading}
          >
            Previous
          </button>
          <span style={{ color: 'var(--muted-ivory)', fontSize: '0.8rem' }}>
            Page {page} of {pageCount}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setPage((currentPage) => Math.min(pageCount, currentPage + 1))}
            disabled={page === pageCount || loading}
          >
            Next
          </button>
        </div>
      )}

      {/* Complete 8-Tab Vehicle Profile Drawer (Section 6.3) */}
      {selectedVehicle && (
        <div className="modal-overlay" onClick={() => setSelectedVehicle(null)}>
          <div
            className="modal-dialog"
            style={{ width: 'min(100%, 960px)', maxHeight: '92vh' }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="modal-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <Truck size={22} color="var(--acid-lime)" />
                <div>
                  <h3 style={{ fontSize: '1.2rem', fontFamily: 'var(--font-mono)', fontWeight: 800 }}>
                    {selectedVehicle.registration_number}
                  </h3>
                  <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                    {selectedVehicle.make} {selectedVehicle.model} ({selectedVehicle.year}) · VIN: {selectedVehicle.vin}
                  </div>
                </div>
              </div>
              <button
                onClick={() => setSelectedVehicle(null)}
                style={{ background: 'transparent', border: 'none', color: 'var(--titanium)', cursor: 'pointer' }}
                aria-label="Close vehicle profile"
              >
                <X size={20} />
              </button>
            </div>

            {/* 8-Tab Navigation Bar */}
            <div
              style={{
                display: 'flex',
                gap: '4px',
                padding: '0 20px',
                borderBottom: '1px solid var(--border-subtle)',
                background: 'var(--deep-graphite)',
                overflowX: 'auto',
              }}
            >
              {[
                { id: 'overview', label: '1. Overview' },
                { id: 'history', label: '2. Service History' },
                { id: 'health', label: '3. Component Health' },
                { id: 'schedules', label: '4. Schedules' },
                { id: 'replacements', label: '5. Part Replacements' },
                { id: 'usage', label: '6. Usage Telemetry' },
                { id: 'documents', label: '7. Documents' },
                { id: 'costs', label: '8. Costs' },
              ].map((tab) => {
                const isActive = activeProfileTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => {
                      setActiveProfileTab(tab.id);
                      loadProfileTabData(tab.id, selectedVehicle.id);
                    }}
                    style={{
                      padding: '10px 14px',
                      background: 'transparent',
                      border: 'none',
                      borderBottom: isActive ? '2px solid var(--acid-lime)' : '2px solid transparent',
                      color: isActive ? 'var(--warm-ivory)' : 'var(--titanium)',
                      fontWeight: isActive ? 700 : 500,
                      fontSize: '0.78rem',
                      cursor: 'pointer',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>

            {/* Tab Contents */}
            <div className="modal-body" style={{ minHeight: '360px' }}>
              {loadingProfileTab ? (
                <div style={{ padding: '40px', textAlign: 'center', color: 'var(--titanium)' }}>
                  Loading tab data...
                </div>
              ) : (
                <>
                  {/* Tab 1: Overview */}
                  {activeProfileTab === 'overview' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
                        <div style={{ background: 'var(--deep-graphite)', padding: '12px 14px', borderRadius: '4px' }}>
                          <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Current Odometer</div>
                          <div style={{ fontSize: '1.25rem', fontWeight: 800, fontFamily: 'var(--font-mono)' }}>
                            {selectedVehicle.current_odometer?.toLocaleString()} km
                          </div>
                        </div>
                        <div style={{ background: 'var(--deep-graphite)', padding: '12px 14px', borderRadius: '4px' }}>
                          <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Fuel & Power</div>
                          <div style={{ fontSize: '1.1rem', fontWeight: 700 }}>{selectedVehicle.fuel_type}</div>
                        </div>
                        <div style={{ background: 'var(--deep-graphite)', padding: '12px 14px', borderRadius: '4px' }}>
                          <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Fleet Status</div>
                          <span className={`badge badge-${selectedVehicle.status.toLowerCase().replace('_', '-')}`} style={{ marginTop: '4px' }}>
                            {selectedVehicle.status}
                          </span>
                        </div>
                      </div>

                      <div style={{ background: 'var(--deep-graphite)', padding: '16px', borderRadius: '4px', fontSize: '0.825rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                        <div><strong>Assigned Owner: </strong>{selectedVehicle.owner_name || 'Not assigned'}</div>
                        <div><strong>Transmission: </strong>{selectedVehicle.transmission || 'Not provided'}</div>
                        <div><strong>Color: </strong>{selectedVehicle.color || 'Not provided'}</div>
                        <div><strong>Registration Date: </strong>{selectedVehicle.registration_date || 'Not provided'}</div>
                        <div><strong>Engine Hours: </strong>{selectedVehicle.engine_hours ?? 'Not provided'}{selectedVehicle.engine_hours != null ? ' hrs' : ''}</div>
                        <div><strong>Service Hub: </strong>SC-MUM-01 Central Hub</div>
                      </div>

                      {selectedVehicle.notes && (
                        <div style={{ fontSize: '0.8rem', color: 'var(--titanium)' }}>
                          <strong>Notes: </strong>{selectedVehicle.notes}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Tab 2: Service History */}
                  {activeProfileTab === 'history' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {profileHistory.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No past service records logged.</div>
                      ) : (
                        profileHistory.map(sr => (
                          <div key={sr.id} style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{sr.service_type} SERVICE · {sr.start_date?.slice(0, 10)}</div>
                              <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>{sr.reported_problem}</div>
                              <div style={{ fontSize: '0.72rem', color: 'var(--muted-ivory)' }}>Odometer at service: {sr.odometer_reading?.toLocaleString()} km</div>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <div style={{ fontWeight: 750, color: 'var(--acid-lime)', fontFamily: 'var(--font-mono)' }}>₹{Number(sr.total_cost).toLocaleString()}</div>
                              <span className="badge badge-success" style={{ fontSize: '0.62rem' }}>{sr.status}</span>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 3: Component Health */}
                  {activeProfileTab === 'health' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {profilePredictions.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No risk assessments computed for this vehicle.</div>
                      ) : (
                        profilePredictions.map(p => (
                          <div key={p.id} style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <span className={`badge badge-${p.risk_category.toLowerCase()}`}>{p.risk_category}</span>
                                <strong style={{ fontSize: '0.85rem' }}>{p.component_name}</strong>
                              </div>
                              <p style={{ fontSize: '0.78rem', color: 'var(--muted-ivory)', marginTop: '4px' }}>{p.recommended_action}</p>
                              <div style={{ fontSize: '0.72rem', color: 'var(--titanium)' }}>Suggested Window: {p.suggested_service_window}</div>
                            </div>
                            <div style={{ fontFamily: 'var(--font-mono)', fontWeight: 800, fontSize: '1.1rem', color: p.risk_category === 'CRITICAL' ? 'var(--signal-red)' : 'var(--warm-ivory)' }}>
                              {p.risk_score ? `${Number(p.risk_score).toFixed(1)}%` : 'N/A'}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 4: Schedules */}
                  {activeProfileTab === 'schedules' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {profileSchedules.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No scheduled maintenance tasks for this vehicle.</div>
                      ) : (
                        profileSchedules.map(sch => (
                          <div key={sch.id} style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{sch.task_name}</div>
                              <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>{sch.description}</div>
                              <div style={{ fontSize: '0.72rem', color: 'var(--muted-ivory)' }}>Assigned Mechanic: {sch.mechanic_name || 'Unassigned'}</div>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: sch.status === 'OVERDUE' ? 'var(--signal-red)' : 'var(--acid-lime)' }}>
                                Due: {sch.due_date || 'N/A'}
                              </div>
                              <span className={`badge badge-${sch.priority === 'URGENT' ? 'danger' : 'neutral'}`}>{sch.priority}</span>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 5: Part Replacements */}
                  {activeProfileTab === 'replacements' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {profileReplacements.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No component replacement records on file.</div>
                      ) : (
                        profileReplacements.map(pr => (
                          <div key={pr.id} style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{pr.part_name || pr.part_number}</div>
                              <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>Component: {pr.component_name} · Reason: {pr.reason}</div>
                              <div style={{ fontSize: '0.72rem', color: 'var(--muted-ivory)' }}>Installed at: {pr.odometer_reading?.toLocaleString()} km</div>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', color: 'var(--acid-lime)' }}>₹{Number(pr.total_cost).toLocaleString()}</div>
                              <div style={{ fontSize: '0.7rem', color: 'var(--titanium)' }}>Qty: {pr.quantity}</div>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 6: Usage Telemetry */}
                  {activeProfileTab === 'usage' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      <div style={{ fontSize: '0.75rem', color: 'var(--titanium)', marginBottom: '4px' }}>Past 30 Daily Telemetry Logs (Chronological sequence):</div>
                      {profileUsage.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No usage telemetry records logged.</div>
                      ) : (
                        profileUsage.slice(0, 10).map(u => (
                          <div key={u.id} style={{ padding: '8px 12px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                            <span style={{ fontFamily: 'var(--font-mono)' }}>{u.recorded_date}</span>
                            <span>{u.distance_traveled} km traveled</span>
                            <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>Odometer: {u.odometer_reading?.toLocaleString()} km</span>
                            <span className="badge badge-neutral" style={{ fontSize: '0.62rem' }}>{u.usage_category}</span>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 7: Documents */}
                  {activeProfileTab === 'documents' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {profileDocs.length === 0 ? (
                        <div style={{ padding: '32px', textAlign: 'center', color: 'var(--titanium)' }}>No certificates or documents attached.</div>
                      ) : (
                        profileDocs.map(doc => (
                          <div key={doc.id} style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{doc.document_type} · {doc.original_filename}</div>
                              <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>Doc No: {doc.document_number || 'N/A'} · Expiry: {doc.expiry_date || 'Permanent'}</div>
                            </div>
                            <a
                              href={`/api/v1/documents/${doc.id}/download`}
                              target="_blank"
                              rel="noreferrer"
                              className="btn btn-secondary btn-sm"
                            >
                              <Download size={13} /> View File
                            </a>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* Tab 8: Costs */}
                  {activeProfileTab === 'costs' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      <div style={{ background: 'var(--deep-graphite)', padding: '16px', borderRadius: '4px' }}>
                        <div style={{ fontSize: '0.7rem', color: 'var(--titanium)', textTransform: 'uppercase' }}>Estimated Total Fleet Maintenance Cost</div>
                        <div style={{ fontSize: '1.6rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--acid-lime)', marginTop: '4px' }}>
                          ₹{profileHistory.reduce((sum, h) => sum + (h.total_cost || 0), 0).toLocaleString()}
                        </div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--muted-ivory)', marginTop: '6px' }}>
                          Calculated across {profileHistory.length} completed repair & preventive service jobs.
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Add Vehicle Modal */}
      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Register Commercial Fleet Vehicle</h3>
              <button
                onClick={() => setShowAddModal(false)}
                style={{ background: 'transparent', border: 'none', color: 'var(--titanium)', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            {formError && <div className="login-error">{formError}</div>}

            <form onSubmit={handleCreateVehicle}>
              <div className="modal-body">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Registration Plate *
                    </label>
                    <input
                      type="text"
                      required
                      placeholder="MH-04-AZ-9988"
                      value={addForm.registration_number}
                      onChange={(e) => setAddForm({ ...addForm, registration_number: e.target.value.toUpperCase() })}
                      className="search-input"
                      style={{ width: '100%' }}
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      VIN Number <span style={{ fontWeight: 400 }}>(optional)</span>
                    </label>
                    <input
                      type="text"
                      maxLength={17}
                      placeholder="MAT628045P1A..."
                      value={addForm.vin}
                      onChange={(e) => setAddForm({ ...addForm, vin: e.target.value.toUpperCase() })}
                      className="search-input"
                      style={{ width: '100%' }}
                    />
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Make *
                    </label>
                    <input
                      type="text"
                      required
                      placeholder="Tata / Ashok Leyland / Volvo"
                      value={addForm.make}
                      onChange={(e) => setAddForm({ ...addForm, make: e.target.value })}
                      className="search-input"
                      style={{ width: '100%' }}
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Model *
                    </label>
                    <input
                      type="text"
                      required
                      placeholder="Prima 2830.K / Signa 4825"
                      value={addForm.model}
                      onChange={(e) => setAddForm({ ...addForm, model: e.target.value })}
                      className="search-input"
                      style={{ width: '100%' }}
                    />
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Vehicle Type
                    </label>
                    <select
                      required
                      value={addForm.vehicle_type}
                      onChange={(e) => setAddForm({ ...addForm, vehicle_type: e.target.value })}
                      className="filter-select"
                      style={{ width: '100%' }}
                    >
                      <option value="" disabled>Select vehicle type</option>
                      <option value="SEDAN">Car - Sedan</option>
                      <option value="HATCHBACK">Car - Hatchback</option>
                      <option value="COUPE">Car - Coupe</option>
                      <option value="MOTORCYCLE">Motorcycle</option>
                      <option value="SUV">SUV</option>
                      <option value="TRUCK">Heavy Truck</option>
                      <option value="VAN">Delivery Van</option>
                      <option value="BUS">Commercial Bus</option>
                      <option value="PICKUP">Pickup</option>
                      <option value="OTHER">Other</option>
                    </select>
                  </div>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Fuel Type
                    </label>
                    <select
                      required
                      value={addForm.fuel_type}
                      onChange={(e) => setAddForm({ ...addForm, fuel_type: e.target.value })}
                      className="filter-select"
                      style={{ width: '100%' }}
                    >
                      <option value="" disabled>Select fuel type</option>
                      <option value="DIESEL">Diesel</option>
                      <option value="ELECTRIC">Electric</option>
                      <option value="CNG">CNG</option>
                      <option value="PETROL">Petrol</option>
                      <option value="HYBRID">Hybrid</option>
                      <option value="LPG">LPG</option>
                    </select>
                  </div>
                  <div>
                    <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                      Year
                    </label>
                    <input
                      type="number"
                      required
                      min="1900"
                      max={new Date().getFullYear() + 1}
                      step="1"
                      value={addForm.year}
                      onChange={(e) => setAddForm({ ...addForm, year: e.target.value })}
                      className="search-input"
                      style={{ width: '100%' }}
                    />
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', display: 'block', marginBottom: '4px' }}>
                    Initial Odometer Reading (KM)
                  </label>
                  <input
                    type="number"
                    min="0"
                    value={addForm.current_odometer}
                    onChange={(e) => setAddForm({ ...addForm, current_odometer: e.target.value })}
                    className="search-input"
                    style={{ width: '100%' }}
                  />
                </div>
              </div>

              <div className="modal-footer">
                <button type="button" onClick={() => setShowAddModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Vehicle
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
