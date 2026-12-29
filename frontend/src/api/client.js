import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('seyonic_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const seyonicApi = {
  getHealth: () => apiClient.get('/health').then((r) => r.data),
  getSettingsStatus: () => apiClient.get('/settings/status').then((r) => r.data),
  getStats: () => apiClient.get('/stats').then((r) => r.data),
  getAgentsStatus: (incidentId) =>
    apiClient.get('/agents/status', { params: incidentId ? { incident_id: incidentId } : {} }).then((r) => r.data),
  getAgentRuns: (incidentId) =>
    apiClient.get('/agents/runs', { params: incidentId ? { incident_id: incidentId } : {} }).then((r) => r.data),
  getToolCalls: (incidentId) =>
    apiClient.get('/agents/tools', { params: incidentId ? { incident_id: incidentId } : {} }).then((r) => r.data),
  listIncidents: (params = {}) => apiClient.get('/incidents', { params }).then((r) => r.data),
  getIncident: (id) => apiClient.get(`/incidents/${id}`).then((r) => r.data),
  createIncident: (payload) => apiClient.post('/incidents', payload).then((r) => r.data),
  createSignal: (payload) => apiClient.post('/signals', payload).then((r) => r.data),
  investigateIncident: (id) => apiClient.post(`/incidents/${id}/investigate`).then((r) => r.data),
  getEvidence: (id) => apiClient.get(`/incidents/${id}/evidence`).then((r) => r.data),
  getTimeline: (id) => apiClient.get(`/incidents/${id}/timeline`).then((r) => r.data),
  getDependencies: (id) => apiClient.get(`/incidents/${id}/dependencies`).then((r) => r.data),
  getHypotheses: (id) => apiClient.get(`/incidents/${id}/hypotheses`).then((r) => r.data),
  getDiagnosis: (id) => apiClient.get(`/incidents/${id}/diagnosis`).then((r) => r.data),
  getRecommendations: (id) => apiClient.get(`/incidents/${id}/recommendations`).then((r) => r.data),
  getIncidentApprovalPackage: (id) => apiClient.get(`/incidents/${id}/approval-package`).then((r) => r.data),
  listApprovalPackages: (params = {}) => apiClient.get('/approval-packages', { params }).then((r) => r.data),
  submitApprovalDecision: (pkgId, payload) =>
    apiClient.post(`/approval-packages/${pkgId}/decision`, payload).then((r) => r.data),
  getPackageExportUrl: (pkgId, format = 'json') =>
    `${API_BASE}/approval-packages/${pkgId}/export?format=${format}`,
  listAudit: (params = {}) => apiClient.get('/audit', { params }).then((r) => r.data),
  getIncidentAudit: (id) => apiClient.get(`/audit/${id}`).then((r) => r.data),
  getAuditExportUrl: (format = 'json', incidentId) =>
    `${API_BASE}/audit/export?format=${format}${incidentId ? `&incident_id=${incidentId}` : ''}`,
  listScenarios: () => apiClient.get('/scenarios').then((r) => r.data),
  runScenario: (id) => apiClient.post(`/scenarios/${id}/run`).then((r) => r.data),
  login: (username, password) => apiClient.post('/auth/login', { username, password }).then((r) => r.data),
  getMe: () => apiClient.get('/auth/me').then((r) => r.data),
};
