/**
 * Billing, GST Tax Invoices, Payments & Server-Generated PDF Downloads.
 */

import { apiRequest, getAuthToken } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, formatDate, formatINR, openModal, renderEmptyState, showToast, statusBadge } from '../components.js';

export async function renderBillingModule(container) {
    const canManage = ['ceo_admin', 'chartered_accountant'].includes(authState.user.role_code);
    try {
        const [invoices, clients] = await Promise.all([
            apiRequest('/api/billing/invoices'),
            apiRequest('/api/clients'),
        ]);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">Billing &amp; Tax Invoices</h2>
                        <p class="text-xs text-slate-400">GST-compliant invoicing (CGST/SGST/IGST), payment tracking &amp; downloadable PDFs.</p>
                    </div>
                    ${canManage ? `
                        <button type="button" id="new-invoice-btn" class="btn-gold px-4 py-2.5 rounded-xl text-xs">
                            <i class="fa-solid fa-plus mr-1.5"></i>Create Tax Invoice
                        </button>
                    ` : ''}
                </div>

                <div class="ssvs-card overflow-hidden">
                    ${invoices.length ? `
                        <div class="overflow-x-auto">
                            <table class="w-full text-left text-xs">
                                <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                                    <tr>
                                        <th class="p-3.5">Invoice #</th>
                                        <th class="p-3.5">Client</th>
                                        <th class="p-3.5">Dates</th>
                                        <th class="p-3.5">Subtotal / Tax</th>
                                        <th class="p-3.5">Total / Paid</th>
                                        <th class="p-3.5">Status</th>
                                        <th class="p-3.5">Actions</th>
                                    </tr>
                                </thead>
                                <tbody class="divide-y divide-slate-800">
                                    ${invoices.map(inv => `
                                        <tr class="hover:bg-slate-900/50">
                                            <td class="p-3.5 font-mono font-bold text-brand-gold">${escapeHtml(inv.invoice_number)}</td>
                                            <td class="p-3.5">
                                                <p class="font-bold text-white">${escapeHtml(inv.client_name || inv.client_id)}</p>
                                                <p class="text-[11px] font-mono text-slate-400">${escapeHtml(inv.client_gstin || 'Unregistered')}</p>
                                            </td>
                                            <td class="p-3.5 font-mono text-slate-300">
                                                ${formatDate(inv.issue_date)}
                                                <p class="text-[10px] text-slate-500">Due: ${formatDate(inv.due_date)}</p>
                                            </td>
                                            <td class="p-3.5 font-mono">
                                                ${formatINR(inv.subtotal)}
                                                <p class="text-[10px] text-slate-400">Tax: ${formatINR(inv.cgst_amount + inv.sgst_amount + inv.igst_amount)}</p>
                                            </td>
                                            <td class="p-3.5 font-mono">
                                                <p class="font-bold text-white">${formatINR(inv.total_amount)}</p>
                                                <p class="text-[10px] text-emerald-400">Paid: ${formatINR(inv.amount_paid)}</p>
                                            </td>
                                            <td class="p-3.5">${statusBadge(inv.payment_status)}</td>
                                            <td class="p-3.5 flex flex-wrap gap-1.5">
                                                <button type="button" data-inv-pdf="${escapeHtml(inv.id)}" data-inv-num="${escapeHtml(inv.invoice_number)}" class="px-2.5 py-1 rounded bg-indigo-500/20 text-indigo-300 hover:bg-indigo-500/30">PDF</button>
                                                ${canManage && inv.payment_status !== 'paid' ? `
                                                    <button type="button" data-inv-pay="${escapeHtml(inv.id)}" data-balance="${inv.balance_due}" class="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30">Record Payment</button>
                                                ` : ''}
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    ` : `<div class="p-6">${renderEmptyState('No invoices generated yet', 'Authorized invoices will appear here.', 'fa-file-invoice-dollar')}</div>`}
                </div>
            </div>
        `;

        if (canManage) {
            document.getElementById('new-invoice-btn')?.addEventListener('click', () =>
                openCreateInvoiceModal(clients, () => renderBillingModule(container))
            );
            document.querySelectorAll('[data-inv-pay]').forEach(btn => {
                btn.addEventListener('click', () => {
                    const invId = btn.getAttribute('data-inv-pay');
                    const bal = btn.getAttribute('data-balance');
                    openRecordPaymentModal(invId, bal, () => renderBillingModule(container));
                });
            });
        }

        document.querySelectorAll('[data-inv-pdf]').forEach(btn => {
            btn.addEventListener('click', async () => {
                const invId = btn.getAttribute('data-inv-pdf');
                const invNum = btn.getAttribute('data-inv-num');
                try {
                    const res = await fetch(`/api/billing/invoices/${invId}/pdf`, {
                        headers: { Authorization: `Bearer ${getAuthToken()}` },
                    });
                    if (!res.ok) throw new Error('Unable to download invoice PDF.');
                    const blob = await res.blob();
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `${invNum.replaceAll('/', '_')}.pdf`;
                    a.click();
                    URL.revokeObjectURL(url);
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        });
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function openCreateInvoiceModal(clients, onSaved) {
    const today = new Date().toISOString().slice(0, 10);
    const due = new Date(Date.now() + 15 * 86400000).toISOString().slice(0, 10);
    openModal(
        'Create Tax Invoice',
        `<form id="create-inv-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-3 gap-3">
                <div class="sm:col-span-3">
                    <label class="block text-slate-300 mb-1">Client *</label>
                    <select id="ni-client" required class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select>
                </div>
                <div><label class="block text-slate-300 mb-1">Issue Date *</label><input id="ni-issue" type="date" required class="ssvs-input" value="${today}"></div>
                <div><label class="block text-slate-300 mb-1">Due Date *</label><input id="ni-due" type="date" required class="ssvs-input" value="${due}"></div>
                <div><label class="block text-slate-300 mb-1">GST Mode</label><select id="ni-tax-mode" class="ssvs-input"><option value="intra">CGST 9% + SGST 9%</option><option value="inter">IGST 18%</option><option value="exempt">Exempt (0%)</option></select></div>
            </div>
            <div class="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                <p class="font-bold text-brand-gold">Service Line Item</p>
                <div class="grid sm:grid-cols-4 gap-2">
                    <input id="ni-desc" required class="ssvs-input sm:col-span-2" value="Statutory Audit &amp; Tax Advisory Fee">
                    <input id="ni-qty" type="number" step="0.5" min="1" required class="ssvs-input" value="1">
                    <input id="ni-price" type="number" min="0" required class="ssvs-input" value="25000">
                </div>
            </div>
            <div><label class="block text-slate-300 mb-1">Notes</label><input id="ni-notes" class="ssvs-input" placeholder="Payment terms: 15 days"></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Generate Invoice</button>
        </form>`
    );
    document.getElementById('create-inv-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const mode = document.getElementById('ni-tax-mode').value;
        const rates = mode === 'intra'
            ? { cgst_rate: 9, sgst_rate: 9, igst_rate: 0 }
            : mode === 'inter'
                ? { cgst_rate: 0, sgst_rate: 0, igst_rate: 18 }
                : { cgst_rate: 0, sgst_rate: 0, igst_rate: 0 };
        try {
            await apiRequest('/api/billing/invoices', {
                method: 'POST',
                body: JSON.stringify({
                    client_id: document.getElementById('ni-client').value,
                    issue_date: document.getElementById('ni-issue').value,
                    due_date: document.getElementById('ni-due').value,
                    ...rates,
                    notes: document.getElementById('ni-notes').value || null,
                    items: [{
                        description: document.getElementById('ni-desc').value,
                        sac_code: '998221',
                        quantity: parseFloat(document.getElementById('ni-qty').value) || 1,
                        unit_price: parseFloat(document.getElementById('ni-price').value) || 0,
                    }],
                }),
            });
            closeModal();
            showToast('Invoice created.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

function openRecordPaymentModal(invId, balance, onSaved) {
    const today = new Date().toISOString().slice(0, 10);
    openModal(
        'Record Invoice Payment',
        `<form id="rec-pay-form" class="space-y-3 text-xs">
            <div><label class="block text-slate-300 mb-1">Amount (₹) *</label><input id="rp-amt" type="number" step="0.01" min="1" required class="ssvs-input" value="${escapeHtml(balance)}"></div>
            <div><label class="block text-slate-300 mb-1">Payment Date *</label><input id="rp-date" type="date" required class="ssvs-input" value="${today}"></div>
            <div><label class="block text-slate-300 mb-1">Mode</label><select id="rp-mode" class="ssvs-input"><option value="bank_transfer">Bank Transfer / NEFT / RTGS</option><option value="upi">UPI</option><option value="cheque">Cheque</option></select></div>
            <div><label class="block text-slate-300 mb-1">Reference / UTR #</label><input id="rp-ref" class="ssvs-input" placeholder="UTR123456"></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Record Payment</button>
        </form>`,
        'max-w-md'
    );
    document.getElementById('rec-pay-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest(`/api/billing/invoices/${invId}/payments`, {
                method: 'POST',
                body: JSON.stringify({
                    amount: parseFloat(document.getElementById('rp-amt').value),
                    payment_date: document.getElementById('rp-date').value,
                    payment_mode: document.getElementById('rp-mode').value,
                    reference_number: document.getElementById('rp-ref').value || null,
                }),
            });
            closeModal();
            showToast('Payment recorded.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
