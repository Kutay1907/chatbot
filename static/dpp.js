/* DPP Page — Dashboard, table, passport detail, lineage */
'use strict';

const DppPage = (() => {
    const API = '/api/dpp';
    let currentCustomer = '';
    let currentPage = 1;
    let currentSort = 'date';
    let currentFilter = {};

    async function init() {
        await loadCustomers();
    }

    async function loadCustomers() {
        const sel = document.getElementById('dpp-customer-select');
        const res = await apiFetch(`${API}?action=customers`);
        if (!res.success) return;
        sel.innerHTML = '<option value="">Select Manufacturer…</option>';
        res.data.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.id;
            opt.textContent = `${c.name} (${c.country})`;
            sel.appendChild(opt);
        });
        sel.addEventListener('change', () => { currentCustomer = sel.value; currentPage = 1; currentFilter = {}; if (currentCustomer) loadAll(); });
    }

    async function loadAll() {
        await Promise.all([loadDashboard(), loadTable()]);
        clearPassport();
    }

    async function loadDashboard() {
        const res = await apiFetch(`${API}?action=dashboard&customer=${currentCustomer}`);
        if (!res.success) return;
        const d = res.data;
        const container = document.getElementById('dpp-stats');
        container.innerHTML = '';
        const cards = [
            { label: 'Total DPPs', value: d.total_dpps, accent: 'dpp-accent' },
            { label: 'Pass Rate', value: d.pass_rate + '%', accent: 'wasabi-accent' },
            { label: 'Avg Energy', value: d.avg_energy_kwh + ' kWh', accent: 'amber-accent' },
            { label: 'Anomalies', value: d.anomaly_count, accent: 'red-accent' },
        ];
        cards.forEach(s => {
            const card = document.createElement('div'); card.className = `stat-card ${s.accent}`;
            const val = document.createElement('div'); val.className = 'stat-value'; val.textContent = s.value;
            const lbl = document.createElement('div'); lbl.className = 'stat-label'; lbl.textContent = s.label;
            card.append(val, lbl); container.appendChild(card);
        });
    }

    async function loadTable() {
        let url = `${API}?action=list&customer=${currentCustomer}&page=${currentPage}&sort=${currentSort}`;
        Object.entries(currentFilter).forEach(([k, v]) => { if (v) url += `&${k}=${v}`; });
        const res = await apiFetch(url);
        if (!res.success) return;
        renderTable(res.data);
    }

    function renderTable(data) {
        const container = document.getElementById('dpp-table-container');
        container.innerHTML = '';
        // Filter buttons
        const filterDiv = document.createElement('div'); filterDiv.className = 'filter-btns';
        const filters = [['All', {}], ['Pass', { status: 'pass' }], ['Fail', { status: 'fail' }], ['Anomalies', { anomaly_only: 'true' }]];
        filters.forEach(([label, f]) => {
            const btn = document.createElement('button'); btn.className = 'filter-btn';
            const isActive = JSON.stringify(f) === JSON.stringify(currentFilter);
            if (isActive) btn.classList.add('active');
            btn.textContent = label;
            btn.addEventListener('click', () => { currentFilter = f; currentPage = 1; loadTable(); });
            filterDiv.appendChild(btn);
        });
        container.appendChild(filterDiv);
        // Table
        const wrap = document.createElement('div'); wrap.className = 'dpp-table-wrap';
        const table = document.createElement('table'); table.className = 'dpp-table';
        const thead = document.createElement('thead');
        const headers = ['DPP ID', 'Product', 'Date', 'Line', 'Status', 'CAM Score', 'Energy'];
        const sortKeys = ['', 'product', 'date', '', '', 'cam_score', 'energy'];
        const tr = document.createElement('tr');
        headers.forEach((h, i) => {
            const th = document.createElement('th'); th.textContent = h + (sortKeys[i] === currentSort ? ' ▼' : '');
            if (sortKeys[i]) th.addEventListener('click', () => { currentSort = sortKeys[i]; loadTable(); });
            tr.appendChild(th);
        });
        thead.appendChild(tr); table.appendChild(thead);
        const tbody = document.createElement('tbody');
        data.items.forEach(item => {
            const row = document.createElement('tr');
            const statusBadge = item.inspection === 'pass' ? '<span class="badge pass">PASS</span>' : '<span class="badge fail">FAIL</span>';
            const anomalyBadge = item.anomaly ? ' <span class="badge anomaly">!</span>' : '';
            const camColor = item.cam_score > 0.7 ? 'var(--red)' : item.cam_score > 0.3 ? 'var(--amber)' : 'var(--green)';
            row.innerHTML = `<td>${esc(item.dpp_id)}</td><td>${esc(item.product_name)}</td><td>${new Date(item.date).toLocaleDateString()}</td><td>${esc(item.line)}</td><td>${statusBadge}${anomalyBadge}</td><td style="color:${camColor}">${item.cam_score.toFixed(2)}</td><td>${item.energy_kwh} kWh</td>`;
            row.addEventListener('click', () => loadPassport(item.dpp_id));
            tbody.appendChild(row);
        });
        table.appendChild(tbody); wrap.appendChild(table); container.appendChild(wrap);
        // Pagination
        const pag = document.createElement('div'); pag.className = 'pagination';
        const prevBtn = document.createElement('button'); prevBtn.className = 'page-btn'; prevBtn.textContent = '← Prev'; prevBtn.disabled = data.page <= 1;
        prevBtn.addEventListener('click', () => { currentPage--; loadTable(); });
        const info = document.createElement('span'); info.className = 'page-info'; info.textContent = `Page ${data.page} of ${data.pages} (${data.total} records)`;
        const nextBtn = document.createElement('button'); nextBtn.className = 'page-btn'; nextBtn.textContent = 'Next →'; nextBtn.disabled = data.page >= data.pages;
        nextBtn.addEventListener('click', () => { currentPage++; loadTable(); });
        pag.append(prevBtn, info, nextBtn); container.appendChild(pag);
    }

    async function loadPassport(dppId) {
        const [detailRes, lineageRes] = await Promise.all([
            apiFetch(`${API}?action=detail&dpp_id=${dppId}`),
            apiFetch(`${API}?action=lineage&dpp_id=${dppId}`)
        ]);
        if (!detailRes.success) return;
        renderPassport(detailRes.data, lineageRes.success ? lineageRes.data : null);
    }

    function renderPassport(r, lineage) {
        const container = document.getElementById('dpp-passport');
        container.innerHTML = '';
        const passport = document.createElement('div'); passport.className = 'passport';
        // Header
        const header = document.createElement('div'); header.className = 'passport-header';
        header.innerHTML = `<div class="passport-id">📋 ${esc(r.dpp_id)}</div><div class="passport-product">${esc(r.product_name)}</div>`;
        passport.appendChild(header);
        const body = document.createElement('div'); body.className = 'passport-body';
        // Info grid
        const grid = document.createElement('div'); grid.className = 'passport-grid';
        const fields = [
            ['Batch', r.batch_id], ['Serial', r.serial_number],
            ['Date', new Date(r.production.date).toLocaleString()], ['Machine', r.production.machine],
            ['Line', r.production.line], ['Operator', r.production.operator_name],
            ['Cycle Time', r.production.cycle_time_sec + 's'], ['Status', r.production.status],
        ];
        fields.forEach(([label, value]) => {
            const f = document.createElement('div'); f.className = 'passport-field';
            f.innerHTML = `<div class="passport-field-label">${label}</div><div class="passport-field-value">${esc(String(value))}</div>`;
            grid.appendChild(f);
        });
        body.appendChild(grid);
        // Route Steps Timeline
        const stTitle = document.createElement('div'); stTitle.className = 'section-title'; stTitle.textContent = 'Route Steps'; body.appendChild(stTitle);
        const timeline = document.createElement('div'); timeline.className = 'timeline';
        r.route_steps.forEach(step => {
            const s = document.createElement('div'); s.className = 'timeline-step';
            s.innerHTML = `<div class="timeline-dot"></div><div class="timeline-step-name">${esc(step.step_name)}</div><div class="timeline-step-meta">${step.duration_sec}s — ${esc(step.machine)}</div>`;
            if (step.input_lots && step.input_lots.length > 0) {
                const lots = document.createElement('div'); lots.className = 'timeline-lots';
                step.input_lots.forEach(lot => {
                    const l = document.createElement('div'); l.className = 'timeline-lot';
                    l.textContent = `📦 ${lot.material} (${lot.quantity_kg}kg) — ${lot.supplier} [${lot.lot_id}]`;
                    lots.appendChild(l);
                });
                s.appendChild(lots);
            }
            timeline.appendChild(s);
        });
        body.appendChild(timeline);
        // Quality + Sustainability
        const qsGrid = document.createElement('div'); qsGrid.className = 'passport-grid';
        const qsFields = [
            ['CAM Score', r.quality.cam_score.toFixed(2) + (r.quality.anomaly_detected ? ' ⚠️' : ' ✅')],
            ['Inspection', r.quality.inspection_result.toUpperCase()],
            ['Energy', r.sustainability.energy_kwh + ' kWh'], ['Carbon', r.sustainability.carbon_footprint_kg + ' kgCO₂'],
            ['Water', r.sustainability.water_usage_liters + ' L'], ['Recycled', r.sustainability.recycled_content_pct + '%'],
        ];
        qsFields.forEach(([label, value]) => {
            const f = document.createElement('div'); f.className = 'passport-field';
            f.innerHTML = `<div class="passport-field-label">${label}</div><div class="passport-field-value">${esc(String(value))}</div>`;
            qsGrid.appendChild(f);
        });
        body.appendChild(qsGrid);
        // Files
        const ftTitle = document.createElement('div'); ftTitle.className = 'section-title'; ftTitle.textContent = 'Files'; body.appendChild(ftTitle);
        r.files.forEach(f => {
            const tag = document.createElement('span'); tag.className = 'detail-tag'; tag.textContent = `📎 ${f.name} (${f.size_mb} MB)`;
            body.appendChild(tag);
        });
        // Compliance
        const cpTitle = document.createElement('div'); cpTitle.className = 'section-title'; cpTitle.textContent = 'Compliance'; body.appendChild(cpTitle);
        const cpDiv = document.createElement('div'); cpDiv.className = 'detail-meta';
        if (r.compliance.eu_espr) cpDiv.innerHTML += '<span class="detail-tag">EU ESPR ✅</span>';
        if (r.compliance.reach) cpDiv.innerHTML += '<span class="detail-tag">REACH ✅</span>';
        if (r.compliance.iso_9001) cpDiv.innerHTML += '<span class="detail-tag">ISO 9001 ✅</span>';
        r.compliance.certifications.forEach(c => { cpDiv.innerHTML += `<span class="detail-tag">${esc(c)}</span>`; });
        body.appendChild(cpDiv);
        // Lineage
        if (lineage && (lineage.nodes.length > 1 || lineage.edges.length > 0)) {
            const lgTitle = document.createElement('div'); lgTitle.className = 'section-title'; lgTitle.textContent = 'Lineage'; body.appendChild(lgTitle);
            const lgDiv = document.createElement('div'); lgDiv.className = 'lineage';
            lineage.nodes.forEach((n, i) => {
                if (i > 0) { const arrow = document.createElement('span'); arrow.className = 'lineage-arrow'; arrow.textContent = '→'; lgDiv.appendChild(arrow); }
                const node = document.createElement('div'); node.className = `lineage-node ${n.type}`;
                node.textContent = n.id; lgDiv.appendChild(node);
            });
            body.appendChild(lgDiv);
        }
        passport.appendChild(body); container.appendChild(passport);
    }

    async function search() {
        const query = document.getElementById('dpp-search').value.trim();
        if (!query || !currentCustomer) return;
        const res = await apiFetch(`${API}?action=search`, { method: 'POST', body: JSON.stringify({ action: 'search', query, customer: currentCustomer }) });
        if (!res.success) return;
        renderSearchResults(res.data);
    }

    function renderSearchResults(data) {
        const container = document.getElementById('dpp-search-results');
        container.innerHTML = '';
        if (!data || data.length === 0) { container.innerHTML = '<div class="empty-state">No matches found</div>'; return; }
        data.slice(0, 10).forEach(r => {
            const card = document.createElement('div'); card.className = 'search-result-card';
            card.innerHTML = `<div class="result-name">${esc(r.dpp_id)}</div><div class="result-path">${esc(r.product_name)} — ${esc(r.match_type)}</div>`;
            card.addEventListener('click', () => loadPassport(r.dpp_id));
            container.appendChild(card);
        });
    }

    function clearPassport() { document.getElementById('dpp-passport').innerHTML = '<div class="empty-state">Click a DPP record to view passport</div>'; }

    return { init, search, loadAll };
})();
