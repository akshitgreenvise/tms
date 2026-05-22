
const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const TOKEN_KEY = 'transformer_iq_token';

export function resolveApiAssetUrl(url) {
  if (!url) return '';
  if (/^https?:\/\//i.test(url) || url.startsWith('data:')) return url;
  return `${API_BASE}${url.startsWith('/') ? url : `/${url}`}`;
}

function getWebSocketBase() {
  const url = new URL(API_BASE);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  url.pathname = '';
  url.search = '';
  url.hash = '';
  return url.toString().replace(/\/$/, '');
}

function getAuthHeader() {
  const token = localStorage.getItem(TOKEN_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    mode: 'cors',
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeader(),
      ...options.headers,
    },
    ...options,
  });

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(body?.detail || response.statusText || 'API error');
    error.status = response.status;
    throw error;
  }
  return body;
}

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export async function login(email, password) {
  return request('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchBrandingByEmail(email) {
  return request(`/api/v1/auth/branding?email=${encodeURIComponent(email)}`);
}

export async function fetchMe() {
  return request('/api/v1/auth/me');
}

export async function fetchDashboardSummary() {
  return request('/api/v1/dashboard/summary');
}

export async function fetchTransformers() {
  return request('/api/v1/transformers');
}

export async function fetchTransformerReading(unitId) {
  return request(`/api/v1/transformers/${encodeURIComponent(unitId)}/readings/latest`);
}

export function createTransformerReadingSocket(unitId) {
  const token = getToken();
  const url = new URL(`${getWebSocketBase()}/api/v1/transformers/${encodeURIComponent(unitId)}/readings/live`);
  if (token) {
    url.searchParams.set('token', token);
  }
  return new WebSocket(url);
}

export async function fetchUsers() {
  return request('/api/v1/users');
}

export async function updateUserStatus(userId, isActive) {
  return request(`/api/v1/users/${encodeURIComponent(userId)}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ is_active: isActive }),
  });
}

export async function createUserInvite(payload) {
  return request('/api/v1/users', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateUserRole(userId, roleName) {
  return request(`/api/v1/users/${encodeURIComponent(userId)}/role`, {
    method: 'PATCH',
    body: JSON.stringify({ role_name: roleName }),
  });
}
