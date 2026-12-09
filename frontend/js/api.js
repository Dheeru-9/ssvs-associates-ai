/**
 * Centralized REST API client for SSVS Associates FastAPI backend.
 */

const TOKEN_STORAGE_KEY = 'ssvs_access_token';
const USER_STORAGE_KEY = 'ssvs_user_context';

export function getAuthToken() {
    return sessionStorage.getItem(TOKEN_STORAGE_KEY) || localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setSession(token, user) {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
    sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
}

export function clearSession() {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(USER_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
}

export function getCachedUser() {
    const raw = sessionStorage.getItem(USER_STORAGE_KEY) || localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    try {
        return JSON.parse(raw);
    } catch {
        return null;
    }
}

export async function apiRequest(path, options = {}) {
    const token = getAuthToken();
    const headers = { ...(options.headers || {}) };
    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
    }
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    const res = await fetch(path, { ...options, headers });

    if (res.status === 401 && path !== '/api/auth/login') {
        clearSession();
        window.dispatchEvent(new CustomEvent('ssvs:unauthorized'));
    }

    if (options.rawResponse) {
        if (!res.ok) {
            const errJson = await res.json().catch(() => ({ detail: res.statusText }));
            throw new Error(errJson.detail || 'Request failed');
        }
        return res;
    }

    const contentType = res.headers.get('content-type') || '';
    const data = contentType.includes('application/json') ? await res.json() : await res.text();
    if (!res.ok) {
        const msg = typeof data === 'object' && data?.detail ? data.detail : `HTTP ${res.status}`;
        throw new Error(msg);
    }
    return data;
}
