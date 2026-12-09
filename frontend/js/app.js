/**
 * Main Application Bootstrapper — coordinates Public Website & Practice Management Shell.
 */

import { authState, restoreSession } from './auth.js';
import { showToast } from './components.js';
import { renderAppShell } from './dashboard.js';
import { renderPublicPage } from './public.js';

const publicShell = document.getElementById('public-shell');
const workspaceShell = document.getElementById('workspace-shell');
const publicContent = document.getElementById('public-content');

let currentPublicView = 'home';
let currentWorkspaceTab = 'overview';
let userHasNavigated = false;
let latestNavSeq = 0;

function updateHeaderAuthButtons() {
    const loggedIn = Boolean(authState.user);
    document.getElementById('header-open-portal-btn')?.classList.toggle('hidden', !loggedIn);
    document.getElementById('header-client-login-btn')?.classList.toggle('hidden', loggedIn);
    document.getElementById('header-emp-login-btn')?.classList.toggle('hidden', loggedIn);
}

async function navigatePublic(view, isInitial = false) {
    if (!isInitial) userHasNavigated = true;
    const seq = ++latestNavSeq;
    currentPublicView = view || 'home';
    workspaceShell.classList.add('hidden');
    publicShell.classList.remove('hidden');
    document.getElementById('pub-mobile-nav')?.classList.add('hidden');
    updateHeaderAuthButtons();
    await renderPublicPage(currentPublicView, publicContent, enterWorkspace);
    if (seq !== latestNavSeq) return;
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function enterWorkspace(user, initialTab = 'overview') {
    userHasNavigated = true;
    latestNavSeq++;
    if (user) authState.user = user;
    if (!authState.user) return navigatePublic('client-login');
    currentWorkspaceTab = initialTab;
    publicShell.classList.add('hidden');
    workspaceShell.classList.remove('hidden');
    renderAppShell(
        workspaceShell,
        currentWorkspaceTab,
        (nextTab) => enterWorkspace(authState.user, nextTab),
        () => navigatePublic('home')
    );
}

document.getElementById('pub-mobile-menu-btn')?.addEventListener('click', () => {
    document.getElementById('pub-mobile-nav')?.classList.toggle('hidden');
});

document.getElementById('header-open-portal-btn')?.addEventListener('click', () => {
    enterWorkspace(authState.user, 'overview');
});

window.addEventListener('ssvs:unauthorized', () => {
    authState.user = null;
    showToast('Session expired or unauthorized. Please sign in again.', 'warning');
    navigatePublic('client-login');
});

document.addEventListener('click', (e) => {
    const navBtn = e.target.closest('[data-public-nav]');
    if (navBtn) {
        navigatePublic(navBtn.getAttribute('data-public-nav'));
    }
});

(async function init() {
    const user = await restoreSession();
    updateHeaderAuthButtons();
    if (!userHasNavigated) {
        if (user && window.location.hash === '#workspace') {
            enterWorkspace(user, 'overview');
        } else {
            await navigatePublic('home', true);
        }
    }
    document.body.dataset.appReady = 'true';
})();
