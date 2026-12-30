import React, { useState, useEffect } from 'react';
import { api } from '../api';
import DashboardVehicleChat from '../components/DashboardVehicleChat';
import DashboardPhoto from '../components/DashboardPhoto';
import {
  Truck,
  AlertTriangle,
  Wrench,
  Activity,
  Package,
  Calendar,
  CheckCircle2,
  Clock,
  ArrowRight,
  TrendingUp,
  RefreshCw,
  Users,
  FileText,
  Building2,
  ShieldAlert,
  Sliders
} from 'lucide-react';

function normalizeActivityResponse(response) {
  if (Array.isArray(response)) return response;
  if (!response || typeof response !== 'object') return [];
  if (Array.isArray(response.activities)) return response.activities;

  const logs = Array.isArray(response.recent_logs) ? response.recent_logs : [];
  const services = Array.isArray(response.recent_services)
    ? response.recent_services.map((service) => ({
        ...service,
        id: `service-${service.id}`,
        action: service.service_type || service.status || 'SERVICE',
        description: `${service.service_type || 'Service'} for ${service.vehicle_name || service.vehicle_reg || 'fleet vehicle'}`,
        user_name: service.mechanic_name || service.service_center_name || 'Service team',
        created_at: service.created_at || service.start_date,
      }))
    : [];

  return [...logs, ...services].sort((left, right) => (
    Date.parse(right.created_at || '') - Date.parse(left.created_at || '')
  ));
}

export default function DashboardView({ onSelectView, onRefreshData }) {
  const [metrics, setMetrics] = useState(null);
  const [monthlyCosts, setMonthlyCosts] = useState([]);
  const [riskDistribution, setRiskDistribution] = useState([]);
  const [inventoryStatus, setInventoryStatus] = useState(null);
  const [upcomingTasks, setUpcomingTasks] = useState([]);
  const [recentActivity, setRecentActivity] = useState([]);
  const [criticalAlerts, setCriticalAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAllDashboardData();
  }, []);

  const loadAllDashboardData = async () => {
    setLoading(true);
    try {
      const [mRes, actRes, costsRes, riskRes, invRes, upRes, alRes] = await Promise.all([
        api.getDashboardMetrics().catch(() => null),
        api.getDashboardActivity().catch(() => []),
        fetch('/api/v1/dashboard/monthly-costs', {
          headers: { Authorization: `Bearer ${localStorage.getItem('vehix_token')}` }
        }).then(r => r.json()).catch(() => []),
        fetch('/api/v1/dashboard/risk-distribution', {
          headers: { Authorization: `Bearer ${localStorage.getItem('vehix_token')}` }
        }).then(r => r.json()).catch(() => []),
        fetch('/api/v1/dashboard/inventory-status', {
          headers: { Authorization: `Bearer ${localStorage.getItem('vehix_token')}` }
        }).then(r => r.json()).catch(() => null),
        fetch('/api/v1/dashboard/upcoming-maintenance', {
          headers: { Authorization: `Bearer ${localStorage.getItem('vehix_token')}` }
        }).then(r => r.json()).catch(() => []),
        api.getAlerts({ per_page: 4, is_resolved: 'false' }).catch(() => ({ alerts: [] }))
      ]);

      setMetrics(mRes);
      setRecentActivity(normalizeActivityResponse(actRes));
      setMonthlyCosts(costsRes || []);
      setRiskDistribution(riskRes || []);
      setInventoryStatus(invRes);
      setUpcomingTasks(upRes || []);
      setCriticalAlerts(alRes.alerts || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  // Find max monthly cost for scaling SVG chart bars
  const maxCost = monthlyCosts.reduce((max, item) => Math.max(max, item.total_cost), 1);

  return (
    <div className="view-container">
      {/* View Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Activity size={24} color="var(--accent)" />
            Command Center Overview
          </h1>
          <p>
            Vehicle status, upcoming maintenance, active service work, and inventory levels.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={() => {
              loadAllDashboardData();
              if (onRefreshData) onRefreshData();
            }}
            className="btn btn-secondary btn-sm"
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Data
          </button>
          <button
            onClick={() => onSelectView('predictions')}
            className="btn btn-primary btn-sm"
          >
            <Activity size={15} /> Maintenance Risk
          </button>
        </div>
      </div>

      <section className="fleet-welcome" aria-label="Fleet overview welcome">
        <div className="fleet-welcome-copy">
          <span className="fleet-welcome-eyebrow">✨ YOUR FLEET, IN FOCUS</span>
          <h2>Keep every journey<br />running smoothly.</h2>
          <p>See what needs attention and keep your vehicles moving with confidence.</p>
          <button type="button" className="fleet-welcome-action" onClick={() => onSelectView('vehicles')}>
            Explore your fleet <ArrowRight size={15} />
          </button>
        </div>
        <div className="fleet-welcome-image" role="img" aria-label="A car driving on an open road" />
        <div className="fleet-welcome-sticker" aria-hidden="true">🚚</div>
      </section>

      {/* Fleet KPI metrics */}
      <div className="metric-grid">
        {/* Metric 1: Total Registered Vehicles */}
        <div
          className="metric-card"
          onClick={() => onSelectView('vehicles')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">Registered Fleet</span>
            <Truck size={18} color="var(--accent)" />
          </div>
          <div className="metric-value">
            {metrics?.total_vehicles || 0}
          </div>
          <div className="metric-sub" style={{ display: 'flex', gap: '10px' }}>
            <span style={{ color: 'var(--diagnostic-green)' }}>
              ● {metrics?.fleet?.active ?? 0} Active
            </span>
            <span style={{ color: 'var(--signal-amber)' }}>
              {metrics?.in_service ?? 0} In Bay
            </span>
          </div>
        </div>

        {/* Metric 2: Vehicles Due for Service Soon */}
        <div
          className="metric-card"
          onClick={() => onSelectView('maintenance')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">Due for Service</span>
            <Calendar size={18} color="var(--signal-amber)" />
          </div>
          <div className="metric-value" style={{ color: 'var(--signal-amber)' }}>
            {metrics?.due_soon || 0}
          </div>
          <div className="metric-sub">
            <span style={{ color: 'var(--signal-red)', fontWeight: 700 }}>
              {metrics?.overdue || 0} Overdue Tasks
            </span>
          </div>
        </div>

        {/* Metric 3: High/Critical Component Risk */}
        <div
          className="metric-card"
          onClick={() => onSelectView('predictions')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">High-Risk Components</span>
            <AlertTriangle size={18} color="var(--signal-red)" />
          </div>
          <div className="metric-value" style={{ color: 'var(--signal-red)' }}>
            {metrics?.high_risk || 0}
          </div>
          <div className="metric-sub">
            <span>Requires inspection intervention</span>
          </div>
        </div>

        {/* Metric 4: Active Work Orders */}
        <div
          className="metric-card"
          onClick={() => onSelectView('services')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">Jobs in Progress</span>
            <Wrench size={18} color="var(--accent)" />
          </div>
          <div className="metric-value">
            {metrics?.active_jobs || 0}
          </div>
          <div className="metric-sub">
            <span style={{ color: 'var(--text-muted)' }}>
              {metrics?.available_mechanics ?? 0} / {metrics?.total_mechanics ?? 0} Mechanics Available
            </span>
          </div>
        </div>

        {/* Metric 5: Low-Stock Inventory Alerts */}
        <div
          className="metric-card"
          onClick={() => onSelectView('inventory')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">Low Stock Parts</span>
            <Package size={18} color={metrics?.low_stock_count > 0 ? 'var(--amber)' : 'var(--text-dim)'} />
          </div>
          <div className="metric-value" style={{ color: metrics?.low_stock_count > 0 ? 'var(--amber)' : 'var(--text-main)' }}>
            {metrics?.low_stock_count || 0}
          </div>
          <div className="metric-sub">
            <span>Below reorder threshold</span>
          </div>
        </div>

        {/* Metric 6: Expiring Documents */}
        <div
          className="metric-card"
          onClick={() => onSelectView('documents')}
          style={{ cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="metric-label">Expiring Documents</span>
            <FileText size={18} color="var(--text-dim)" />
          </div>
          <div className="metric-value">
            {metrics?.expiring_docs || 0}
          </div>
          <div className="metric-sub">
            <span>Next 30 days renewal window</span>
          </div>
        </div>
      </div>

      <DashboardVehicleChat />

      {/* Main Grid: Analytical Charts and Live Operational Feeds */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.4fr) minmax(0, 1fr)', gap: '20px', marginBottom: '24px' }}>
        {/* Left Column: Monthly Maintenance Expenditure (Database Aggregated) */}
        <div className="glass-panel dashboard-photo-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <DashboardPhoto dashboard="workOrders" variant="panel" />
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--text-main)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <TrendingUp size={18} color="var(--accent)" /> Monthly Maintenance Expenditure
              </h2>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                Historical fleet repair and parts investment across past 12 months (INR)
              </p>
            </div>
            <button onClick={() => onSelectView('reports')} className="btn btn-secondary btn-sm">
              Full Analytics <ArrowRight size={13} />
            </button>
          </div>

          {/* Bar Chart Visualization */}
          {monthlyCosts.length === 0 ? (
            <div style={{ height: '220px', display: 'grid', placeItems: 'center', color: 'var(--text-dim)', fontSize: '0.85rem' }}>
              No service records found for the period.
            </div>
          ) : (
            <div style={{ height: '220px', display: 'flex', alignItems: 'flex-end', gap: '10px', paddingTop: '20px', borderBottom: '1px solid var(--border-subtle)' }}>
              {monthlyCosts.map((item, idx) => {
                const heightPct = Math.max(10, Math.min(100, Math.round((item.total_cost / maxCost) * 100)));
                return (
                  <div
                    key={idx}
                    style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}
                    title={`${item.month_label}: INR ${item.total_cost.toLocaleString()} (${item.service_count} services)`}
                  >
                    <div style={{ fontSize: '0.65rem', color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
                      ₹{Math.round(item.total_cost / 1000)}k
                    </div>
                    <div
                      style={{
                        width: '100%',
                        height: `${heightPct}%`,
                        background: 'linear-gradient(180deg, var(--accent) 0%, rgba(37, 99, 235, 0.25) 100%)',
                        borderRadius: '3px 3px 0 0',
                        transition: 'height 0.3s ease',
                      }}
                    />
                    <div style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                      {item.month_label.slice(5)}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-dim)' }}>
            <span>Source: SQL service_records aggregation</span>
            <span style={{ color: 'var(--accent)', fontWeight: 600 }}>
              Total 30-Day Spend: ₹{metrics?.maintenance_cost ? Number(metrics.maintenance_cost).toLocaleString() : '0'}
            </span>
          </div>
        </div>

        {/* Right Column: Component Risk Distribution */}
        <div className="glass-panel dashboard-photo-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <DashboardPhoto dashboard="maintenanceAI" variant="panel" />
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--text-main)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldAlert size={18} color="var(--amber)" /> Component Risk Profiles
              </h2>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                Rule-based diagnostic risk breakdown across active fleet
              </p>
            </div>
            <button onClick={() => onSelectView('predictions')} className="btn btn-secondary btn-sm">
              Assessments <ArrowRight size={13} />
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {riskDistribution.map(r => {
              const count = r.count;
              const total = riskDistribution.reduce((acc, x) => acc + x.count, 0) || 1;
              const pct = Math.round((count / total) * 100);
              const color = r.risk === 'CRITICAL' ? 'var(--crimson)' : r.risk === 'HIGH' ? 'var(--amber)' : r.risk === 'MODERATE' ? 'var(--accent)' : 'var(--green)';

              return (
                <div key={r.risk} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ fontWeight: 650, color }}>{r.risk} RISK</span>
                    <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-dim)' }}>
                      {count} components ({pct}%)
                    </span>
                  </div>
                  <div style={{ height: '6px', background: 'var(--bg-surface-elevated)', borderRadius: '999px', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${pct}%`, background: color }} />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Quick Critical Alerts Stream */}
          <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '14px', marginTop: '4px' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-dim)', textTransform: 'uppercase', marginBottom: '8px' }}>
              Active System Warnings
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {criticalAlerts.slice(0, 2).map(alert => (
                <div
                  key={alert.id}
                  onClick={() => onSelectView('alerts')}
                  style={{
                    padding: '8px 12px',
                    background: 'var(--bg-surface-elevated)',
                    borderLeft: `3px solid ${alert.severity === 'CRITICAL' ? 'var(--crimson)' : 'var(--amber)'}`,
                    borderRadius: 'var(--radius-sm)',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ fontSize: '0.8rem', fontWeight: 650, color: 'var(--text-main)' }}>
                    {alert.title}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {alert.message}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Lower Grid: Upcoming Maintenance Timeline + Recent Activity */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.2fr) minmax(0, 1fr)', gap: '20px' }}>
        {/* Upcoming Maintenance Timeline */}
        <div className="glass-panel dashboard-photo-panel" style={{ padding: '24px' }}>
          <DashboardPhoto dashboard="schedule" variant="panel" />
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--text-main)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Calendar size={18} color="var(--accent)" /> Upcoming Maintenance Schedule
              </h2>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                Scheduled service tasks due in the next 14 days
              </p>
            </div>
            <button onClick={() => onSelectView('maintenance')} className="btn btn-secondary btn-sm">
              Open Planner <ArrowRight size={13} />
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {upcomingTasks.length === 0 ? (
              <div style={{ padding: '32px 12px', textAlign: 'center', color: 'var(--text-dim)', fontSize: '0.85rem' }}>
                No maintenance tasks scheduled for the next 14 days.
              </div>
            ) : (
              upcomingTasks.slice(0, 4).map(task => (
                <div
                  key={task.id}
                  style={{
                    padding: '12px 14px',
                    background: 'var(--bg-surface-elevated)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)', fontSize: '0.85rem' }}>
                      {task.task_name}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                      {task.vehicle_name || 'Fleet Vehicle'} ({task.vehicle_reg}) · {task.service_center_name || 'Regional Hub'}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.78rem', fontFamily: 'var(--font-mono)', fontWeight: 700, color: task.status === 'OVERDUE' ? 'var(--crimson)' : 'var(--accent)' }}>
                      Due: {task.due_date || 'N/A'}
                    </div>
                    <span className={`badge badge-${task.priority === 'URGENT' ? 'danger' : task.priority === 'HIGH' ? 'warning' : 'neutral'}`} style={{ fontSize: '0.62rem' }}>
                      {task.priority}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Recent Audit / Operational Activity Feed */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--text-main)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Clock size={18} color="var(--accent)" /> Recent Activity Stream
              </h2>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                Auditable database operations, vehicle dispatches, and inventory logs
              </p>
            </div>
            <button onClick={() => onSelectView('audit')} className="btn btn-secondary btn-sm">
              Audit Logs <ArrowRight size={13} />
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {recentActivity.length === 0 ? (
              <div style={{ padding: '32px 12px', textAlign: 'center', color: 'var(--text-dim)', fontSize: '0.85rem' }}>
                No recent activity records logged.
              </div>
            ) : (
              recentActivity.slice(0, 5).map(act => (
                <div
                  key={act.id}
                  style={{
                    padding: '10px 12px',
                    background: 'var(--bg-surface-elevated)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div>
                    <div style={{ fontSize: '0.8rem', fontWeight: 650, color: 'var(--text-main)' }}>
                      {act.description}
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-dim)' }}>
                      By {act.user_name || 'System Operator'} · {act.created_at ? new Date(act.created_at).toLocaleTimeString() : ''}
                    </div>
                  </div>
                  <span className="badge badge-neutral" style={{ fontSize: '0.62rem' }}>
                    {act.action}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
