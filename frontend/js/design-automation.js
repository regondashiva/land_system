/**
 * Design Automation - Reusable components and utilities
 * Intelligent Land Registry System
 */

const DesignAutomation = {
    /** Create modal with automation */
    createModal({ id, title, bodyHtml, size = 'modal-lg', onShow, onHide }) {
        const sizeClass = size === 'xl' ? 'modal-xl' : size === 'sm' ? 'modal-sm' : 'modal-lg';
        const html = `
            <div class="modal fade modal-advanced" id="${id}" tabindex="-1">
                <div class="modal-dialog ${sizeClass} modal-dialog-centered modal-dialog-scrollable">
                    <div class="modal-content modal-advanced">
                        <div class="modal-header modal-header-advanced">
                            <h5 class="modal-title">${title}</h5>
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                        </div>
                        <div class="modal-body">${bodyHtml}</div>
                    </div>
                </div>
            </div>
        `;
        const existing = document.getElementById(id);
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', html);
        const el = document.getElementById(id);
        const modal = new bootstrap.Modal(el);
        if (onShow) el.addEventListener('shown.bs.modal', onShow);
        if (onHide) el.addEventListener('hidden.bs.modal', onHide);
        modal.show();
        return { modal, element: el };
    },

    /** Skeleton loader HTML for stats */
    skeletonStats(count = 4) {
        return Array(count).fill(0).map((_, i) => `
            <div class="stat-card stat-advanced skeleton-card">
                <div class="skeleton skeleton-avatar"></div>
                <div class="flex-grow-1">
                    <div class="skeleton skeleton-text"></div>
                    <div class="skeleton skeleton-text"></div>
                </div>
            </div>
        `).join('');
    },

    /** Skeleton for activity list (dashboard-advanced) */
    skeletonActivity(lines = 5) {
        return Array(lines).fill(0).map(() => `
            <div class="dashboard-activity-item" style="border-left-color:transparent">
                <div class="skeleton skeleton-text" style="height:1rem;width:70%"></div>
                <div class="skeleton skeleton-text mt-2" style="height:0.8rem;width:90%"></div>
                <div class="d-flex justify-content-between mt-2">
                    <div class="skeleton" style="width:4rem;height:1.2rem;border-radius:4px"></div>
                    <div class="skeleton" style="width:5rem;height:0.8rem"></div>
                </div>
            </div>
        `).join('');
    },

    /** Auto-validate form on submit with visual feedback */
    autoValidateForm(formId, rules = {}) {
        const form = document.getElementById(formId);
        if (!form) return false;
        let valid = true;
        form.querySelectorAll('[required]').forEach(input => {
            const value = (input.value || '').trim();
            const isValid = value.length > 0;
            input.classList.toggle('is-invalid', !isValid);
            if (!isValid) valid = false;
        });
        return valid;
    },

    /** Toast queue - multiple toasts */
    toastQueue: [],
    showToastQueued(message, type = 'info', title = null) {
        const t = title || type.charAt(0).toUpperCase() + type.slice(1);
        this.toastQueue.push({ message, type, title: t });
        this._processToastQueue();
    },
    _processToastQueue() {
        if (this.toastQueue.length === 0) return;
        const { message, type, title } = this.toastQueue[0];
        if (typeof showToast === 'function') {
            showToast(message, type);
            if (document.getElementById('toastTitle')) {
                document.getElementById('toastTitle').textContent = title;
            }
        }
        this.toastQueue.shift();
        setTimeout(() => this._processToastQueue(), 5000);
    },

    /** Replace element content with skeleton, then with real content */
    async withSkeleton(containerId, fetchFn, skeletonHtml) {
        const el = document.getElementById(containerId);
        if (!el) return;
        el.innerHTML = skeletonHtml || this.skeletonActivity();
        try {
            const content = await fetchFn();
            el.innerHTML = typeof content === 'string' ? content : '';
            if (content && content.innerHTML) el.appendChild(content);
        } catch (e) {
            el.innerHTML = '<div class="text-muted">Failed to load</div>';
        }
    },

    /** Dark mode toggle */
    toggleTheme() {
        const html = document.documentElement;
        const isDark = html.getAttribute('data-theme') === 'dark';
        html.setAttribute('data-theme', isDark ? 'light' : 'dark');
        localStorage.setItem('theme', isDark ? 'light' : 'dark');
        return !isDark;
    },

    /** Init theme from localStorage */
    initTheme() {
        const saved = localStorage.getItem('theme');
        if (saved === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
    }
};

// Global access
window.DesignAutomation = DesignAutomation;
window.createModal = DesignAutomation.createModal.bind(DesignAutomation);

// Auto-init theme on load
document.addEventListener('DOMContentLoaded', () => DesignAutomation.initTheme());
