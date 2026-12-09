/**
 * Employee, Department & Role Management Module (CEO / CA views).
 */

import { apiRequest } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, openModal, roleDisplayName, showToast, statusBadge } from '../components.js';

export async function renderEmployeesModule(container) {
    const isCeo = authState.user.role_code === 'ceo_admin';
    try {
        const [employees, departments] = await Promise.all([
            apiRequest('/api/employees'),
            apiRequest('/api/employees/departments/list'),
        ]);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">Employees &amp; Departments</h2>
                        <p class="text-xs text-slate-400">Manage Chartered Accountants, Staff Executives, Article Assistants &amp; Departments.</p>
                    </div>
                    ${isCeo ? `
                        <div class="flex gap-2">
                            <button type="button" id="add-dept-btn" class="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold">Add Department</button>
                            <button type="button" id="add-emp-btn" class="btn-gold px-4 py-2.5 rounded-xl text-xs"><i class="fa-solid fa-user-plus mr-1.5"></i>Register Employee</button>
                        </div>
                    ` : ''}
                </div>

                <!-- Departments Strip -->
                <div class="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    ${departments.map(d => `
                        <div class="ssvs-card p-4">
                            <span class="text-[10px] font-mono text-brand-gold">${escapeHtml(d.code)}</span>
                            <p class="text-sm font-bold text-white mt-0.5">${escapeHtml(d.name)}</p>
                            <p class="text-[11px] text-slate-400 mt-1">${escapeHtml(d.description || '')}</p>
                        </div>
                    `).join('')}
                </div>

                <!-- Employees Table -->
                <div class="ssvs-card overflow-hidden">
                    <div class="overflow-x-auto">
                        <table class="w-full text-left text-xs">
                            <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                                <tr>
                                    <th class="p-3.5">Code</th>
                                    <th class="p-3.5">Name &amp; Email</th>
                                    <th class="p-3.5">Role</th>
                                    <th class="p-3.5">Department</th>
                                    <th class="p-3.5">Designation</th>
                                    <th class="p-3.5">Status</th>
                                    ${isCeo ? '<th class="p-3.5">Actions</th>' : ''}
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-slate-800">
                                ${employees.map(e => `
                                    <tr class="hover:bg-slate-900/60">
                                        <td class="p-3.5 font-mono text-brand-gold">${escapeHtml(e.employee_code)}</td>
                                        <td class="p-3.5">
                                            <p class="font-bold text-white">${escapeHtml(e.full_name)}</p>
                                            <p class="text-[11px] text-slate-400">${escapeHtml(e.email)}</p>
                                        </td>
                                        <td class="p-3.5">${escapeHtml(roleDisplayName(e.role_code))}</td>
                                        <td class="p-3.5 text-slate-300">${escapeHtml(e.department_name || '—')}</td>
                                        <td class="p-3.5 text-slate-300">${escapeHtml(e.designation)}</td>
                                        <td class="p-3.5">${statusBadge(e.is_active ? 'active' : 'inactive')}</td>
                                        ${isCeo ? `
                                            <td class="p-3.5">
                                                <button type="button" data-toggle-emp="${escapeHtml(e.id)}" data-active="${e.is_active}" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs">
                                                    ${e.is_active ? 'Deactivate' : 'Activate'}
                                                </button>
                                            </td>
                                        ` : ''}
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;

        if (isCeo) {
            document.getElementById('add-emp-btn')?.addEventListener('click', () =>
                openRegisterEmployeeModal(departments, () => renderEmployeesModule(container))
            );
            document.getElementById('add-dept-btn')?.addEventListener('click', () =>
                openAddDepartmentModal(() => renderEmployeesModule(container))
            );
            document.querySelectorAll('[data-toggle-emp]').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const id = btn.getAttribute('data-toggle-emp');
                    const active = btn.getAttribute('data-active') === 'true';
                    try {
                        await apiRequest(`/api/employees/${id}`, {
                            method: 'PATCH',
                            body: JSON.stringify({ is_active: !active }),
                        });
                        showToast(`Employee ${!active ? 'activated' : 'deactivated'}.`, 'success');
                        renderEmployeesModule(container);
                    } catch (err) {
                        showToast(err.message, 'error');
                    }
                });
            });
        }
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function openRegisterEmployeeModal(departments, onSaved) {
    openModal(
        'Register Firm Employee',
        `<form id="reg-emp-form" class="space-y-3 text-xs">
            <div class="grid sm:grid-cols-2 gap-3">
                <div>
                    <label class="block text-slate-300 mb-1">Employee Code *</label>
                    <input id="ne-code" required class="ssvs-input uppercase" placeholder="SSVS-EMP-010">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Full Name *</label>
                    <input id="ne-name" required class="ssvs-input" placeholder="Full Name">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Email *</label>
                    <input id="ne-email" type="email" required class="ssvs-input" placeholder="staff@ssvs.local">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Initial Password *</label>
                    <input id="ne-pass" type="password" required minlength="8" class="ssvs-input">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Role *</label>
                    <select id="ne-role" class="ssvs-input">
                        <option value="chartered_accountant">Chartered Accountant</option>
                        <option value="ca_employee">CA Employee</option>
                        <option value="article_assistant">Article Assistant / Student</option>
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Department</label>
                    <select id="ne-dept" class="ssvs-input">
                        <option value="">None</option>
                        ${departments.map(d => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.name)}</option>`).join('')}
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Designation *</label>
                    <input id="ne-desig" required class="ssvs-input" placeholder="Tax Executive / Audit Manager">
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">ICAI Membership # (Optional)</label>
                    <input id="ne-icai" class="ssvs-input" placeholder="FCA-...">
                </div>
            </div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Create Employee Account</button>
        </form>`
    );
    document.getElementById('reg-emp-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/employees', {
                method: 'POST',
                body: JSON.stringify({
                    employee_code: document.getElementById('ne-code').value,
                    full_name: document.getElementById('ne-name').value,
                    email: document.getElementById('ne-email').value,
                    password: document.getElementById('ne-pass').value,
                    role_code: document.getElementById('ne-role').value,
                    department_id: document.getElementById('ne-dept').value || null,
                    designation: document.getElementById('ne-desig').value,
                    icai_membership_no: document.getElementById('ne-icai').value || null,
                }),
            });
            closeModal();
            showToast('Employee registered.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

function openAddDepartmentModal(onSaved) {
    openModal(
        'Create Department',
        `<form id="dept-form" class="space-y-3 text-xs">
            <div><label class="block text-slate-300 mb-1">Code *</label><input id="nd-code" required class="ssvs-input uppercase" placeholder="RISK_ADVISORY"></div>
            <div><label class="block text-slate-300 mb-1">Name *</label><input id="nd-name" required class="ssvs-input" placeholder="Risk Advisory"></div>
            <div><label class="block text-slate-300 mb-1">Description</label><textarea id="nd-desc" class="ssvs-input"></textarea></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Save Department</button>
        </form>`,
        'max-w-md'
    );
    document.getElementById('dept-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/employees/departments', {
                method: 'POST',
                body: JSON.stringify({
                    code: document.getElementById('nd-code').value,
                    name: document.getElementById('nd-name').value,
                    description: document.getElementById('nd-desc').value,
                }),
            });
            closeModal();
            showToast('Department created.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
