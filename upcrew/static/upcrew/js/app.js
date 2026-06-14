document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-dialog-open]').forEach((trigger) => {
        trigger.addEventListener('click', () => {
            const dialog = document.getElementById(trigger.dataset.dialogOpen);

            if (dialog && typeof dialog.showModal === 'function') {
                dialog.showModal();
                return;
            }

            const form = document.getElementById(trigger.dataset.deleteForm);
            const message = trigger.dataset.confirmMessage || 'Are you sure?';

            if (form && window.confirm(message)) {
                form.requestSubmit();
            }
        });
    });

    document.querySelectorAll('dialog').forEach((dialog) => {
        dialog.addEventListener('click', (event) => {
            if (event.target === dialog) {
                dialog.close();
            }
        });
    });

    // Back navigation
    document.querySelectorAll('[data-back]').forEach((link) => {
        if (history.length > 1) {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                history.back();
            });
        }
    });

    // Live people search
    const searchInput = document.querySelector('[data-live-search]');
    if (searchInput) {
        const resultsEl = document.getElementById(searchInput.dataset.resultsTarget);
        const resultsUrl = searchInput.dataset.resultsUrl;
        let debounceTimer = null;
        let activeRequest = null;

        const fetchResults = async (query) => {
            if (activeRequest) activeRequest.abort();
            const controller = new AbortController();
            activeRequest = controller;

            const params = new URLSearchParams({ q: query });
            const form = searchInput.closest('form');
            if (form) {
                form.querySelectorAll('input[type="hidden"]').forEach((hidden) => {
                    params.set(hidden.name, hidden.value);
                });
            }

            resultsEl.dataset.loading = '';
            try {
                const res = await fetch(`${resultsUrl}?${params}`, {
                    signal: controller.signal,
                    headers: { 'X-Requested-With': 'XMLHttpRequest' },
                });
                if (res.ok) resultsEl.innerHTML = await res.text();
            } catch (e) {
                if (e.name !== 'AbortError') throw e;
            } finally {
                delete resultsEl.dataset.loading;
                activeRequest = null;
            }
        };

        const minLength = parseInt(searchInput.dataset.minLength ?? '2', 10);

        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            const query = searchInput.value.trim();

            if (query.length > 0 && query.length < minLength) return;

            debounceTimer = setTimeout(() => fetchResults(query), 250);
        });
    }

    // Scroll reveal for landing page
    if (document.querySelector('.reveal, .ccard')) {
        const io = new IntersectionObserver((entries) => {
            entries.forEach((e) => {
                if (e.isIntersecting) { e.target.classList.add('is-visible'); io.unobserve(e.target); }
            });
        }, { threshold: 0.18, rootMargin: '0px 0px -40px 0px' });
        document.querySelectorAll('.reveal, .ccard').forEach((el) => io.observe(el));
        document.querySelectorAll('.hero .ccard').forEach((el) => {
            requestAnimationFrame(() => el.classList.add('is-visible'));
        });
        setTimeout(() => {
            document.querySelectorAll('.reveal, .ccard').forEach((el) => el.classList.add('is-visible'));
        }, 1600);
    }
});
