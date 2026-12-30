import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Settings,
  Database,
  Sliders,
  Download,
  CheckCircle2,
  Server,
  RefreshCw,
  FileSpreadsheet
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function SettingsView() {
  const { user } = useAuth();
  const [metrics, setMetrics] = useState(null);
  const [modelStatus, setModelStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSystemInfo();
  }, []);

  const loadSystemInfo = async () => {
    setLoading(true);
    try {
      const [data, status] = await Promise.all([
        api.getDashboardMetrics(),
        api.getPredictionModelStatus(),
      ]);
      setMetrics(data);
      setModelStatus(status);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleExportCsv = (endpointName, filename) => {
    const token = localStorage.getItem('vehix_token');
    fetch(`/api/v1/reports/export/${endpointName}`, {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(res => res.blob())
      .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
      })
      .catch(err => console.error(err));
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Settings size={24} color="var(--acid-lime)" />
            System settings
          </h1>
          <p>
            Database status, prediction model readiness, and data exports.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={loadSystemInfo} title="Reload metrics">
          <RefreshCw size={15} /> Refresh System Status
        </button>
      </div>

      {/* Grid: 3 Sections */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '24px' }}>
        {/* Section 1: Relational Database Topology */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Database size={20} color="var(--acid-lime)" />
            <h2 style={{ fontSize: '1.15rem', fontWeight: 750, color: 'var(--warm-ivory)' }}>
              Relational Database Health
            </h2>
          </div>
          <p style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)' }}>
            VEHIX utilizes a 3NF normalized relational schema with 21 core entities, foreign key constraints, and transactional consistency.
          </p>

          <div style={{
            background: 'var(--deep-graphite)',
            padding: '16px',
            borderRadius: 'var(--radius-sm)',
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '14px',
          }}>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                Registered Vehicles
              </div>
              <div style={{ fontSize: '1.4rem', fontWeight: 750, fontFamily: 'var(--font-mono)', color: 'var(--warm-ivory)' }}>
                {metrics?.total_vehicles ?? 0}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                Active Services
              </div>
              <div style={{ fontSize: '1.4rem', fontWeight: 750, fontFamily: 'var(--font-mono)', color: 'var(--warm-ivory)' }}>
                {metrics?.active_jobs ?? 0}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                High-Risk Alerts
              </div>
              <div style={{ fontSize: '1.4rem', fontWeight: 750, fontFamily: 'var(--font-mono)', color: 'var(--signal-red)' }}>
                {metrics?.high_risk ?? 0}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--titanium)', textTransform: 'uppercase', fontWeight: 700 }}>
                Low-Stock Alerts
              </div>
              <div style={{ fontSize: '1.4rem', fontWeight: 750, fontFamily: 'var(--font-mono)', color: 'var(--signal-amber)' }}>
                {metrics?.low_stock_count ?? 0}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.8rem', color: 'var(--diagnostic-green)' }}>
            <CheckCircle2 size={16} />
            <span>Referential integrity enforced across 21 core relational tables.</span>
          </div>
        </div>

        {/* Predictive model readiness */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Sliders size={20} color="var(--acid-lime)" />
            <h2 style={{ fontSize: '1.15rem', fontWeight: 750, color: 'var(--warm-ivory)' }}>
              Predictive model readiness
            </h2>
          </div>
          <p style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)' }}>
            Review the training source and readiness of the currently loaded model.
          </p>

          <div style={{ padding: '12px 14px', background: 'var(--deep-graphite)', borderRadius: '4px', fontSize: '0.825rem', color: 'var(--muted-ivory)' }}>
            {modelStatus
              ? modelStatus.trained
                ? modelStatus.synthetic
                  ? `Prototype trained on ${Number(modelStatus.sample_count).toLocaleString()} examples across ${Number(modelStatus.synthetic_vehicle_count ?? modelStatus.vehicle_count).toLocaleString()} simulated vehicles.`
                  : `Trained on ${Number(modelStatus.sample_count).toLocaleString()} recorded inspections across ${Number(modelStatus.vehicle_count).toLocaleString()} vehicles.`
                : `${Number(modelStatus.sample_count || 0).toLocaleString()} labeled inspections available. Training requires at least ${Number(modelStatus.minimum_samples_required || 0)} records, both outcome classes, and five vehicles.`
              : 'Model status unavailable.'}
          </div>
          {modelStatus?.training_data_note && (
            <p style={{ fontSize: '0.75rem', color: 'var(--amber)' }}>
              {modelStatus.training_data_note}
            </p>
          )}
        </div>

        {/* Section 3: Data Exports (Formula Injection Protected) */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Download size={20} color="var(--acid-lime)" />
            <h2 style={{ fontSize: '1.15rem', fontWeight: 750, color: 'var(--warm-ivory)' }}>
              Data exports
            </h2>
          </div>
          <p style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)' }}>
            Download live operational records in sanitized CSV format with formula injection sanitization (CVE-2014-3524).
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <button
              className="btn btn-secondary"
              style={{ justifyContent: 'space-between', width: '100%' }}
              onClick={() => handleExportCsv('maintenance-costs', 'vehix_maintenance_costs.csv')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileSpreadsheet size={16} color="var(--acid-lime)" />
                <span>Maintenance Expenses & Invoices CSV</span>
              </div>
              <Download size={14} />
            </button>
            <button
              className="btn btn-secondary"
              style={{ justifyContent: 'space-between', width: '100%' }}
              onClick={() => handleExportCsv('fleet-summary', 'vehix_fleet_summary.csv')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileSpreadsheet size={16} color="var(--acid-lime)" />
                <span>Complete Vehicle Fleet Registry CSV</span>
              </div>
              <Download size={14} />
            </button>
            <button
              className="btn btn-secondary"
              style={{ justifyContent: 'space-between', width: '100%' }}
              onClick={() => handleExportCsv('inventory', 'vehix_inventory_report.csv')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileSpreadsheet size={16} color="var(--acid-lime)" />
                <span>Spare Parts Inventory & Valuations CSV</span>
              </div>
              <Download size={14} />
            </button>
          </div>
        </div>

        {/* Current account */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Server size={20} color="var(--acid-lime)" />
            <h2 style={{ fontSize: '1.15rem', fontWeight: 750, color: 'var(--warm-ivory)' }}>
              Current account
            </h2>
          </div>
          <p style={{ fontSize: '0.825rem', color: 'var(--muted-ivory)' }}>
            Signed-in account and access role.
          </p>

          <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ padding: '6px 10px', background: 'var(--deep-graphite)', borderRadius: '4px' }}>
              <strong>Name: </strong>{user?.full_name || user?.username || 'Unavailable'}
            </div>
            <div style={{ padding: '6px 10px', background: 'var(--deep-graphite)', borderRadius: '4px' }}>
              <strong>Username: </strong>{user?.username || 'Unavailable'}
            </div>
            <div style={{ padding: '6px 10px', background: 'var(--deep-graphite)', borderRadius: '4px' }}>
              <strong>Role: </strong>{user?.role?.replace(/_/g, ' ') || 'Unavailable'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

