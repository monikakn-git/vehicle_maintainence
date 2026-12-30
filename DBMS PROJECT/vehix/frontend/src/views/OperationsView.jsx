import React, { useState, useEffect } from 'react';
import { api } from '../api';
import DashboardPhoto from '../components/DashboardPhoto';
import {
  Building2,
  Users,
  Cpu,
  Truck,
  Briefcase,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Layers,
  MapPin,
  Star,
  Search,
  ExternalLink,
  ChevronRight
} from 'lucide-react';

export default function OperationsView({ onSelectView }) {
  const [activeTab, setActiveTab] = useState('centers'); // 'centers' | 'mechanics' | 'suppliers' | 'components'
  const [serviceCenters, setServiceCenters] = useState([]);
  const [mechanics, setMechanics] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [components, setComponents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  const cleanDisplayLabel = (value, fallback) => {
    if (typeof value !== 'string') return fallback;
    const cleaned = value.replace(/\bsynthetic\b/gi, '').replace(/\s+/g, ' ').trim();
    return !cleaned || /placeholder|not supplied/i.test(cleaned) ? fallback : cleaned;
  };

  useEffect(() => {
    loadAllOperationsData();
  }, []);

  const loadAllOperationsData = async () => {
    setLoading(true);
    try {
      const [scRes, mRes, supRes, compRes] = await Promise.all([
        api.getServiceCenters(),
        api.getMechanics(),
        api.getSuppliers(),
        api.getComponents(),
      ]);
      setServiceCenters(scRes.service_centers || scRes.centers || scRes.items || scRes || []);
      setMechanics(mRes.mechanics || mRes.items || mRes || []);
      setSuppliers(supRes.suppliers || supRes.items || supRes || []);
      setComponents(compRes.components || compRes.items || compRes || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header dashboard-photo-header">
        <DashboardPhoto dashboard="operations" />
        <div className="view-title-group">
          <h1>
            <Building2 size={24} color="var(--acid-lime)" />
            Operations, Infrastructure & Catalog
          </h1>
          <p>
            Regional service hubs, mechanic workload schedules, parts suppliers, and component service intervals.
          </p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid var(--border-subtle)', marginBottom: '24px' }}>
        {[
          { id: 'centers', label: 'Service Centers & Hubs', icon: Building2, count: serviceCenters.length },
          { id: 'mechanics', label: 'Mechanics & Workload', icon: Users, count: mechanics.length },
          { id: 'suppliers', label: 'Suppliers Directory', icon: Truck, count: suppliers.length },
          { id: 'components', label: 'Component Catalog', icon: Cpu, count: components.length },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setSearch('');
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '12px 18px',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid var(--acid-lime)' : '2px solid transparent',
                color: isActive ? 'var(--warm-ivory)' : 'var(--titanium)',
                fontWeight: isActive ? 700 : 500,
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all var(--transition-fast)',
              }}
            >
              <Icon size={16} color={isActive ? 'var(--acid-lime)' : 'var(--titanium)'} />
              <span>{tab.label}</span>
              <span
                style={{
                  fontSize: '0.675rem',
                  padding: '1px 6px',
                  borderRadius: '10px',
                  background: isActive ? 'rgba(214, 255, 67, 0.15)' : 'var(--deep-graphite)',
                  color: isActive ? 'var(--acid-lime)' : 'var(--titanium)',
                  fontWeight: 700,
                }}
              >
                {tab.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Tab 1: Service Centers */}
      {activeTab === 'centers' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {serviceCenters.map(sc => (
            <div key={sc.id} className="glass-panel" style={{ padding: '22px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <span className="badge badge-accent" style={{ marginBottom: '6px' }}>
                    {sc.code}
                  </span>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--warm-ivory)' }}>
                    {cleanDisplayLabel(sc.name, 'Service Center')}
                  </h3>
                </div>
                <span className="badge badge-success">OPERATIONAL</span>
              </div>

              <div style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <MapPin size={14} color="var(--acid-lime)" />
                  <span>{sc.address || ''}, {sc.city}, {sc.state}</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Clock size={14} color="var(--titanium)" />
                  <span>Operating Hours: {sc.operating_hours || '08:00 - 20:00'}</span>
                </div>
              </div>

              <div style={{
                background: 'var(--deep-graphite)',
                padding: '12px 14px',
                borderRadius: 'var(--radius-sm)',
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '12px',
              }}>
                <div>
                  <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                    Bay Capacity
                  </div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 750, color: 'var(--warm-ivory)', fontFamily: 'var(--font-mono)' }}>
                    {sc.capacity} Bays
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                    Hub Manager
                  </div>
                  <div style={{ fontSize: '0.85rem', fontWeight: 650, color: 'var(--warm-ivory)' }}>
                    {sc.manager_name || 'Assigned Manager'}
                  </div>
                </div>
              </div>

              {sc.specializations && (
                <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                  <strong style={{ color: 'var(--muted-ivory)' }}>Specializations: </strong>
                  {cleanDisplayLabel(sc.specializations, 'Not provided')}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Tab 2: Mechanics & Workload */}
      {activeTab === 'mechanics' && (
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Mechanic</th>
                <th>Employee ID</th>
                <th>Service Hub</th>
                <th>Specialization</th>
                <th>Shift</th>
                <th>Hourly Rate</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {mechanics.map(m => (
                <tr key={m.id}>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--warm-ivory)' }}>
                      {cleanDisplayLabel(m.name, `Mechanic ${m.employee_id}`)}
                    </div>
                    <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                      {Number(m.experience_years) > 0
                        ? `${m.experience_years} ${Number(m.experience_years) === 1 ? 'year' : 'years'} experience`
                        : 'Experience not provided'}
                    </div>
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>
                    {m.employee_id}
                  </td>
                  <td>
                    {m.service_center_name || 'Assigned Hub'}
                  </td>
                  <td>
                    <span style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                      {cleanDisplayLabel(m.specialization, 'Not provided')}
                    </span>
                  </td>
                  <td>
                    <span className="badge badge-neutral">
                      {m.shift}
                    </span>
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>
                    ₹{Number(m.hourly_rate ?? 450).toLocaleString('en-IN', {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })}/hr
                  </td>
                  <td>
                    <span className={`badge badge-${m.status === 'AVAILABLE' ? 'success' : m.status === 'BUSY' ? 'warning' : 'neutral'}`}>
                      {m.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Suppliers Directory */}
      {activeTab === 'suppliers' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {suppliers.map(sup => (
            <div key={sup.id} className="glass-panel" style={{ padding: '22px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <span className="badge badge-accent" style={{ marginBottom: '6px' }}>
                    {sup.code}
                  </span>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--warm-ivory)' }}>
                    {sup.name}
                  </h3>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px', background: 'rgba(214, 255, 67, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
                  <Star size={13} fill="var(--acid-lime)" color="var(--acid-lime)" />
                  <span style={{ fontSize: '0.75rem', fontWeight: 750, color: 'var(--acid-lime)' }}>
                    {sup.rating ? Number(sup.rating).toFixed(1) : '4.8'}
                  </span>
                </div>
              </div>

              <div style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div><strong>Contact: </strong>{sup.contact_person || 'Commercial Team'}</div>
                <div><strong>Email: </strong>{sup.email || 'N/A'}</div>
                <div><strong>Location: </strong>{sup.city}, {sup.state}</div>
                <div><strong>GSTIN: </strong><span style={{ fontFamily: 'var(--font-mono)' }}>{sup.gstin || 'N/A'}</span></div>
              </div>

              <div style={{
                background: 'var(--deep-graphite)',
                padding: '12px 14px',
                borderRadius: 'var(--radius-sm)',
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '12px',
              }}>
                <div>
                  <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                    Lead Time
                  </div>
                  <div style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--warm-ivory)', fontFamily: 'var(--font-mono)' }}>
                    {sup.lead_time_days || 4} Days
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.675rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                    Payment Terms
                  </div>
                  <div style={{ fontSize: '0.85rem', fontWeight: 650, color: 'var(--warm-ivory)' }}>
                    {sup.payment_terms || 'Net 30'}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 4: Component Catalog */}
      {activeTab === 'components' && (
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Component System</th>
                <th>Category</th>
                <th>Service Interval (KM)</th>
                <th>Service Interval (Days)</th>
                <th>Lifespan (KM)</th>
                <th>Criticality</th>
                <th>Compatibility</th>
              </tr>
            </thead>
            <tbody>
              {components.map(c => (
                <tr key={c.id}>
                  <td>
                    <div style={{ fontWeight: 750, color: 'var(--warm-ivory)' }}>
                      {c.name}
                    </div>
                    {c.notes && (
                      <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                        {c.notes}
                      </div>
                    )}
                  </td>
                  <td>
                    <span className="badge badge-neutral">
                      {c.category}
                    </span>
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                    {c.service_interval_km ? `${c.service_interval_km.toLocaleString()} km` : 'Condition-based'}
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>
                    {c.service_interval_days ? `${c.service_interval_days} days` : 'N/A'}
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>
                    {c.typical_lifespan_km ? `${c.typical_lifespan_km.toLocaleString()} km` : 'Permanent'}
                  </td>
                  <td>
                    <span className={`badge badge-${c.criticality === 'CRITICAL' ? 'danger' : c.criticality === 'HIGH' ? 'warning' : 'neutral'}`}>
                      {c.criticality}
                    </span>
                  </td>
                  <td style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                    {c.compatible_types || 'All Vehicles'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

