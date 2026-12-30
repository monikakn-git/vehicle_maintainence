import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Bell,
  AlertTriangle,
  AlertOctagon,
  Info,
  CheckCheck,
  CheckCircle2,
  ExternalLink,
  Filter,
  Search,
  RefreshCw
} from 'lucide-react';

export default function AlertsView({ onSelectView }) {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [severityFilter, setSeverityFilter] = useState('');
  const [resolvedFilter, setResolvedFilter] = useState('false');
  const [search, setSearch] = useState('');

  useEffect(() => {
    fetchAlerts();
  }, [severityFilter, resolvedFilter]);

  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const params = { per_page: 50 };
      if (severityFilter) params.severity = severityFilter;
      if (resolvedFilter) params.is_resolved = resolvedFilter;
      const res = await api.getAlerts(params);
      setAlerts(res.alerts || res.items || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleMarkRead = async (alertId) => {
    try {
      await api.markAlertRead(alertId);
      setAlerts(alerts.map(a => a.id === alertId ? { ...a, is_read: true } : a));
    } catch (err) {
      console.error(err);
    }
  };

  const handleResolve = async (alertId) => {
    try {
      await api.resolveAlert(alertId);
      if (resolvedFilter === 'false') {
        setAlerts(alerts.filter(a => a.id !== alertId));
      } else {
        setAlerts(alerts.map(a => a.id === alertId ? { ...a, is_resolved: true } : a));
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllAlertsRead();
      fetchAlerts();
    } catch (err) {
      console.error(err);
    }
  };

  const filteredAlerts = alerts.filter(a =>
    !search ||
    a.title.toLowerCase().includes(search.toLowerCase()) ||
    a.message.toLowerCase().includes(search.toLowerCase()) ||
    (a.vehicle_reg && a.vehicle_reg.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Bell size={24} color="var(--accent)" />
            Alerts & Notification Center
          </h1>
          <p>
            Real-time fleet maintenance warnings, component failure risks, expiring documents, and stock deficits.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button className="btn btn-secondary" onClick={handleMarkAllRead}>
            <CheckCheck size={16} /> Mark All as Read
          </button>
          <button className="btn btn-secondary" onClick={fetchAlerts} title="Refresh alerts">
            <RefreshCw size={16} />
          </button>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '20px' }}>
        <div style={{ position: 'relative', flex: 1, minWidth: '260px' }}>
          <Search
            size={16}
            color="var(--text-dim)"
            style={{ position: 'absolute', left: '12px', top: '12px' }}
          />
          <input
            type="text"
            className="search-input"
            style={{ width: '100%', paddingLeft: '36px' }}
            placeholder="Search alerts by title, description or vehicle..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="filter-select"
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical Only</option>
          <option value="WARNING">Warnings</option>
          <option value="INFO">Informational</option>
        </select>
        <select
          className="filter-select"
          value={resolvedFilter}
          onChange={(e) => setResolvedFilter(e.target.value)}
        >
          <option value="false">Active / Unresolved</option>
          <option value="true">Resolved History</option>
          <option value="">All Statuses</option>
        </select>
      </div>

      {/* Alerts List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {loading ? (
          <div className="glass-panel" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-dim)' }}>
            Loading active system alerts...
          </div>
        ) : filteredAlerts.length === 0 ? (
          <div className="glass-panel" style={{ padding: '48px', textAlign: 'center', color: 'var(--text-dim)' }}>
            <CheckCircle2 size={36} color="var(--green)" style={{ margin: '0 auto 12px' }} />
            <div style={{ fontSize: '1rem', fontWeight: 650, color: 'var(--text-main)' }}>
              All Clear. No Unresolved Alerts
            </div>
            <p style={{ fontSize: '0.825rem', marginTop: '4px' }}>
              All vehicles, inventory levels, and maintenance schedules operating within configured thresholds.
            </p>
          </div>
        ) : (
          filteredAlerts.map(alert => {
            const isCritical = alert.severity === 'CRITICAL';
            const isWarning = alert.severity === 'WARNING';
            const Icon = isCritical ? AlertOctagon : isWarning ? AlertTriangle : Info;
            const accentColor = isCritical ? 'var(--crimson)' : isWarning ? 'var(--amber)' : 'var(--accent)';

            return (
              <div
                key={alert.id}
                className="glass-panel"
                style={{
                  padding: '18px 22px',
                  display: 'flex',
                  alignItems: 'flex-start',
                  justifyContent: 'space-between',
                  borderLeft: `4px solid ${accentColor}`,
                  opacity: alert.is_read ? 0.82 : 1,
                  background: alert.is_read ? 'var(--bg-card)' : 'var(--bg-surface-elevated)',
                  gap: '16px',
                }}
              >
                <div style={{ display: 'flex', gap: '16px', flex: 1 }}>
                  <div
                    style={{
                      width: '36px',
                      height: '36px',
                      borderRadius: 'var(--radius-sm)',
                      background: isCritical ? 'var(--crimson-soft)' : isWarning ? 'var(--amber-soft)' : 'var(--accent-soft)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <Icon size={20} color={accentColor} />
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span className={`badge badge-${alert.severity.toLowerCase()}`}>
                        {alert.severity}
                      </span>
                      <span className="badge badge-neutral" style={{ fontSize: '0.65rem' }}>
                        {alert.alert_type.replace(/_/g, ' ')}
                      </span>
                      {alert.vehicle_reg && (
                        <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--text-main)' }}>
                          {alert.vehicle_reg}
                        </span>
                      )}
                      <span style={{ fontSize: '0.72rem', color: 'var(--text-dim)' }}>
                        {alert.created_at ? new Date(alert.created_at).toLocaleString() : ''}
                      </span>
                    </div>
                    <h3 style={{ fontSize: '0.975rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                      {alert.title}
                    </h3>
                    <p style={{ fontSize: '0.825rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                      {alert.message}
                    </p>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                  {alert.action_url && (
                    <button
                      className="btn btn-primary btn-sm"
                      onClick={() => {
                        const view = alert.action_url.replace('/', '');
                        if (onSelectView) onSelectView(view);
                      }}
                    >
                      Inspect <ExternalLink size={12} />
                    </button>
                  )}
                  {!alert.is_read && (
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleMarkRead(alert.id)}
                      title="Mark as read"
                    >
                      Mark read
                    </button>
                  )}
                  {!alert.is_resolved && (
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleResolve(alert.id)}
                      title="Resolve issue"
                    >
                      Resolve
                    </button>
                  )}
                  {alert.is_resolved && (
                    <span className="badge badge-success">RESOLVED</span>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

