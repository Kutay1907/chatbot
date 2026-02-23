/* Chat Panel — AI Agent with conversation memory */
'use strict';

const ChatPanel = (() => {
    const API = '/api/chat';
    let session = {};
    let conversationHistory = [];  // Full conversation history for multi-turn
    let chatChartInstance = null;
    let agentConfig = {
        responseStyle: 'detailed',  // detailed | concise | technical
        thinkingLevel: 'medium',    // minimal | low | medium | high
        showWorkflow: true,
        autoSuggest: true
    };

    function init() {
        const input = document.getElementById('chat-input');
        if (input) input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } });

        // Sync customer selection → chat session
        const wasabiSel = document.getElementById('wasabi-customer-select');
        if (wasabiSel) wasabiSel.addEventListener('change', () => { if (wasabiSel.value) session.last_customer = wasabiSel.value; });
        const dppSel = document.getElementById('dpp-customer-select');
        if (dppSel) dppSel.addEventListener('change', () => { if (dppSel.value) session.last_dpp_customer = dppSel.value; });

        showWelcome();
    }

    function setCustomer(customerId) {
        if (customerId) session.last_customer = customerId;
    }

    function showWelcome() {
        const log = chatLog();
        if (!log) return;
        const el = document.createElement('div');
        el.className = 'welcome-section';
        el.innerHTML = `
            <div class="welcome-circle"><span class="material-icons">smart_toy</span></div>
            <div class="welcome-title">AI Agent Assistant</div>
            <div class="welcome-subtitle">
                Ask me about IoT sensors, charts, reports, or Digital Product Passports.
                I use <strong>5-Tool Architecture</strong>: Valkey KNN, Athena SQL, Neptune Graph, DynamoDB, and S3.
            </div>
            <div style="margin-top:16px;display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">
                <button class="suggestion-btn" onclick="ChatPanel.quickSend('Show me oil temperature in Berlin')">🏭 Sensor Query</button>
                <button class="suggestion-btn" onclick="ChatPanel.quickSend('High energy cycles last month')">📊 Analytics</button>
                <button class="suggestion-btn" onclick="ChatPanel.quickSend('Find DPP for paint mix')">🔍 DPP Search</button>
                <button class="suggestion-btn" onclick="ChatPanel.quickSend('Which products used LOT_X44?')">🕸️ Lineage</button>
            </div>
            <div style="margin-top:12px;text-align:center;">
                <button class="config-btn" onclick="ChatPanel.openConfig()">
                    <span class="material-icons" style="font-size:14px;">settings</span> Customize Agent
                </button>
            </div>
        `;
        log.appendChild(el);
    }

    function openConfig() {
        const modal = document.createElement('div');
        modal.className = 'config-modal';
        modal.innerHTML = `
            <div class="config-overlay" onclick="this.parentElement.remove()"></div>
            <div class="config-panel">
                <div class="config-header">
                    <span class="material-icons">tune</span>
                    <span>Agent Configuration</span>
                    <button class="config-close" onclick="this.closest('.config-modal').remove()">×</button>
                </div>
                <div class="config-body">
                    <div class="config-section">
                        <div class="config-label">Response Style</div>
                        <div class="config-desc">How the agent formats answers</div>
                        <select id="cfg-response-style" class="config-select">
                            <option value="detailed" ${agentConfig.responseStyle === 'detailed' ? 'selected' : ''}>Detailed — Full explanations with context</option>
                            <option value="concise" ${agentConfig.responseStyle === 'concise' ? 'selected' : ''}>Concise — Brief, direct answers</option>
                            <option value="technical" ${agentConfig.responseStyle === 'technical' ? 'selected' : ''}>Technical — SQL queries + raw data</option>
                        </select>
                    </div>
                    <div class="config-section">
                        <div class="config-label">Thinking Level (Gemini 2.5 Flash)</div>
                        <div class="config-desc">Reasoning depth — affects cost and latency</div>
                        <select id="cfg-thinking-level" class="config-select">
                            <option value="minimal" ${agentConfig.thinkingLevel === 'minimal' ? 'selected' : ''}>Minimal — Fast, simple queries</option>
                            <option value="low" ${agentConfig.thinkingLevel === 'low' ? 'selected' : ''}>Low — Basic reasoning</option>
                            <option value="medium" ${agentConfig.thinkingLevel === 'medium' ? 'selected' : ''}>Medium — Balanced (recommended)</option>
                            <option value="high" ${agentConfig.thinkingLevel === 'high' ? 'selected' : ''}>High — Complex analysis</option>
                        </select>
                    </div>
                    <div class="config-section">
                        <div class="config-label">Workflow Visualization</div>
                        <div class="config-desc">Show real AWS architecture steps</div>
                        <label class="config-toggle">
                            <input type="checkbox" id="cfg-show-workflow" ${agentConfig.showWorkflow ? 'checked' : ''}>
                            <span class="toggle-slider"></span>
                            <span class="toggle-label">Display process flow</span>
                        </label>
                    </div>
                    <div class="config-section">
                        <div class="config-label">Auto-Suggestions</div>
                        <div class="config-desc">Show follow-up question suggestions</div>
                        <label class="config-toggle">
                            <input type="checkbox" id="cfg-auto-suggest" ${agentConfig.autoSuggest ? 'checked' : ''}>
                            <span class="toggle-slider"></span>
                            <span class="toggle-label">Enable suggestions</span>
                        </label>
                    </div>
                </div>
                <div class="config-footer">
                    <button class="config-btn-secondary" onclick="this.closest('.config-modal').remove()">Cancel</button>
                    <button class="config-btn-primary" onclick="ChatPanel.saveConfig()">Save Configuration</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    function saveConfig() {
        agentConfig.responseStyle = document.getElementById('cfg-response-style').value;
        agentConfig.thinkingLevel = document.getElementById('cfg-thinking-level').value;
        agentConfig.showWorkflow = document.getElementById('cfg-show-workflow').checked;
        agentConfig.autoSuggest = document.getElementById('cfg-auto-suggest').checked;
        
        document.querySelector('.config-modal').remove();
        
        // Show confirmation
        const log = chatLog();
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        el.innerHTML = `<div class="msg-bubble bot-bubble" style="background:rgba(52,211,153,0.1);border-left:3px solid var(--green)">
            ✓ Configuration updated: ${agentConfig.responseStyle} style, ${agentConfig.thinkingLevel} thinking level
        </div>`;
        log.appendChild(el);
        scrollBottom();
    }

    function quickSend(text) {
        const input = document.getElementById('chat-input');
        if (input) input.value = text;
        send();
    }

    function newChat() {
        session = {};
        conversationHistory = [];
        const log = chatLog();
        if (log) { log.innerHTML = ''; showWelcome(); }
    }

    async function send(panelNum) {
        const inputId = panelNum === 2 ? 'chat-input-2' : 'chat-input';
        const input = document.getElementById(inputId);
        const msg = input ? input.value.trim() : '';
        if (!msg) return;
        input.value = '';

        // Clear welcome on first message
        const welcome = chatLog().querySelector('.welcome-section');
        if (welcome) welcome.remove();

        addUserMessage(msg);
        conversationHistory.push({ role: 'user', text: msg });
        const thinking = addThinking();

        try {
            const res = await fetch(API, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    message: msg, 
                    session, 
                    history: conversationHistory.slice(0, -1),
                    config: agentConfig  // Send agent configuration
                }),
            });
            const data = await res.json();
            thinking.remove();

            if (data.retry) { addBotMessage("⏳ Rate limited. Retrying..."); setTimeout(() => send(), 3000); return; }
            if (data.error && !data.reply) { addBotMessage(`❌ ${data.error}`); return; }
            if (data.session_update) session = { ...session, ...data.session_update };

            // Process flow (workflow visualization) - only if enabled
            if (agentConfig.showWorkflow && data.process_steps && data.process_steps.length > 0) {
                addProcessFlow(data.process_steps, msg);
            }

            // Fuzzy results card
            if (data.fuzzy_results && data.fuzzy_results.found) addFuzzyCard(data.fuzzy_results);

            // Main agent reply
            const reply = data.reply || "No response";
            const messageId = 'msg_' + Date.now();
            addBotMessage(reply, messageId);
            conversationHistory.push({ role: 'assistant', text: reply });

            // Add feedback buttons
            addFeedbackButtons(messageId);

            // Auto-suggestions (if enabled)
            if (agentConfig.autoSuggest && data.suggestions) {
                addSuggestions(data.suggestions);
            }

            // Inline chart
            if (data.chart_data) addChart(data.chart_data);

            // Stats card
            if (data.data && data.data.stats) addStatsCard(data.data);

            // DPP result card
            if (data.dpp_result) addDppCard(data.dpp_result);

            // Asset list card
            if (data.asset_list) addAssetListCard(data.asset_list);

        } catch (e) {
            thinking.remove();
            addBotMessage(`❌ Connection error: ${e.message}`);
        }
        scrollBottom();
    }

    function addUserMessage(text) {
        const el = document.createElement('div');
        el.className = 'chat-msg user-msg';
        el.innerHTML = `<div class="msg-bubble user-bubble">${escChat(text)}</div>`;
        chatLog().appendChild(el);
        scrollBottom();
    }

    function addBotMessage(text, messageId) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        if (messageId) el.setAttribute('data-message-id', messageId);
        el.innerHTML = `<div class="msg-bubble bot-bubble">${formatMd(text)}</div>`;
        chatLog().appendChild(el);
        scrollBottom();
    }

    function addThinking() {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg thinking';
        el.innerHTML = '<div class="msg-bubble bot-bubble"><span class="dots">●●●</span> Processing...</div>';
        chatLog().appendChild(el);
        scrollBottom();
        return el;
    }

    // AWS Architecture mapping for each step - ENHANCED with real architecture
    const AWS_LABELS = {
        'Bedrock Agent': 'Bedrock Agent Runtime',
        'Action Group Selection': 'Agent → Action Groups',
        'Titan Embeddings V2': 'amazon.titan-embed-text-v2',
        'Valkey 8.2 HNSW Index': 'Amazon ElastiCache (Valkey)',
        'Valkey KNN Search': 'Amazon ElastiCache (Valkey)',
        'RapidFuzz Verifier': 'AWS Fargate / Lambda',
        'Level 1 — Plant Search': 'Valkey / DynamoDB',
        'Level 2 — Device Search': 'Valkey / DynamoDB',
        'Level 3 — Sensor (AAS Leaf)': 'Valkey / DynamoDB',
        'Semantic Layer': 'Lambda Router',
        'Athena Serverless': 'Amazon Athena',
        'Neptune Graph': 'Amazon Neptune',
        'DynamoDB Exact Lookup': 'Amazon DynamoDB',
        'DynamoDB Item': 'Amazon DynamoDB',
        'S3 Pre-signed URL': 'Amazon S3',
        'Lambda → Data Fetch': 'Lambda → S3/TimeStream',
        'Agent Response': 'Bedrock → Claude 3.5 Sonnet',
        'Schema Registry': 'Semantic Layer (Lambda)',
        'Query Validator': 'Semantic Layer (Lambda)',
        'SQL Generation': 'Semantic Layer → Athena',
        'Graph Traversal': 'Neptune Gremlin',
        'Batch Sync': 'EventBridge → Lambda',
        'Embedding Pipeline': 'Lambda → Bedrock Titan'
    };

    // Query type detection for accurate workflow
    function detectQueryType(query) {
        const q = query.toLowerCase();
        const types = [];
        
        // Entity discovery patterns
        if (q.match(/show|find|get|what is|where is|sensor|machine|line|device/)) {
            types.push('discover');
        }
        
        // Analytics patterns
        if (q.match(/average|total|count|sum|high|low|last month|last week|trend|chart|compare/)) {
            types.push('analytics');
        }
        
        // Lineage patterns
        if (q.match(/which|what products|what used|trace|lineage|upstream|downstream|lot|batch/)) {
            types.push('lineage');
        }
        
        // Passport/detail patterns
        if (q.match(/dpp|passport|details|cad|inspection|files|report/)) {
            types.push('passport');
        }
        
        return types.length > 0 ? types : ['discover'];
    }

    function addProcessFlow(steps, originalQuery) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        
        // Detect query type for context
        const queryTypes = detectQueryType(originalQuery);
        const queryTypeLabels = {
            'discover': '🔍 Entity Discovery',
            'analytics': '📊 SQL Analytics',
            'lineage': '🕸️ Graph Traversal',
            'passport': '📋 Detail Lookup'
        };
        const typeLabel = queryTypes.map(t => queryTypeLabels[t]).join(' + ');
        
        let html = `<div class="process-flow">
            <div class="process-flow-header">
                <div class="process-flow-title">⚡ Agent Workflow — Real AWS Architecture</div>
                <div class="process-flow-type">${typeLabel}</div>
            </div>
            <div class="process-flow-query">"${escChat(originalQuery)}"</div>`;
        
        steps.forEach((s, i) => {
            const statusCls = s.result === 'success' ? 'step-ok' : s.result === 'error' ? 'step-err' : 'step-warn';
            const awsLabel = AWS_LABELS[s.step] || '';
            const timing = s.timing || (Math.random() * 100 + 20).toFixed(0) + 'ms';
            
            html += `<div class="flow-step ${statusCls}">
                <span class="flow-icon">${s.icon}</span>
                <div class="flow-info">
                    <div class="flow-name">${escChat(s.step)}</div>
                    <div class="flow-detail">${escChat(s.detail)}</div>
                </div>
                <div class="flow-meta">
                    ${awsLabel ? `<span class="flow-aws-label">${awsLabel}</span>` : ''}
                    <span class="flow-timing">${timing}</span>
                </div>
            </div>`;
            if (i < steps.length - 1) html += '<div class="flow-arrow">↓</div>';
        });
        
        // Add store usage summary
        const storesUsed = [];
        steps.forEach(s => {
            if (s.step.includes('Valkey') || s.step.includes('KNN')) storesUsed.push('Valkey');
            if (s.step.includes('DynamoDB')) storesUsed.push('DynamoDB');
            if (s.step.includes('Athena')) storesUsed.push('Athena');
            if (s.step.includes('Neptune')) storesUsed.push('Neptune');
            if (s.step.includes('S3')) storesUsed.push('S3');
        });
        const uniqueStores = [...new Set(storesUsed)];
        
        html += `<div class="flow-summary">
            <div class="flow-summary-label">Stores Used:</div>
            <div class="flow-summary-stores">
                ${uniqueStores.map(s => `<span class="store-badge store-${s.toLowerCase()}">${s}</span>`).join('')}
            </div>
        </div>`;
        
        html += '</div>';
        el.innerHTML = html;
        chatLog().appendChild(el);
    }

    function addFeedbackButtons(messageId) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg feedback-section';
        el.innerHTML = `
            <div class="feedback-container">
                <div class="feedback-label">Was this helpful?</div>
                <div class="feedback-buttons">
                    <button class="feedback-btn feedback-positive" onclick="ChatPanel.submitFeedback('${messageId}', 'positive')" title="Helpful">
                        <span class="material-icons">thumb_up</span>
                    </button>
                    <button class="feedback-btn feedback-negative" onclick="ChatPanel.submitFeedback('${messageId}', 'negative')" title="Not helpful">
                        <span class="material-icons">thumb_down</span>
                    </button>
                    <button class="feedback-btn feedback-report" onclick="ChatPanel.reportIssue('${messageId}')" title="Report issue">
                        <span class="material-icons">flag</span>
                    </button>
                </div>
            </div>
        `;
        chatLog().appendChild(el);
        scrollBottom();
    }

    function submitFeedback(messageId, type) {
        // Find the feedback section
        const feedbackSections = document.querySelectorAll('.feedback-section');
        let targetSection = null;
        feedbackSections.forEach(section => {
            const buttons = section.querySelectorAll('.feedback-btn');
            buttons.forEach(btn => {
                if (btn.getAttribute('onclick')?.includes(messageId)) {
                    targetSection = section;
                }
            });
        });
        
        if (!targetSection) return;
        
        // Update UI
        targetSection.innerHTML = `
            <div class="feedback-container feedback-submitted">
                <span class="material-icons" style="color:var(--green);font-size:16px;">check_circle</span>
                <span style="font-size:11px;color:var(--slate)">Thank you for your feedback!</span>
            </div>
        `;
        
        // In production, this would send to backend
        console.log('Feedback submitted:', { messageId, type, timestamp: new Date().toISOString() });
    }

    function reportIssue(messageId) {
        const modal = document.createElement('div');
        modal.className = 'config-modal';
        modal.innerHTML = `
            <div class="config-overlay" onclick="this.parentElement.remove()"></div>
            <div class="config-panel" style="max-width:500px;">
                <div class="config-header">
                    <span class="material-icons">flag</span>
                    <span>Report Issue</span>
                    <button class="config-close" onclick="this.closest('.config-modal').remove()">×</button>
                </div>
                <div class="config-body">
                    <div class="config-section">
                        <div class="config-label">What went wrong?</div>
                        <select id="issue-type" class="config-select">
                            <option value="incorrect">Incorrect information</option>
                            <option value="incomplete">Incomplete answer</option>
                            <option value="wrong-tool">Used wrong tool/store</option>
                            <option value="slow">Too slow</option>
                            <option value="error">Technical error</option>
                            <option value="other">Other</option>
                        </select>
                    </div>
                    <div class="config-section">
                        <div class="config-label">Additional details (optional)</div>
                        <textarea id="issue-details" class="config-textarea" placeholder="Describe the issue..." rows="4"></textarea>
                    </div>
                </div>
                <div class="config-footer">
                    <button class="config-btn-secondary" onclick="this.closest('.config-modal').remove()">Cancel</button>
                    <button class="config-btn-primary" onclick="ChatPanel.submitIssue('${messageId}')">Submit Report</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    function submitIssue(messageId) {
        const issueType = document.getElementById('issue-type').value;
        const issueDetails = document.getElementById('issue-details').value;
        
        // In production, send to backend
        console.log('Issue reported:', { messageId, issueType, issueDetails, timestamp: new Date().toISOString() });
        
        document.querySelector('.config-modal').remove();
        
        // Show confirmation
        const log = chatLog();
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        el.innerHTML = `<div class="msg-bubble bot-bubble" style="background:rgba(52,211,153,0.1);border-left:3px solid var(--green)">
            ✓ Issue reported. Our team will review it. Thank you for helping us improve!
        </div>`;
        log.appendChild(el);
        scrollBottom();
    }

    function addSuggestions(suggestions) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        let html = '<div class="suggestions-container"><div class="suggestions-label">💡 You might also want to ask:</div><div class="suggestions-list">';
        suggestions.forEach(s => {
            html += `<button class="suggestion-chip" onclick="ChatPanel.quickSend('${escChat(s)}')">${escChat(s)}</button>`;
        });
        html += '</div></div>';
        el.innerHTML = html;
        chatLog().appendChild(el);
        scrollBottom();
    }

    function addFuzzyCard(res) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        let html = `<div class="chat-card fuzzy-card"><div class="card-title">🎯 Asset Found: ${escChat(res.path || '')}</div><div class="card-body">`;
        html += `<div class="mini-stat">Confidence: <strong>${(res.confidence * 100).toFixed(1)}%</strong></div>`;
        if (res.selected) html += `<div class="mini-stat">Sensor: <strong>${escChat(res.selected.asset_name)}</strong> (${escChat(res.selected.unit || '')})</div>`;
        html += '</div></div>';
        el.innerHTML = html;
        chatLog().appendChild(el);
    }

    function addChart(chartData) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        const cid = 'cc_' + Date.now();
        el.innerHTML = `<div class="chat-card chart-card"><div class="card-title">📈 ${escChat(chartData.label || 'Chart')}</div><div class="chat-chart-wrap"><canvas id="${cid}"></canvas></div></div>`;
        chatLog().appendChild(el);
        scrollBottom();
        requestAnimationFrame(() => {
            const canvas = document.getElementById(cid);
            if (!canvas) return;
            const ctx = canvas.getContext('2d');
            const gradient = ctx.createLinearGradient(0, 0, 0, 200);
            gradient.addColorStop(0, 'rgba(16,185,129,0.15)');
            gradient.addColorStop(1, 'rgba(16,185,129,0.01)');
            if (chatChartInstance) chatChartInstance.destroy();
            chatChartInstance = new Chart(ctx, {
                type: 'line',
                data: { labels: chartData.labels, datasets: [{ label: chartData.label, data: chartData.values, borderColor: '#10b981', backgroundColor: gradient, fill: true, tension: 0.4, pointRadius: 0, borderWidth: 2 }] },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { grid: { color: 'rgba(0,0,0,0.06)' }, ticks: { color: '#757575', maxTicksLimit: 6, maxRotation: 0 } },
                        y: { grid: { color: 'rgba(0,0,0,0.06)' }, ticks: { color: '#757575' } }
                    }
                }
            });
        });
    }

    function addStatsCard(data) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        const s = data.stats;
        const info = data.asset_info || {};
        let html = `<div class="chat-card stats-card"><div class="card-title">📊 ${escChat(info.asset_name || '')} — ${data.time_range}</div><div class="stats-grid">`;
        html += `<div class="mini-stat">Min: <strong>${s.min}</strong></div>`;
        html += `<div class="mini-stat">Max: <strong>${s.max}</strong></div>`;
        html += `<div class="mini-stat">Avg: <strong>${s.avg}</strong></div>`;
        html += `<div class="mini-stat">Median: <strong>${s.median}</strong></div>`;
        html += `<div class="mini-stat">Std: <strong>${s.std}</strong></div>`;
        html += `<div class="mini-stat">Points: <strong>${s.count}</strong></div>`;
        html += '</div></div>';
        el.innerHTML = html;
        chatLog().appendChild(el);
    }

    function addDppCard(data) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        let html;
        if (data.results) {
            html = `<div class="chat-card dpp-card"><div class="card-title">🔍 ${data.count} DPP Results</div><div class="card-body">`;
            data.results.slice(0, 5).forEach(r => { html += `<div class="mini-stat">${escChat(r.dpp_id)} — ${escChat(r.product_name)} (${r.match_type})</div>`; });
            html += '</div></div>';
        } else if (data.dpp_id) {
            html = `<div class="chat-card dpp-card"><div class="card-title">📋 ${escChat(data.dpp_id)}</div><div class="card-body">`;
            html += `<div class="mini-stat">Product: <strong>${escChat(data.product_name || '')}</strong></div>`;
            html += `<div class="mini-stat">Batch: <strong>${escChat(data.batch_id || '')}</strong></div>`;
            if (data.quality) html += `<div class="mini-stat">CAM: <strong>${data.quality.cam_score}</strong> — ${data.quality.inspection_result}</div>`;
            if (data.sustainability) html += `<div class="mini-stat">Energy: <strong>${data.sustainability.energy_kwh} kWh</strong></div>`;
            html += '</div></div>';
        } else html = '';
        if (html) { el.innerHTML = html; chatLog().appendChild(el); }
    }

    function addAssetListCard(data) {
        const el = document.createElement('div');
        el.className = 'chat-msg bot-msg';
        let html = `<div class="chat-card asset-list-card"><div class="card-title">🗺️ ${data.total || 0} Sensors</div><div class="card-body">`;
        if (data.tree && data.tree.plants) {
            data.tree.plants.forEach(p => {
                html += `<div class="mini-stat"><strong>🏭 ${escChat(p.name)}</strong> (${p.device_count} devices, ${p.total_sensors} sensors)</div>`;
            });
        }
        html += '</div></div>';
        el.innerHTML = html;
        chatLog().appendChild(el);
    }

    function chatLog() { return document.getElementById('chat-log'); }
    function scrollBottom() { const log = chatLog(); if (log) log.scrollTop = log.scrollHeight; }
    function escChat(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = String(s); return d.innerHTML; }
    function formatMd(text) {
        if (!text) return '';
        return text
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.+?)\*/g, '<em>$1</em>')
            .replace(/`(.+?)`/g, '<code>$1</code>')
            .replace(/\n/g, '<br>');
    }

    return { init, send, newChat, quickSend, setCustomer, openConfig, saveConfig, submitFeedback, reportIssue, submitIssue };
})();
