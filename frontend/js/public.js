/**
 * Public-facing corporate website renderer for SSVS Associates (11 pages/views).
 * Preserves the navy & gold aesthetic while fetching configurable firm info from FastAPI.
 */

import { apiRequest } from './api.js';
import { authState, loadDemoAccounts, loginWithPassword, registerClientAccount } from './auth.js';
import { escapeHtml, formatDate, showToast } from './components.js';

let cachedPublicInfo = null;

const DEMO_PASSWORD_MAP = {
    ceo_admin: 'SsvsAdmin@2026',
    chartered_accountant: 'SsvsCa@2026',
    ca_employee: 'SsvsStaff@2026',
    article_assistant: 'SsvsArticle@2026',
    individual_client: 'SsvsClient@2026',
    business_client: 'SsvsBiz@2026',
};

export async function fetchPublicFirmInfo(force = false) {
    if (cachedPublicInfo && !force) return cachedPublicInfo;
    try {
        cachedPublicInfo = await apiRequest('/api/public/firm-info');
    } catch {
        cachedPublicInfo = {
            firm_profile: {
                firm_name: 'SSVS Associates',
                tagline: 'Chartered Accountants & Tax Advisory Suite',
                head_office: 'Configurable in Admin Settings',
                email: 'contact@ssvsassociates.example.com',
                phone: '+91 98765 43210',
                whatsapp_number: '919876543210',
            },
            services: [],
            team: [],
            statutory_deadlines: [],
        };
    }
    return cachedPublicInfo;
}

export async function renderPublicPage(view, container, onAuthenticated) {
    const info = await fetchPublicFirmInfo();
    const firm = info.firm_profile || {};

    switch (view) {
        case 'about':
            container.innerHTML = renderAboutPage(firm);
            break;
        case 'team':
            container.innerHTML = renderTeamPage(info.team || [], firm);
            break;
        case 'services':
            container.innerHTML = renderServicesPage(info.services || []);
            break;
        case 'industries':
            container.innerHTML = renderIndustriesPage();
            break;
        case 'resources':
            container.innerHTML = renderResourcesPage(info.statutory_deadlines || [], firm);
            bindResourcesHandlers();
            break;
        case 'contact':
            container.innerHTML = renderContactPage(firm, info.services || []);
            bindContactForm();
            break;
        case 'client-login':
            await loadDemoAccounts();
            container.innerHTML = renderAuthPortalPage('client', onAuthenticated);
            bindAuthHandlers('client', onAuthenticated);
            break;
        case 'employee-login':
            await loadDemoAccounts();
            container.innerHTML = renderAuthPortalPage('employee', onAuthenticated);
            bindAuthHandlers('employee', onAuthenticated);
            break;
        case 'privacy':
            container.innerHTML = renderPrivacyPage(firm);
            break;
        case 'terms':
            container.innerHTML = renderTermsPage(firm);
            break;
        case 'home':
        default:
            container.innerHTML = renderHomePage(firm, info.services || [], info.team || []);
            break;
    }
}

function renderHomePage(firm, services, team) {
    const featured = services.slice(0, 6);
    return `
        <section class="relative bg-gradient-to-b from-brand-900 via-slate-950 to-slate-950 py-20 border-b border-slate-800">
            <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
                <div class="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-gold/10 border border-brand-gold/30 text-brand-gold text-xs font-semibold tracking-wide uppercase mb-6">
                    <i class="fa-solid fa-certificate"></i> Chartered Accountancy &amp; Compliance Practice
                </div>
                <h1 class="font-serif text-4xl sm:text-6xl font-extrabold tracking-tight text-white mb-6 leading-tight">
                    ${escapeHtml(firm.firm_name || 'SSVS Associates')} <br>
                    <span class="bg-gradient-to-r from-brand-gold via-yellow-200 to-amber-400 bg-clip-text text-transparent">Tax, Audit &amp; Practice Suite</span>
                </h1>
                <p class="text-slate-300 text-base sm:text-lg max-w-3xl mx-auto mb-10 leading-relaxed">
                    Trusted Chartered Accountancy firm delivering direct &amp; indirect taxation, statutory &amp; tax audits, MCA/ROC governance, and an encrypted digital client portal.
                </p>
                <div class="flex flex-wrap justify-center gap-4">
                    <button type="button" data-public-nav="client-login" class="btn-gold px-7 py-3.5 rounded-xl text-sm shadow-xl">
                        <i class="fa-solid fa-user-lock mr-2"></i>Client Portal Login
                    </button>
                    <button type="button" data-public-nav="employee-login" class="px-7 py-3.5 rounded-xl bg-slate-900 border border-slate-700 text-slate-100 hover:border-brand-gold font-bold text-sm transition">
                        <i class="fa-solid fa-briefcase mr-2 text-brand-gold"></i>Firm Staff Login
                    </button>
                    <button type="button" data-public-nav="contact" class="px-7 py-3.5 rounded-xl bg-slate-900/60 border border-slate-800 text-slate-300 hover:text-white font-semibold text-sm transition">
                        Schedule Consultation
                    </button>
                </div>
            </div>
        </section>

        <!-- Company Intro & Why Choose SSVS -->
        <section class="py-16 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 border-b border-slate-900">
            <div class="grid lg:grid-cols-12 gap-10 items-center">
                <div class="lg:col-span-6 space-y-5">
                    <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">About SSVS Associates</span>
                    <h2 class="font-serif text-3xl font-bold text-white">Precision Compliance Backed by Digital Governance</h2>
                    <p class="text-slate-300 text-sm leading-relaxed">
                        We combine partner-led Chartered Accountancy expertise with strict document isolation, structured audit working papers, and transparent statutory deadline tracking for individuals, startups, and corporate enterprises.
                    </p>
                    <div class="grid sm:grid-cols-2 gap-4 pt-2">
                        <div class="ssvs-card p-4">
                            <p class="text-brand-gold font-bold text-sm mb-1"><i class="fa-solid fa-shield-halved mr-2"></i>Private Document Vault</p>
                            <p class="text-xs text-slate-400">Encrypted private storage with role-based access and signed downloads.</p>
                        </div>
                        <div class="ssvs-card p-4">
                            <p class="text-brand-gold font-bold text-sm mb-1"><i class="fa-solid fa-user-check mr-2"></i>CA-Verified Filings</p>
                            <p class="text-xs text-slate-400">Every statutory computation and return undergoes authorized CA review.</p>
                        </div>
                        <div class="ssvs-card p-4">
                            <p class="text-brand-gold font-bold text-sm mb-1"><i class="fa-solid fa-calendar-check mr-2"></i>Proactive Calendars</p>
                            <p class="text-xs text-slate-400">Track GST, TDS, Income Tax, Audit, and ROC due dates in real time.</p>
                        </div>
                        <div class="ssvs-card p-4">
                            <p class="text-brand-gold font-bold text-sm mb-1"><i class="fa-solid fa-key mr-2"></i>DSC Token Custody</p>
                            <p class="text-xs text-slate-400">Structured tracking for physical Digital Signature tokens and renewals.</p>
                        </div>
                    </div>
                </div>
                <div class="lg:col-span-6 ssvs-card p-8 space-y-5">
                    <h3 class="font-serif text-xl font-bold text-white">Core Practice Areas</h3>
                    <div class="grid sm:grid-cols-2 gap-3">
                        ${featured.map(s => `
                            <div class="p-3.5 rounded-xl bg-slate-950 border border-slate-800">
                                <p class="text-xs font-bold text-brand-gold">${escapeHtml(s.category)}</p>
                                <p class="text-sm font-semibold text-white mt-0.5">${escapeHtml(s.name)}</p>
                            </div>
                        `).join('')}
                    </div>
                    <button type="button" data-public-nav="services" class="text-xs font-bold text-brand-gold hover:underline flex items-center gap-2">
                        Explore All 14 Service Lines <i class="fa-solid fa-arrow-right"></i>
                    </button>
                </div>
            </div>
        </section>

        <!-- Team & Industries Strip -->
        <section class="py-16 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="grid md:grid-cols-3 gap-6">
                <div class="ssvs-card p-6 space-y-3">
                    <h3 class="font-serif text-xl font-bold text-white">Leadership &amp; Team</h3>
                    <p class="text-xs text-slate-400">${team.length ? escapeHtml(team[0].name) + ' &amp; Specialist Practice Leads' : 'Partner-led audit, tax &amp; corporate advisory professionals.'}</p>
                    <button type="button" data-public-nav="team" class="text-xs font-bold text-brand-gold hover:underline">Meet Our Team &rarr;</button>
                </div>
                <div class="ssvs-card p-6 space-y-3">
                    <h3 class="font-serif text-xl font-bold text-white">Industries Served</h3>
                    <p class="text-xs text-slate-400">IT/SaaS, Manufacturing, Healthcare, Real Estate, Retail, and Growth Startups.</p>
                    <button type="button" data-public-nav="industries" class="text-xs font-bold text-brand-gold hover:underline">View Industry Coverage &rarr;</button>
                </div>
                <div class="ssvs-card p-6 space-y-3">
                    <h3 class="font-serif text-xl font-bold text-white">Tax Resources &amp; AI Desk</h3>
                    <p class="text-xs text-slate-400">Live statutory due dates, GST penalty calculator, checklists &amp; AI helpdesk.</p>
                    <button type="button" data-public-nav="resources" class="text-xs font-bold text-brand-gold hover:underline">Open Resources &rarr;</button>
                </div>
            </div>
        </section>
    `;
}

function renderAboutPage(firm) {
    return `
        <section class="max-w-6xl mx-auto px-4 py-14 space-y-10">
            <div class="space-y-4">
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">About The Firm</span>
                <h1 class="font-serif text-4xl font-bold text-white">${escapeHtml(firm.firm_name || 'SSVS Associates')}</h1>
                <p class="text-slate-300 max-w-3xl text-sm leading-relaxed">
                    SSVS Associates is a Chartered Accountancy practice dedicated to statutory integrity, proactive tax governance, and structured financial advisory. Our integrated digital platform connects clients, article assistants, tax executives, and Chartered Accountants in a single auditable workspace.
                </p>
            </div>
            <div class="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
                <i class="fa-solid fa-circle-info mr-2"></i>
                <strong>Firm Verification Note:</strong> ${escapeHtml(firm.verification_notice || 'Office addresses, registration numbers, and service confirmations can be edited by the CEO Administrator in System Settings.')}
            </div>
            <div class="grid md:grid-cols-3 gap-6">
                <div class="ssvs-card p-6 space-y-2">
                    <h3 class="font-bold text-white">Professional Ethics</h3>
                    <p class="text-xs text-slate-400">All statutory attestations, audit opinions, and tax representations are reviewed and signed off exclusively by authorized Chartered Accountants.</p>
                </div>
                <div class="ssvs-card p-6 space-y-2">
                    <h3 class="font-bold text-white">Client Confidentiality</h3>
                    <p class="text-xs text-slate-400">Zero cross-client visibility enforced at both the API authorization layer and PostgreSQL Row Level Security layer.</p>
                </div>
                <div class="ssvs-card p-6 space-y-2">
                    <h3 class="font-bold text-white">Office Presence</h3>
                    <p class="text-xs text-slate-400">${escapeHtml(firm.head_office || 'Configurable in Admin Settings')}</p>
                </div>
            </div>
        </section>
    `;
}

function renderTeamPage(team, firm) {
    const cards = team.length
        ? team
        : [{ name: 'Managing Partner (Configurable)', designation: 'FCA', specialization: 'Audit & Assurance', confirmed: false }];
    return `
        <section class="max-w-6xl mx-auto px-4 py-14 space-y-8">
            <div>
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">Our Practice Leaders</span>
                <h1 class="font-serif text-4xl font-bold text-white mt-2">Our Team at ${escapeHtml(firm.firm_name || 'SSVS Associates')}</h1>
                <p class="text-xs text-slate-400 mt-2">Partner &amp; specialist profiles are dynamically managed via CEO System Settings.</p>
            </div>
            <div class="grid md:grid-cols-3 gap-6">
                ${cards.map(m => `
                    <div class="ssvs-card p-6 space-y-3">
                        <div class="w-12 h-12 rounded-xl bg-brand-gold/15 text-brand-gold flex items-center justify-center font-serif font-bold text-xl">
                            ${escapeHtml((m.name || 'S')[0])}
                        </div>
                        <div>
                            <h3 class="text-base font-bold text-white">${escapeHtml(m.name)}</h3>
                            <p class="text-xs text-brand-gold font-semibold">${escapeHtml(m.designation)}</p>
                        </div>
                        <p class="text-xs text-slate-400">${escapeHtml(m.specialization)}</p>
                        ${m.confirmed === false ? '<span class="inline-block text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400">Editable Placeholder</span>' : ''}
                    </div>
                `).join('')}
            </div>
        </section>
    `;
}

function renderServicesPage(services) {
    return `
        <section class="max-w-7xl mx-auto px-4 py-14 space-y-8">
            <div>
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">Practice Offerings</span>
                <h1 class="font-serif text-4xl font-bold text-white mt-2">Comprehensive CA &amp; Compliance Services</h1>
                <p class="text-xs text-slate-400 mt-2">Confirmed firm offerings and configurable advisory lines (editable by CEO Admin).</p>
            </div>
            <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                ${services.map(s => `
                    <div class="ssvs-card p-6 flex flex-col justify-between space-y-4">
                        <div class="space-y-2">
                            <div class="flex items-center justify-between gap-2">
                                <span class="text-[11px] font-bold uppercase tracking-wider text-brand-gold">${escapeHtml(s.category)}</span>
                                <span class="text-[10px] px-2 py-0.5 rounded-full ${s.confirmed ? 'bg-emerald-500/15 text-emerald-400' : 'bg-amber-500/15 text-amber-300'}">
                                    ${s.confirmed ? 'Confirmed Offering' : 'Configurable'}
                                </span>
                            </div>
                            <h3 class="text-lg font-bold text-white">${escapeHtml(s.name)}</h3>
                            <p class="text-xs text-slate-400 leading-relaxed">${escapeHtml(s.summary)}</p>
                        </div>
                        <button type="button" data-public-nav="contact" class="text-xs font-semibold text-brand-gold hover:underline text-left">
                            Enquire About This Service &rarr;
                        </button>
                    </div>
                `).join('')}
            </div>
        </section>
    `;
}

function renderIndustriesPage() {
    const sectors = [
        { icon: 'fa-laptop-code', title: 'IT, SaaS & Technology', desc: 'Export of services LUT/GST refunds, ESOP & FEMA advisory, and transfer pricing coordination.' },
        { icon: 'fa-industry', title: 'Manufacturing & Engineering', desc: 'Inventory & cost audits, input tax credit reconciliation, and statutory compliance.' },
        { icon: 'fa-heart-pulse', title: 'Healthcare & Clinics', desc: 'Entity structuring, professional tax/TDS compliance, and internal financial controls.' },
        { icon: 'fa-building', title: 'Real Estate & Infrastructure', desc: 'Works contract GST tracking, project accounting, and RERA/MCA compliance documentation.' },
        { icon: 'fa-cart-shopping', title: 'Retail, Trading & E-Commerce', desc: 'Multi-state GST reconciliation, TCS tracking, and automated monthly bookkeeping.' },
        { icon: 'fa-rocket', title: 'Startups, MSMEs & LLPs', desc: 'Company incorporation, DPIIT/ROC filings, payroll setup, and investor-ready financials.' },
    ];
    return `
        <section class="max-w-7xl mx-auto px-4 py-14 space-y-8">
            <div>
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">Sector Expertise</span>
                <h1 class="font-serif text-4xl font-bold text-white mt-2">Industries We Serve</h1>
            </div>
            <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                ${sectors.map(sec => `
                    <div class="ssvs-card p-6 space-y-3">
                        <div class="w-11 h-11 rounded-xl bg-brand-gold/10 text-brand-gold flex items-center justify-center text-lg">
                            <i class="fa-solid ${sec.icon}"></i>
                        </div>
                        <h3 class="text-lg font-bold text-white">${sec.title}</h3>
                        <p class="text-xs text-slate-400 leading-relaxed">${sec.desc}</p>
                    </div>
                `).join('')}
            </div>
        </section>
    `;
}

function renderResourcesPage(deadlines, firm) {
    return `
        <section class="max-w-7xl mx-auto px-4 py-14 space-y-10">
            <div>
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">Client &amp; Taxpayer Tools</span>
                <h1 class="font-serif text-4xl font-bold text-white mt-2">Resources, Tax Calendar &amp; AI Helpdesk</h1>
            </div>

            <div class="grid lg:grid-cols-12 gap-8">
                <!-- Statutory Deadlines & Penalty Calculator -->
                <div class="lg:col-span-7 space-y-6">
                    <div class="ssvs-card p-6 space-y-4">
                        <h2 class="text-lg font-bold text-white">Upcoming Statutory Compliance Schedule</h2>
                        <div class="space-y-3">
                            ${deadlines.map(d => `
                                <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between gap-4">
                                    <div>
                                        <span class="text-[10px] font-bold uppercase text-brand-gold">${escapeHtml(d.category)} &bull; ${escapeHtml(d.period_label)}</span>
                                        <p class="text-sm font-bold text-white">${escapeHtml(d.title)}</p>
                                        <p class="text-xs text-slate-400">${escapeHtml(d.description)}</p>
                                    </div>
                                    <span class="text-xs font-mono text-amber-300 shrink-0">${formatDate(d.due_date)}</span>
                                </div>
                            `).join('') || '<p class="text-xs text-slate-500">No upcoming statutory templates configured.</p>'}
                        </div>
                    </div>

                    <div class="ssvs-card p-6 space-y-4">
                        <h2 class="text-lg font-bold text-amber-400">GST Late Filing Interest &amp; Late Fee Estimator</h2>
                        <div class="grid sm:grid-cols-3 gap-4 text-xs">
                            <div>
                                <label class="block text-slate-300 mb-1">Tax Liability (&#8377;)</label>
                                <input id="pub-pen-tax" type="number" value="50000" class="ssvs-input">
                            </div>
                            <div>
                                <label class="block text-slate-300 mb-1">Days Delayed</label>
                                <input id="pub-pen-days" type="number" value="12" class="ssvs-input">
                            </div>
                            <div>
                                <label class="block text-slate-300 mb-1">Estimated Total (18% p.a. + &#8377;50/day)</label>
                                <p id="pub-pen-result" class="text-xl font-bold font-mono text-emerald-400 pt-1">&#8377;896</p>
                            </div>
                        </div>
                        <p class="text-[11px] text-slate-500">Illustrative estimator only. Actual statutory fee/interest depends on return type and nil-return status.</p>
                    </div>
                </div>

                <!-- Interactive AI Tax Helpdesk -->
                <div class="lg:col-span-5 ssvs-card flex flex-col h-[520px] overflow-hidden">
                    <div class="p-4 bg-slate-950 border-b border-slate-800 flex items-center justify-between">
                        <div>
                            <h3 class="text-sm font-bold text-white">SSVS AI Tax Helpdesk</h3>
                            <p class="text-[11px] text-emerald-400">Guidance Only &bull; Reviewed by CAs</p>
                        </div>
                        <a href="https://wa.me/${escapeHtml(firm.whatsapp_number || '919876543210')}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-slate-950 text-xs font-bold">
                            <i class="fa-brands fa-whatsapp mr-1"></i>WhatsApp
                        </a>
                    </div>
                    <div id="pub-chat-stream" class="flex-1 p-4 overflow-y-auto space-y-3 text-xs bg-slate-950/60">
                        <div class="p-3 rounded-xl bg-slate-800 text-slate-200 max-w-[85%]">
                            Hello! Ask about ITR document checklists, GST due dates, TDS sections, Audit readiness, or ROC filings.
                        </div>
                    </div>
                    <div class="p-3 border-t border-slate-800 bg-slate-950 flex gap-2">
                        <input id="pub-chat-input" type="text" placeholder="Ask a compliance question..." class="ssvs-input text-xs">
                        <button type="button" id="pub-chat-send" class="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs">Send</button>
                    </div>
                </div>
            </div>
        </section>
    `;
}

function bindResourcesHandlers() {
    const taxInput = document.getElementById('pub-pen-tax');
    const daysInput = document.getElementById('pub-pen-days');
    const out = document.getElementById('pub-pen-result');
    const recalc = () => {
        const tax = parseFloat(taxInput?.value) || 0;
        const days = parseFloat(daysInput?.value) || 0;
        const total = Math.round((tax * 0.18 * days) / 365 + days * 50);
        if (out) out.textContent = '₹' + total.toLocaleString('en-IN');
    };
    taxInput?.addEventListener('input', recalc);
    daysInput?.addEventListener('input', recalc);

    const chatInput = document.getElementById('pub-chat-input');
    const chatSend = document.getElementById('pub-chat-send');
    const stream = document.getElementById('pub-chat-stream');
    const submitChat = async () => {
        const q = chatInput?.value.trim();
        if (!q || q.length < 2) return;
        chatInput.value = '';
        const userBubble = document.createElement('div');
        userBubble.className = 'p-3 rounded-xl bg-emerald-950 border border-emerald-800 text-emerald-100 max-w-[85%] ml-auto';
        userBubble.textContent = q;
        stream.appendChild(userBubble);

        try {
            const res = await apiRequest('/api/ai/helpdesk', {
                method: 'POST',
                body: JSON.stringify({ query: q }),
            });
            const botBubble = document.createElement('div');
            botBubble.className = 'p-3 rounded-xl bg-slate-800 text-slate-200 max-w-[90%] space-y-1';
            botBubble.innerHTML = `<p>${escapeHtml(res.reply)}</p><p class="text-[10px] text-amber-300">${escapeHtml(res.disclaimer)}</p>`;
            stream.appendChild(botBubble);
            stream.scrollTop = stream.scrollHeight;
        } catch (err) {
            showToast(err.message, 'error');
        }
    };
    chatSend?.addEventListener('click', submitChat);
    chatInput?.addEventListener('keypress', (e) => { if (e.key === 'Enter') submitChat(); });
}

function renderContactPage(firm, services) {
    return `
        <section class="max-w-6xl mx-auto px-4 py-14 space-y-10">
            <div>
                <span class="text-xs font-bold uppercase tracking-widest text-brand-gold">Get In Touch</span>
                <h1 class="font-serif text-4xl font-bold text-white mt-2">Contact ${escapeHtml(firm.firm_name || 'SSVS Associates')}</h1>
            </div>
            <div class="grid lg:grid-cols-12 gap-8">
                <form id="public-contact-form" class="lg:col-span-7 ssvs-card p-8 space-y-4">
                    <h2 class="text-lg font-bold text-white">Send an Inquiry</h2>
                    <input type="text" id="contact-hp" name="website_hp" class="hidden" tabindex="-1" autocomplete="off">
                    <div class="grid sm:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-xs text-slate-300 mb-1">Full Name *</label>
                            <input id="contact-name" type="text" required minlength="2" class="ssvs-input" placeholder="Your full name">
                        </div>
                        <div>
                            <label class="block text-xs text-slate-300 mb-1">Email Address *</label>
                            <input id="contact-email" type="email" required class="ssvs-input" placeholder="you@company.com">
                        </div>
                        <div>
                            <label class="block text-xs text-slate-300 mb-1">Phone Number</label>
                            <input id="contact-phone" type="text" class="ssvs-input" placeholder="+91 ...">
                        </div>
                        <div>
                            <label class="block text-xs text-slate-300 mb-1">Company / Entity</label>
                            <input id="contact-company" type="text" class="ssvs-input" placeholder="Optional">
                        </div>
                    </div>
                    <div>
                        <label class="block text-xs text-slate-300 mb-1">Service of Interest</label>
                        <select id="contact-service" class="ssvs-input">
                            <option value="General Advisory">General Advisory</option>
                            ${services.map(s => `<option value="${escapeHtml(s.name)}">${escapeHtml(s.name)}</option>`).join('')}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs text-slate-300 mb-1">Message *</label>
                        <textarea id="contact-message" rows="4" required minlength="10" class="ssvs-input" placeholder="Tell us about your tax, audit, or compliance requirements..."></textarea>
                    </div>
                    <button type="submit" class="btn-gold px-6 py-3 rounded-xl text-sm">Submit Inquiry</button>
                    <p id="contact-status" class="text-xs text-emerald-400 hidden"></p>
                </form>

                <div class="lg:col-span-5 space-y-6">
                    <div class="ssvs-card p-6 space-y-4 text-xs">
                        <h3 class="text-base font-bold text-white">Office Information</h3>
                        <p class="text-slate-300"><i class="fa-solid fa-location-dot text-brand-gold mr-2"></i><strong>Head Office:</strong> ${escapeHtml(firm.head_office || 'Configurable')}</p>
                        <p class="text-slate-300"><i class="fa-solid fa-building text-brand-gold mr-2"></i><strong>Branch Office:</strong> ${escapeHtml(firm.branch_office || 'Configurable')}</p>
                        <p class="text-slate-300"><i class="fa-solid fa-envelope text-brand-gold mr-2"></i>${escapeHtml(firm.email || '')}</p>
                        <p class="text-slate-300"><i class="fa-solid fa-phone text-brand-gold mr-2"></i>${escapeHtml(firm.phone || '')}</p>
                        <p class="text-slate-400"><i class="fa-solid fa-clock text-brand-gold mr-2"></i>${escapeHtml(firm.office_hours || 'Mon - Sat: 9:30 AM - 6:30 PM')}</p>
                    </div>
                    <div class="ssvs-card p-6 text-center space-y-2 border-dashed">
                        <i class="fa-solid fa-map-location-dot text-3xl text-brand-gold"></i>
                        <p class="text-sm font-semibold text-white">Google Maps Embed Placeholder</p>
                        <p class="text-xs text-slate-400">${escapeHtml(firm.map_embed_note || 'Configure verified office coordinates in Admin Settings.')}</p>
                    </div>
                </div>
            </div>
        </section>
    `;
}

function bindContactForm() {
    const form = document.getElementById('public-contact-form');
    form?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await apiRequest('/api/public/contact', {
                method: 'POST',
                body: JSON.stringify({
                    name: document.getElementById('contact-name').value,
                    email: document.getElementById('contact-email').value,
                    phone: document.getElementById('contact-phone').value,
                    company: document.getElementById('contact-company').value,
                    service_interest: document.getElementById('contact-service').value,
                    message: document.getElementById('contact-message').value,
                    website_hp: document.getElementById('contact-hp').value,
                }),
            });
            form.reset();
            const statusEl = document.getElementById('contact-status');
            statusEl.textContent = res.message;
            statusEl.classList.remove('hidden');
            showToast('Inquiry submitted successfully.', 'success');
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
}

function renderAuthPortalPage(portalType) {
    const isClient = portalType === 'client';
    const relevantDemos = (authState.demoAccounts || []).filter((a) =>
        isClient
            ? ['individual_client', 'business_client'].includes(a.role_code)
            : ['ceo_admin', 'chartered_accountant', 'ca_employee', 'article_assistant'].includes(a.role_code)
    );

    return `
        <section class="max-w-lg mx-auto px-4 py-14">
            <div class="ssvs-card p-8 space-y-6 shadow-2xl">
                <div class="text-center space-y-2">
                    <div class="w-12 h-12 rounded-xl bg-brand-gold/15 text-brand-gold mx-auto flex items-center justify-center text-xl">
                        <i class="fa-solid ${isClient ? 'fa-user-shield' : 'fa-briefcase'}"></i>
                    </div>
                    <h1 class="font-serif text-2xl font-bold text-white">${isClient ? 'Client Portal Login' : 'Firm Staff &amp; CA Login'}</h1>
                    <p class="text-xs text-slate-400">
                        ${isClient ? 'Access your private document vault, compliance status, requests &amp; invoices.' : 'Secure access for CEO, Chartered Accountants, Employees &amp; Article Assistants.'}
                    </p>
                </div>

                ${isClient ? `
                    <div class="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-950 border border-slate-800 text-xs">
                        <button type="button" id="tab-signin-btn" class="py-2 rounded-lg bg-brand-gold text-brand-900 font-bold">Sign In</button>
                        <button type="button" id="tab-register-btn" class="py-2 rounded-lg text-slate-300 font-semibold">New Client Register</button>
                    </div>
                ` : ''}

                <form id="portal-login-form" class="space-y-4">
                    <div>
                        <label class="block text-xs font-semibold text-slate-300 mb-1">Email Address *</label>
                        <input id="login-email" type="email" required class="ssvs-input" placeholder="name@domain.com">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-slate-300 mb-1">Password *</label>
                        <input id="login-password" type="password" required minlength="6" class="ssvs-input" placeholder="Enter password">
                    </div>
                    <button type="submit" id="login-submit-btn" class="btn-gold w-full py-3 rounded-xl text-sm">Sign In Securely</button>
                </form>

                ${isClient ? `
                    <form id="portal-register-form" class="hidden space-y-3">
                        <div class="grid sm:grid-cols-2 gap-3">
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">Account Type *</label>
                                <select id="reg-type" class="ssvs-input text-xs">
                                    <option value="individual_client">Individual Client</option>
                                    <option value="business_client">Business / Corporate</option>
                                </select>
                            </div>
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">Full Name *</label>
                                <input id="reg-name" type="text" required class="ssvs-input" placeholder="Full name">
                            </div>
                        </div>
                        <div id="reg-company-wrap" class="hidden">
                            <label class="block text-xs text-slate-300 mb-1">Company Legal Name</label>
                            <input id="reg-company" type="text" class="ssvs-input" placeholder="Company Pvt Ltd / LLP">
                        </div>
                        <div class="grid sm:grid-cols-2 gap-3">
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">Email *</label>
                                <input id="reg-email" type="email" required class="ssvs-input" placeholder="you@domain.com">
                            </div>
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">Phone</label>
                                <input id="reg-phone" type="text" class="ssvs-input" placeholder="+91 ...">
                            </div>
                        </div>
                        <div class="grid sm:grid-cols-2 gap-3">
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">PAN (Optional)</label>
                                <input id="reg-pan" type="text" class="ssvs-input uppercase" placeholder="ABCDE1234F">
                            </div>
                            <div>
                                <label class="block text-xs text-slate-300 mb-1">Password (min 8 chars) *</label>
                                <input id="reg-password" type="password" required minlength="8" class="ssvs-input">
                            </div>
                        </div>
                        <button type="submit" class="btn-gold w-full py-3 rounded-xl text-sm">Create Client Account</button>
                    </form>
                ` : ''}

                ${relevantDemos.length ? `
                    <div class="pt-4 border-t border-slate-800 space-y-2">
                        <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Evaluation Demo Accounts (Dev Mode)</p>
                        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            ${relevantDemos.map(d => `
                                <button type="button" data-demo-email="${escapeHtml(d.email)}" data-demo-role="${escapeHtml(d.role_code)}" class="demo-fill-btn text-left p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-brand-gold text-[11px]">
                                    <span class="font-bold text-brand-gold block">${escapeHtml(d.role_code.replace(/_/g, ' ').toUpperCase())}</span>
                                    <span class="text-slate-300">${escapeHtml(d.email)}</span>
                                </button>
                            `).join('')}
                        </div>
                    </div>
                ` : ''}
            </div>
        </section>
    `;
}

function bindAuthHandlers(portalType, onAuthenticated) {
    const loginForm = document.getElementById('portal-login-form');
    loginForm?.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const user = await loginWithPassword(
                document.getElementById('login-email').value,
                document.getElementById('login-password').value
            );
            onAuthenticated(user);
        } catch (err) {
            showToast(err.message, 'error');
        }
    });

    document.querySelectorAll('.demo-fill-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
            const email = btn.getAttribute('data-demo-email');
            const role = btn.getAttribute('data-demo-role');
            document.getElementById('login-email').value = email;
            document.getElementById('login-password').value = DEMO_PASSWORD_MAP[role] || '';
        });
    });

    if (portalType === 'client') {
        const signInTab = document.getElementById('tab-signin-btn');
        const regTab = document.getElementById('tab-register-btn');
        const regForm = document.getElementById('portal-register-form');
        const regType = document.getElementById('reg-type');
        const compWrap = document.getElementById('reg-company-wrap');

        signInTab?.addEventListener('click', () => {
            loginForm.classList.remove('hidden');
            regForm.classList.add('hidden');
            signInTab.className = 'py-2 rounded-lg bg-brand-gold text-brand-900 font-bold';
            regTab.className = 'py-2 rounded-lg text-slate-300 font-semibold';
        });
        regTab?.addEventListener('click', () => {
            loginForm.classList.add('hidden');
            regForm.classList.remove('hidden');
            regTab.className = 'py-2 rounded-lg bg-brand-gold text-brand-900 font-bold';
            signInTab.className = 'py-2 rounded-lg text-slate-300 font-semibold';
        });
        regType?.addEventListener('change', () => {
            compWrap.classList.toggle('hidden', regType.value !== 'business_client');
        });
        regForm?.addEventListener('submit', async (e) => {
            e.preventDefault();
            try {
                const user = await registerClientAccount({
                    account_type: regType.value,
                    full_name: document.getElementById('reg-name').value,
                    company_name: document.getElementById('reg-company').value || null,
                    email: document.getElementById('reg-email').value,
                    phone: document.getElementById('reg-phone').value || null,
                    pan: document.getElementById('reg-pan').value || null,
                    password: document.getElementById('reg-password').value,
                });
                onAuthenticated(user);
            } catch (err) {
                showToast(err.message, 'error');
            }
        });
    }
}

function renderPrivacyPage(firm) {
    return `
        <section class="max-w-4xl mx-auto px-4 py-14 space-y-6 text-sm text-slate-300 leading-relaxed">
            <h1 class="font-serif text-3xl font-bold text-white">Privacy Policy</h1>
            <p>${escapeHtml(firm.firm_name || 'SSVS Associates')} handles financial, tax, and identity documents under strict confidentiality and role-based access controls.</p>
            <h2 class="text-lg font-bold text-white pt-2">1. Document Storage &amp; Isolation</h2>
            <p>Uploaded documents are stored in private, non-public storage buckets and isolated per client record using server-side authorization and database Row Level Security.</p>
            <h2 class="text-lg font-bold text-white pt-2">2. AI Document Assistance</h2>
            <p>Local PDF text extraction and classification run solely to assist authorized staff and clients. Client files are never sent to external public AI services without explicit authorization.</p>
        </section>
    `;
}

function renderTermsPage(firm) {
    return `
        <section class="max-w-4xl mx-auto px-4 py-14 space-y-6 text-sm text-slate-300 leading-relaxed">
            <h1 class="font-serif text-3xl font-bold text-white">Terms &amp; Conditions</h1>
            <p>Use of the ${escapeHtml(firm.firm_name || 'SSVS Associates')} Practice Management Platform is subject to engagement terms agreed with the firm.</p>
            <h2 class="text-lg font-bold text-white pt-2">1. Professional Review</h2>
            <p>Automated checklists, document classifications, and tax calculators are advisory aids only. All statutory filings and professional opinions require review and approval by an authorized Chartered Accountant.</p>
            <h2 class="text-lg font-bold text-white pt-2">2. Account Security</h2>
            <p>Users must safeguard login credentials and report unauthorized access immediately to firm administrators.</p>
        </section>
    `;
}
