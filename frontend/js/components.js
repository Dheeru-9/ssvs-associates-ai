/**
 * Reusable safe DOM helpers, toasts, modals, badges, and formatting utilities.
 */

export function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

export function formatINR(amount) {
    const num = Number(amount || 0);
    return '₹' + num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function formatBytes(bytes) {
    const b = Number(bytes || 0);
    if (b < 1024) return `${b} B`;
    if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
    return `${(b / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatDate(isoStr) {
    if (!isoStr) return '—';
    const d = new Date(isoStr);
    if (Number.isNaN(d.getTime())) return escapeHtml(isoStr);
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

export function statusBadge(status) {
    const s = String(status || 'unknown').toLowerCase();
    const map = {
        active: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        completed: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        filed: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        paid: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        resolved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
        pending_review: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        pending_approval: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        expires_soon: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        partially_paid: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        waiting_on_client: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        in_progress: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        in_preparation: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        issued: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        uploaded: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        upcoming: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        open: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
        overdue: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
        rejected: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
        expired: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
        inactive: 'bg-slate-700/40 text-slate-400 border-slate-600/40',
    };
    const cls = map[s] || 'bg-slate-800 text-slate-300 border-slate-700';
    const label = escapeHtml(s.replace(/_/g, ' ').toUpperCase());
    return `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${cls}">${label}</span>`;
}

export function roleDisplayName(roleCode) {
    const names = {
        ceo_admin: 'CEO / Super Admin',
        chartered_accountant: 'Chartered Accountant',
        ca_employee: 'CA Employee',
        article_assistant: 'Article Assistant',
        individual_client: 'Individual Client',
        business_client: 'Business Client',
    };
    return names[roleCode] || roleCode;
}

export function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const colors = {
        success: 'bg-emerald-950/95 border-emerald-500/50 text-emerald-200',
        error: 'bg-rose-950/95 border-rose-500/50 text-rose-200',
        warning: 'bg-amber-950/95 border-amber-500/50 text-amber-200',
        info: 'bg-slate-900/95 border-brand-gold/50 text-slate-100',
    };
    const toast = document.createElement('div');
    toast.className = `px-4 py-3 rounded-xl border shadow-2xl text-xs font-medium flex items-center gap-3 max-w-sm transition-opacity ${colors[type] || colors.info}`;
    toast.innerHTML = `<i class="fa-solid ${type === 'error' ? 'fa-circle-exclamation' : type === 'success' ? 'fa-circle-check' : 'fa-circle-info'}"></i><span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 4200);
}

export function openModal(title, bodyHtml, widthClass = 'max-w-2xl') {
    const root = document.getElementById('modal-root');
    if (!root) return;
    root.innerHTML = `
        <div class="fixed inset-0 z-50 modal-backdrop flex items-center justify-center p-4" id="active-modal-overlay">
            <div class="bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl w-full ${widthClass} max-h-[90vh] flex flex-col overflow-hidden">
                <div class="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
                    <h3 class="text-base font-bold text-white">${escapeHtml(title)}</h3>
                    <button type="button" id="modal-close-btn" class="text-slate-400 hover:text-white p-1" aria-label="Close dialog">
                        <i class="fa-solid fa-xmark text-lg"></i>
                    </button>
                </div>
                <div id="modal-body-slot" class="p-6 overflow-y-auto space-y-4 text-sm"></div>
            </div>
        </div>
    `;
    document.getElementById('modal-body-slot').innerHTML = bodyHtml;
    document.getElementById('modal-close-btn').onclick = closeModal;
    document.getElementById('active-modal-overlay').onclick = (e) => {
        if (e.target.id === 'active-modal-overlay') closeModal();
    };
}

export function closeModal() {
    const root = document.getElementById('modal-root');
    if (root) root.innerHTML = '';
}

export function confirmDialog(title, message) {
    return new Promise((resolve) => {
        openModal(
            title,
            `<p class="text-slate-300 text-sm">${escapeHtml(message)}</p>
             <div class="flex justify-end gap-3 pt-4">
                <button type="button" id="confirm-cancel-btn" class="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 text-xs font-semibold hover:bg-slate-700">Cancel</button>
                <button type="button" id="confirm-ok-btn" class="px-4 py-2 rounded-lg bg-rose-600 text-white text-xs font-bold hover:bg-rose-500">Confirm</button>
             </div>`,
            'max-w-md'
        );
        document.getElementById('confirm-cancel-btn').onclick = () => { closeModal(); resolve(false); };
        document.getElementById('confirm-ok-btn').onclick = () => { closeModal(); resolve(true); };
    });
}

export function renderEmptyState(title, subtitle, icon = 'fa-folder-open') {
    return `
        <div class="text-center py-12 px-4 rounded-2xl border border-dashed border-slate-800 bg-slate-950/40">
            <i class="fa-solid ${escapeHtml(icon)} text-3xl text-slate-600 mb-3"></i>
            <p class="text-sm font-semibold text-slate-300">${escapeHtml(title)}</p>
            <p class="text-xs text-slate-500 mt-1">${escapeHtml(subtitle)}</p>
        </div>
    `;
}

export function renderLoading(label = 'Loading data...') {
    return `<div class="py-10 text-center text-xs text-slate-400"><i class="fa-solid fa-spinner fa-spin mr-2 text-brand-gold"></i>${escapeHtml(label)}</div>`;
}
