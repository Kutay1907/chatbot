/* Wasabi Page — Customer switcher, tree view, search, charts */
'use strict';

const WasabiPage = (() => {
    const API = '/api/wasabi';
    let currentCustomer = '';
    let chartInstance = null;

    async function init() {
        await loadCustomers();
    }

    async function loadCustomers() {
        const sel = document.getElementById('wasabi-customer-select');
        const res = await apiFetch(`${API}?action=customers`);
        if (!res.success) return;
        sel.innerHTML = '<option value="">Select Customer…</option>';
        res.data.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.id;
            opt.textContent = `${c.name} (${c.city})`;
            sel.appendChild(opt);
        });
        sel.addEventListener('change', () => { currentCustomer = sel.value; if (currentCustomer) loadCustomerData(); });
    }

    async function loadCustomerData() {
        showLoading('wasabi-content');
        const [custRes, treeRes] = await Promise.all([
            apiFetch(`${API}?action=customers`),
            apiFetch(`${API}?action=tree&customer_id=${currentCustomer}`),
        ]);
        if (!custRes.success || !treeRes.success) return;
        const cust = custRes.data.find(c => c.id === currentCustomer);
        renderStats(cust);
        renderTree(treeRes.data);
        clearDetail();
        clearSearch();
    }

    function renderStats(c) {
        const container = document.getElementById('wasabi-stats');
        container.innerHTML = '';
        const stats = [
            { label: 'Total Assets', value: c.total_assets, accent: 'wasabi-accent' },
            { label: 'Plants', value: c.plants, accent: 'wasabi-accent' },
            { label: 'Devices', value: c.devices, accent: 'amber-accent' },
            { label: 'Sensors', value: c.sensors, accent: 'dpp-accent' },
        ];
        stats.forEach(s => {
            const card = document.createElement('div');
            card.className = `stat-card ${s.accent}`;
            const val = document.createElement('div'); val.className = 'stat-value'; val.textContent = s.value.toLocaleString();
            const lbl = document.createElement('div'); lbl.className = 'stat-label'; lbl.textContent = s.label;
            card.append(val, lbl);
            container.appendChild(card);
        });
    }

    function renderTree(data) {
        const container = document.getElementById('wasabi-tree');
        container.innerHTML = '';
        if (!data.plants || data.plants.length === 0) { container.innerHTML = '<div class="empty-state">No assets found</div>'; return; }
        data.plants.forEach(plant => {
            const node = createTreeNode('🏭', plant.name, `${plant.device_count} devices`, plant.devices, d => {
                return createTreeNode('⚙️', d.name, `${d.sensor_count} sensors`, d.sensors, s => {
                    const leaf = document.createElement('div'); leaf.className = 'tree-leaf';
                    leaf.innerHTML = `<span class="tree-icon">📡</span><span class="tree-name">${esc(s.name)}</span><span class="tree-badge">${esc(s.unit)}</span>`;
                    leaf.addEventListener('click', () => { document.querySelectorAll('.tree-leaf').forEach(l => l.classList.remove('selected')); leaf.classList.add('selected'); loadAssetDetail(s.sk, 'today'); });
                    return leaf;
                });
            });
            container.appendChild(node);
        });
    }

    function createTreeNode(icon, name, badge, children, childRenderer) {
        const wrap = document.createElement('div'); wrap.className = 'tree-node';
        const toggle = document.createElement('div'); toggle.className = 'tree-toggle';
        toggle.innerHTML = `<span class="tree-arrow">▶</span><span class="tree-icon">${icon}</span><span class="tree-name">${esc(name)}</span><span class="tree-badge">${badge}</span>`;
        const childWrap = document.createElement('div'); childWrap.className = 'tree-children';
        children.forEach(c => childWrap.appendChild(childRenderer(c)));
        toggle.addEventListener('click', () => { toggle.querySelector('.tree-arrow').classList.toggle('open'); childWrap.classList.toggle('open'); });
        wrap.append(toggle, childWrap);
        return wrap;
    }

    async function search() {
        const query = document.getElementById('wasabi-search').value.trim();
        if (!query || !currentCustomer) return;
        const res = await apiFetch(`${API}?action=search`, { method: 'POST', body: JSON.stringify({ action: 'search', query, customer_id: currentCustomer }) });
        if (!res.success) return;
        renderSearchResults(res.data);
    }

    function renderSearchResults(data) {
        const container = document.getElementById('wasabi-search-results');
        container.innerHTML = '';
        if (!data.found) { container.innerHTML = `<div class="empty-state">No match for "${esc(data.query)}"</div>`; return; }
        const title = document.createElement('div'); title.className = 'section-title'; title.textContent = `Path: ${data.path}`; container.appendChild(title);
        data.levels.forEach(level => {
            if (!level.candidates) return;
            const lt = document.createElement('div'); lt.className = 'section-title'; lt.textContent = `Level ${level.level}: ${level.name}`; container.appendChild(lt);
            level.candidates.slice(0, 5).forEach(c => {
                const card = document.createElement('div'); card.className = 'search-result-card';
                const sel = c === level.selected;
                if (sel) card.style.borderColor = 'var(--wasabi)';
                card.innerHTML = `<div class="result-name">${sel ? '✅ ' : ''}${esc(c.asset_name)}</div>
          <div class="score-bars"><span class="score-label">Fuzz</span><div class="score-bar"><div class="score-bar-fill fuzz" style="width:${(c.score_detail.fuzz_score * 100).toFixed(0)}%"></div></div><span class="score-value">${(c.score_detail.fuzz_score * 100).toFixed(0)}%</span></div>
          <div class="score-bars"><span class="score-label">Cosine</span><div class="score-bar"><div class="score-bar-fill cosine" style="width:${(c.score_detail.cosine_score * 100).toFixed(0)}%"></div></div><span class="score-value">${(c.score_detail.cosine_score * 100).toFixed(0)}%</span></div>
          <div class="score-bars"><span class="score-label">Total</span><div class="score-bar"><div class="score-bar-fill total" style="width:${(c.score_detail.total * 100).toFixed(0)}%"></div></div><span class="score-value">${(c.score_detail.total * 100).toFixed(0)}%</span></div>`;
                if (c.asset_type === 'EAC') card.addEventListener('click', () => loadAssetDetail(c.sk, 'today'));
                container.appendChild(card);
            });
        });
    }

    async function loadAssetDetail(assetId, range) {
        const res = await apiFetch(`${API}?action=data&id=${assetId}&range=${range}`);
        if (!res.success) return;
        renderDetail(res.data, range);
    }

    function renderDetail(data, activeRange) {
        const container = document.getElementById('wasabi-detail');
        container.innerHTML = '';
        const info = data.asset_info;
        const panel = document.createElement('div'); panel.className = 'detail-panel';
        panel.innerHTML = `<div class="detail-header">📡 ${esc(info.asset_name)}</div>
      <div class="detail-meta"><span class="detail-tag">Unit: ${esc(info.unit)}</span><span class="detail-tag">Parent: ${esc(info.parent_name)}</span><span class="detail-tag">Points: ${data.data_points}</span></div>`;
        // Stats
        const statsHtml = Object.entries(data.stats).filter(([k]) => k !== 'count').map(([k, v]) => `<span class="detail-tag">${k}: ${v} ${esc(info.unit)}</span>`).join('');
        const metaDiv = document.createElement('div'); metaDiv.className = 'detail-meta'; metaDiv.innerHTML = statsHtml; panel.appendChild(metaDiv);
        // Chart
        const chartWrap = document.createElement('div'); chartWrap.className = 'chart-container';
        const canvas = document.createElement('canvas'); canvas.id = 'wasabi-chart'; chartWrap.appendChild(canvas); panel.appendChild(chartWrap);
        // Time range buttons
        const ranges = ['today', 'last_24h', 'last_7_days', 'last_30_days'];
        const btnWrap = document.createElement('div'); btnWrap.className = 'time-range-btns';
        ranges.forEach(r => {
            const btn = document.createElement('button'); btn.className = `time-btn${r === activeRange ? ' active' : ''}`; btn.textContent = r.replace(/_/g, ' ');
            btn.addEventListener('click', () => loadAssetDetail(info.asset_id, r));
            btnWrap.appendChild(btn);
        });
        panel.appendChild(btnWrap);
        container.appendChild(panel);
        // Render chart
        requestAnimationFrame(() => renderChart(canvas, data.chart_data));
    }

    function renderChart(canvas, chartData) {
        if (chartInstance) chartInstance.destroy();
        const ctx = canvas.getContext('2d');
        const gradient = ctx.createLinearGradient(0, 0, 0, 250);
        gradient.addColorStop(0, 'rgba(16,185,129,0.3)'); gradient.addColorStop(1, 'rgba(16,185,129,0.02)');
        chartInstance = new Chart(ctx, {
            type: 'line',
            data: { labels: chartData.labels, datasets: [{ label: chartData.label, data: chartData.values, borderColor: '#10b981', backgroundColor: gradient, fill: true, tension: 0.4, pointRadius: 0, borderWidth: 2 }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { mode: 'index', intersect: false } }, scales: { x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b', maxTicksLimit: 8, maxRotation: 0 } }, y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b' } } }, interaction: { mode: 'nearest', axis: 'x' } }
        });
    }

    function clearDetail() { document.getElementById('wasabi-detail').innerHTML = '<div class="empty-state">Select a sensor to view data</div>'; }
    function clearSearch() { document.getElementById('wasabi-search-results').innerHTML = ''; }
    function showLoading(id) { document.getElementById(id).innerHTML = '<div class="loading">Loading…</div>'; }

    return { init, search, loadCustomerData };
})();
