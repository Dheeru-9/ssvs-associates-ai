/**
 * Database-Driven Reports & Analytics Module.
 */

import { apiRequest } from '../api.js';
import { escapeHtml, formatINR } from '../components.js';

export async function renderReportsModule(container) {
    try {
        const rep = await apiRequest('/api/reports/summary');
        const c = rep.client_summary || {};
        const t = rep.task_summary || {};
        const d = rep.document_summary || {};
        const fin = rep.financial_summary;

        container.innerHTML = `
            <div class="space-y-6">
                <div>
                    <h2 class="text-xl font-bold text-white">Practice Reports &amp; Analytics</h2>
                    <p class="text-xs text-slate-400">Live PostgreSQL / SQLAlchemy metrics scoped to your authorization level.</p>
                </div>

                <div class="grid md:grid-cols-3 gap-5 text-xs">
                    <div class="ssvs-card p-5 space-y-2">
                        <h3 class="font-bold text-brand-gold uppercase">Client Summary</h3>
                        <p class="flex justify-between"><span>Total Clients:</span><strong>${c.total ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Individual:</span><strong>${c.individual ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Business / Corporate:</span><strong>${c.business ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Onboarding Pending:</span><strong class="text-amber-300">${c.onboarding ?? 0}</strong></p>
                    </div>
                    <div class="ssvs-card p-5 space-y-2">
                        <h3 class="font-bold text-sky-400 uppercase">Task Completion</h3>
                        <p class="flex justify-between"><span>Total Tasks:</span><strong>${t.total ?? 0}</strong></p>
                        <p class="flex justify-between"><span>In Progress / Pending Review:</span><strong>${(t.in_progress ?? 0) + (t.pending_review ?? 0)}</strong></p>
                        <p class="flex justify-between"><span>Completed:</span><strong class="text-emerald-400">${t.completed ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Overdue:</span><strong class="text-rose-400">${t.overdue ?? 0}</strong></p>
                    </div>
                    <div class="ssvs-card p-5 space-y-2">
                        <h3 class="font-bold text-emerald-400 uppercase">Document Vault</h3>
                        <p class="flex justify-between"><span>Total Documents:</span><strong>${d.total ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Awaiting Review:</span><strong class="text-amber-300">${d.pending_review ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Approved:</span><strong class="text-emerald-400">${d.approved ?? 0}</strong></p>
                        <p class="flex justify-between"><span>Rejected:</span><strong class="text-rose-400">${d.rejected ?? 0}</strong></p>
                    </div>
                </div>

                ${fin ? `
                    <div class="ssvs-card p-6 grid sm:grid-cols-4 gap-4 text-xs">
                        <div><p class="text-slate-400">Invoices Issued</p><p class="text-xl font-bold text-white">${fin.total_invoices}</p></div>
                        <div><p class="text-slate-400">Total Billed</p><p class="text-xl font-bold font-mono text-white">${formatINR(fin.total_billed)}</p></div>
                        <div><p class="text-slate-400">Total Collected</p><p class="text-xl font-bold font-mono text-emerald-400">${formatINR(fin.total_collected)}</p></div>
                        <div><p class="text-slate-400">Outstanding</p><p class="text-xl font-bold font-mono text-amber-300">${formatINR(fin.total_outstanding)}</p></div>
                    </div>
                ` : ''}

                ${(rep.employee_workload || []).length ? `
                    <div class="ssvs-card p-6 space-y-3">
                        <h3 class="text-sm font-bold text-white">Employee Workload Summary</h3>
                        <table class="w-full text-left text-xs">
                            <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                                <tr><th class="p-3">Employee</th><th class="p-3">Designation</th><th class="p-3">Open Tasks</th><th class="p-3">Completed</th></tr>
                            </thead>
                            <tbody class="divide-y divide-slate-800">
                                ${rep.employee_workload.map(w => `
                                    <tr>
                                        <td class="p-3 font-bold text-white">${escapeHtml(w.full_name)}</td>
                                        <td class="p-3 text-slate-300">${escapeHtml(w.designation)}</td>
                                        <td class="p-3 font-mono text-amber-300">${w.open_tasks}</td>
                                        <td class="p-3 font-mono text-emerald-400">${w.completed_tasks}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                ` : ''}
            </div>
        `;
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}
