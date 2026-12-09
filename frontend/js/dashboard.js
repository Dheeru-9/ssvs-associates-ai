/**
 * Practice Management Shell (Sidebar, Header, Notifications, Profile) & Role-Specific Dashboards.
 */

import { apiRequest } from './api.js';
import { authState, logoutUser } from './auth.js';
import {
    escapeHtml,
    formatDate,
    formatINR,
    openModal,
    renderLoading,
    roleDisplayName,
    showToast,
} from './components.js';
import { renderAdminModule } from './modules/admin.js';
import { renderBillingModule } from './modules/billing.js';
import { renderClientsModule } from './modules/clients.js';
import { renderCommunicationModule } from './modules/communication.js';
import { renderComplianceModule } from './modules/compliance.js';
import { renderDocumentsModule } from './modules/documents.js';
import { renderEmployeesModule } from './modules/employees.js';
import { renderReportsModule } from './modules/reports.js';
import { renderTasksModule } from './modules/tasks.js';

export function getNavItemsForRole(roleCode) {
    const isInternal = ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(roleCode);
    const items = [
        { id: 'overview', label: 'Dashboard', icon: 'fa-gauge-high' },
        { id: 'clients', label: isInternal ? 'Clients' : (roleCode === 'business_client' ? 'Company Profile' : 'My Profile & KYC'), icon: 'fa-building-user' },
    ];
    if (roleCode === 'ceo_admin' || roleCode === 'chartered_accountant') {
        items.push({ id: 'employees', label: 'Employees & Teams', icon: 'fa-users-gear' });
    }
    items.push(
        { id: 'documents', label: 'Document Vault', icon: 'fa-folder-open' },
        { id: 'tasks', label: 'Tasks', icon: 'fa-list-check' },
        { id: 'compliance', label: 'CA Compliance & DSC', icon: 'fa-scale-balanced' }
    );
    if (['ceo_admin', 'chartered_accountant', 'individual_client', 'business_client'].includes(roleCode)) {
        items.push({ id: 'billing', label: 'Billing & Invoices', icon: 'fa-file-invoice-dollar' });
    }
    items.push(
        { id: 'communication', label: 'Requests & Messages', icon: 'fa-comments' },
        { id: 'reports', label: 'Reports & Analytics', icon: 'fa-chart-column' }
    );
    if (roleCode === 'ceo_admin') {
        items.push({ id: 'admin', label: 'Admin & Audit Logs', icon: 'fa-shield-halved' });
    }
    return items;
}

export function renderAppShell(container, activeTab, onSwitchTab, onExitToPublic) {
    const user = authState.user;
    if (!user) return;
    const navItems = getNavItemsForRole(user.role_code);

    container.innerHTML = `
        <div class="min-h-screen flex bg-slate-950 text-slate-100">
            <!-- Sidebar -->
            <aside id="app-sidebar" class="w-64 bg-brand-900 border-r border-slate-800 flex flex-col shrink-0 hidden lg:flex">
                <div class="h-16 px-5 border-b border-slate-800 flex items-center justify-between">
                    <div class="flex items-center gap-2.5">
                        <div class="w-9 h-9 rounded-lg bg-brand-gold text-brand-900 font-serif font-bold flex items-center justify-center">S</div>
                        <div>
                            <p class="font-serif font-bold text-sm text-white leading-tight">SSVS Associates</p>
                            <p class="text-[10px] text-brand-gold uppercase tracking-wider">${escapeHtml(roleDisplayName(user.role_code))}</p>
                        </div>
                    </div>
                </div>
                <nav class="flex-1 py-4 px-3 space-y-1 overflow-y-auto" id="sidebar-nav">
                    ${navItems.map(item => `
                        <button type="button" data-tab="${item.id}" class="sidebar-nav-btn w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition ${activeTab === item.id ? 'nav-item-active' : 'text-slate-300 hover:bg-slate-800/60 hover:text-white'}">
                            <i class="fa-solid ${item.icon} w-4 text-center"></i>
                            <span>${escapeHtml(item.label)}</span>
                        </button>
                    `).join('')}
                </nav>
                <div class="p-4 border-t border-slate-800 space-y-2 text-xs">
                    <button type="button" id="back-public-btn" class="w-full py-2 px-3 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-300 flex items-center justify-center gap-2">
                        <i class="fa-solid fa-globe"></i> Public Website
                    </button>
                    <button type="button" id="sidebar-logout-btn" class="w-full py-2 px-3 rounded-lg bg-rose-950/60 border border-rose-800/50 hover:bg-rose-900/60 text-rose-200 flex items-center justify-center gap-2">
                        <i class="fa-solid fa-right-from-bracket"></i> Sign Out
                    </button>
                </div>
            </aside>

            <!-- Main Content -->
            <div class="flex-1 flex flex-col min-w-0">
                <header class="h-16 bg-slate-900/90 backdrop-blur border-b border-slate-800 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
                    <div class="flex items-center gap-3">
                        <button type="button" id="mobile-menu-btn" class="lg:hidden p-2 rounded-lg bg-slate-800 text-slate-200">
                            <i class="fa-solid fa-bars"></i>
                        </button>
                        <h2 id="workspace-page-title" class="text-sm sm:text-base font-bold text-white">
                            ${escapeHtml(navItems.find(i => i.id === activeTab)?.label || 'Dashboard')}
                        </h2>
                    </div>

                    <div class="flex items-center gap-3">
                        <button type="button" id="notif-bell-btn" class="relative p-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-brand-gold" title="Notifications">
                            <i class="fa-solid fa-bell"></i>
                            <span id="notif-badge" class="hidden absolute -top-1 -right-1 w-4 h-4 rounded-full bg-brand-gold text-brand-900 text-[10px] font-bold flex items-center justify-center">0</span>
                        </button>
                        <button type="button" id="profile-menu-btn" class="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-brand-gold text-xs">
                            <span class="w-6 h-6 rounded-full bg-brand-gold/20 text-brand-gold font-bold flex items-center justify-center">${escapeHtml(user.full_name[0])}</span>
                            <span class="hidden sm:inline font-semibold text-slate-200">${escapeHtml(user.full_name)}</span>
                        </button>
                    </div>
                </header>

                <!-- Mobile nav drawer -->
                <div id="mobile-nav-drawer" class="hidden lg:hidden bg-brand-900 border-b border-slate-800 p-3 space-y-1">
                    ${navItems.map(item => `
                        <button type="button" data-tab="${item.id}" class="sidebar-nav-btn w-full flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-semibold ${activeTab === item.id ? 'nav-item-active' : 'text-slate-300'}">
                            <i class="fa-solid ${item.icon} w-4"></i><span>${escapeHtml(item.label)}</span>
                        </button>
                    `).join('')}
                    <button type="button" id="mobile-logout-btn" class="w-full py-2 px-3 rounded-lg bg-rose-950/60 text-rose-200 text-xs font-semibold text-left">Sign Out</button>
                </div>

                <main id="workspace-module-container" class="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto"></main>
            </div>
        </div>
    `;

    document.querySelectorAll('.sidebar-nav-btn').forEach((btn) => {
        btn.addEventListener('click', () => onSwitchTab(btn.getAttribute('data-tab')));
    });
    document.getElementById('mobile-menu-btn')?.addEventListener('click', () => {
        document.getElementById('mobile-nav-drawer')?.classList.toggle('hidden');
    });
    document.getElementById('back-public-btn')?.addEventListener('click', onExitToPublic);
    const doLogout = () => {
        logoutUser();
        onExitToPublic();
    };
    document.getElementById('sidebar-logout-btn')?.addEventListener('click', doLogout);
    document.getElementById('mobile-logout-btn')?.addEventListener('click', doLogout);

    document.getElementById('notif-bell-btn')?.addEventListener('click', openNotificationsModal);
    document.getElementById('profile-menu-btn')?.addEventListener('click', openProfileModal);

    refreshUnreadNotifications();
    loadWorkspaceTab(activeTab, document.getElementById('workspace-module-container'), onSwitchTab);
}

async function refreshUnreadNotifications() {
    try {
        const list = await apiRequest('/api/communication/notifications');
        const unread = list.filter(n => !n.is_read).length;
        const badge = document.getElementById('notif-badge');
        if (badge) {
            badge.textContent = String(unread);
            badge.classList.toggle('hidden', unread === 0);
        }
    } catch {
        // ignore transient fetch errors
    }
}

async function openNotificationsModal() {
    try {
        const list = await apiRequest('/api/communication/notifications');
        openModal(
            'Notifications',
            `<div class="space-y-3">
                <div class="flex justify-end">
                    <button type="button" id="mark-all-read-btn" class="text-xs text-brand-gold hover:underline">Mark all as read</button>
                </div>
                ${list.length ? list.map(n => `
                    <div class="p-3 rounded-xl border ${n.is_read ? 'bg-slate-950/60 border-slate-800' : 'bg-brand-gold/5 border-brand-gold/30'}">
                        <div class="flex justify-between gap-2">
                            <p class="text-xs font-bold text-white">${escapeHtml(n.title)}</p>
                            <span class="text-[10px] text-slate-400">${formatDate(n.created_at)}</span>
                        </div>
                        <p class="text-xs text-slate-300 mt-1">${escapeHtml(n.message)}</p>
                    </div>
                `).join('') : '<p class="text-xs text-slate-400 text-center py-6">No notifications yet.</p>'}
            </div>`,
            'max-w-lg'
        );
        document.getElementById('mark-all-read-btn')?.addEventListener('click', async () => {
            await apiRequest('/api/communication/notifications/read-all', { method: 'POST' });
            refreshUnreadNotifications();
            showToast('All notifications marked read.', 'success');
            openNotificationsModal();
        });
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function openProfileModal() {
    const u = authState.user;
    openModal(
        'My Profile',
        `<form id="profile-edit-form" class="space-y-4">
            <div class="p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-1">
                <p><span class="text-slate-400">Email:</span> <strong class="text-white">${escapeHtml(u.email)}</strong></p>
                <p><span class="text-slate-400">Role:</span> <strong class="text-brand-gold">${escapeHtml(roleDisplayName(u.role_code))}</strong></p>
            </div>
            <div>
                <label class="block text-xs text-slate-300 mb-1">Full Name</label>
                <input id="prof-name" type="text" required class="ssvs-input" value="${escapeHtml(u.full_name)}">
            </div>
            <div>
                <label class="block text-xs text-slate-300 mb-1">Phone</label>
                <input id="prof-phone" type="text" class="ssvs-input" value="${escapeHtml(u.phone || '')}">
            </div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Changes</button>
        </form>`,
        'max-w-md'
    );
    document.getElementById('profile-edit-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const updated = await apiRequest('/api/auth/profile', {
                method: 'PATCH',
                body: JSON.stringify({
                    full_name: document.getElementById('prof-name').value,
                    phone: document.getElementById('prof-phone').value,
                }),
            });
            authState.user = updated;
            showToast('Profile updated.', 'success');
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

export async function loadWorkspaceTab(tab, container, onSwitchTab) {
    if (!container) return;
    container.innerHTML = renderLoading();
    switch (tab) {
        case 'clients':
            await renderClientsModule(container);
            break;
        case 'employees':
            await renderEmployeesModule(container);
            break;
        case 'documents':
            await renderDocumentsModule(container);
            break;
        case 'tasks':
            await renderTasksModule(container);
            break;
        case 'compliance':
            await renderComplianceModule(container);
            break;
        case 'billing':
            await renderBillingModule(container);
            break;
        case 'communication':
            await renderCommunicationModule(container);
            break;
        case 'reports':
            await renderReportsModule(container);
            break;
        case 'admin':
            await renderAdminModule(container);
            break;
        case 'overview':
        default:
            await renderDashboardOverview(container, onSwitchTab);
            break;
    }
}

async function renderDashboardOverview(container, onSwitchTab) {
    try {
        const data = await apiRequest('/api/dashboard/overview');
        const m = data.metrics || {};
        const role = data.role_code;
        const isInternal = ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(role);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="ssvs-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <p class="text-xs font-bold uppercase tracking-wider text-brand-gold">${escapeHtml(roleDisplayName(role))} Workspace</p>
                        <h1 class="font-serif text-2xl font-bold text-white mt-1">Welcome, ${escapeHtml(authState.user.full_name)}</h1>
                        <p class="text-xs text-slate-400 mt-1">Live practice metrics scoped strictly to your authorized permissions.</p>
                    </div>
                    <div class="flex flex-wrap gap-2">
                        <button type="button" data-quick-tab="documents" class="btn-gold px-4 py-2 rounded-xl text-xs">Upload / Vault</button>
                        <button type="button" data-quick-tab="tasks" class="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold">View Tasks</button>
                        <button type="button" data-quick-tab="compliance" class="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold">Compliance Calendar</button>
                    </div>
                </div>

                <!-- Role Metrics Grid -->
                <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div class="ssvs-card p-4">
                        <p class="text-xs text-slate-400">${isInternal ? 'Authorized Clients' : 'Active Profile'}</p>
                        <p class="text-2xl font-bold text-white mt-1">${m.total_clients ?? 0}</p>
                    </div>
                    ${role === 'ceo_admin' || role === 'chartered_accountant' ? `
                        <div class="ssvs-card p-4">
                            <p class="text-xs text-slate-400">Active Employees</p>
                            <p class="text-2xl font-bold text-brand-gold mt-1">${m.total_employees ?? 0}</p>
                        </div>
                    ` : `
                        <div class="ssvs-card p-4">
                            <p class="text-xs text-slate-400">Authorized Documents</p>
                            <p class="text-2xl font-bold text-brand-gold mt-1">${m.total_documents ?? 0}</p>
                        </div>
                    `}
                    <div class="ssvs-card p-4">
                        <p class="text-xs text-slate-400">Pending Tasks</p>
                        <p class="text-2xl font-bold text-sky-400 mt-1">${m.pending_tasks ?? 0}</p>
                        <p class="text-[11px] text-rose-400 mt-0.5">${m.overdue_tasks ?? 0} overdue &bull; ${m.completed_tasks ?? 0} completed</p>
                    </div>
                    <div class="ssvs-card p-4">
                        <p class="text-xs text-slate-400">Docs Awaiting Review</p>
                        <p class="text-2xl font-bold text-amber-300 mt-1">${m.docs_awaiting_review ?? 0}</p>
                        <p class="text-[11px] text-slate-400 mt-0.5">${m.pending_requests ?? 0} open requests</p>
                    </div>
                </div>

                ${data.revenue_summary ? `
                    <div class="grid sm:grid-cols-3 gap-4">
                        <div class="ssvs-card p-5">
                            <p class="text-xs text-slate-400">Total Billed (${data.revenue_summary.invoice_count} invoices)</p>
                            <p class="text-xl font-bold font-mono text-white mt-1">${formatINR(data.revenue_summary.total_billed)}</p>
                        </div>
                        <div class="ssvs-card p-5">
                            <p class="text-xs text-slate-400">Collected</p>
                            <p class="text-xl font-bold font-mono text-emerald-400 mt-1">${formatINR(data.revenue_summary.total_collected)}</p>
                        </div>
                        <div class="ssvs-card p-5">
                            <p class="text-xs text-slate-400">Outstanding Balance</p>
                            <p class="text-xl font-bold font-mono text-amber-300 mt-1">${formatINR(data.revenue_summary.outstanding)}</p>
                        </div>
                    </div>
                ` : ''}

                <div class="grid lg:grid-cols-2 gap-6">
                    <div class="ssvs-card p-6 space-y-4">
                        <h3 class="text-base font-bold text-white">Upcoming Compliance Deadlines (30 Days)</h3>
                        <div class="space-y-2 text-xs">
                            ${(data.upcoming_deadlines || []).map(d => `
                                <div class="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                                    <div>
                                        <span class="text-[10px] font-bold uppercase text-brand-gold">${escapeHtml(d.category)}</span>
                                        <p class="font-semibold text-white">${escapeHtml(d.title)}</p>
                                    </div>
                                    <span class="font-mono text-amber-300">${formatDate(d.due_date)}</span>
                                </div>
                            `).join('') || '<p class="text-slate-500">No upcoming deadlines in the next 30 days.</p>'}
                        </div>
                    </div>

                    <div class="ssvs-card p-6 space-y-4">
                        <h3 class="text-base font-bold text-white">Recent Activity Log</h3>
                        <div class="space-y-2 text-xs">
                            ${(data.recent_activity || []).map(a => `
                                <div class="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                                    <div>
                                        <p class="font-semibold text-white">${escapeHtml(a.action)}</p>
                                        <p class="text-[11px] text-slate-400">${escapeHtml(a.entity_type)} &bull; ${escapeHtml(a.actor_role || 'system')}</p>
                                    </div>
                                    <span class="text-[11px] text-slate-500">${formatDate(a.created_at)}</span>
                                </div>
                            `).join('') || '<p class="text-slate-500">No recent activity recorded yet.</p>'}
                        </div>
                    </div>
                </div>
            </div>
        `;
        container.querySelectorAll('[data-quick-tab]').forEach(btn => {
            btn.addEventListener('click', () => onSwitchTab(btn.getAttribute('data-quick-tab')));
        });
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}
