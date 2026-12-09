/**
 * Client & Corporate Profile Management Module.
 */

import { apiRequest } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, formatDate, openModal, renderEmptyState, showToast, statusBadge } from '../components.js';

export async function renderClientsModule(container) {
    const role = authState.user.role_code;
    const canManage = ['ceo_admin', 'chartered_accountant'].includes(role);
    const isClient = ['individual_client', 'business_client'].includes(role);

    try {
        const [clients, employees] = await Promise.all([
            apiRequest('/api/clients'),
            canManage ? apiRequest('/api/employees').catch(() => []) : Promise.resolve([]),
        ]);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">${isClient ? 'My Profile &amp; Entity Records' : 'Client Portfolio'}</h2>
                        <p class="text-xs text-slate-400">Individual &amp; Corporate clients, KYC checklists, staff assignments &amp; AI completeness checks.</p>
                    </div>
                    ${canManage ? `
                        <button type="button" id="add-client-btn" class="btn-gold px-4 py-2.5 rounded-xl text-xs">
                            <i class="fa-solid fa-plus mr-1.5"></i>Add Client
                        </button>
                    ` : ''}
                </div>

                ${!isClient ? `
                    <div class="ssvs-card p-4 flex flex-col sm:flex-row gap-3">
                        <input id="client-search-q" type="text" class="ssvs-input text-xs" placeholder="Search by name, code, PAN, or GSTIN...">
                        <select id="client-type-filter" class="ssvs-input text-xs sm:w-48">
                            <option value="">All Client Types</option>
                            <option value="individual">Individual</option>
                            <option value="business">Business / Corporate</option>
                        </select>
                    </div>
                ` : ''}

                <div id="clients-list-wrap" class="grid md:grid-cols-2 gap-4">
                    ${renderClientCards(clients, canManage)}
                </div>
            </div>
        `;

        const reloadFiltered = async () => {
            const q = document.getElementById('client-search-q')?.value || '';
            const cType = document.getElementById('client-type-filter')?.value || '';
            const params = new URLSearchParams();
            if (q) params.set('q', q);
            if (cType) params.set('client_type', cType);
            const updated = await apiRequest(`/api/clients?${params.toString()}`);
            document.getElementById('clients-list-wrap').innerHTML = renderClientCards(updated, canManage);
            bindClientCardActions(updated, employees, canManage, () => renderClientsModule(container));
        };

        document.getElementById('client-search-q')?.addEventListener('input', reloadFiltered);
        document.getElementById('client-type-filter')?.addEventListener('change', reloadFiltered);

        if (canManage) {
            document.getElementById('add-client-btn')?.addEventListener('click', () =>
                openAddClientModal(employees, () => renderClientsModule(container))
            );
        }
        bindClientCardActions(clients, employees, canManage, () => renderClientsModule(container));
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function renderClientCards(clients, canManage) {
    if (!clients.length) {
        return `<div class="md:col-span-2">${renderEmptyState('No clients found', 'Create a client or check your assignment permissions.', 'fa-building-user')}</div>`;
    }
    return clients.map(c => `
        <div class="ssvs-card p-5 space-y-3">
            <div class="flex items-start justify-between gap-3">
                <div>
                    <span class="text-[10px] font-mono text-brand-gold">${escapeHtml(c.client_code)} &bull; ${escapeHtml(c.client_type.toUpperCase())}</span>
                    <h3 class="text-base font-bold text-white mt-0.5">${escapeHtml(c.display_name)}</h3>
                    <p class="text-xs text-slate-400">${escapeHtml(c.category)} &bull; ${escapeHtml(c.city || 'Location unset')}</p>
                </div>
                ${statusBadge(c.status)}
            </div>
            <div class="grid grid-cols-2 gap-2 text-[11px] bg-slate-950 p-3 rounded-xl border border-slate-800 font-mono">
                <div><span class="text-slate-500">PAN:</span> <span class="text-slate-200">${escapeHtml(c.pan || '—')}</span></div>
                <div><span class="text-slate-500">GSTIN:</span> <span class="text-slate-200">${escapeHtml(c.gstin || '—')}</span></div>
                <div><span class="text-slate-500">TAN:</span> <span class="text-slate-200">${escapeHtml(c.tan || '—')}</span></div>
                <div><span class="text-slate-500">Onboarding:</span> <span class="text-amber-300">${escapeHtml(c.onboarding_status)}</span></div>
            </div>
            ${c.company ? `<p class="text-[11px] text-sky-400 font-mono">CIN: ${escapeHtml(c.company.cin || 'N/A')} | ${escapeHtml(c.company.entity_type)}</p>` : ''}
            <div class="flex flex-wrap gap-2 pt-1">
                <button type="button" data-client-detail="${escapeHtml(c.id)}" class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold">View Profile &amp; Checklist</button>
                <button type="button" data-client-ai="${escapeHtml(c.id)}" class="px-3 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 text-xs font-semibold">AI Completeness</button>
                ${canManage ? `<button type="button" data-client-assign="${escapeHtml(c.id)}" class="px-3 py-1.5 rounded-lg bg-brand-gold/15 hover:bg-brand-gold/25 text-brand-gold text-xs font-semibold">Assign Staff</button>` : ''}
            </div>
        </div>
    `).join('');
}

function bindClientCardActions(clients, employees, canManage, onReload) {
    document.querySelectorAll('[data-client-detail]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-client-detail');
            const detail = await apiRequest(`/api/clients/${id}`);
            openModal(
                detail.display_name,
                `<div class="space-y-4 text-xs">
                    <div class="grid sm:grid-cols-2 gap-3 p-3 rounded-xl bg-slate-950 border border-slate-800">
                        <p><span class="text-slate-400">Email:</span> ${escapeHtml(detail.email || '—')}</p>
                        <p><span class="text-slate-400">Phone:</span> ${escapeHtml(detail.phone || '—')}</p>
                        <p><span class="text-slate-400">PAN:</span> ${escapeHtml(detail.pan || '—')}</p>
                        <p><span class="text-slate-400">GSTIN:</span> ${escapeHtml(detail.gstin || '—')}</p>
                        <p class="sm:col-span-2"><span class="text-slate-400">Address:</span> ${escapeHtml(detail.address || '—')}</p>
                    </div>
                    <div>
                        <h4 class="font-bold text-white mb-2">Onboarding Document Checklist</h4>
                        <div class="space-y-1.5">
                            ${(detail.checklist_json || []).map(item => `
                                <div class="p-2 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                                    <span>${escapeHtml(item.item)}</span>
                                    <span class="${item.completed ? 'text-emerald-400' : 'text-amber-300'} font-semibold">${item.completed ? 'Completed' : 'Pending'}</span>
                                </div>
                            `).join('') || '<p class="text-slate-500">No checklist items.</p>'}
                        </div>
                    </div>
                    <div>
                        <h4 class="font-bold text-white mb-2">Recent Activity</h4>
                        ${(detail.activity_history || []).slice(0, 5).map(a => `
                            <div class="py-1.5 border-b border-slate-800 flex justify-between">
                                <span>${escapeHtml(a.action)}</span>
                                <span class="text-slate-500">${formatDate(a.created_at)}</span>
                            </div>
                        `).join('') || '<p class="text-slate-500">No recorded activity.</p>'}
                    </div>
                </div>`
            );
        });
    });

    document.querySelectorAll('[data-client-ai]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-client-ai');
            try {
                const res = await apiRequest(`/api/ai/completeness/${id}`);
                openModal(
                    'AI Document Completeness Suggestion',
                    `<div class="space-y-4 text-xs">
                        <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                            <span>Estimated Document Readiness</span>
                            <strong class="text-2xl text-brand-gold">${res.completeness_percent}%</strong>
                        </div>
                        <div>
                            <p class="font-bold text-white mb-1">Missing Categories:</p>
                            <p class="text-amber-300">${res.missing_categories.length ? escapeHtml(res.missing_categories.join(', ')) : 'None — core categories present'}</p>
                        </div>
                        <div>
                            <p class="font-bold text-white mb-1">Suggested Tasks:</p>
                            <ul class="list-disc pl-5 space-y-1 text-slate-300">
                                ${(res.suggested_tasks || []).map(t => `<li>${escapeHtml(t)}</li>`).join('') || '<li>No missing items detected.</li>'}
                            </ul>
                        </div>
                        <p class="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-200">${escapeHtml(res.disclaimer)}</p>
                    </div>`
                );
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });

    if (canManage) {
        document.querySelectorAll('[data-client-assign]').forEach(btn => {
            btn.addEventListener('click', () => {
                const clientId = btn.getAttribute('data-client-assign');
                openModal(
                    'Assign Staff / CA to Client',
                    `<form id="assign-staff-form" class="space-y-4 text-xs">
                        <div>
                            <label class="block text-slate-300 mb-1">Select Employee / CA *</label>
                            <select id="assign-emp-id" required class="ssvs-input">
                                ${employees.map(e => `<option value="${escapeHtml(e.id)}">${escapeHtml(e.full_name)} (${escapeHtml(e.designation)})</option>`).join('')}
                            </select>
                        </div>
                        <div>
                            <label class="block text-slate-300 mb-1">Assignment Role *</label>
                            <select id="assign-role" class="ssvs-input">
                                <option value="lead_ca">Lead Chartered Accountant</option>
                                <option value="staff">Staff Executive</option>
                                <option value="article">Article Assistant</option>
                            </select>
                        </div>
                        <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Assignment</button>
                    </form>`,
                    'max-w-md'
                );
                document.getElementById('assign-staff-form')?.addEventListener('submit', async (e) => {
                    e.preventDefault();
                    try {
                        await apiRequest(`/api/clients/${clientId}/assignments`, {
                            method: 'POST',
                            body: JSON.stringify({
                                employee_id: document.getElementById('assign-emp-id').value,
                                assignment_role: document.getElementById('assign-role').value,
                            }),
                        });
                        closeModal();
                        showToast('Staff assigned to client.', 'success');
                        onReload();
                    } catch (err) {
                        showToast(err.message, 'error');
                    }
                });
            });
        });
    }
}

function openAddClientModal(employees, onSaved) {
    openModal(
        'Add New Client',
        `<form id="create-client-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-2 gap-3">
                <div>
                    <label class="block text-slate-300 mb-1">Client Code *</label>
                    <input id="nc-code" required class="ssvs-input uppercase" placeholder="SSVS-BIZ-0009">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Client Type *</label>
                    <select id="nc-type" class="ssvs-input">
                        <option value="individual">Individual</option>
                        <option value="business">Business / Corporate</option>
                    </select>
                </div>
                <div class="sm:col-span-2">
                    <label class="block text-slate-300 mb-1">Display / Legal Name *</label>
                    <input id="nc-name" required class="ssvs-input" placeholder="Client or Company Name">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">PAN</label>
                    <input id="nc-pan" class="ssvs-input uppercase" placeholder="AAACA1234F">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">GSTIN</label>
                    <input id="nc-gstin" class="ssvs-input uppercase" placeholder="36AAACA1234F1Z5">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Email</label>
                    <input id="nc-email" type="email" class="ssvs-input" placeholder="client@domain.com">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Phone</label>
                    <input id="nc-phone" class="ssvs-input" placeholder="+91 ...">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Assigned Lead CA</label>
                    <select id="nc-ca" class="ssvs-input">
                        <option value="">Unassigned</option>
                        ${employees.filter(e => ['chartered_accountant', 'ceo_admin'].includes(e.role_code)).map(e => `<option value="${escapeHtml(e.id)}">${escapeHtml(e.full_name)}</option>`).join('')}
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Category</label>
                    <input id="nc-cat" class="ssvs-input" value="General">
                </div>
            </div>
            <label class="flex items-center gap-2 pt-1 text-slate-300">
                <input type="checkbox" id="nc-create-login"> Create Client Portal Login Account
            </label>
            <div id="nc-pass-wrap" class="hidden">
                <label class="block text-slate-300 mb-1">Initial Portal Password (min 8 chars)</label>
                <input id="nc-pass" type="password" minlength="8" class="ssvs-input">
            </div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Create Client</button>
        </form>`
    );
    document.getElementById('nc-create-login')?.addEventListener('change', (e) => {
        document.getElementById('nc-pass-wrap').classList.toggle('hidden', !e.target.checked);
    });
    document.getElementById('create-client-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const createLogin = document.getElementById('nc-create-login').checked;
            await apiRequest('/api/clients', {
                method: 'POST',
                body: JSON.stringify({
                    client_code: document.getElementById('nc-code').value,
                    client_type: document.getElementById('nc-type').value,
                    display_name: document.getElementById('nc-name').value,
                    pan: document.getElementById('nc-pan').value || null,
                    gstin: document.getElementById('nc-gstin').value || null,
                    email: document.getElementById('nc-email').value || null,
                    phone: document.getElementById('nc-phone').value || null,
                    assigned_ca_id: document.getElementById('nc-ca').value || null,
                    category: document.getElementById('nc-cat').value || 'General',
                    create_portal_user: createLogin,
                    portal_password: createLogin ? document.getElementById('nc-pass').value : null,
                }),
            });
            closeModal();
            showToast('Client created successfully.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
