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

            resultsEl.dataset.loading = '';
            try {
                const res = await fetch(`${resultsUrl}?q=${encodeURIComponent(query)}`, {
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

        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            const query = searchInput.value.trim();

            if (query.length < 2) {
                resultsEl.innerHTML = '';
                return;
            }

            debounceTimer = setTimeout(() => fetchResults(query), 250);
        });
    }
});
