import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  UserCheck,
  Search,
  Plus,
  Shield,
  Key,
  Mail,
  Phone,
  Clock,
  X,
  CheckCircle2,
  XCircle
} from 'lucide-react';

export default function UsersView() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    role: 'FLEET_MANAGER',
    phone: '',
  });
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    fetchUsers();
  }, [roleFilter]);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const params = { per_page: 50 };
      if (roleFilter) params.role = roleFilter;
      const res = await api.getUsers(params);
      setUsers(res.users || res.items || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!formData.username || !formData.email || !formData.password || !formData.full_name) {
      setErrorMsg('Please complete all required fields.');
      return;
    }
    setSaving(true);
    setErrorMsg('');
    try {
      await api.createUser(formData);
      setShowAddModal(false);
      setFormData({
        username: '',
        email: '',
        password: '',
        full_name: '',
        role: 'FLEET_MANAGER',
        phone: '',
      });
      fetchUsers();
    } catch (err) {
      setErrorMsg(err.message || 'Failed to create user account.');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (user) => {
    try {
      await api.updateUser(user.id, { is_active: !user.is_active });
      setUsers(users.map(u => u.id === user.id ? { ...u, is_active: !u.is_active } : u));
    } catch (err) {
      console.error(err);
    }
  };

  const filteredUsers = users.filter(u =>
    !search ||
    u.username.toLowerCase().includes(search.toLowerCase()) ||
    u.full_name.toLowerCase().includes(search.toLowerCase()) ||
    u.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <UserCheck size={24} color="var(--acid-lime)" />
            User Administration & RBAC
          </h1>
          <p>
            System users, roles, authenticated operator credentials, and operational permissions.
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => {
            setErrorMsg('');
            setShowAddModal(true);
          }}
        >
          <Plus size={16} /> Add System User
        </button>
      </div>

      {/* Filter Toolbar */}
      <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
        <div style={{ position: 'relative', flex: 1, maxWidth: '400px' }}>
          <Search
            size={16}
            color="var(--titanium)"
            style={{ position: 'absolute', left: '12px', top: '12px' }}
          />
          <input
            type="text"
            className="search-input"
            style={{ width: '100%', paddingLeft: '36px' }}
            placeholder="Search by username, full name, email..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="filter-select"
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
        >
          <option value="">All System Roles</option>
          <option value="ADMIN">ADMIN</option>
          <option value="FLEET_MANAGER">FLEET_MANAGER</option>
          <option value="SERVICE_MANAGER">SERVICE_MANAGER</option>
          <option value="MECHANIC">MECHANIC</option>
          <option value="INVENTORY_MANAGER">INVENTORY_MANAGER</option>
          <option value="VEHICLE_OWNER">VEHICLE_OWNER</option>
        </select>
      </div>

      {/* Users Table */}
      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Operator</th>
              <th>Username</th>
              <th>System Role</th>
              <th>Contact Info</th>
              <th>Last Active</th>
              <th>Account Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan="7" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                  Loading user records...
                </td>
              </tr>
            ) : filteredUsers.length === 0 ? (
              <tr>
                <td colSpan="7" style={{ textAlign: 'center', padding: '36px', color: 'var(--titanium)' }}>
                  No users found matching query.
                </td>
              </tr>
            ) : (
              filteredUsers.map(u => (
                <tr key={u.id}>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--warm-ivory)' }}>
                      {u.full_name}
                    </div>
                    <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                      ID #{u.id}
                    </div>
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                    {u.username}
                  </td>
                  <td>
                    <span className={`badge badge-${u.role === 'ADMIN' ? 'danger' : u.role.includes('MANAGER') ? 'accent' : 'neutral'}`}>
                      {u.role}
                    </span>
                  </td>
                  <td>
                    <div style={{ fontSize: '0.8rem', color: 'var(--muted-ivory)' }}>
                      {u.email}
                    </div>
                    <div style={{ fontSize: '0.725rem', color: 'var(--titanium)' }}>
                      {u.phone || 'N/A'}
                    </div>
                  </td>
                  <td style={{ fontSize: '0.75rem', color: 'var(--titanium)' }}>
                    {u.last_login ? new Date(u.last_login).toLocaleString() : 'Never'}
                  </td>
                  <td>
                    <span className={`badge badge-${u.is_active ? 'success' : 'danger'}`}>
                      {u.is_active ? 'ACTIVE' : 'SUSPENDED'}
                    </span>
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleToggleActive(u)}
                    >
                      {u.is_active ? 'Suspend' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Add User Modal */}
      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-dialog" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Create System Operator Account</h3>
              <button
                onClick={() => setShowAddModal(false)}
                style={{ background: 'transparent', border: 'none', color: 'var(--titanium)', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleCreateUser}>
              <div className="modal-body">
                {errorMsg && <div className="login-error">{errorMsg}</div>}
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                    Full Legal Name *
                  </label>
                  <input
                    type="text"
                    className="search-input"
                    style={{ width: '100%' }}
                    placeholder="e.g. Ramesh Kumar"
                    value={formData.full_name}
                    onChange={e => setFormData({ ...formData, full_name: e.target.value })}
                    required
                  />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Username *
                    </label>
                    <input
                      type="text"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="e.g. ramesh.kumar"
                      value={formData.username}
                      onChange={e => setFormData({ ...formData, username: e.target.value })}
                      required
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      System Role *
                    </label>
                    <select
                      className="filter-select"
                      style={{ width: '100%' }}
                      value={formData.role}
                      onChange={e => setFormData({ ...formData, role: e.target.value })}
                    >
                      <option value="ADMIN">ADMIN</option>
                      <option value="FLEET_MANAGER">FLEET_MANAGER</option>
                      <option value="SERVICE_MANAGER">SERVICE_MANAGER</option>
                      <option value="MECHANIC">MECHANIC</option>
                      <option value="INVENTORY_MANAGER">INVENTORY_MANAGER</option>
                      <option value="VEHICLE_OWNER">VEHICLE_OWNER</option>
                    </select>
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Email Address *
                    </label>
                    <input
                      type="email"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="user@vehix.io"
                      value={formData.email}
                      onChange={e => setFormData({ ...formData, email: e.target.value })}
                      required
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                      Password *
                    </label>
                    <input
                      type="password"
                      className="search-input"
                      style={{ width: '100%' }}
                      placeholder="••••••••"
                      value={formData.password}
                      onChange={e => setFormData({ ...formData, password: e.target.value })}
                      required
                    />
                  </div>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--muted-ivory)', marginBottom: '6px' }}>
                    Contact Phone Number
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
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setShowAddModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Creating...' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

