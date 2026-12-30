import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  FileText,
  Upload,
  Download,
  AlertTriangle,
  CheckCircle2,
  Calendar,
  Truck,
  Shield,
  FileCheck,
  Trash2,
} from 'lucide-react';

export default function DocumentsView({ onSelectView }) {
  const [documents, setDocuments] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fileError, setFileError] = useState('');
  const [deleteError, setDeleteError] = useState('');
  const [deletingDocumentId, setDeletingDocumentId] = useState(null);
  const [filterType, setFilterType] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);

  // Upload Form
  const [uploadForm, setUploadForm] = useState({
    vehicle_id: '',
    document_type: 'INSURANCE',
    document_number: '',
    issuing_authority: '',
    expiry_date: '',
    notes: '',
  });
  const [selectedFile, setSelectedFile] = useState(null);

  useEffect(() => {
    loadDocuments();
    loadVehicles();
  }, [filterType]);

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterType) params.document_type = filterType;
      const res = await api.getDocuments(params);
      setDocuments(res.documents || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadVehicles = async () => {
    try {
      const res = await api.getVehicles({ per_page: 50 });
      setVehicles(res.vehicles || []);
      if (res.vehicles?.length > 0) setUploadForm(f => ({ ...f, vehicle_id: res.vehicles[0].id }));
    } catch (err) {
      console.error(err);
    }
  };

  const handleViewFile = async (doc) => {
    setFileError('');
    const viewer = window.open('about:blank', '_blank');
    if (!viewer) {
      setFileError('Allow pop-ups to view this document.');
      return;
    }
    viewer.opener = null;
    try {
      const url = await api.getDocumentFile(doc.id);
      viewer.location.href = url;
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (err) {
      viewer.close();
      setFileError(err.message || 'Could not open the document.');
    }
  };

  const handleRemoveDocument = async (doc) => {
    if (!window.confirm(`Remove "${doc.original_filename}" from the document vault?`)) return;

    setDeleteError('');
    setDeletingDocumentId(doc.id);
    try {
      await api.deleteDocument(doc.id);
      setDocuments((currentDocuments) => currentDocuments.filter((item) => item.id !== doc.id));
    } catch (err) {
      setDeleteError(err.message || 'Could not remove the document.');
    } finally {
      setDeletingDocumentId(null);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      alert('Please choose a document file (PDF or Image)');
      return;
    }
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('vehicle_id', uploadForm.vehicle_id);
    formData.append('document_type', uploadForm.document_type);
    formData.append('document_number', uploadForm.document_number);
    formData.append('issuing_authority', uploadForm.issuing_authority);
    if (uploadForm.expiry_date) formData.append('expiry_date', uploadForm.expiry_date);
    formData.append('notes', uploadForm.notes);

    try {
      await api.uploadDocument(formData);
      setShowUploadModal(false);
      setSelectedFile(null);
      loadDocuments();
    } catch (err) {
      alert(err.message || 'Failed to upload document');
    }
  };

  return (
    <div className="view-container">
      {/* Header */}
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <FileText size={28} color="var(--amber)" /> Compliance & Document Vault
          </h1>
          <p>Registration certificates, commercial insurance policies, pollution control and warranties</p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button onClick={() => setShowUploadModal(true)} className="btn btn-primary btn-sm">
            <Upload size={14} /> Upload Document
          </button>
        </div>
      </div>

      {fileError && <p className="login-error" role="alert">{fileError}</p>}
      {deleteError && <p className="login-error" role="alert">{deleteError}</p>}

      {/* Filter Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '22px', flexWrap: 'wrap' }}>
        {[
          { label: 'All Documents', val: '' },
          { label: 'Insurance Policies', val: 'INSURANCE' },
          { label: 'Registration (RC)', val: 'RC' },
          { label: 'Pollution (PUC)', val: 'PUC' },
          { label: 'Invoices & Warranty', val: 'INVOICE' },
        ].map((tab) => (
          <button
            key={tab.label}
            onClick={() => setFilterType(tab.val)}
            style={{
              padding: '8px 16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid',
              borderColor: filterType === tab.val ? 'var(--cyan)' : 'var(--border-subtle)',
              background: filterType === tab.val ? 'rgba(0, 229, 255, 0.1)' : 'transparent',
              color: filterType === tab.val ? 'var(--cyan)' : 'var(--text-muted)',
              fontSize: '0.825rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Documents Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
        {documents.map((doc) => {
          const isExpired = doc.is_expired;
          const isInsurance = doc.document_type === 'INSURANCE';
          const isRC = doc.document_type === 'RC';

          return (
            <div
              key={doc.id}
              className="glass-panel"
              style={{
                padding: '22px',
                borderRadius: 'var(--radius-lg)',
                borderTop: isExpired ? '3px solid var(--crimson)' : '3px solid var(--amber)',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                  <span className={`badge ${isInsurance ? 'badge-cyan' : isRC ? 'badge-purple' : 'badge-amber'}`}>
                    {doc.document_type}
                  </span>
                  {doc.expiry_date && (
                    <span className={`badge ${isExpired ? 'badge-crimson' : 'badge-emerald'}`} style={{ fontSize: '0.675rem' }}>
                      {isExpired ? 'EXPIRED' : `VALID UNTIL ${doc.expiry_date}`}
                    </span>
                  )}
                </div>

                <h3 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                  {doc.original_filename}
                </h3>

                <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                  Vehicle: <span className="font-mono" style={{ color: 'var(--text-main)', fontWeight: 700 }}>{doc.vehicle_reg}</span>
                </div>

                <div style={{ background: 'var(--bg-surface-elevated)', padding: '10px', borderRadius: 'var(--radius-sm)', fontSize: '0.75rem', color: 'var(--text-dim)', marginBottom: '16px' }}>
                  <div>Doc No: <strong style={{ color: 'var(--text-muted)' }}>{doc.document_number || 'N/A'}</strong></div>
                  <div>Authority: {doc.issuing_authority || 'N/A'}</div>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-subtle)', paddingTop: '12px' }}>
                <span style={{ fontSize: '0.725rem', color: 'var(--text-dim)' }}>
                  Size: {doc.file_size ? `${Math.round(doc.file_size / 1024)} KB` : 'N/A'}
                </span>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    type="button"
                    onClick={() => handleViewFile(doc)}
                    className="btn btn-secondary btn-sm"
                  >
                    <Download size={13} /> View File
                  </button>
                  <button
                    type="button"
                    onClick={() => handleRemoveDocument(doc)}
                    className="btn btn-danger btn-sm"
                    disabled={deletingDocumentId === doc.id}
                    aria-label={`Remove ${doc.original_filename}`}
                  >
                    <Trash2 size={13} /> {deletingDocumentId === doc.id ? 'Removing…' : 'Remove'}
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Upload Modal */}
      {showUploadModal && (
        <div className="modal-overlay" onClick={() => setShowUploadModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <Upload size={20} color="var(--amber)" />
                <span>Upload Compliance Document</span>
              </div>
              <button onClick={() => setShowUploadModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}>
                ✕
              </button>
            </div>

            <form onSubmit={handleUpload} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Target Vehicle *</label>
                <select
                  value={uploadForm.vehicle_id}
                  onChange={(e) => setUploadForm({ ...uploadForm, vehicle_id: e.target.value })}
                  className="select-field"
                >
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.registration_number} — {v.make} {v.model}
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Document Type</label>
                  <select
                    value={uploadForm.document_type}
                    onChange={(e) => setUploadForm({ ...uploadForm, document_type: e.target.value })}
                    className="select-field"
                  >
                    <option value="INSURANCE">Commercial Insurance</option>
                    <option value="RC">Registration Certificate (RC)</option>
                    <option value="PUC">Pollution Under Control (PUC)</option>
                    <option value="INVOICE">Service Invoice</option>
                    <option value="WARRANTY">Component Warranty</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Document Number</label>
                  <input
                    type="text"
                    placeholder="POL-2026-9901 / RC4412"
                    value={uploadForm.document_number}
                    onChange={(e) => setUploadForm({ ...uploadForm, document_number: e.target.value })}
                    className="input-field"
                    maxLength={100}
                    required
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Expiry Date</label>
                  <input
                    type="date"
                    value={uploadForm.expiry_date}
                    onChange={(e) => setUploadForm({ ...uploadForm, expiry_date: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Issuing Authority</label>
                  <input
                    type="text"
                    placeholder="RTO / Bajaj Allianz / Govt"
                    value={uploadForm.issuing_authority}
                    onChange={(e) => setUploadForm({ ...uploadForm, issuing_authority: e.target.value })}
                    className="input-field"
                  />
                </div>
              </div>

              <div>
                <label style={{ fontSize: '0.775rem', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Select File (PDF, PNG, JPG)</label>
                <input
                  type="file"
                  required
                  accept=".pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setSelectedFile(e.target.files[0])}
                  style={{ color: 'var(--text-main)', fontSize: '0.85rem' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowUploadModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Upload Vault File
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
