/**
 * Client Requests, Threaded Communication (Internal vs Client-Visible) & Website Inquiries.
 */

import { apiRequest } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, formatDate, openModal, renderEmptyState, showToast, statusBadge } from '../components.js';

export async function renderCommunicationModule(container) {
    const role = authState.user.role_code;
    const isInternal = ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(role);
    const canSeeInquiries = ['ceo_admin', 'chartered_accountant'].includes(role);

    try {
        const [requests, clients, inquiries] = await Promise.all([
            apiRequest('/api/communication/requests'),
            apiRequest('/api/clients'),
            canSeeInquiries ? apiRequest('/api/public/inquiries').catch(() => []) : Promise.resolve([]),
        ]);
        const clientMap = Object.fromEntries(clients.map(c => [c.id, c.display_name]));
        const selectedClientId = clients[0]?.id || null;
        const messages = selectedClientId ? await apiRequest(`/api/communication/messages?client_id=${selectedClientId}`) : [];

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">Client Requests &amp; Firm Communication</h2>
                        <p class="text-xs text-slate-400">Client-visible messages are strictly separated from internal firm notes.</p>
                    </div>
                    <button type="button" id="new-request-btn" class="btn-gold px-4 py-2.5 rounded-xl text-xs">
                        <i class="fa-solid fa-plus mr-1.5"></i>New Request
                    </button>
                </div>

                <div class="grid lg:grid-cols-12 gap-6">
                    <!-- Requests List -->
                    <div class="lg:col-span-6 ssvs-card p-5 space-y-4">
                        <h3 class="text-sm font-bold text-white">Service &amp; Document Requests (${requests.length})</h3>
                        <div class="space-y-2.5 max-h-[420px] overflow-y-auto">
                            ${requests.map(r => `
                                <div class="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-1.5 text-xs">
                                    <div class="flex justify-between items-center gap-2">
                                        <span class="font-bold text-brand-gold uppercase text-[10px]">${escapeHtml(r.request_type.replace('_', ' '))}</span>
                                        ${statusBadge(r.status)}
                                    </div>
                                    <p class="font-bold text-white">${escapeHtml(r.subject)}</p>
                                    <p class="text-slate-400">${escapeHtml(r.description)}</p>
                                    <div class="flex justify-between items-center text-[10px] text-slate-500 pt-1">
                                        <span>${escapeHtml(clientMap[r.client_id] || '')}</span>
                                        <span>${formatDate(r.created_at)}</span>
                                    </div>
                                    ${isInternal && r.status !== 'resolved' ? `
                                        <button type="button" data-resolve-req="${escapeHtml(r.id)}" class="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 text-[11px] font-semibold">Mark Resolved</button>
                                    ` : ''}
                                </div>
                            `).join('') || renderEmptyState('No requests yet', 'Submit a document request or query.', 'fa-comments')}
                        </div>
                    </div>

                    <!-- Messaging Thread -->
                    <div class="lg:col-span-6 ssvs-card p-5 flex flex-col h-[500px]">
                        <div class="flex items-center justify-between gap-2 pb-3 border-b border-slate-800">
                            <h3 class="text-sm font-bold text-white">Client Thread</h3>
                            <select id="msg-client-select" class="ssvs-input text-xs w-56">
                                ${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}
                            </select>
                        </div>
                        <div id="msg-thread-list" class="flex-1 py-3 overflow-y-auto space-y-2.5 text-xs">
                            ${renderMessageList(messages)}
                        </div>
                        <form id="post-msg-form" class="pt-3 border-t border-slate-800 space-y-2 text-xs">
                            <textarea id="msg-body" rows="2" required class="ssvs-input" placeholder="Write a message..."></textarea>
                            <div class="flex items-center justify-between gap-2">
                                ${isInternal ? `
                                    <label class="flex items-center gap-2 text-amber-300">
                                        <input type="checkbox" id="msg-internal"> Internal Firm Note (hidden from client)
                                    </label>
                                ` : '<span></span>'}
                                <button type="submit" class="btn-gold px-4 py-2 rounded-xl text-xs">Send Message</button>
                            </div>
                        </form>
                    </div>
                </div>

                ${canSeeInquiries ? `
                    <div class="ssvs-card p-5 space-y-3">
                        <h3 class="text-sm font-bold text-white">Website Contact Inquiries (${inquiries.length})</h3>
                        <div class="grid md:grid-cols-2 gap-3 text-xs">
                            ${inquiries.slice(0, 6).map(inq => `
                                <div class="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-1">
                                    <div class="flex justify-between"><strong class="text-white">${escapeHtml(inq.name)}</strong><span class="text-slate-500">${formatDate(inq.created_at)}</span></div>
                                    <p class="text-brand-gold">${escapeHtml(inq.email)} &bull; ${escapeHtml(inq.service_interest || 'General')}</p>
                                    <p class="text-slate-300">${escapeHtml(inq.message)}</p>
                                </div>
                            `).join('') || '<p class="text-xs text-slate-500">No website inquiries yet.</p>'}
                        </div>
                    </div>
                ` : ''}
            </div>
        `;

        document.getElementById('new-request-btn')?.addEventListener('click', () =>
            openCreateRequestModal(clients, () => renderCommunicationModule(container))
        );

        document.querySelectorAll('[data-resolve-req]').forEach(btn => {
            btn.addEventListener('click', async () => {
                await apiRequest(`/api/communication/requests/${btn.getAttribute('data-resolve-req')}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ status: 'resolved' }),
                });
                showToast('Request marked resolved.', 'success');
                renderCommunicationModule(container);
            });
        });

        const loadThread = async () => {
            const cid = document.getElementById('msg-client-select')?.value;
            if (!cid) return;
            const list = await apiRequest(`/api/communication/messages?client_id=${cid}`);
            document.getElementById('msg-thread-list').innerHTML = renderMessageList(list);
        };
        document.getElementById('msg-client-select')?.addEventListener('change', loadThread);

        document.getElementById('post-msg-form')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const cid = document.getElementById('msg-client-select')?.value;
            if (!cid) return;
            try {
                await apiRequest('/api/communication/messages', {
                    method: 'POST',
                    body: JSON.stringify({
                        client_id: cid,
                        body: document.getElementById('msg-body').value,
                        is_internal_note: document.getElementById('msg-internal')?.checked ?? false,
                    }),
                });
                document.getElementById('msg-body').value = '';
                await loadThread();
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function renderMessageList(messages) {
    if (!messages.length) {
        return '<p class="text-slate-500 text-center py-8">No messages in this thread yet.</p>';
    }
    return messages.map(m => `
        <div class="p-3 rounded-xl border ${m.is_internal_note ? 'bg-amber-500/10 border-amber-500/30' : 'bg-slate-950 border-slate-800'}">
            <div class="flex justify-between text-[10px] mb-1">
                <strong class="text-white">${escapeHtml(m.sender_name)} (${escapeHtml(m.sender_role)})</strong>
                <span class="text-slate-500">${m.is_internal_note ? 'INTERNAL NOTE • ' : ''}${formatDate(m.created_at)}</span>
            </div>
            <p class="text-slate-200">${escapeHtml(m.body)}</p>
        </div>
    `).join('');
}

function openCreateRequestModal(clients, onSaved) {
    openModal(
        'Submit Client Request',
        `<form id="create-req-form" class="space-y-3 text-xs">
            <div><label class="block text-slate-300 mb-1">Client *</label><select id="nr-client" class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
            <div><label class="block text-slate-300 mb-1">Request Type</label><select id="nr-type" class="ssvs-input"><option value="document_request">Document Request</option><option value="query">Tax / Audit Query</option><option value="service_request">Service Request</option><option value="notice_assistance">Notice Assistance</option></select></div>
            <div><label class="block text-slate-300 mb-1">Subject *</label><input id="nr-sub" required class="ssvs-input" placeholder="Need Form 16 / GST reconciliation update"></div>
            <div><label class="block text-slate-300 mb-1">Description *</label><textarea id="nr-desc" required minlength="5" class="ssvs-input"></textarea></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Submit Request</button>
        </form>`,
        'max-w-md'
    );
    document.getElementById('create-req-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/communication/requests', {
                method: 'POST',
                body: JSON.stringify({
                    client_id: document.getElementById('nr-client').value,
                    request_type: document.getElementById('nr-type').value,
                    subject: document.getElementById('nr-sub').value,
                    description: document.getElementById('nr-desc').value,
                }),
            });
            closeModal();
            showToast('Request created.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
