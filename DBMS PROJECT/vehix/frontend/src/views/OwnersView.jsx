import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  Users,
  Search,
  Plus,
  Truck,
  Phone,
  Mail,
  MapPin,
  Building2,
  UserCheck,
  X,
  Edit2,
  CheckCircle2
} from 'lucide-react';

export default function OwnersView({ onSelectView }) {
  const [owners, setOwners] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [selectedOwner, setSelectedOwner] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    owner_type: 'CORPORATE',
    email: '',
    phone: '',
    address: '',
    city: '',
    state: '',
    pincode: '',
  });
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    fetchOwners();
  }, [page, search]);

  const fetchOwners = async () => {
    setLoading(true);
    try {
      const res = await api.getOwners({ page, per_page: 15, search });
      setOwners(res.items || []);
      setTotalPages(res.pages || 1);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOwner = async (owner) => {
    try {
      const details = await api.getOwner(owner.id);
      setSelectedOwner(details);
    } catch (err) {
      setSelectedOwner(owner);
    }
  };

  const handleSaveOwner = async (e) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      setErrorMsg('Owner name is required.');
      return;
    }
    setSaving(true);
    setErrorMsg('');
    try {
      await api.createOwner(formData);
      setShowAddModal(false);
      setFormData({
        name: '',
        owner_type: 'CORPORATE',
        email: '',
        phone: '',
        address: '',
        city: '',
        state: '',
        pincode: '',
      });
      fetchOwners();
    } catch (err) {
      setErrorMsg(err.message || 'Failed to save owner.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Users size={24} color="var(--acid-lime)" />
            Vehicle Owners Directory
          </h1>
          <p>
            Central registry of commercial fleets, logistics partners, and individual vehicle operators.
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => {
            setErrorMsg('');
            setShowAddModal(true);
          }}
        >
          <Plus size={16} /> Register New Owner
        </button>
      </div>

      {/* Search and Filters */}
      <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
        <div style={{ position: 'relative', flex: 1, maxWidth: '420px' }}>
          <Search
            size={16}
            color="var(--titanium)"
            style={{ position: 'absolute', left: '12px', top: '12px' }}
          />
          <input
            type="text"
            className="search-input"
            style={{ width: '100%', paddingLeft: '36px' }}
            placeholder="Search by owner name, city, phone, email..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </div>

      {/* Main Grid: Owners List + Details Panel */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: selectedOwner ? '1.2fr 0.8fr' : '1fr',
          gap: '20px',
        }}
      >
        {/* Table of Owners */}
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Owner Name</th>
                <th>Category</th>
                <th>Contact</th>
                <th>Location</th>
                <th>Fleet Count</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                    Loading owners registry...
                  </td>
                </tr>
              ) : owners.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                    No vehicle owners found.
                  </td>
                </tr>
              ) : (
                owners.map((owner) => {
                  const isSelected = selectedOwner?.id === owner.id;
                  return (
                    <tr
                      key={owner.id}
                      style={{
                        background: isSelected ? 'rgba(214, 255, 67, 0.08)' : undefined,
                        cursor: 'pointer',
                      }}
                      onClick={() => handleSelectOwner(owner)}
                    >
                      <td>
                        <div style={{ fontWeight: 700, color: 'var(--warm-ivory)' }}>
                          {owner.name}
                        </div>
                        <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                          ID: #{owner.id}
                        </div>
                      </td>
                      <td>
                        <span className={`badge badge-${owner.owner_type === 'FLEET' ? 'accent' : owner.owner_type === 'CORPORATE' ? 'info' : 'neutral'}`}>
                          {owner.owner_type}
                        </span>
                      </td>
                      <td>
                        <div style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                          {owner.phone || 'N/A'}
                        </div>
                        <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                          {owner.email || 'N/A'}
                        </div>
                      </td>
                      <td>
                        <div style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                          {owner.city ? `${owner.city}, ${owner.state}` : 'Unspecified'}
                        </div>
                      </td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Truck size={14} color="var(--acid-lime)" />
                          <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                            {owner.vehicle_count || 0}
                          </span>
                        </div>
                      </td>
                      <td>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSelectOwner(owner);
                          }}
                        >
                          View Fleet
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>

          {/* Pagination */}
          {totalPages > 1 && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '12px 16px',
                borderTop: '1px solid var(--border-subtle)',
                background: 'var(--deep-graphite)',
              }}
            >
              <span style={{ fontSize: '0.78rem', color: 'var(--titanium)' }}>
                Page {page} of {totalPages}
              </span>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  className="btn btn-secondary btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage(p => p - 1)}
                >
                  Previous
                </button>
                <button
                  className="btn btn-secondary btn-sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage(p => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Selected Owner Detail Drawer */}
        {selectedOwner && (
          <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <span className="badge badge-accent" style={{ marginBottom: '6px' }}>
                  {selectedOwner.owner_type} PARTNER
                </span>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 750, color: 'var(--warm-ivory)' }}>
                  {selectedOwner.name}
                </h2>
                <div style={{ fontSize: '0.78rem', color: 'var(--titanium)' }}>
                  Account Reference #{selectedOwner.id}
                </div>
              </div>
              <button
                onClick={() => setSelectedOwner(null)}
                style={{ background: 'transparent', border: 'none', color: 'var(--titanium)', cursor: 'pointer' }}
                aria-label="Close details"
              >
                <X size={18} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.85rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--muted-ivory)' }}>
                <Phone size={15} color="var(--acid-lime)" />
                <span>{selectedOwner.phone || 'No phone recorded'}</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--muted-ivory)' }}>
                <Mail size={15} color="var(--acid-lime)" />
                <span>{selectedOwner.email || 'No email recorded'}</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--muted-ivory)' }}>
                <MapPin size={15} color="var(--acid-lime)" />
                <span>{selectedOwner.address || ''} {selectedOwner.city} {selectedOwner.state} {selectedOwner.pincode}</span>
              </div>
            </div>

            {/* Associated Fleet Vehicles */}
            <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '16px' }}>
              <div style={{ fontSize: '0.78rem', fontWeight: 750, color: 'var(--titanium)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '12px' }}>
                Associated Fleet Vehicles ({selectedOwner.vehicles?.length || selectedOwner.vehicle_count || 0})
              </div>
              {selectedOwner.vehicles && selectedOwner.vehicles.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '320px', overflowY: 'auto' }}>
                  {selectedOwner.vehicles.map(v => (
                    <div
                      key={v.id}
                      style={{
                        padding: '10px 12px',
                        background: 'var(--deep-graphite)',
                        borderRadius: 'var(--radius-sm)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 750, fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
                          {v.registration_number}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                          {v.make} {v.model} ({v.year})
                        </div>
                      </div>
                      <span className={`badge badge-${v.status.toLowerCase().replace('_', '-')}`} style={{ fontSize: '0.65rem' }}>
                        {v.status}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: '0.825rem', color: 'var(--titanium)', padding: '16px 0' }}>
                  No active vehicles registered to this owner account.
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Add Owner Modal */}
      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-dialog" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Register Vehicle Owner Account</h3>
              <button
                onClick={() => setShowAddModal(false)}
                style={{ background: 'transparent', border: 'none', color: 'var(--titanium)', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleSaveOwner}>
              <div className="modal-body">
                {errorMsg && <div className="login-error">{errorMsg}</div>}
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                    Owner / Company Name *
                  </label>
                  <input
                    type="text"
                    className="search-input"
                    style={{ width: '100%' }}
                    placeholder="Owner or organization name"
                    value={formData.name}
                    onChange={e => setFormData({ ...formData, name: e.target.value })}
                    required
                  />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Owner Type
                    </label>
                    <select
                      className="filter-select"
                      style={{ width: '100%' }}
                      value={formData.owner_type}
                      onChange={e => setFormData({ ...formData, owner_type: e.target.value })}
                    >
                      <option value="FLEET">FLEET (Multi-Vehicle Operator)</option>
                      <option value="CORPORATE">CORPORATE (Enterprise Account)</option>
                      <option value="INDIVIDUAL">INDIVIDUAL (Single Owner)</option>
                    </select>
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Phone Contact
                    </label>
                    <input
                      type="text"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="+91 98765 00000"
                      value={formData.phone}
                      onChange={e => setFormData({ ...formData, phone: e.target.value })}
                    />
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Email Address
                    </label>
                    <input
                      type="email"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="contact@company.com"
                      value={formData.email}
                      onChange={e => setFormData({ ...formData, email: e.target.value })}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      City
                    </label>
                    <input
                      type="text"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="e.g. Mumbai, Bengaluru"
                      value={formData.city}
                      onChange={e => setFormData({ ...formData, city: e.target.value })}
                    />
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      State
                    </label>
                    <input
                      type="text"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="e.g. Maharashtra"
                      value={formData.state}
                      onChange={e => setFormData({ ...formData, state: e.target.value })}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      PIN Code
                    </label>
                    <input
                      type="text"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="400051"
                      value={formData.pincode}
                      onChange={e => setFormData({ ...formData, pincode: e.target.value })}
                    />
                  </div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setShowAddModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Creating...' : 'Register Owner'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

