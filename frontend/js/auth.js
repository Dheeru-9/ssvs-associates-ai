/**
 * Authentication state controller for Client Login, Employee Login, Registration, and Session Refresh.
 */

import { apiRequest, clearSession, getAuthToken, getCachedUser, setSession } from './api.js';
import { showToast } from './components.js';

export const authState = {
    user: getCachedUser(),
    demoAccounts: [],
};

export async function restoreSession() {
    const token = getAuthToken();
    if (!token) {
        authState.user = null;
        return null;
    }
    try {
        const user = await apiRequest('/api/auth/me');
        authState.user = user;
        setSession(token, user);
        return user;
    } catch {
        clearSession();
        authState.user = null;
        return null;
    }
}

export async function loadDemoAccounts() {
    try {
        const res = await apiRequest('/api/auth/demo-accounts');
        authState.demoAccounts = res.enabled ? res.accounts || [] : [];
    } catch {
        authState.demoAccounts = [];
    }
    return authState.demoAccounts;
}

export async function loginWithPassword(email, password) {
    const res = await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
    });
    authState.user = res.user;
    setSession(res.access_token, res.user);
    showToast(`Welcome, ${res.user.full_name}`, 'success');
    return res.user;
}

export async function registerClientAccount(payload) {
    const res = await apiRequest('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify(payload),
    });
    authState.user = res.user;
    setSession(res.access_token, res.user);
    showToast('Client account registered and signed in.', 'success');
    return res.user;
}

export function logoutUser() {
    clearSession();
    authState.user = null;
    showToast('Signed out securely.', 'info');
}
