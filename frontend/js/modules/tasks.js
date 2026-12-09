/**
 * Task Management & Review Workflow Module.
 */

import { apiRequest } from '../api.js';
import { authState } from '../auth.js';
import { closeModal, escapeHtml, formatDate, openModal, renderEmptyState, showToast, statusBadge } from '../components.js';

export async function renderTasksModule(container) {
    const role = authState.user.role_code;
    const isInternal = ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(role);
    const canCreate = ['ceo_admin', 'chartered_accountant', 'ca_employee'].includes(role);
    const canApprove = ['ceo_admin', 'chartered_accountant'].includes(role);

    try {
        const [tasks, clients, employees] = await Promise.all([
            apiRequest('/api/tasks'),
            apiRequest('/api/clients'),
            isInternal ? apiRequest('/api/employees').catch(() => []) : Promise.resolve([]),
        ]);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">Task &amp; Review Workflow</h2>
                        <p class="text-xs text-slate-400">Track engagement deliverables, priorities, due dates, and CA quality review.</p>
                    </div>
                    ${canCreate ? `
                        <button type="button" id="create-task-btn" class="btn-gold px-4 py-2.5 rounded-xl text-xs">
                            <i class="fa-solid fa-plus mr-1.5"></i>Create Task
                        </button>
                    ` : ''}
                </div>

                <div class="ssvs-card p-4 flex flex-wrap gap-3 text-xs">
                    <select id="task-status-filter" class="ssvs-input sm:w-52">
                        <option value="">All Statuses</option>
                        <option value="not_started">Not Started</option>
                        <option value="in_progress">In Progress</option>
                        <option value="pending_review">Pending Review</option>
                        <option value="completed">Completed</option>
                        <option value="on_hold">On Hold</option>
                    </select>
                </div>

                <div id="tasks-table-wrap" class="ssvs-card overflow-hidden">
                    ${renderTasksTable(tasks, clients, employees, isInternal, canApprove)}
                </div>
            </div>
        `;

        document.getElementById('task-status-filter')?.addEventListener('change', async (e) => {
            const st = e.target.value;
            const filtered = await apiRequest(`/api/tasks${st ? `?status=${st}` : ''}`);
            document.getElementById('tasks-table-wrap').innerHTML = renderTasksTable(filtered, clients, employees, isInternal, canApprove);
            bindTaskActions(filtered, isInternal, canApprove, () => renderTasksModule(container));
        });

        if (canCreate) {
            document.getElementById('create-task-btn')?.addEventListener('click', () =>
                openCreateTaskModal(clients, employees, () => renderTasksModule(container))
            );
        }
        bindTaskActions(tasks, isInternal, canApprove, () => renderTasksModule(container));
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function renderTasksTable(tasks, clients, employees, isInternal, canApprove) {
    if (!tasks.length) {
        return `<div class="p-6">${renderEmptyState('No tasks found', 'Tasks assigned to your clients or role will appear here.', 'fa-list-check')}</div>`;
    }
    const clientMap = Object.fromEntries(clients.map(c => [c.id, c.display_name]));
    const empMap = Object.fromEntries(employees.map(e => [e.id, e.full_name]));

    return `
        <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
                <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                    <tr>
                        <th class="p-3.5">Task</th>
                        <th class="p-3.5">Client</th>
                        <th class="p-3.5">Assigned To</th>
                        <th class="p-3.5">Priority / Due</th>
                        <th class="p-3.5">Status</th>
                        <th class="p-3.5">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-800">
                    ${tasks.map(t => `
                        <tr class="hover:bg-slate-900/50">
                            <td class="p-3.5">
                                <p class="font-bold text-white">${escapeHtml(t.title)}</p>
                                <p class="text-[11px] text-slate-400">${escapeHtml(t.task_type)}</p>
                            </td>
                            <td class="p-3.5 text-slate-300">${escapeHtml(clientMap[t.client_id] || 'Internal')}</td>
                            <td class="p-3.5 text-slate-300">${escapeHtml(empMap[t.assigned_to] || 'Unassigned')}</td>
                            <td class="p-3.5 font-mono">
                                <span class="uppercase text-[10px] font-bold text-amber-300">${escapeHtml(t.priority)}</span>
                                <p class="text-slate-400">${formatDate(t.due_date)}</p>
                            </td>
                            <td class="p-3.5">${statusBadge(t.status)}</td>
                            <td class="p-3.5">
                                <div class="flex flex-wrap gap-1.5">
                                    ${isInternal && t.status !== 'completed' ? `
                                        <button type="button" data-task-progress="${escapeHtml(t.id)}" data-next="in_progress" class="px-2 py-1 rounded bg-sky-500/20 text-sky-300">Start</button>
                                        <button type="button" data-task-progress="${escapeHtml(t.id)}" data-next="pending_review" class="px-2 py-1 rounded bg-amber-500/20 text-amber-300">Submit Review</button>
                                    ` : ''}
                                    ${canApprove && t.status !== 'completed' ? `
                                        <button type="button" data-task-progress="${escapeHtml(t.id)}" data-next="completed" class="px-2 py-1 rounded bg-emerald-500/20 text-emerald-300">Approve</button>
                                    ` : ''}
                                    <button type="button" data-task-comments="${escapeHtml(t.id)}" class="px-2 py-1 rounded bg-slate-800 text-slate-200">Comments (${(t.comments || []).length})</button>
                                </div>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

function bindTaskActions(tasks, isInternal, _canApprove, onReload) {
    const taskMap = Object.fromEntries(tasks.map(t => [t.id, t]));
    document.querySelectorAll('[data-task-progress]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-task-progress');
            const next = btn.getAttribute('data-next');
            try {
                await apiRequest(`/api/tasks/${id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ status: next }),
                });
                showToast(`Task updated to ${next.replace('_', ' ')}.`, 'success');
                onReload();
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });

    document.querySelectorAll('[data-task-comments]').forEach(btn => {
        btn.addEventListener('click', () => {
            const t = taskMap[btn.getAttribute('data-task-comments')];
            openModal(
                `Task Comments: ${t.title}`,
                `<div class="space-y-4 text-xs">
                    <div class="space-y-2 max-h-60 overflow-y-auto">
                        ${(t.comments || []).map(c => `
                            <div class="p-3 rounded-xl bg-slate-950 border border-slate-800">
                                <p class="text-slate-200">${escapeHtml(c.comment)}</p>
                                <p class="text-[10px] text-slate-500 mt-1">${formatDate(c.created_at)} ${c.is_internal ? '&bull; Internal Note' : ''}</p>
                            </div>
                        `).join('') || '<p class="text-slate-500">No comments yet.</p>'}
                    </div>
                    <form id="task-comment-form" class="space-y-2">
                        <textarea id="tc-body" required class="ssvs-input" placeholder="Add comment..."></textarea>
                        ${isInternal ? `<label class="flex items-center gap-2 text-slate-300"><input id="tc-internal" type="checkbox" checked> Internal Firm Comment</label>` : ''}
                        <button type="submit" class="btn-gold px-4 py-2 rounded-xl text-xs">Post Comment</button>
                    </form>
                </div>`
            );
            document.getElementById('task-comment-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    await apiRequest(`/api/tasks/${t.id}/comments`, {
                        method: 'POST',
                        body: JSON.stringify({
                            comment: document.getElementById('tc-body').value,
                            is_internal: document.getElementById('tc-internal')?.checked ?? false,
                        }),
                    });
                    closeModal();
                    showToast('Comment posted.', 'success');
                    onReload();
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        });
    });
}

function openCreateTaskModal(clients, employees, onSaved) {
    openModal(
        'Create Practice Task',
        `<form id="create-task-form" class="space-y-3 text-xs">
            <div><label class="block text-slate-300 mb-1">Task Title *</label><input id="nt-title" required class="ssvs-input" placeholder="Prepare GSTR-3B reconciliation"></div>
            <div class="grid sm:grid-cols-2 gap-3">
                <div>
                    <label class="block text-slate-300 mb-1">Client</label>
                    <select id="nt-client" class="ssvs-input">
                        <option value="">Internal / Firm-wide</option>
                        ${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Assign To Employee</label>
                    <select id="nt-emp" class="ssvs-input">
                        <option value="">Unassigned</option>
                        ${employees.map(e => `<option value="${escapeHtml(e.id)}">${escapeHtml(e.full_name)}</option>`).join('')}
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Priority</label>
                    <select id="nt-prio" class="ssvs-input">
                        <option value="medium">Medium</option>
                        <option value="high">High</option>
                        <option value="urgent">Urgent</option>
                        <option value="low">Low</option>
                    </select>
                </div>
                <div>
                    <label class="block text-slate-300 mb-1">Due Date</label>
                    <input id="nt-due" type="date" class="ssvs-input">
                </div>
            </div>
            <div><label class="block text-slate-300 mb-1">Description</label><textarea id="nt-desc" class="ssvs-input"></textarea></div>
            <button type="submit" class="btn-gold px-5 py-2.5 rounded-xl text-xs">Create Task</button>
        </form>`
    );
    document.getElementById('create-task-form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await apiRequest('/api/tasks', {
                method: 'POST',
                body: JSON.stringify({
                    title: document.getElementById('nt-title').value,
                    client_id: document.getElementById('nt-client').value || null,
                    assigned_to: document.getElementById('nt-emp').value || null,
                    priority: document.getElementById('nt-prio').value,
                    due_date: document.getElementById('nt-due').value || null,
                    description: document.getElementById('nt-desc').value || null,
                }),
            });
            closeModal();
            showToast('Task created.', 'success');
            onSaved();
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}
