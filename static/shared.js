/* Shared utilities used by both Wasabi and DPP pages */
'use strict';

function esc(str) {
    const d = document.createElement('div');
    d.textContent = str;
    return d.innerHTML;
}

async function apiFetch(url, opts = {}) {
    try {
        const defaults = { headers: { 'Content-Type': 'application/json' } };
        const res = await fetch(url, { ...defaults, ...opts });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return await res.json();
    } catch (e) {
        console.error('API Error:', e);
        return { success: false, error: e.message };
    }
}

// Tab switching
function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            document.getElementById(`${tab}-page`).classList.add('active');
            document.querySelectorAll('.sidebar-page').forEach(p => p.classList.remove('active'));
            document.getElementById(`${tab}-sidebar`).classList.add('active');
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    initTabs();
    await Promise.all([WasabiPage.init(), DppPage.init()]);
    ChatPanel.init();
});
