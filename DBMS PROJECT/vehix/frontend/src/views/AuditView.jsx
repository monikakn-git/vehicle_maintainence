import React, { useState, useEffect } from 'react';
import { api } from '../api';
import { ShieldCheck, History, Search, RefreshCw, Key, Database } from 'lucide-react';

export default function AuditView() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    loadLogs();
  }, []);

  const loadLogs = async () => {
    setLoading(true);
    try {
      const res = await api.getAuditLogs({ per_page: 50 });
      setLogs(res.audit_logs || []);
      setTotal(res.total || 0);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <ShieldCheck size={28} color="var(--emerald)" /> System Audit & Security Trail ({total})
          </h1>
          <p>Immutable event logging of all database mutations, status modifications, and security actions</p>
        </div>

        <button onClick={loadLogs} className="btn btn-secondary btn-sm">
          <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Trail
        </button>
      </div>

      {/* Logs Table */}
      <div className="glass-panel table-responsive">
        <table className="data-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Action</th>
              <th>Entity</th>
              <th>Actor</th>
              <th>Description</th>
              <th>IP Address</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  {log.created_at ? log.created_at.replace('T', ' ').slice(0, 19) : 'Just now'}
                </td>
                <td>
                  <span className="badge badge-cyan" style={{ fontSize: '0.7rem' }}>
                    {log.action}
                  </span>
                </td>
                <td style={{ fontWeight: 600, color: 'var(--text-main)' }}>
                  {log.entity_type} {log.entity_id ? `#${log.entity_id}` : ''}
                </td>
                <td style={{ color: 'var(--text-muted)' }}>{log.user_name || 'System'}</td>
                <td style={{ color: 'var(--text-main)', fontSize: '0.85rem' }}>{log.description}</td>
                <td className="font-mono" style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                  {log.ip_address || '127.0.0.1'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
