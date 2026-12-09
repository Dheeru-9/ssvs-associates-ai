/**
 * Permanent Document Management Vault (Private Storage, Versioning, Signed Downloads, Review & AI Extraction).
 */

import { apiRequest, getAuthToken } from '../api.js';
import { authState } from '../auth.js';
import {
    closeModal,
    confirmDialog,
    escapeHtml,
    formatBytes,
    formatDate,
    openModal,
    renderEmptyState,
    showToast,
    statusBadge,
} from '../components.js';

export async function renderDocumentsModule(container) {
    const role = authState.user.role_code;
    const isReviewer = ['ceo_admin', 'chartered_accountant'].includes(role);

    try {
        const [docs, categories, clients] = await Promise.all([
            apiRequest('/api/documents'),
            apiRequest('/api/documents/categories'),
            apiRequest('/api/clients'),
        ]);

        container.innerHTML = `
            <div class="space-y-6">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                        <h2 class="text-xl font-bold text-white">Document Management Vault</h2>
                        <p class="text-xs text-slate-400">Private encrypted storage with folder organization, version tracking, CA review &amp; AI extraction.</p>
                    </div>
                </div>

                <!-- Upload Panel -->
                <form id="doc-upload-form" class="ssvs-card p-6 space-y-4">
                    <h3 class="text-sm font-bold text-brand-gold">Upload Document</h3>
                    <div class="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                        <div>
                            <label class="block text-slate-300 mb-1">Client *</label>
                            <select id="up-client" required class="ssvs-input">
                                ${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}
                            </select>
                        </div>
                        <div>
                            <label class="block text-slate-300 mb-1">Category (Auto-suggested if blank)</label>
                            <select id="up-category" class="ssvs-input">
                                <option value="">Auto-detect via AI</option>
                                ${categories.map(cat => `<option value="${escapeHtml(cat.id)}">${escapeHtml(cat.name)}</option>`).join('')}
                            </select>
                        </div>
                        <div>
                            <label class="block text-slate-300 mb-1">Folder Path</label>
                            <input id="up-folder" type="text" class="ssvs-input" value="/FY2026-27">
                        </div>
                        <div>
                            <label class="block text-slate-300 mb-1">Document Title</label>
                            <input id="up-title" type="text" class="ssvs-input" placeholder="Optional custom title">
                        </div>
                    </div>
                    <div class="grid sm:grid-cols-2 gap-3 text-xs items-end">
                        <div>
                            <label class="block text-slate-300 mb-1">Select File (PDF, PNG, JPG, XLSX, CSV, DOCX, ZIP &bull; Max 25MB) *</label>
                            <input id="up-file" type="file" required class="ssvs-input text-xs">
                        </div>
                        <div class="flex gap-3">
                            <input id="up-desc" type="text" class="ssvs-input" placeholder="Description or notes...">
                            <button type="submit" id="up-submit-btn" class="btn-gold px-5 py-2.5 rounded-xl text-xs shrink-0">
                                <i class="fa-solid fa-cloud-arrow-up mr-1.5"></i>Upload
                            </button>
                        </div>
                    </div>
                </form>

                <!-- Search & Filters -->
                <div class="ssvs-card p-4 grid sm:grid-cols-4 gap-3 text-xs">
                    <input id="doc-filter-q" type="text" class="ssvs-input sm:col-span-2" placeholder="Search filename, title, or extracted text...">
                    <select id="doc-filter-client" class="ssvs-input">
                        <option value="">All Authorized Clients</option>
                        ${clients.map(c => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.display_name)}</option>`).join('')}
                    </select>
                    <select id="doc-filter-cat" class="ssvs-input">
                        <option value="">All Categories</option>
                        ${categories.map(cat => `<option value="${escapeHtml(cat.id)}">${escapeHtml(cat.name)}</option>`).join('')}
                    </select>
                </div>

                <!-- Documents Table -->
                <div id="documents-table-wrap" class="ssvs-card overflow-hidden">
                    ${renderDocumentsTable(docs, clients, isReviewer)}
                </div>
            </div>
        `;

        document.getElementById('doc-upload-form')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const fileInput = document.getElementById('up-file');
            if (!fileInput.files.length) return;
            const fd = new FormData();
            fd.append('file', fileInput.files[0]);
            fd.append('client_id', document.getElementById('up-client').value);
            const cat = document.getElementById('up-category').value;
            if (cat) fd.append('category_id', cat);
            fd.append('folder_path', document.getElementById('up-folder').value || '/');
            const title = document.getElementById('up-title').value.trim();
            if (title) fd.append('title', title);
            const desc = document.getElementById('up-desc').value.trim();
            if (desc) fd.append('description', desc);

            try {
                await apiRequest('/api/documents/upload', { method: 'POST', body: fd });
                showToast('Document uploaded and persisted privately.', 'success');
                renderDocumentsModule(container);
            } catch (err) {
                showToast(err.message, 'error');
            }
        });

        const reloadDocs = async () => {
            const params = new URLSearchParams();
            const q = document.getElementById('doc-filter-q')?.value.trim();
            const cid = document.getElementById('doc-filter-client')?.value;
            const cat = document.getElementById('doc-filter-cat')?.value;
            if (q) params.set('q', q);
            if (cid) params.set('client_id', cid);
            if (cat) params.set('category_id', cat);
            const filtered = await apiRequest(`/api/documents?${params.toString()}`);
            document.getElementById('documents-table-wrap').innerHTML = renderDocumentsTable(filtered, clients, isReviewer);
            bindDocActions(filtered, isReviewer, () => reloadDocs());
        };

        document.getElementById('doc-filter-q')?.addEventListener('input', reloadDocs);
        document.getElementById('doc-filter-client')?.addEventListener('change', reloadDocs);
        document.getElementById('doc-filter-cat')?.addEventListener('change', reloadDocs);

        bindDocActions(docs, isReviewer, () => renderDocumentsModule(container));
    } catch (err) {
        container.innerHTML = `<div class="ssvs-card p-6 text-rose-400 text-sm">${escapeHtml(err.message)}</div>`;
    }
}

function renderDocumentsTable(docs, clients, isReviewer) {
    if (!docs.length) {
        return `<div class="p-6">${renderEmptyState('No documents stored yet', 'Upload a document above to persist it in the private vault.', 'fa-file-shield')}</div>`;
    }
    const clientMap = Object.fromEntries(clients.map(c => [c.id, c.display_name]));
    return `
        <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
                <thead class="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
                    <tr>
                        <th class="p-3.5">Document</th>
                        <th class="p-3.5">Client / Folder</th>
                        <th class="p-3.5">Category / AI Tag</th>
                        <th class="p-3.5">Ver / Size</th>
                        <th class="p-3.5">Status</th>
                        <th class="p-3.5">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-800">
                    ${docs.map(d => `
                        <tr class="hover:bg-slate-900/50">
                            <td class="p-3.5">
                                <p class="font-bold text-white">${escapeHtml(d.title)}</p>
                                <p class="text-[11px] text-slate-400 font-mono">${escapeHtml(d.original_filename)}</p>
                            </td>
                            <td class="p-3.5">
                                <p class="text-slate-200">${escapeHtml(clientMap[d.client_id] || d.client_id)}</p>
                                <p class="text-[11px] text-slate-500 font-mono">${escapeHtml(d.folder_path)}</p>
                            </td>
                            <td class="p-3.5">
                                <p class="text-slate-200">${escapeHtml(d.category_name || 'Uncategorized')}</p>
                                ${d.ai_classification ? `<p class="text-[10px] text-brand-gold">AI: ${escapeHtml(d.ai_classification)} ${d.ai_reviewed ? '(Verified)' : '(Suggestion)'}</p>` : ''}
                            </td>
                            <td class="p-3.5 font-mono text-slate-300">
                                v${d.current_version} &bull; ${formatBytes(d.file_size_bytes)}
                                <p class="text-[10px] text-slate-500">${formatDate(d.created_at)}</p>
                            </td>
                            <td class="p-3.5">${statusBadge(d.status)}</td>
                            <td class="p-3.5">
                                <div class="flex flex-wrap gap-1.5">
                                    <button type="button" data-doc-download="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-sky-500/20 text-sky-300 hover:bg-sky-500/30">Download</button>
                                    <button type="button" data-doc-ai="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30">AI Inspect</button>
                                    <button type="button" data-doc-rename="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-slate-800 text-slate-200 hover:bg-slate-700">Rename</button>
                                    <button type="button" data-doc-version="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-slate-800 text-slate-200 hover:bg-slate-700">+Version</button>
                                    ${isReviewer ? `<button type="button" data-doc-review="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-brand-gold/20 text-brand-gold hover:bg-brand-gold/30">Review</button>` : ''}
                                    ${isReviewer ? `<button type="button" data-doc-delete="${escapeHtml(d.id)}" class="px-2.5 py-1 rounded bg-rose-500/20 text-rose-300 hover:bg-rose-500/30">Delete</button>` : ''}
                                </div>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

function bindDocActions(docs, isReviewer, onReload) {
    const docMap = Object.fromEntries(docs.map(d => [d.id, d]));

    document.querySelectorAll('[data-doc-download]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-doc-download');
            try {
                const { signed_url } = await apiRequest(`/api/documents/${id}/signed-url`);
                window.open(signed_url, '_blank');
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });

    document.querySelectorAll('[data-doc-ai]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-doc-ai');
            try {
                const res = await apiRequest(`/api/ai/analyze-document/${id}`, { method: 'POST' });
                openModal(
                    'Local AI Document Extraction & Classification',
                    `<div class="space-y-3 text-xs">
                        <div class="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200">
                            ${escapeHtml(res.disclaimer)}
                        </div>
                        <div class="grid sm:grid-cols-2 gap-3 p-3 rounded-xl bg-slate-950 border border-slate-800">
                            <p><span class="text-slate-400">Suggested Category:</span> <strong class="text-brand-gold">${escapeHtml(res.suggested_category_code)}</strong> (${Math.round((res.confidence || 0) * 100)}%)</p>
                            <p><span class="text-slate-400">Method:</span> ${escapeHtml(res.extraction_method)}</p>
                        </div>
                        ${res.warnings?.length ? `<p class="text-amber-300">${escapeHtml(res.warnings.join(' | '))}</p>` : ''}
                        <div>
                            <p class="font-bold text-white mb-1">Extracted Identifiers (Suggestion):</p>
                            <pre class="p-3 rounded-xl bg-slate-950 border border-slate-800 overflow-x-auto text-[11px] text-emerald-300">${escapeHtml(JSON.stringify(res.extracted_entities, null, 2))}</pre>
                        </div>
                        <div>
                            <p class="font-bold text-white mb-1">Text Preview:</p>
                            <pre class="p-3 rounded-xl bg-slate-950 border border-slate-800 max-h-40 overflow-y-auto whitespace-pre-wrap text-[11px] text-slate-300">${escapeHtml(res.text_preview || 'No embedded text extracted.')}</pre>
                        </div>
                    </div>`
                );
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    });

    document.querySelectorAll('[data-doc-rename]').forEach(btn => {
        btn.addEventListener('click', () => {
            const d = docMap[btn.getAttribute('data-doc-rename')];
            openModal(
                'Rename / Update Document',
                `<form id="doc-rename-form" class="space-y-3 text-xs">
                    <div><label class="block text-slate-300 mb-1">Title *</label><input id="dr-title" required class="ssvs-input" value="${escapeHtml(d.title)}"></div>
                    <div><label class="block text-slate-300 mb-1">Folder Path</label><input id="dr-folder" class="ssvs-input" value="${escapeHtml(d.folder_path)}"></div>
                    <div><label class="block text-slate-300 mb-1">Description</label><textarea id="dr-desc" class="ssvs-input">${escapeHtml(d.description || '')}</textarea></div>
                    <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Save</button>
                </form>`,
                'max-w-md'
            );
            document.getElementById('doc-rename-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    await apiRequest(`/api/documents/${d.id}`, {
                        method: 'PATCH',
                        body: JSON.stringify({
                            title: document.getElementById('dr-title').value,
                            folder_path: document.getElementById('dr-folder').value,
                            description: document.getElementById('dr-desc').value,
                        }),
                    });
                    closeModal();
                    showToast('Document updated.', 'success');
                    onReload();
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        });
    });

    document.querySelectorAll('[data-doc-version]').forEach(btn => {
        btn.addEventListener('click', () => {
            const d = docMap[btn.getAttribute('data-doc-version')];
            openModal(
                `Upload New Version (${d.title})`,
                `<form id="doc-ver-form" class="space-y-3 text-xs">
                    <div><label class="block text-slate-300 mb-1">New File *</label><input id="dv-file" type="file" required class="ssvs-input"></div>
                    <div><label class="block text-slate-300 mb-1">Change Notes</label><input id="dv-notes" class="ssvs-input" placeholder="Revised statement..."></div>
                    <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Upload v${d.current_version + 1}</button>
                </form>`,
                'max-w-md'
            );
            document.getElementById('doc-ver-form')?.addEventListener('submit', async (e) => {
                e.preventDefault();
                const fd = new FormData();
                fd.append('file', document.getElementById('dv-file').files[0]);
                fd.append('change_notes', document.getElementById('dv-notes').value);
                try {
                    await apiRequest(`/api/documents/${d.id}/versions`, { method: 'POST', body: fd });
                    closeModal();
                    showToast('New version uploaded.', 'success');
                    onReload();
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        });
    });

    if (isReviewer) {
        document.querySelectorAll('[data-doc-review]').forEach(btn => {
            btn.addEventListener('click', () => {
                const d = docMap[btn.getAttribute('data-doc-review')];
                openModal(
                    `Review Document: ${d.title}`,
                    `<form id="doc-rev-form" class="space-y-3 text-xs">
                        <div>
                            <label class="block text-slate-300 mb-1">Decision *</label>
                            <select id="drev-status" class="ssvs-input">
                                <option value="approved">Approve</option>
                                <option value="rejected">Reject (Requires Re-upload)</option>
                                <option value="pending_review">Keep Pending Review</option>
                            </select>
                        </div>
                        <div><label class="block text-slate-300 mb-1">Review Notes</label><textarea id="drev-notes" class="ssvs-input">${escapeHtml(d.review_notes || '')}</textarea></div>
                        <button type="submit" class="btn-gold px-5 py-2 rounded-xl text-xs">Submit Review</button>
                    </form>`,
                    'max-w-md'
                );
                document.getElementById('doc-rev-form')?.addEventListener('submit', async (e) => {
                    e.preventDefault();
                    try {
                        await apiRequest(`/api/documents/${d.id}/review`, {
                            method: 'POST',
                            body: JSON.stringify({
                                status: document.getElementById('drev-status').value,
                                review_notes: document.getElementById('drev-notes').value,
                            }),
                        });
                        closeModal();
                        showToast('Document review saved.', 'success');
                        onReload();
                    } catch (err) {
                        showToast(err.message, 'error');
                    }
                });
            });
        });

        document.querySelectorAll('[data-doc-delete]').forEach(btn => {
            btn.addEventListener('click', async () => {
                const id = btn.getAttribute('data-doc-delete');
                if (await confirmDialog('Delete Document', 'Soft-delete this document from active client listings?')) {
                    try {
                        await apiRequest(`/api/documents/${id}`, { method: 'DELETE' });
                        showToast('Document deleted.', 'success');
                        onReload();
                    } catch (err) {
                        showToast(err.message, 'error');
                    }
                }
            });
        });
    }
}
