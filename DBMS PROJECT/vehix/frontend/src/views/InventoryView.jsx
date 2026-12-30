import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Package,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Plus,
  Search,
  Filter,
  Layers,
  MapPin,
  CheckCircle2,
} from 'lucide-react';

function displayInventoryLabel(value) {
  if (typeof value !== 'string') return value || '';
  const label = value.trim().replace(/^synthetic\s+/i, '');
  return label ? `${label.charAt(0).toUpperCase()}${label.slice(1)}` : '';
}

function displayPartNumber(value) {
  return typeof value === 'string' ? value.replace(/^SYN-/i, '') : value;
}

function isSampleInventoryData({ inventory, parts, serviceCenters }) {
  return [
    ...inventory.map((item) => [item.part_name, item.service_center_name]),
    ...parts.map((part) => [part.name, part.brand, part.description]),
    ...serviceCenters.map((center) => [center.name]),
  ].some((values) => values.some(
    (value) => typeof value === 'string' && /\bsynthetic\b|\[synthetic\]/i.test(value)
  ));
}

export default function InventoryView({ onSelectView }) {
  const [activeTab, setActiveTab] = useState('inventory'); // 'inventory' | 'parts' | 'suppliers'
  const [inventory, setInventory] = useState([]);
  const [parts, setParts] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [lowStockOnly, setLowStockOnly] = useState(false);

  // Restock / Movement Modal
  const [showMoveModal, setShowMoveModal] = useState(false);
  const [moveForm, setMoveForm] = useState({
    spare_part_id: '',
    service_center_id: '',
    movement_type: 'RECEIVED',
    quantity: 10,
    unit_cost: 500,
    reason: 'Replenishment order',
  });
  const [serviceCenters, setServiceCenters] = useState([]);
  const [hasSampleData, setHasSampleData] = useState(false);
  const canLogStockMovement = parts.length > 0 && serviceCenters.length > 0;

  useEffect(() => {
    loadData();
  }, [lowStockOnly]);

  const loadData = async () => {
    setLoading(true);
    try {
      const params = {};
      if (lowStockOnly) params.low_stock = 'true';
      const [invRes, partsRes, supRes, scRes] = await Promise.all([
        api.getInventory(params).catch(() => ({ inventory: [] })),
        api.getSpareParts().catch(() => ({ spare_parts: [] })),
        api.getSuppliers().catch(() => ({ suppliers: [] })),
        api.getServiceCenters().catch(() => ({ service_centers: [] })),
      ]);
      const inventoryRows = invRes.inventory || [];
      const partRows = partsRes.spare_parts || [];
      const centerRows = scRes.service_centers || [];
      setInventory(inventoryRows);
      setParts(partRows);
      setSuppliers(supRes.suppliers || []);
      setServiceCenters(centerRows);
      setHasSampleData(isSampleInventoryData({
        inventory: inventoryRows,
        parts: partRows,
        serviceCenters: centerRows,
      }));

      if (partRows.length > 0) setMoveForm(f => ({ ...f, spare_part_id: partRows[0].id }));
      if (centerRows.length > 0) setMoveForm(f => ({ ...f, service_center_id: centerRows[0].id }));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleStockMovement = async (e) => {
    e.preventDefault();
    try {
      await api.recordStockMovement(moveForm);
      setShowMoveModal(false);
      loadData();
    } catch (err) {
      alert(err.message || 'Failed to update stock');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Package size={28} color="var(--purple)" /> Spare Parts & Inventory Matrix
          </h1>
          <p>Multi-hub stock levels, reorder threshold triggers, batch tracking and supplier directory</p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={() => setShowMoveModal(true)}
            className="btn btn-primary btn-sm"
            disabled={!canLogStockMovement}
            title={!canLogStockMovement ? 'Add a spare part and service center before logging stock.' : undefined}
          >
            <Plus size={14} /> Log Stock Movement
          </button>
        </div>
      </div>

      {hasSampleData && (
        <div className="inventory-sample-notice" role="note" aria-label="Demo data, not live stock">
          Demo data <span aria-hidden="true">·</span> Not live stock
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="tabs-nav">
        <button
          onClick={() => setActiveTab('inventory')}
          className={`tab-btn ${activeTab === 'inventory' ? 'active' : ''}`}
        >
          <Layers size={16} /> Hub Stock Matrix ({inventory.length})
        </button>
        <button
          onClick={() => setActiveTab('parts')}
          className={`tab-btn ${activeTab === 'parts' ? 'active' : ''}`}
        >
          <Package size={16} /> Parts Master Catalog ({parts.length})
        </button>
        <button
          onClick={() => setActiveTab('suppliers')}
          className={`tab-btn ${activeTab === 'suppliers' ? 'active' : ''}`}
        >
          <MapPin size={16} /> Approved Suppliers ({suppliers.length})
        </button>
      </div>

      {/* Tab 1: Hub Stock Matrix */}
      {activeTab === 'inventory' && (
        <>
          <div className="inventory-filter-row">
            <label className="inventory-filter-toggle">
              <input
                type="checkbox"
                checked={lowStockOnly}
                onChange={(e) => setLowStockOnly(e.target.checked)}
                className="inventory-filter-checkbox"
              />
              <span>Show Low-Stock Warnings Only</span>
            </label>
          </div>

          <div className="glass-panel table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Part Number</th>
                  <th>Description</th>
                  <th>Service Center</th>
                  <th>Bin Location</th>
                  <th>Available Quantity</th>
                  <th>Reorder Level</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {inventory.map((item) => {
                  const isLow = item.is_low_stock || item.quantity <= (item.reorder_threshold || 5);
                  return (
                    <tr key={item.id}>
                      <td className="font-mono" style={{ fontWeight: 700, color: 'var(--text-main)' }}>
                        {displayPartNumber(item.part_number)}
                      </td>
                      <td style={{ color: 'var(--text-main)', fontWeight: 600 }}>{displayInventoryLabel(item.part_name)}</td>
                      <td>{displayInventoryLabel(item.service_center_name) || 'Central Hub'}</td>
                      <td className="font-mono">{item.bin_location || 'RACK-A-01'}</td>
                      <td>
                        <span style={{ fontSize: '1rem', fontWeight: 800, color: isLow ? 'var(--crimson)' : 'var(--text-main)' }}>
                          {item.quantity}
                        </span>{' '}
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>units</span>
                      </td>
                      <td>{item.reorder_threshold || 5} units</td>
                      <td>
                        {isLow ? (
                          <span className="badge badge-crimson">
                            <AlertTriangle size={12} /> REORDER REQUIRED
                          </span>
                        ) : (
                          <span className="badge badge-emerald">
                            <CheckCircle2 size={12} /> IN STOCK
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* Tab 2: Spare Parts Catalog */}
      {activeTab === 'parts' && (
        <div className="glass-panel table-responsive">
          <table className="data-table">
            <thead>
              <tr>
                <th>Part Number</th>
                <th>Part Name</th>
                <th>Category</th>
                <th>Brand</th>
                <th>Unit Cost</th>
                <th>Min Threshold</th>
              </tr>
            </thead>
            <tbody>
              {parts.map((part) => (
                <tr key={part.id}>
                  <td className="font-mono" style={{ fontWeight: 700, color: 'var(--accent)' }}>
                    {displayPartNumber(part.part_number)}
                  </td>
                  <td style={{ color: 'var(--text-main)', fontWeight: 600 }}>{displayInventoryLabel(part.name)}</td>
                  <td>
                    <span className="badge badge-muted">{part.category}</span>
                  </td>
                  <td>{part.brand || 'OEM'}</td>
                  <td style={{ fontWeight: 700, color: 'var(--text-main)' }}>₹{Number(part.unit_cost || 0).toLocaleString('en-IN')}</td>
                  <td>{part.reorder_threshold} {part.unit}s</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Suppliers */}
      {activeTab === 'suppliers' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: '20px' }}>
          {suppliers.map((sup) => (
            <div key={sup.id} className="glass-panel" style={{ padding: '22px', borderRadius: 'var(--radius-lg)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-main)' }}>{sup.name}</h3>
                <span className="badge badge-accent">{sup.code}</span>
              </div>
              <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                Contact: <strong style={{ color: 'var(--text-main)' }}>{sup.contact_person}</strong> · {sup.phone}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.775rem', color: 'var(--text-dim)', borderTop: '1px solid var(--border-subtle)', paddingTop: '10px' }}>
                <span>Location: {sup.city}, {sup.state}</span>
                <span>Terms: {sup.payment_terms || 'Net 30'}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Stock Movement Modal */}
      {showMoveModal && (
        <div className="modal-overlay" onClick={() => setShowMoveModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <Package size={20} color="var(--purple)" />
                <span>Log Inventory Movement</span>
              </div>
              <button onClick={() => setShowMoveModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleStockMovement} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {!canLogStockMovement && (
                <p className="empty-state" role="status">
                  Add at least one spare part and service center before recording a stock movement.
                </p>
              )}
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Spare Part</label>
                <select
                  value={moveForm.spare_part_id}
                  onChange={(e) => setMoveForm({ ...moveForm, spare_part_id: e.target.value })}
                  className="select-field"
                  required
                  disabled={!parts.length}
                >
                  {!parts.length && <option value="">No spare parts available</option>}
                  {parts.map((p) => (
                    <option key={p.id} value={p.id}>
                      {displayPartNumber(p.part_number)} — {displayInventoryLabel(p.name)} (₹{Number(p.unit_cost || 0).toLocaleString('en-IN')})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Target Service Center Hub</label>
                <select
                  value={moveForm.service_center_id}
                  onChange={(e) => setMoveForm({ ...moveForm, service_center_id: e.target.value })}
                  className="select-field"
                  required
                  disabled={!serviceCenters.length}
                >
                  {!serviceCenters.length && <option value="">No service centers available</option>}
                  {serviceCenters.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {displayInventoryLabel(sc.name)} ({sc.city})
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Movement Type</label>
                  <select
                    value={moveForm.movement_type}
                    onChange={(e) => setMoveForm({ ...moveForm, movement_type: e.target.value })}
                    className="select-field"
                  >
                    <option value="RECEIVED">RECEIVED (Restock)</option>
                    <option value="ISSUED">ISSUED (Used in Service)</option>
                    <option value="ADJUSTED">ADJUSTED (Audit Reconciliation)</option>
                    <option value="RETURNED">RETURNED</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Quantity</label>
                  <input
                    type="number"
                    min="1"
                    value={moveForm.quantity}
                    onChange={(e) => setMoveForm({ ...moveForm, quantity: parseInt(e.target.value) || 1 })}
                    className="input-field"
                  />
                </div>
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Reason / Purchase Order Ref</label>
                <input
                  type="text"
                  placeholder="PO-2026-9901 / Monthly restocking"
                  value={moveForm.reason}
                  onChange={(e) => setMoveForm({ ...moveForm, reason: e.target.value })}
                  className="input-field"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowMoveModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={!canLogStockMovement}>
                  Commit Movement
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
