/**
 * CA Practice Compliance Modules: Income Tax, GST, TDS, Audit, MCA/ROC, Payroll, DSC Inventory & Calendar.
 */

import { apiRequest } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, formatDate, formatINR, openModal, showToast, statusBadge } from '../components.js';

export async function renderComplianceModule(container) {
    const role = authState.user.role_code;
    const isInternal = ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(role);
    const canApprove = ['ceo_admin', 'chartered_accountant'].includes(role);
    const canSeePayroll = role !== 'article_assistant';

    try {
        const [records, dscTokens, deadlines, clients, taxRows, auditRows, payrollRows] = await Promise.all([
            apiRequest('/api/compliance/records'),
            apiRequest('/api/compliance/dsc'),
            apiRequest('/api/compliance/deadlines'),
            apiRequest('/api/clients'),
            apiRequest('/api/compliance/tax'),
            apiRequest('/api/compliance/audits'),
            canSeePayroll ? apiRequest('/api/compliance/payroll').catch(() => []) : Promise.resolve([]),
        ]);

        const clientMap = Object.fromEntries(clients.map(c => [c.id, c.display_name]));

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">CA Statutory Compliance &amp; DSC Suite</h2>
                        <p class="text-xs text-slate-400">Assisted tracking, preparation &amp; CA review across Income Tax, GST, TDS, Audit, MCA/ROC, Payroll &amp; DSC Tokens.</p>
                    </div>
                    ${isInternal ? `
                        <div class="flex flex-wrap gap-2">
                            <button type="button" id="add-comp-btn" class="btn-gold px-3.5 py-2 rounded-xl text-xs">+ Compliance Record</button>
                            <button type="button" id="add-dsc-btn" class="px-3.5 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold">+ Add DSC Token</button>
                            <button type="button" id="add-deadline-btn" class="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold">+ Add Deadline</button>
                        </div>
                    ` : ''}
                </div>

                <div class="p-3 rounded-xl bg-sky-500/10 border border-sky-500/30 text-sky-200 text-xs">
                    <i class="fa-solid fa-shield-halved mr-2"></i>
                    All statutory computations and filing statuses require authorized Chartered Accountant review before external portal filing.
                </div>

                <!-- Sub-tabs -->
                <div class="flex flex-wrap gap-2 border-b border-slate-800 pb-3 text-xs">
                    <button type="button" data-ctab="workflow" class="ctab-btn px-3.5 py-2 rounded-lg bg-brand-gold text-brand-900 font-bold">Workflow Tracker (${records.length})</button>
                    <button type="button" data-ctab="calendar" class="ctab-btn px-3.5 py-2 rounded-lg bg-slate-900 text-slate-300 font-semibold">Compliance Calendar (${deadlines.length})</button>
                    <button type="button" data-ctab="dsc" class="ctab-btn px-3.5 py-2 rounded-lg bg-slate-900 text-slate-300 font-semibold">DSC Inventory (${dscTokens.length})</button>
                    <button type="button" data-ctab="tax" class="ctab-btn px-3.5 py-2 rounded-lg bg-slate-900 text-slate-300 font-semibold">IT / GST / TDS Computations (${taxRows.length})</button>
                    <button type="button" data-ctab="audit" class="ctab-btn px-3.5 py-2 rounded-lg bg-slate-900 text-slate-300 font-semibold">Audits (${auditRows.length})</button>
                    ${canSeePayroll ? `<button type="button" data-ctab="payroll" class="ctab-btn px-3.5 py-2 rounded-lg bg-slate-900 text-slate-300 font-semibold">Payroll (${payrollRows.length})</button>` : ''}
                </div>

                <div id="ctab-panel"></div>
            </div>
        `;

        const renderPanel = (tabName) => {
            document.querySelectorAll('.ctab-btn').forEach(b => {
                const active = b.getAttribute('data-ctab') === tabName;
                b.className = `ctab-btn px-3.5 py-2 rounded-lg text-xs ${active ? 'bg-brand-gold text-brand-900 font-bold' : 'bg-slate-900 text-slate-300 font-semibold'}`;
            });
            const panel = document.getElementById('ctab-panel');
            if (tabName === 'dsc') {
                panel.innerHTML = renderDSCPanel(dscTokens);
            } else if (tabName === 'calendar') {
                panel.innerHTML = renderCalendarPanel(deadlines, clientMap, canApprove, () => renderComplianceModule(container));
                bindDeadlineButtons(canApprove, () => renderComplianceModule(container));
            } else if (tabName === 'tax') {
                panel.innerHTML = renderTaxPanel(taxRows, clientMap, isInternal, clients, () => renderComplianceModule(container));
            } else if (tabName === 'audit') {
                panel.innerHTML = renderAuditPanel(auditRows, clientMap, isInternal, clients, () => renderComplianceModule(container));
            } else if (tabName === 'payroll') {
                panel.innerHTML = renderPayrollPanel(payrollRows, clientMap, isInternal, canApprove, clients, () => renderComplianceModule(container));
            } else {
                panel.innerHTML = renderWorkflowPanel(records, clientMap, isInternal, canApprove);
                bindWorkflowActions(() => renderComplianceModule(container));
            }
        };

        document.querySelectorAll('.ctab-btn').forEach(btn => {
            btn.addEventListener('click', () => renderPanel(btn.getAttribute('data-ctab')));
        });
        renderPanel('workflow');

        if (isInternal) {
            document.getElementById('add-comp-btn')?.addEventListener('click', () =>
                openAddComplianceModal(clients, () => renderComplianceModule(container))
            );
            document.getElementById('add-dsc-btn')?.addEventListener('click', () =>
                openAddDSCModal(clients, () => renderComplianceModule(container))
            );
            document.getElementById('add-deadline-btn')?.addEventListener('click', () =>
                openAddDeadlineModal(clients, () => renderComplianceModule(container))
            );
        }
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function renderWorkflowPanel(records, clientMap, isInternal, canApprove) {
    return `
        <div class="ssvs-card overflow-hidden">
            <div class="overflow-x-auto">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                        <tr>
                            <th class="p-3.5">Client</th>
                            <th class="p-3.5">Module</th>
                            <th class="p-3.5">Period / FY</th>
                            <th class="p-3.5">Due Date</th>
                            <th class="p-3.5">Status</th>
                            ${isInternal ? '<th class="p-3.5">Review Actions</th>' : ''}
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        ${records.map(r => `
                            <tr>
                                <td class="p-3.5 font-semibold text-white">${escapeHtml(clientMap[r.client_id] || r.client_id)}</td>
                                <td class="p-3.5 uppercase font-bold text-brand-gold">${escapeHtml(r.module.replace('_', ' '))}</td>
                                <td class="p-3.5">${escapeHtml(r.period_label)} &bull; ${escapeHtml(r.assessment_or_fy)}</td>
                                <td class="p-3.5 font-mono">${formatDate(r.due_date)}</td>
                                <td class="p-3.5">${statusBadge(r.status)}</td>
                                ${isInternal ? `
                                    <td class="p-3.5 flex flex-wrap gap-1.5">
                                        <button type="button" data-comp-status="${escapeHtml(r.id)}" data-val="pending_review" class="px-2 py-1 rounded bg-amber-500/20 text-amber-300">Submit Review</button>
                                        ${canApprove ? `<button type="button" data-comp-status="${escapeHtml(r.id)}" data-val="approved" class="px-2 py-1 rounded bg-emerald-500/20 text-emerald-300">CA Approve</button>` : ''}
                                        ${canApprove ? `<button type="button" data-comp-status="${escapeHtml(r.id)}" data-val="filed" class="px-2 py-1 rounded bg-sky-500/20 text-sky-300">Mark Filed</button>` : ''}
                                    </td>
                                ` : ''}
                            </tr>
                        `).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-500">No compliance records yet.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function bindWorkflowActions(onReload) {
    document.querySelectorAll('[data-comp-status]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-comp-status');
            const val = btn.getAttribute('data-val');
            try {
                await apiRequest(`/api/compliance/records/${id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ status: val }),
                });
                showToast(`Compliance status updated to ${val}.`, 'success');
                onReload();
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });
}

function renderDSCPanel(tokens) {
    return `
        <div class="ssvs-card overflow-hidden">
            <div class="overflow-x-auto">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                        <tr>
                            <th class="p-3.5">Holder</th>
                            <th class="p-3.5">Entity</th>
                            <th class="p-3.5">Class</th>
                            <th class="p-3.5">Safe Location</th>
                            <th class="p-3.5">Serial #</th>
                            <th class="p-3.5">Expiry</th>
                            <th class="p-3.5">Status</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        ${tokens.map(t => `
                            <tr>
                                <td class="p-3.5 font-bold text-white">${escapeHtml(t.holder_name)}</td>
                                <td class="p-3.5 text-slate-300">${escapeHtml(t.entity_name)}</td>
                                <td class="p-3.5">${escapeHtml(t.class_type)}</td>
                                <td class="p-3.5 font-mono text-purple-300">${escapeHtml(t.safe_location)}</td>
                                <td class="p-3.5 font-mono text-slate-400">${escapeHtml(t.token_serial)}</td>
                                <td class="p-3.5 font-mono">${formatDate(t.expiry_date)}</td>
                                <td class="p-3.5">${statusBadge(t.status)}</td>
                            </tr>
                        `).join('') || '<tr><td colspan="7" class="p-6 text-center text-slate-500">No DSC tokens registered.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderCalendarPanel(deadlines, clientMap, canApprove) {
    return `
        <div class="grid md:grid-cols-2 gap-4 text-xs">
            ${deadlines.map(d => `
                <div class="ssvs-card p-5 space-y-2">
                    <div class="flex justify-between items-center">
                        <span class="text-[10px] font-bold uppercase text-brand-gold">${escapeHtml(d.category)} &bull; ${escapeHtml(d.period_label)}</span>
                        ${statusBadge(d.filing_status)}
                    </div>
                    <h4 class="text-sm font-bold text-white">${escapeHtml(d.title)}</h4>
                    <p class="text-slate-400">${escapeHtml(d.description || '')}</p>
                    <div class="pt-2 border-t border-slate-800 flex justify-between items-center">
                        <span class="font-mono text-amber-300">Due: ${formatDate(d.due_date)}</span>
                        <span class="text-slate-400">${d.client_id ? escapeHtml(clientMap[d.client_id] || '') : 'Statutory Template'}</span>
                    </div>
                    ${canApprove && d.filing_status !== 'filed' ? `
                        <button type="button" data-mark-deadline-filed="${escapeHtml(d.id)}" class="mt-2 px-3 py-1 rounded bg-emerald-500/20 text-emerald-300 font-semibold">Mark Filed</button>
                    ` : ''}
                </div>
            `).join('')}
        </div>
    `;
}

function bindDeadlineButtons(canApprove, onReload) {
    if (!canApprove) return;
    document.querySelectorAll('[data-mark-deadline-filed]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-mark-deadline-filed');
            try {
                await apiRequest(`/api/compliance/deadlines/${id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ filing_status: 'filed' }),
                });
                showToast('Deadline marked filed.', 'success');
                onReload();
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });
}

function renderTaxPanel(taxRows, clientMap, isInternal, clients, onReload) {
    setTimeout(() => {
        document.getElementById('add-tax-rec-btn')?.addEventListener('click', () => {
            openModal(
                'Record Tax Computation (IT / GST / TDS)',
                `<form id="tax-rec-form" class="space-y-3 text-xs">
                    <div class="grid sm:grid-cols-2 gap-3">
                        <div><label class="block text-slate-300 mb-1">Client *</label><select id="tr-client" class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                        <div><label class="block text-slate-300 mb-1">Tax Type *</label><select id="tr-type" class="ssvs-input"><option value="income_tax">Income Tax</option><option value="gst_gstr1">GST GSTR-1</option><option value="gst_gstr3b">GST GSTR-3B</option><option value="gst_reconciliation">GST Reconciliation</option><option value="tds">TDS Return</option></select></div>
                        <div><label class="block text-slate-300 mb-1">AY / FY *</label><input id="tr-ay" required class="ssvs-input" value="AY 2026-27"></div>
                        <div><label class="block text-slate-300 mb-1">Period *</label><input id="tr-period" required class="ssvs-input" value="Annual / Q3"></div>
                        <div><label class="block text-slate-300 mb-1">Taxable Amount (₹)</label><input id="tr-taxable" type="number" class="ssvs-input" value="0"></div>
                        <div><label class="block text-slate-300 mb-1">Tax Payable (₹)</label><input id="tr-payable" type="number" class="ssvs-input" value="0"></div>
                    </div>
                    <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Save Record</button>
                </form>`
            );
            document.getElementById('tax-rec-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                await apiRequest('/api/compliance/tax', {
                    method: 'POST',
                    body: JSON.stringify({
                        client_id: document.getElementById('tr-client').value,
                        tax_type: document.getElementById('tr-type').value,
                        assessment_year: document.getElementById('tr-ay').value,
                        period_label: document.getElementById('tr-period').value,
                        taxable_amount: parseFloat(document.getElementById('tr-taxable').value) || 0,
                        tax_payable: parseFloat(document.getElementById('tr-payable').value) || 0,
                    }),
                });
                closeModal();
                showToast('Tax computation record added.', 'success');
                onReload();
            });
        });
    }, 0);

    return `
        <div class="space-y-4">
            ${isInternal ? `<div class="flex justify-end"><button type="button" id="add-tax-rec-btn" class="btn-gold px-4 py-2 rounded-xl text-xs">+ Add Tax Record</button></div>` : ''}
            <div class="ssvs-card overflow-hidden">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                        <tr><th class="p-3.5">Client</th><th class="p-3.5">Type</th><th class="p-3.5">Period</th><th class="p-3.5">Taxable</th><th class="p-3.5">Payable</th><th class="p-3.5">Status</th></tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        ${taxRows.map(r => `
                            <tr>
                                <td class="p-3.5 font-semibold text-white">${escapeHtml(clientMap[r.client_id] || '')}</td>
                                <td class="p-3.5 uppercase text-brand-gold">${escapeHtml(r.tax_type)}</td>
                                <td class="p-3.5">${escapeHtml(r.assessment_year)} &bull; ${escapeHtml(r.period_label)}</td>
                                <td class="p-3.5 font-mono">${formatINR(r.taxable_amount)}</td>
                                <td class="p-3.5 font-mono">${formatINR(r.tax_payable)}</td>
                                <td class="p-3.5">${statusBadge(r.filing_status)}</td>
                            </tr>
                        `).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-500">No tax computation records yet.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderAuditPanel(auditRows, clientMap, isInternal, clients, onReload) {
    setTimeout(() => {
        document.getElementById('add-audit-rec-btn')?.addEventListener('click', () => {
            openModal(
                'New Audit Engagement',
                `<form id="audit-rec-form" class="space-y-3 text-xs">
                    <div><label class="block text-slate-300 mb-1">Client *</label><select id="au-client" class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                    <div class="grid sm:grid-cols-2 gap-3">
                        <div><label class="block text-slate-300 mb-1">Audit Type *</label><select id="au-type" class="ssvs-input"><option value="statutory">Statutory Audit</option><option value="tax_audit">Tax Audit (44AB)</option><option value="internal">Internal Audit</option><option value="gst_audit">GST Audit</option></select></div>
                        <div><label class="block text-slate-300 mb-1">Financial Year *</label><input id="au-fy" required class="ssvs-input" value="FY 2025-26"></div>
                    </div>
                    <div><label class="block text-slate-300 mb-1">Working Papers Notes</label><textarea id="au-notes" class="ssvs-input"></textarea></div>
                    <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Create Audit Record</button>
                </form>`
            );
            document.getElementById('audit-rec-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                await apiRequest('/api/compliance/audits', {
                    method: 'POST',
                    body: JSON.stringify({
                        client_id: document.getElementById('au-client').value,
                        audit_type: document.getElementById('au-type').value,
                        financial_year: document.getElementById('au-fy').value,
                        working_papers_notes: document.getElementById('au-notes').value,
                    }),
                });
                closeModal();
                showToast('Audit record created.', 'success');
                onReload();
            });
        });
    }, 0);

    return `
        <div class="space-y-4">
            ${isInternal ? `<div class="flex justify-end"><button type="button" id="add-audit-rec-btn" class="btn-gold px-4 py-2 rounded-xl text-xs">+ Add Audit Engagement</button></div>` : ''}
            <div class="ssvs-card overflow-hidden">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                        <tr><th class="p-3.5">Client</th><th class="p-3.5">Audit Type</th><th class="p-3.5">FY</th><th class="p-3.5">Evidence</th><th class="p-3.5">Review Status</th></tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        ${auditRows.map(a => `
                            <tr>
                                <td class="p-3.5 font-semibold text-white">${escapeHtml(clientMap[a.client_id] || '')}</td>
                                <td class="p-3.5 uppercase text-brand-gold">${escapeHtml(a.audit_type.replace('_', ' '))}</td>
                                <td class="p-3.5">${escapeHtml(a.financial_year)}</td>
                                <td class="p-3.5">${escapeHtml(a.evidence_status)}</td>
                                <td class="p-3.5">${statusBadge(a.review_status)}</td>
                            </tr>
                        `).join('') || '<tr><td colspan="5" class="p-6 text-center text-slate-500">No audit records yet.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderPayrollPanel(payrollRows, clientMap, isInternal, canApprove, clients, onReload) {
    setTimeout(() => {
        document.getElementById('add-payroll-btn')?.addEventListener('click', () => {
            openModal(
                'Add Payroll Entry',
                `<form id="payroll-rec-form" class="space-y-3 text-xs">
                    <div class="grid sm:grid-cols-2 gap-3">
                        <div><label class="block text-slate-300 mb-1">Client *</label><select id="pr-client" class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                        <div><label class="block text-slate-300 mb-1">Employee Name *</label><input id="pr-emp" required class="ssvs-input"></div>
                        <div><label class="block text-slate-300 mb-1">Pay Period *</label><input id="pr-period" required class="ssvs-input" value="Nov 2026"></div>
                        <div><label class="block text-slate-300 mb-1">Basic Salary (₹) *</label><input id="pr-basic" type="number" required class="ssvs-input" value="30000"></div>
                        <div><label class="block text-slate-300 mb-1">HRA (₹)</label><input id="pr-hra" type="number" class="ssvs-input" value="12000"></div>
                        <div><label class="block text-slate-300 mb-1">PF + TDS Deductions (₹)</label><input id="pr-pf" type="number" class="ssvs-input" value="3600"></div>
                    </div>
                    <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Save Payroll Record</button>
                </form>`
            );
            document.getElementById('payroll-rec-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                await apiRequest('/api/compliance/payroll', {
                    method: 'POST',
                    body: JSON.stringify({
                        client_id: document.getElementById('pr-client').value,
                        employee_name: document.getElementById('pr-emp').value,
                        pay_period: document.getElementById('pr-period').value,
                        basic_salary: parseFloat(document.getElementById('pr-basic').value) || 0,
                        hra: parseFloat(document.getElementById('pr-hra').value) || 0,
                        pf_deduction: parseFloat(document.getElementById('pr-pf').value) || 0,
                    }),
                });
                closeModal();
                showToast('Payroll record created.', 'success');
                onReload();
            });
        });

        document.querySelectorAll('[data-approve-payroll]').forEach(btn => {
            btn.addEventListener('click', async () => {
                await apiRequest(`/api/compliance/payroll/${btn.getAttribute('data-approve-payroll')}/approve`, { method: 'POST' });
                showToast('Payroll approved.', 'success');
                onReload();
            });
        });
    }, 0);

    return `
        <div class="space-y-4">
            ${isInternal ? `<div class="flex justify-end"><button type="button" id="add-payroll-btn" class="btn-gold px-4 py-2 rounded-xl text-xs">+ Add Payroll Record</button></div>` : ''}
            <div class="ssvs-card overflow-hidden">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                        <tr><th class="p-3.5">Client</th><th class="p-3.5">Employee</th><th class="p-3.5">Period</th><th class="p-3.5">Gross</th><th class="p-3.5">Net Payable</th><th class="p-3.5">Status</th><th></th></tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        ${payrollRows.map(p => `
                            <tr>
                                <td class="p-3.5 text-slate-300">${escapeHtml(clientMap[p.client_id] || '')}</td>
                                <td class="p-3.5 font-bold text-white">${escapeHtml(p.employee_name)}</td>
                                <td class="p-3.5">${escapeHtml(p.pay_period)}</td>
                                <td class="p-3.5 font-mono">${formatINR(p.gross_salary)}</td>
                                <td class="p-3.5 font-mono text-emerald-400">${formatINR(p.net_salary)}</td>
                                <td class="p-3.5">${statusBadge(p.approval_status)}</td>
                                <td class="p-3.5">${canApprove && p.approval_status !== 'approved' ? `<button type="button" data-approve-payroll="${escapeHtml(p.id)}" class="px-2 py-1 rounded bg-emerald-500/20 text-emerald-300">Approve</button>` : ''}</td>
                            </tr>
                        `).join('') || '<tr><td colspan="7" class="p-6 text-center text-slate-500">No payroll records yet.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function openAddComplianceModal(clients, onSaved) {
    openModal(
        'Add Compliance Workflow Record',
        `<form id="add-comp-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-2 gap-3">
                <div><label class="block text-slate-300 mb-1">Client *</label><select id="ac-client" class="ssvs-input">${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                <div><label class="block text-slate-300 mb-1">Module *</label><select id="ac-mod" class="ssvs-input"><option value="income_tax">Income Tax</option><option value="gst">GST</option><option value="tds">TDS</option><option value="audit">Audit</option><option value="mca_roc">MCA / ROC</option><option value="payroll">Payroll</option></select></div>
                <div><label class="block text-slate-300 mb-1">Period *</label><input id="ac-period" required class="ssvs-input" placeholder="Nov 2026 / Q3"></div>
                <div><label class="block text-slate-300 mb-1">FY / AY *</label><input id="ac-fy" required class="ssvs-input" value="FY 2026-27"></div>
                <div><label class="block text-slate-300 mb-1">Due Date</label><input id="ac-due" type="date" class="ssvs-input"></div>
                <div><label class="block text-slate-300 mb-1">Status</label><select id="ac-status" class="ssvs-input"><option value="collecting_docs">Collecting Docs</option><option value="in_preparation">In Preparation</option><option value="pending_review">Pending Review</option></select></div>
            </div>
            <div><label class="block text-slate-300 mb-1">Notes</label><textarea id="ac-notes" class="ssvs-input"></textarea></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Record</button>
        </form>`
    );
    document.getElementById('add-comp-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/compliance/records', {
                method: 'POST',
                body: JSON.stringify({
                    client_id: document.getElementById('ac-client').value,
                    module: document.getElementById('ac-mod').value,
                    period_label: document.getElementById('ac-period').value,
                    assessment_or_fy: document.getElementById('ac-fy').value,
                    due_date: document.getElementById('ac-due').value || null,
                    status: document.getElementById('ac-status').value,
                    summary_notes: document.getElementById('ac-notes').value || null,
                }),
            });
            closeModal();
            showToast('Compliance record created.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

function openAddDSCModal(clients, onSaved) {
    openModal(
        'Register DSC Hardware Token',
        `<form id="add-dsc-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-2 gap-3">
                <div><label class="block text-slate-300 mb-1">Client</label><select id="dsc-client" class="ssvs-input"><option value="">Firm / Unlinked</option>${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                <div><label class="block text-slate-300 mb-1">Holder Name *</label><input id="dsc-holder" required class="ssvs-input"></div>
                <div><label class="block text-slate-300 mb-1">Entity Name *</label><input id="dsc-entity" required class="ssvs-input"></div>
                <div><label class="block text-slate-300 mb-1">Token Serial # *</label><input id="dsc-serial" required class="ssvs-input" placeholder="HYD-TOK-2026"></div>
                <div><label class="block text-slate-300 mb-1">Safe Location *</label><input id="dsc-loc" required class="ssvs-input" placeholder="Cabinet A, Locker 4"></div>
                <div><label class="block text-slate-300 mb-1">Expiry Date *</label><input id="dsc-exp" type="date" required class="ssvs-input"></div>
            </div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save DSC Token</button>
        </form>`
    );
    document.getElementById('add-dsc-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/compliance/dsc', {
                method: 'POST',
                body: JSON.stringify({
                    client_id: document.getElementById('dsc-client').value || null,
                    holder_name: document.getElementById('dsc-holder').value,
                    entity_name: document.getElementById('dsc-entity').value,
                    token_serial: document.getElementById('dsc-serial').value,
                    safe_location: document.getElementById('dsc-loc').value,
                    expiry_date: document.getElementById('dsc-exp').value,
                }),
            });
            closeModal();
            showToast('DSC token saved to database.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

function openAddDeadlineModal(clients, onSaved) {
    openModal(
        'Add Compliance Deadline',
        `<form id="add-dl-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-2 gap-3">
                <div><label class="block text-slate-300 mb-1">Client</label><select id="dl-client" class="ssvs-input"><option value="">All / Template</option>${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}</select></div>
                <div><label class="block text-slate-300 mb-1">Category *</label><select id="dl-cat" class="ssvs-input"><option value="gst">GST</option><option value="income_tax">Income Tax</option><option value="tds">TDS</option><option value="audit">Audit</option><option value="mca_roc">MCA / ROC</option><option value="payroll">Payroll</option></select></div>
                <div><label class="block text-slate-300 mb-1">Title *</label><input id="dl-title" required class="ssvs-input"></div>
                <div><label class="block text-slate-300 mb-1">Period *</label><input id="dl-period" required class="ssvs-input" value="Monthly"></div>
                <div><label class="block text-slate-300 mb-1">Due Date *</label><input id="dl-date" type="date" required class="ssvs-input"></div>
            </div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Deadline</button>
        </form>`
    );
    document.getElementById('add-dl-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/compliance/deadlines', {
                method: 'POST',
                body: JSON.stringify({
                    client_id: document.getElementById('dl-client').value || null,
                    category: document.getElementById('dl-cat').value,
                    title: document.getElementById('dl-title').value,
                    period_label: document.getElementById('dl-period').value,
                    due_date: document.getElementById('dl-date').value,
                }),
            });
            closeModal();
            showToast('Deadline added.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
