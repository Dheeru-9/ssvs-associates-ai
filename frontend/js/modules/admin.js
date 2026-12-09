/**
 * CEO / Super Administrator Settings & Audit Logs Module.
 */

import { apiRequest } from '../api.js';
import { escapeHtml, formatDate, showToast } from '../components.js';

export async function renderAdminModule(container) {
    try {
        const [settings, logs, roles] = await Promise.all([
            apiRequest('/api/admin/settings'),
            apiRequest('/api/admin/audit-logs?limit=50'),
            apiRequest('/api/admin/roles'),
        ]);

        const firmSetting = settings.find(s => s.key === 'firm_profile')?.value_json || {};

        container.innerHTML = `
            <div class="space-y-6">
                <div>
                    <h2 class="text-xl font-bold text-white">System Administration &amp; Security Audit Logs</h2>
                    <p class="text-xs text-slate-400">Edit public firm details, inspect RBAC role definitions, and review immutable audit logs.</p>
                </div>

                <!-- Editable Firm Profile -->
                <form id="admin-firm-form" class="ssvs-card p-6 space-y-4 text-xs">
                    <h3 class="text-sm font-bold text-brand-gold">Editable Firm Contact &amp; Branding Settings</h3>
                    <div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                        <div><label class="block text-slate-300 mb-1">Firm Name</label><input id="af-name" class="ssvs-input" value="${escapeHtml(firmSetting.firm_name || 'SSVS Associates')}"></div>
                        <div><label class="block text-slate-300 mb-1">Public Email</label><input id="af-email" class="ssvs-input" value="${escapeHtml(firmSetting.email || '')}"></div>
                        <div><label class="block text-slate-300 mb-1">Phone</label><input id="af-phone" class="ssvs-input" value="${escapeHtml(firmSetting.phone || '')}"></div>
                        <div><label class="block text-slate-300 mb-1">Firm GSTIN</label><input id="af-gstin" class="ssvs-input" value="${escapeHtml(firmSetting.gstin || '')}"></div>
                        <div><label class="block text-slate-300 mb-1">ICAI FRN</label><input id="af-frn" class="ssvs-input" value="${escapeHtml(firmSetting.icai_frn || '')}"></div>
                        <div><label class="block text-slate-300 mb-1">WhatsApp Digits</label><input id="af-wa" class="ssvs-input" value="${escapeHtml(firmSetting.whatsapp_number || '')}"></div>
                        <div class="sm:col-span-2 lg:col-span-3"><label class="block text-slate-300 mb-1">Head Office Address</label><input id="af-ho" class="ssvs-input" value="${escapeHtml(firmSetting.head_office || '')}"></div>
                        <div class="sm:col-span-2 lg:col-span-3"><label class="block text-slate-300 mb-1">Branch Office Address</label><input id="af-bo" class="ssvs-input" value="${escapeHtml(firmSetting.branch_office || '')}"></div>
                    </div>
                    <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Firm Settings</button>
                </form>

                <!-- Roles Matrix -->
                <div class="ssvs-card p-6 space-y-3">
                    <h3 class="text-sm font-bold text-white">RBAC Roles</h3>
                    <div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
                        ${roles.map(r => `
                            <div class="p-3 rounded-xl bg-slate-950 border border-slate-800">
                                <p class="font-bold text-brand-gold">${escapeHtml(r.name)}</p>
                                <p class="text-[11px] font-mono text-slate-500">${escapeHtml(r.code)}</p>
                                <p class="text-slate-400 mt-1">${escapeHtml(r.description || '')}</p>
                            </div>
                        `).join('')}
                    </div>
                </div>

                <!-- Audit Logs -->
                <div class="ssvs-card overflow-hidden">
                    <div class="p-4 border-b border-slate-800"><h3 class="text-sm font-bold text-white">Recent Audit Logs</h3></div>
                    <div class="overflow-x-auto max-h-96">
                        <table class="w-full text-left text-xs">
                            <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                                <tr><th class="p-3">Time</th><th class="p-3">Actor</th><th class="p-3">Action</th><th class="p-3">Entity</th><th class="p-3">IP</th></tr>
                            </thead>
                            <tbody class="divide-y divide-slate-800">
                                ${logs.map(l => `
                                    <tr>
                                        <td class="p-3 font-mono text-slate-400">${formatDate(l.created_at)}</td>
                                        <td class="p-3">${escapeHtml(l.actor_email)} <span class="text-slate-500">(${escapeHtml(l.actor_role || '')})</span></td>
                                        <td class="p-3 font-semibold text-white">${escapeHtml(l.action)}</td>
                                        <td class="p-3 text-slate-300">${escapeHtml(l.entity_type)}</td>
                                        <td class="p-3 font-mono text-slate-500">${escapeHtml(l.ip_address || '—')}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;

        document.getElementById('admin-firm-form')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const updated = {
                ...firmSetting,
                firm_name: document.getElementById('af-name').value,
                email: document.getElementById('af-email').value,
                phone: document.getElementById('af-phone').value,
                gstin: document.getElementById('af-gstin').value,
                icai_frn: document.getElementById('af-frn').value,
                whatsapp_number: document.getElementById('af-wa').value,
                head_office: document.getElementById('af-ho').value,
                branch_office: document.getElementById('af-bo').value,
            };
            try {
                await apiRequest('/api/admin/settings/firm_profile', {
                    method: 'PUT',
                    body: JSON.stringify({ value_json: updated, is_public: true }),
                });
                showToast('Firm settings saved.', 'success');
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}
