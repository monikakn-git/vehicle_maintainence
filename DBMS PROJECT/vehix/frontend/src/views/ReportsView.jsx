import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  BarChart3,
  TrendingUp,
  PieChart,
  Users,
  Package,
  Activity,
  Download,
  FileSpreadsheet,
  CheckCircle2,
  Clock,
  Truck,
  ArrowRight
} from 'lucide-react';

export default function ReportsView({ onSelectView }) {
  const [fleetSummary, setFleetSummary] = useState(null);
  const [costs, setCosts] = useState(null);
  const [health, setHealth] = useState(null);
  const [inventoryVal, setInventoryVal] = useState(null);
  const [performance, setPerformance] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadReports();
  }, []);

  const loadReports = async () => {
    setLoading(true);
    try {
      const [fRes, cRes, hRes, iRes, pRes] = await Promise.all([
        api.getFleetReport().catch(() => null),
        api.getCostsReport().catch(() => null),
        api.getHealthReport().catch(() => null),
        api.getInventoryValuationReport().catch(() => null),
        api.getServicePerformance().catch(() => null),
      ]);
      setFleetSummary(fRes);
      setCosts(cRes);
      setHealth(hRes);
      setInventoryVal(iRes);
      setPerformance(pRes);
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
      .catch(err => console.error('Export failed:', err));
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <BarChart3 size={24} color="var(--acid-lime)" />
            Fleet Reports
          </h1>
          <p>
            Review maintenance costs, parts usage, and fleet status. Export reports as CSV.
          </p>
        </div>

        {/* CSV Export Actions (Formula Injection Protected) */}
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => handleExportCsv('maintenance-costs', 'vehix_maintenance_costs.csv')}
          >
            <Download size={14} color="var(--acid-lime)" /> Export Costs CSV
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => handleExportCsv('fleet-summary', 'vehix_fleet_summary.csv')}
          >
            <Download size={14} color="var(--acid-lime)" /> Export Fleet CSV
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => handleExportCsv('inventory', 'vehix_inventory_report.csv')}
          >
            <Download size={14} color="var(--acid-lime)" /> Export Inventory CSV
          </button>
        </div>
      </div>

      {/* Primary KPI Highlights */}
      <div className="metric-grid">
        <div className="metric-card">
          <span className="metric-label">Total Fleet Units</span>
          <div className="metric-value">{fleetSummary?.total_vehicles ?? 0}</div>
          <div className="metric-sub">Avg Odometer: {(fleetSummary?.average_odometer ?? 0).toLocaleString()} km</div>
        </div>
        <div className="metric-card">
          <span className="metric-label">Service Completion Rate</span>
          <div className="metric-value" style={{ color: 'var(--diagnostic-green)' }}>
            {performance?.completion_rate_pct ?? 0}%
          </div>
          <div className="metric-sub">{performance?.completed_services ?? 0} Completed Work Orders</div>
        </div>
        <div className="metric-card">
          <span className="metric-label">Schedule Overdue Rate</span>
          <div className="metric-value" style={{ color: 'var(--signal-amber)' }}>
            {performance?.overdue_rate_pct ?? 0}%
          </div>
          <div className="metric-sub">{performance?.overdue_schedules ?? 0} Overdue Tasks</div>
        </div>
        <div className="metric-card">
          <span className="metric-label">Inventory Valuation</span>
          <div className="metric-value" style={{ color: 'var(--acid-lime)' }}>
            ₹{((inventoryVal?.total_valuation ?? 0) / 100000).toFixed(2)} L
          </div>
          <div className="metric-sub">{inventoryVal?.low_stock_items_count ?? 0} items at reorder threshold</div>
        </div>
      </div>

      {/* Row 1: Powertrain Distribution & Monthly Expenditures */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(440px, 1fr))', gap: '22px', marginBottom: '24px' }}>
        {/* Powertrain Distribution */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--warm-ivory)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PieChart size={18} color="var(--acid-lime)" /> Fleet Powertrain & Fuel Distribution
          </h2>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {fleetSummary?.by_fuel_type ? (
              Object.entries(fleetSummary.by_fuel_type).map(([fuel, count]) => {
                const total = fleetSummary.total_vehicles ?? 0;
                const pct = total ? Math.round((count / total) * 100) : 0;
                return (
                  <div key={fuel}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '4px' }}>
                      <span style={{ fontWeight: 650, color: 'var(--warm-ivory)' }}>{fuel}</span>
                      <span style={{ color: 'var(--acid-lime)', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                        {count} Units ({pct}%)
                      </span>
                    </div>
                    <div style={{ height: '7px', background: 'var(--deep-graphite)', borderRadius: '999px', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${pct}%`, background: 'var(--acid-lime)' }} />
                    </div>
                  </div>
                );
              })
            ) : (
              <div style={{ color: 'var(--titanium)' }}>Loading fleet composition...</div>
            )}
          </div>
        </div>

        {/* Monthly Maintenance Expenditures Breakdown */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--warm-ivory)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <TrendingUp size={18} color="var(--acid-lime)" /> Monthly Maintenance Costs (Labor vs Parts)
          </h2>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '340px', overflowY: 'auto' }}>
            {costs?.monthly_trends?.length ? (
              costs.monthly_trends.slice(-6).map((item, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: '12px 14px',
                    background: 'var(--deep-graphite)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 750, color: 'var(--warm-ivory)', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
                      {item.month}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                      Labor: ₹{item.labor_cost.toLocaleString()} · Parts: ₹{item.parts_cost.toLocaleString()}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontWeight: 750, color: 'var(--acid-lime)', fontFamily: 'var(--font-mono)', fontSize: '0.9rem' }}>
                      ₹{item.total_cost.toLocaleString()}
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--muted-ivory)' }}>
                      {item.job_count} Services
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--titanium)' }}>No expenditure trends recorded.</div>
            )}
          </div>
        </div>
      </div>

      {/* Row 2: Top Spending Vehicles & Inventory by Category */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(440px, 1fr))', gap: '22px' }}>
        {/* Top Spending Vehicles */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--warm-ivory)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Truck size={18} color="var(--acid-lime)" /> Top Fleet Maintenance Expenditure by Vehicle
          </h2>

          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Vehicle Registration</th>
                  <th>Make / Model</th>
                  <th>Services</th>
                  <th>Total Spent (INR)</th>
                </tr>
              </thead>
              <tbody>
                {costs?.top_spending_vehicles?.length ? (
                  costs.top_spending_vehicles.slice(0, 5).map(v => (
                    <tr key={v.vehicle_id}>
                      <td style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                        {v.registration_number}
                      </td>
                      <td style={{ color: 'var(--muted-ivory)' }}>
                        {v.vehicle_name}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)' }}>
                        {v.service_count}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 750, color: 'var(--warm-ivory)' }}>
                        ₹{Number(v.total_spent).toLocaleString()}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="4" style={{ textAlign: 'center', color: 'var(--titanium)' }}>
                      No vehicle cost records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Inventory Valuation by Category */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 750, color: 'var(--warm-ivory)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Package size={18} color="var(--acid-lime)" /> Spare Parts Valuation by Category
          </h2>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {inventoryVal?.by_category?.length ? (
              inventoryVal.by_category.map(cat => (
                <div
                  key={cat.category}
                  style={{
                    padding: '10px 14px',
                    background: 'var(--deep-graphite)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div>
                    <span className="badge badge-neutral" style={{ fontSize: '0.7rem' }}>
                      {cat.category}
                    </span>
                    <span style={{ marginLeft: '10px', fontSize: '0.78rem', color: 'var(--titanium)' }}>
                      {cat.total_units} units in stock
                    </span>
                  </div>
                  <div style={{ fontWeight: 750, fontFamily: 'var(--font-mono)', color: 'var(--warm-ivory)', fontSize: '0.85rem' }}>
                    ₹{Number(cat.valuation).toLocaleString()}
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--titanium)' }}>No inventory valuation records found.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
