/**
 * Centralized typed API client for VEHIX.
 * Handles JWT authentication, bearer header injection, and typed endpoints.
 */

const API_BASE = '/api/v1';

export function getAuthToken() {
  return localStorage.getItem('vehix_token');
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem('vehix_token', token);
  } else {
    localStorage.removeItem('vehix_token');
  }
}

async function request(endpoint, options = {}) {
  const token = getAuthToken();
  const headers = {
    ...(options.headers || {}),
  };

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // If unauthorized and not on login endpoint, notify
    if (!endpoint.includes('/auth/login')) {
      console.warn('Session expired or unauthorized.');
    }
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    if (response.status === 429) {
      throw new Error('Too many attempts. Please wait before trying again.');
    }
    const errorMsg = data.error || data.message || `Request failed with status ${response.status}`;
    throw new Error(errorMsg);
  }

  return data;
}

// ─── API Endpoints ────────────────────────────────────────────────────────────

export const api = {
  // Auth
  login: (username, password, role) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password, role }),
    }),
  register: (data) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getProfile: () => request('/auth/me'),
  updateProfile: (data) =>
    request('/auth/me', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Dashboard
  getDashboardMetrics: () => request('/dashboard/metrics'),
  getDashboardActivity: () => request('/dashboard/recent-activity'),

  // Vehicles
  getVehicles: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/vehicles?${q}`);
  },
  getVehicle: (id) => request(`/vehicles/${id}`),
  createVehicle: (data) =>
    request('/vehicles', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateVehicle: (id, data) =>
    request(`/vehicles/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteVehicle: (id) =>
    request(`/vehicles/${id}`, {
      method: 'DELETE',
    }),
  getVehicleHistory: (vehicleId, params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/vehicles/${vehicleId}/history?${q}`);
  },
  getVehicleComponents: (vehicleId) => request(`/vehicles/${vehicleId}/components`),

  getDocumentFile: async (id) => {
    const token = getAuthToken();
    const response = await fetch(`${API_BASE}/documents/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.error || `Could not load document (${response.status})`);
    }
    return URL.createObjectURL(await response.blob());
  },

  // Owners
  getOwners: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/owners?${q}`);
  },
  getOwner: (id) => request(`/owners/${id}`),
  createOwner: (data) =>
    request('/owners', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateOwner: (id, data) =>
    request(`/owners/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteOwner: (id) =>
    request(`/owners/${id}`, {
      method: 'DELETE',
    }),

  // Predictions
  getPredictions: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/predictions?${q}`);
  },
  getPredictionModelStatus: () => request('/predictions/model-status'),
  runPredictionDemoTest: () =>
    request('/predictions/demo-test', { method: 'POST' }),
  trainPredictionModel: (source = 'recorded') =>
    request('/predictions/train', {
      method: 'POST',
      body: JSON.stringify({ source }),
    }),
  recordInspectionOutcome: (data) =>
    request('/predictions/inspection-outcomes', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  generateAssessment: (vehicleId, componentId) =>
    request('/predictions/assess', {
      method: 'POST',
      body: JSON.stringify({ vehicle_id: vehicleId, component_id: componentId }),
    }),
  inferVehicleRisk: (data) =>
    request('/predictions/infer', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  assessAllVehicles: () =>
    request('/predictions/assess-all', {
      method: 'POST',
    }),

  // Vehicle-specific maintenance forecast and grounded maintenance Q&A
  getMaintenanceAssistantContext: (vehicleId) =>
    request(`/maintenance-assistant/context?vehicle_id=${encodeURIComponent(vehicleId)}`),
  getMaintenanceAssistantHistory: (vehicleId) =>
    request(`/maintenance-assistant/history?vehicle_id=${encodeURIComponent(vehicleId)}`),
  analyzeVehicleMaintenance: (data) =>
    request('/maintenance-assistant/analyze', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  askMaintenanceAssistant: (data) =>
    request('/maintenance-assistant/ask', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Service Records
  getServiceRecords: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/service-records?${q}`);
  },
  getServiceRecord: (id) => request(`/service-records/${id}`),
  createServiceRecord: (data) =>
    request('/service-records', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateServiceRecord: (id, data) =>
    request(`/service-records/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  completeServiceRecord: (id, data) =>
    request(`/service-records/${id}/complete`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Maintenance Schedules
  getMaintenanceSchedules: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/maintenance?${q}`);
  },
  createMaintenanceSchedule: (data) =>
    request('/maintenance', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateMaintenanceSchedule: (id, data) =>
    request(`/maintenance/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  completeMaintenanceSchedule: (id, data) =>
    request(`/maintenance/${id}/complete`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Inventory & Parts
  getInventory: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/inventory?${q}`);
  },
  getMovements: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/inventory/movements?${q}`);
  },
  receiveStock: (data) =>
    request('/inventory/receive', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  issueStock: (data) =>
    request('/inventory/issue', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  adjustStock: (data) =>
    request('/inventory/adjust', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  recordStockMovement: (data) => {
    if (data.movement_type === 'RECEIVED') {
      return api.receiveStock(data);
    } else if (data.movement_type === 'ISSUED') {
      return api.issueStock(data);
    } else {
      return api.adjustStock(data);
    }
  },
  getSpareParts: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/spare-parts?${q}`);
  },
  createSparePart: (data) =>
    request('/spare-parts', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getSuppliers: () => request('/suppliers'),

  // Usage / Telemetry
  getUsage: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/usage?${q}`);
  },
  getUsageTrends: (vehicleId) => request(`/usage/vehicle/${vehicleId}/trends`),
  recordUsage: (data) =>
    request('/usage', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Documents
  getDocuments: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/documents?${q}`);
  },
  uploadDocument: (formData) =>
    request('/documents', {
      method: 'POST',
      body: formData,
    }),
  deleteDocument: (docId) =>
    request(`/documents/${docId}`, {
      method: 'DELETE',
    }),
  getDocumentDownloadUrl: (docId) => `${API_BASE}/documents/${docId}/download`,

  // Alerts
  getAlerts: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/alerts?${q}`);
  },
  getUnreadAlertsCount: () => request('/alerts/unread-count'),
  markAlertRead: (id) => request(`/alerts/${id}/read`, { method: 'PATCH' }),
  markAllAlertsRead: () => request('/alerts/mark-all-read', { method: 'POST' }),
  resolveAlert: (id) => request(`/alerts/${id}/resolve`, { method: 'PATCH' }),

  // Reports
  getFleetReport: () => request('/reports/fleet-summary'),
  getCostsReport: () => request('/reports/maintenance-costs'),
  getHealthReport: () => request('/reports/predictive-health'),
  getInventoryValuationReport: () => request('/reports/inventory-valuation'),
  getMechanicWorkloadReport: () => request('/reports/mechanic-workload'),
  getServicePerformance: () => request('/reports/service-performance'),

  // Service Centers & Mechanics
  getServiceCenters: () => request('/service-centers'),
  getMechanics: () => request('/mechanics'),
  getComponents: () => request('/components'),

  // Users (Admin)
  getUsers: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/users?${q}`);
  },
  createUser: (data) =>
    request('/users', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateUser: (id, data) =>
    request(`/users/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Audit Logs
  getAuditLogs: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/audit-logs?${q}`);
  },
};
