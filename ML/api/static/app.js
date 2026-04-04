const API_BASE = '/';
const POLL_INTERVAL_MS = 2000;
const ESCALATION_SECONDS = 30;
const AUDIO_COOLDOWN_MS = 10000;
const AUDIO_ESCALATION_REPEAT_MS = 30000;
const ALERT_STATES = ['DETECTED', 'DISPATCHED', 'IN_PROGRESS', 'RESOLVED'];

const state = {
    route: 'operator',
    alerts: [],
    selectedAlertId: null,
    lifecycle: {},
    lifecycleTimes: {},
    liveRecord: null,
    health: null,
    riskSummary: null,
    trendHistory: [],
    audio: {
        enabled: true,
        volume: 0.6,
        isSilenced: false,
        lastEscalationByAlert: {},
        lastToneAt: 0,
        lastSpeechAt: 0,
        lastSeverity: 'INFO',
        degradedAnnounced: false,
    },
    seenAlerts: new Set(),
    network: {
        nodes: [
            { id: 'TANK', x: 0.5, y: 0.15, label: 'Main Tank', type: 'source' },
            { id: 'J1', x: 0.5, y: 0.4, label: 'Central Hub', type: 'hub' },
            { id: 'J2', x: 0.3, y: 0.55, label: 'West Branch', type: 'hub' },
            { id: 'J3', x: 0.7, y: 0.55, label: 'East Branch', type: 'hub' },
            { id: 'ZONE-1', x: 0.2, y: 0.7, label: 'Zone 1', type: 'zone' },
            { id: 'ZONE-2', x: 0.4, y: 0.75, label: 'Zone 2', type: 'zone' },
            { id: 'ZONE-3', x: 0.6, y: 0.75, label: 'Zone 3', type: 'zone' },
            { id: 'ZONE-4', x: 0.8, y: 0.7, label: 'Zone 4', type: 'zone' },
            { id: 'ZONE-5', x: 0.35, y: 0.3, label: 'Zone 5', type: 'zone' },
            { id: 'ZONE-6', x: 0.65, y: 0.3, label: 'Zone 6', type: 'zone' },
        ],
        links: [
            ['TANK', 'J1'], ['J1', 'J2'], ['J1', 'J3'],
            ['J1', 'ZONE-5'], ['J1', 'ZONE-6'],
            ['J2', 'ZONE-1'], ['J2', 'ZONE-2'],
            ['J3', 'ZONE-3'], ['J3', 'ZONE-4']
        ]
    }
};

const el = {
    routeButtons: Array.from(document.querySelectorAll('.route-btn')),
    views: {
        operator: document.getElementById('view-operator'),
        field: document.getElementById('view-field'),
        supervisor: document.getElementById('view-supervisor'),
    },
    metricAlerts: document.getElementById('metric-alerts'),
    metricWaterLoss: document.getElementById('metric-water-loss'),
    metricFinancialLoss: document.getElementById('metric-financial-loss'),
    metricClock: document.getElementById('metric-clock'),
    globalStatus: document.getElementById('global-status-pill'),
    alertList: document.getElementById('alert-list'),
    mapStateChip: document.getElementById('map-state-chip'),
    operatorDetail: document.getElementById('operator-detail'),
    flowTrack: document.getElementById('flow-track'),
    healthList: document.getElementById('health-list'),
    mapCanvas: document.getElementById('map-canvas'),
    triggerButtons: Array.from(document.querySelectorAll('[data-trigger]')),
    btnDispatch: document.getElementById('btn-dispatch'),
    btnProgress: document.getElementById('btn-progress'),
    btnResolve: document.getElementById('btn-resolve'),
    audioEnabled: document.getElementById('audio-enabled'),
    audioVolume: document.getElementById('audio-volume'),
    audioTest: document.getElementById('audio-test'),
    audioSilence: document.getElementById('audio-silence'),
    audioLog: document.getElementById('audio-log'),
    audioWaveform: document.getElementById('audio-waveform'),
    fieldCard: document.getElementById('field-card'),
    fieldOpenMaps: document.getElementById('field-open-maps'),
    fieldMarkResolved: document.getElementById('field-mark-resolved'),
    kpiWater: document.getElementById('kpi-water-saved'),
    kpiCost: document.getElementById('kpi-cost-saved'),
    kpiResponse: document.getElementById('kpi-response-time'),
    trendLeaks: document.getElementById('trend-leaks'),
    trendZones: document.getElementById('trend-zones'),
    btnPublicReport: document.getElementById('btn-public-report'),
    publicReportModal: document.getElementById('public-report-modal'),
    closePublicModal: document.getElementById('close-public-modal'),
    submitPublicReport: document.getElementById('submit-public-report'),
    prZone: document.getElementById('pr-zone'),
    prIssue: document.getElementById('pr-issue'),
    prDesc: document.getElementById('pr-desc'),
    pressureChartCtx: document.getElementById('pressure-chart'),
    flowChartCtx: document.getElementById('flow-chart'),
};

const charts = {
    pressure: null,
    flow: null
};

function initCharts() {
    if (!window.Chart) return;
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 0 },
        plugins: { legend: { display: false } },
        scales: {
            x: { display: false },
            y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#8ea8c5' } }
        }
    };
    
    if (el.pressureChartCtx) {
        charts.pressure = new Chart(el.pressureChartCtx, {
            type: 'line',
            data: { labels: [], datasets: [{ data: [], borderColor: '#53ebff', tension: 0.4, borderWidth: 2 }] },
            options: commonOptions
        });
    }
    if (el.flowChartCtx) {
        charts.flow = new Chart(el.flowChartCtx, {
            type: 'line',
            data: { labels: [], datasets: [{ data: [], borderColor: '#62ffc7', tension: 0.4, borderWidth: 2 }] },
            options: commonOptions
        });
    }
}

class AudioController {
    constructor() {
        this.ctx = window.AudioContext ? new AudioContext() : null;
        this.synth = window.speechSynthesis;
    }

    beep(level = 'normal', gainScale = 1.0) {
        if (!state.audio.enabled || !this.ctx) return;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.connect(gain);
        gain.connect(this.ctx.destination);

        if (level === 'critical') {
            osc.type = 'square';
            osc.frequency.setValueAtTime(620, this.ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(980, this.ctx.currentTime + 0.4);
        } else if (level === 'warning') {
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(420, this.ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(600, this.ctx.currentTime + 0.35);
        } else {
            osc.type = 'sine';
            osc.frequency.setValueAtTime(320, this.ctx.currentTime);
        }

        gain.gain.setValueAtTime(state.audio.volume * 0.16 * gainScale, this.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.55);
        osc.start();
        osc.stop(this.ctx.currentTime + 0.56);
    }

    speak(text, gainScale = 1.0) {
        if (!state.audio.enabled || !this.synth) return;
        const utter = new SpeechSynthesisUtterance(text);
        utter.volume = Math.min(1, state.audio.volume * gainScale);
        utter.rate = 0.92;
        utter.pitch = 0.85;
        this.synth.speak(utter);
    }

    shouldBypassCooldown(severity) {
        const normalized = String(severity || 'INFO').toUpperCase();
        return normalized === 'CRITICAL' || normalized === 'EMERGENCY';
    }

    canPlay(severity, channel) {
        const now = Date.now();
        const bypass = this.shouldBypassCooldown(severity);
        if (bypass) return true;

        if (channel === 'tone') {
            return now - state.audio.lastToneAt >= AUDIO_COOLDOWN_MS;
        }
        return now - state.audio.lastSpeechAt >= AUDIO_COOLDOWN_MS;
    }

    notify({ severity = 'WARNING', tone = 'warning', speech = '', gainScale = 1.0, force = false }) {
        const normalized = String(severity).toUpperCase();
        if (!state.audio.enabled) return;
        if (state.audio.isSilenced && !force && !/CRITICAL|EMERGENCY/.test(normalized)) return;

        // Auto-resume AudioContext on first notification if user has interacted, 
        // to bypass autoplay restrictions.
        if (this.ctx && this.ctx.state === 'suspended') {
            this.ctx.resume().catch(console.warn);
        }

        const allowTone = force || this.canPlay(normalized, 'tone');
        const allowSpeech = speech && (force || this.canPlay(normalized, 'speech'));

        if (allowTone) {
            this.beep(tone, gainScale);
            state.audio.lastToneAt = Date.now();
        }
        if (allowSpeech) {
            this.speak(speech, gainScale);
            state.audio.lastSpeechAt = Date.now();
            this.log(`[Voice] ${speech}`);
            this.animateWaveform();
        }

        state.audio.lastSeverity = normalized;
    }

    silence() {
        state.audio.isSilenced = true;
        this.log("[Audio] System Silenced. Visual alerts remain active.");
        if (el.audioSilence) el.audioSilence.textContent = "🔇 Silenced";
    }

    resetSilence() {
        state.audio.isSilenced = false;
        if (el.audioSilence) el.audioSilence.textContent = "🔕 Silence Alarm";
    }

    log(msg) {
        if (!el.audioLog) return;
        const time = new Date().toLocaleTimeString('en-GB', { hour12: false });
        const entry = document.createElement('div');
        entry.className = 'audio-log-entry';
        entry.textContent = `[${time}] ${msg}`;
        el.audioLog.prepend(entry);
    }

    animateWaveform() {
        if (!el.audioWaveform) return;
        el.audioWaveform.classList.add('active');
        setTimeout(() => el.audioWaveform.classList.remove('active'), 2500);
    }
}

const audio = new AudioController();

// Global document click listener to reliably unlock audio context
document.body.addEventListener('click', () => {
    if (audio.ctx && audio.ctx.state === 'suspended') {
        audio.ctx.resume();
    }
}, { once: true });


function normalizeConfidence(value) {
    if (typeof value !== 'number' || Number.isNaN(value)) return 0.82;
    return value > 1 ? value / 100 : value;
}

function normalizeAlerts(payload) {
    const rawAlerts = Array.isArray(payload) ? payload : payload?.alerts || [];
    return rawAlerts.map((a, idx) => {
        const id = a.id || a.alert_id || `sim-${idx}`;
        const type = (a.type || a.classification || 'LEAK').toUpperCase();
        const severity = (a.severity || 'HIGH').toUpperCase();
        const confidence = normalizeConfidence(a.confidence);
        const ts = a.timestamp || new Date().toISOString();
        const loss = Number(a.lossLph || a.loss_lph || a.loss || 0);
        const zone = a.zone || a.pipe_id || 'ZONE-3';
        return {
            id,
            type,
            severity,
            confidence,
            timestamp: ts,
            lifecycle_state: a.lifecycle_state || 'DETECTED',
            message: a.message || `${type} anomaly detected`,
            zone,
            lossLph: Math.max(0, Math.round(loss)),
            // New Predictive Fields
            healthScore: a.health_score || 100,
            failureProb: a.failure_probability || 0,
            riskLevel: a.risk_level || 'LOW',
            eta: a.estimated_failure_time || 'Stable',
            reasons: a.risk_reasons || a.reasons || [],
            lat: a.lat || 23.2599,
            lon: a.lon || 77.4126,
        };
    });
}

function getAlertState(alertId) {
    return state.lifecycle[alertId] || 'DETECTED';
}

function setAlertState(alertId, nextState) {
    state.lifecycle[alertId] = nextState;
    state.lifecycleTimes[`${alertId}:${nextState}`] = Date.now();
}

function secondsSince(tsIso) {
    return Math.floor((Date.now() - new Date(tsIso).getTime()) / 1000);
}

function updateClock() {
    el.metricClock.textContent = new Date().toLocaleTimeString('en-GB', { hour12: false });
}

function setRoute(route) {
    state.route = route;
    Object.entries(el.views).forEach(([key, node]) => {
        node.classList.toggle('active', key === route);
    });
    el.routeButtons.forEach((btn) => {
        btn.classList.toggle('active', btn.dataset.route === route);
    });
}

function severityTagClass(sev) {
    const s = sev.toLowerCase();
    if (s.includes('critical') || s.includes('high')) return 'high';
    if (s.includes('warn') || s.includes('medium')) return 'medium';
    return 'low';
}

function renderTopMetrics() {
    const activeAlerts = state.alerts.filter((a) => getAlertState(a.id) !== 'RESOLVED');
    const totalLossLph = activeAlerts.reduce((sum, a) => sum + a.lossLph, 0);
    const totalLossRupees = Math.round(totalLossLph * 0.2); // Assuming conversion rate

    el.metricAlerts.textContent = String(activeAlerts.length);
    el.metricWaterLoss.textContent = `${totalLossLph} L/hr`;
    el.metricFinancialLoss.textContent = `₹${totalLossRupees}/hr`;

    const degraded = state.health?.system_status === 'DEGRADED';
    el.globalStatus.textContent = degraded ? `System Degraded: ${state.health.reason || 'Dependency issue'}` : 'System Operational';
    el.globalStatus.style.color = degraded ? 'var(--amber)' : 'var(--teal)';

    if (degraded && !state.audio.degradedAnnounced) {
        audio.notify({
            severity: 'WARNING',
            tone: 'warning',
            speech: `System degraded. ${state.health.reason || 'A dependency is unavailable.'}`,
            gainScale: 1.0,
        });
        state.audio.degradedAnnounced = true;
    }
    if (!degraded) {
        state.audio.degradedAnnounced = false;
    }
}

function renderAlertList() {
    if (!state.alerts.length) {
        el.alertList.innerHTML = '<div class="chip">No active anomaly. System stable.</div>';
        return;
    }

    el.alertList.innerHTML = state.alerts
        .map((a) => {
            const stateLabel = getAlertState(a.id);
            const isHighAlert = /CRITICAL|HIGH/.test(a.severity);
            const lossInRupees = Math.round(a.lossLph * 0.25);

            return `
                <article class="alert-card ${a.type.toLowerCase()} ${state.selectedAlertId === a.id ? 'selected' : ''} ${isHighAlert ? 'high-alert' : ''}" data-alert-id="${a.id}">
                    <div class="title-row">${isHighAlert ? '🔴 HIGH ALERT' : a.message}</div>
                    <div class="zone-row">${a.zone} - ${isHighAlert ? 'Critical Breach' : a.type}</div>
                    ${isHighAlert ? `
                    <div class="details-row">
                        <span>PR ↓ 42%</span> | <span>FL ↑ 68%</span>
                    </div>
                    <div class="loss-row">Est. ₹${lossInRupees.toLocaleString()}/hr loss</div>
                    ` : `
                    <div class="scan-row">${a.zone} | ${a.type} | ${a.severity} | ₹${lossInRupees}/hr</div>
                    `}
                    <div class="alert-actions">
                        <button class="btn-alert-action" onclick="event.stopPropagation(); updateLifecycle('DISPATCHED', '${a.id}')">Dispatch</button>
                        <button class="btn-alert-action">Details</button>
                    </div>
                    <span class="tag ${severityTagClass(a.severity)}">${stateLabel}</span>
                </article>
            `;
        })
        .join('');

    Array.from(el.alertList.querySelectorAll('.alert-card')).forEach((card) => {
        card.addEventListener('click', () => {
            state.selectedAlertId = card.dataset.alertId;
            renderOperator();
        });
    });
}

function renderFlowTrack(alert) {
    const flow = state.liveRecord?.flow || 0;
    const maxFlow = 100; // Expected max flow reference
    const pct = Math.min(100, Math.max(0, (flow / maxFlow) * 100));
    
    // Dynamic real-time flow bar tracker
    const bars = Array.from({length: 20}).map((_, i) => {
        const threshold = (i + 1) * 5;
        const isActive = pct >= threshold;
        const color = flow > 80 ? 'var(--amber)' : flow > 50 ? 'var(--teal)' : 'rgba(255, 255, 255, 0.4)';
        return `<div style="flex: 1; height: 100%; margin: 0 2px; background: ${isActive ? color : 'rgba(255,255,255,0.05)'}; transition: all 0.2s ease; border-radius: 2px;"></div>`;
    }).join('');

    el.flowTrack.innerHTML = `
        <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-family: 'IBM Plex Mono', monospace;">
            <span style="color: #aaa; text-transform: uppercase;">Live System Flow</span>
            <strong style="color: var(--teal); text-shadow: 0 0 5px var(--teal);">${Number(flow).toFixed(2)} L/s</strong>
        </div>
        <div style="display: flex; height: 25px; width: 100%;">
            ${bars}
        </div>
        <div style="display: flex; justify-content: space-between; margin-top: 5px; font-size: 10px; opacity: 0.5;">
            <span>0</span><span>CRITICAL PEAK</span>
        </div>
    `;
}

function renderHealth() {
    const health = state.health || { feeds: {} };
    const feeds = health.feeds || {};
    const rows = [
        ['SCADA Feed', feeds.scada || 'UNKNOWN'],
        ['Weather Feed', feeds.weather || 'UNKNOWN'],
        ['Satellite Proxy', feeds.satellite_proxy || 'UNKNOWN'],
        ['Simulator State', health.simulator_state || 'UNKNOWN'],
    ];

    el.healthList.innerHTML = rows
        .map(([name, value]) => {
            const cls = /ACTIVE|OPERATIONAL|SIMULATED|NORMAL/i.test(value)
                ? 'status-good'
                : /DEGRADED|WARN/i.test(value)
                    ? 'status-warn'
                    : 'status-bad';
            return `<div class="health-item"><span>${name}</span><span class="${cls}">${value}</span></div>`;
        })
        .join('');
}

function renderOperatorDetail(alert) {
    if (!alert) {
        el.operatorDetail.innerHTML = '<div class="chip">Select an alert to initiate AI diagnostic sequence.</div>';
        return;
    }

    const rec = state.liveRecord || {};
    const isLeak = alert.type === 'LEAK';
    const isContamination = alert.type === 'CONTAMINATION';
    const isTheft = alert.type === 'THEFT';
    
    // Detailed AI metrics matching prompt
    const prDrop = isLeak ? '38%' : isContamination ? 'Negative (-12 PSI)' : isTheft ? '15%' : '12%';
    const flSpike = isLeak ? '55%' : isContamination ? '0% (Stable)' : isTheft ? '20%' : '5%';
    const moisture = isLeak ? 'HIGH (92%)' : isContamination ? 'NORMAL (18%)' : isTheft ? 'DRY (5%)' : 'NORMAL (18%)';
    const rainfall = 'NO RAINFALL';
    const phLevel = isContamination ? 'ANOMALY (pH 5.2)' : 'NORMAL (pH 7.1)';

    const currentStatus = getAlertState(alert.id);
    const currentIndex = ALERT_STATES.indexOf(currentStatus);
    const lifecycleHtml = ALERT_STATES
        .map((step, idx) => {
            const isActive = idx <= currentIndex;
            const isCurrent = idx === currentIndex;
            return `<div class="flow-step ${isActive ? 'active' : ''} ${isCurrent ? 'glowing' : ''}">${step}</div>`;
        })
        .join('');
        
    let conclusionText = 'Unconfirmed Anomaly';
    let conclusionColor = 'var(--text)';
    let analysisString = '';
    
    if (isLeak) {
        conclusionText = 'Leak Detected';
        conclusionColor = 'var(--red)';
        analysisString = `Pressure dropped ${prDrop}, flow increased ${flSpike}, soil moisture high, no rainfall detected.`;
    } else if (isContamination) {
        conclusionText = 'Possible sewage ingress';
        conclusionColor = 'var(--blue)';
        analysisString = `Negative pressure detected with stable flow and pH anomaly. High risk of contamination.`;
    } else if (isTheft) {
        conclusionText = 'Unauthorized Tap / Theft';
        conclusionColor = 'var(--amber)';
        analysisString = `Pressure dropped ${prDrop}, but soil remains completely dry. Suspected diversion.`;
    }

    // Predictive Health Logic
    const health = alert.healthScore || 100;
    const failureProb = alert.failureProb || 0;
    const healthColor = health > 80 ? 'var(--mint)' : health > 50 ? 'var(--amber)' : 'var(--red)';
    const reasonsHtml = (alert.reasons || [])
        .map(r => `<div style="margin-bottom: 4px; font-size: 0.8rem; opacity: 0.8;">• ${r}</div>`)
        .join('');

    el.operatorDetail.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
            <div>
                <h3 style="margin:0; font-size: 1.2rem; color: var(--cyan);">${alert.type} :: ${alert.zone}</h3>
                <span class="chip">Detected: ${new Date(alert.timestamp).toLocaleTimeString()}</span>
            </div>
            <div class="tag ${severityTagClass(alert.severity)}" style="font-size: 0.8rem; padding: 4px 12px;">${alert.severity} PRIORITY</div>
        </div>

        <!-- PIPE HEALTH PANEL (PREDICTIVE LAYER) -->
        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 15px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                <span style="font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 1px;">Pipe Health Index</span>
                <span style="font-weight: bold; color: ${healthColor};">${health}% Health</span>
            </div>
            <div style="height: 8px; background: rgba(0,0,0,0.3); border-radius: 4px; overflow: hidden; margin-bottom: 15px;">
                <div style="height: 100%; width: ${health}%; background: ${healthColor}; box-shadow: 0 0 10px ${healthColor}; transition: width 1s ease;"></div>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 4px; border-left: 3px solid ${healthColor};">
                    <div style="font-size: 0.7rem; color: var(--muted); text-transform: uppercase;">Failure Risk</div>
                    <div style="font-size: 1.1rem; font-weight: bold; color: ${healthColor};">${alert.riskLevel}</div>
                </div>
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 4px; border-left: 3px solid var(--cyan);">
                    <div style="font-size: 0.7rem; color: var(--muted); text-transform: uppercase;">Est. Failure</div>
                    <div style="font-size: 1.1rem; font-weight: bold; color: var(--cyan);">${alert.eta}</div>
                </div>
            </div>
        </div>
        
        <div class="flow-steps" style="margin-bottom: 20px; display: flex; flex-wrap: wrap;">
            ${lifecycleHtml}
        </div>

        <div class="detail-grid">
            <div class="detail-metric">Pressure Drop<strong>${prDrop}</strong></div>
            <div class="detail-metric">Flow Spike<strong>${flSpike}</strong></div>
            <div class="detail-metric">Soil Moisture<strong>${moisture}</strong></div>
            <div class="detail-metric">AI Confidence<strong>${Math.round(alert.confidence * 100)}%</strong></div>
        </div>
        
        <div class="ai-box" style="margin-top: 15px; padding: 15px; background: rgba(0, 255, 150, 0.05); border: 1px solid rgba(0, 255, 150, 0.2); border-left: 4px solid var(--mint); border-radius: 4px;">
            <h4 style="margin: 0 0 10px 0; color: var(--mint); display: flex; align-items: center; gap: 8px; font-size: 0.9rem; text-transform: uppercase;">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a2 2 0 0 1 2 2v2.1c3.48.56 6.17 3.32 6.84 6.84L21 13v2a2 2 0 0 1-2 2h-1v2a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-2H5a2 2 0 0 1-2-2v-2l.16-.06A7.05 7.05 0 0 1 10 6.1V4a2 2 0 0 1 2-2z"></path></svg>
                AI DIAGNOSTIC & EXPLAINABILITY
            </h4>
            <div style="margin-top: 10px; font-size: 0.85rem; color: #bed6f7;">
                <div style="margin-bottom: 12px; font-weight: bold; color: var(--text);">Risk Indicators:</div>
                <div style="margin-bottom: 15px; border-left: 2px solid rgba(255,255,255,0.1); padding-left: 10px;">
                    ${reasonsHtml || '<div style="opacity: 0.5;">No specific risk factors flagged.</div>'}
                </div>
                <p><strong>Status:</strong> <span style="color: ${conclusionColor}; font-weight: bold;">${conclusionText}</span></p>
                
                ${isContamination ? `<button class="btn info" style="width: 100%; margin-top: 15px; background: rgba(90, 168, 255, 0.2); border-color: var(--blue);" onclick="updateLifecycle('ISOLATED')">Isolate Supply Valve</button>` : ''}
            </div>
        </div>
    `;
}

function renderOperator() {
    renderAlertList();
    const selected = state.alerts.find((a) => a.id === state.selectedAlertId) || state.alerts[0] || null;
    if (selected && !state.selectedAlertId) state.selectedAlertId = selected.id;
    renderOperatorDetail(selected);
    renderFlowTrack(selected);
    renderHealth();

    const mapLabel = selected
        ? `${selected.zone} | ${selected.type} | ${getAlertState(selected.id)}`
        : 'No Active Incident';
    el.mapStateChip.textContent = mapLabel;
}

function renderField() {
    const active = state.alerts.find((a) => getAlertState(a.id) !== 'RESOLVED') || null;
    if (!active) {
        el.fieldCard.innerHTML = `
            <div style="text-align: center; padding: 40px; color: var(--muted);">
                <div style="font-size: 3rem; margin-bottom: 20px; opacity: 0.3;">📡</div>
                <h3 style="margin-bottom: 10px;">Standby Mode</h3>
                <p>No active field deployments assigned to your unit.</p>
            </div>
        `;
        return;
    }

    const currentStatus = getAlertState(active.id);
    const steps = ['DISPATCHED', 'IN_PROGRESS', 'RESOLVED'];
    const currentIdx = steps.indexOf(currentStatus);

    el.fieldCard.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px;">
            <div>
                <span style="color: var(--muted); font-size: 0.8rem; text-transform: uppercase;">Active Mission</span>
                <h3 style="margin: 4px 0; font-size: 1.8rem; color: var(--cyan);">${active.zone}</h3>
            </div>
            <div class="tag high" style="padding: 6px 16px; font-size: 1rem;">${active.type}</div>
        </div>

        <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 20px; margin-bottom: 24px;">
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                <div>
                    <label style="display: block; color: var(--muted); font-size: 0.7rem; text-transform: uppercase; margin-bottom: 4px;">Assigned By</label>
                    <div style="font-family: var(--font-mono);">CENTRAL-HUB-01</div>
                </div>
                <div>
                    <label style="display: block; color: var(--muted); font-size: 0.7rem; text-transform: uppercase; margin-bottom: 4px;">Confidence</label>
                    <div style="font-family: var(--font-mono); color: var(--mint);">${Math.round(active.confidence * 100)}% Verified</div>
                </div>
                <div style="grid-column: span 2;">
                    <label style="display: block; color: var(--muted); font-size: 0.7rem; text-transform: uppercase; margin-bottom: 4px;">Location Ref</label>
                    <div style="font-family: var(--font-mono); font-size: 0.9rem;">GPS: ${active.lat.toFixed(4)}, ${active.lon.toFixed(4)}</div>
                </div>
            </div>
        </div>

        <div style="margin-bottom: 24px;">
            <label style="display: block; color: var(--muted); font-size: 0.7rem; text-transform: uppercase; margin-bottom: 12px;">Deployment Progress</label>
            <div style="display: flex; gap: 8px;">
                ${steps.map((s, i) => `
                    <div style="flex: 1; height: 10px; border-radius: 5px; background: ${i <= currentIdx ? (s === 'RESOLVED' ? 'var(--ok)' : 'var(--cyan)') : 'rgba(255,255,255,0.05)'}; box-shadow: ${i === currentIdx ? '0 0 10px var(--cyan)' : 'none'}; transition: all 0.4s ease;"></div>
                `).join('')}
            </div>
            <div style="display: flex; justify-content: space-between; margin-top: 8px; font-size: 0.7rem; color: var(--muted);">
                <span>DISPATCHED</span>
                <span>RESOLVED</span>
            </div>
        </div>
    `;
}

function renderBars(container, entries) {
    const max = Math.max(1, ...entries.map((i) => i.value));
    container.innerHTML = entries
        .map((item) => `
            <div class="bar">
                <span>${item.label}</span>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.round((item.value / max) * 100)}%"></div></div>
                <strong>${item.value}</strong>
            </div>
        `)
        .join('');
}

function averageResponseMinutes() {
    const resolvedPairs = Object.keys(state.lifecycle)
        .filter((id) => state.lifecycle[id] === 'RESOLVED')
        .map((id) => {
            const start = state.lifecycleTimes[`${id}:DETECTED`];
            const done = state.lifecycleTimes[`${id}:RESOLVED`];
            if (!start || !done) return null;
            return (done - start) / 60000;
        })
        .filter((v) => typeof v === 'number');

    if (!resolvedPairs.length) return 0;
    return resolvedPairs.reduce((a, b) => a + b, 0) / resolvedPairs.length;
}

function renderSupervisor() {
    const totalLoss = state.alerts.reduce((sum, a) => sum + a.lossLph, 0);
    const waterSaved = Math.max(0, Math.round(totalLoss * 24 * 0.6));
    const costSaved = waterSaved * 0.8;
    const response = averageResponseMinutes();

    el.kpiWater.textContent = `${waterSaved} L/day`;
    el.kpiCost.textContent = `Rs ${costSaved.toFixed(0)} /day`;
    el.kpiResponse.textContent = `${response.toFixed(1)} min`;

    const leakTrend = state.trendHistory.slice(-8).map((x, i) => ({ label: `T-${8 - i}`, value: x.activeAlerts }));
    renderBars(el.trendLeaks, leakTrend.length ? leakTrend : [{ label: 'T-1', value: 0 }]);

    const zoneCounts = {};
    state.alerts.forEach((a) => {
        zoneCounts[a.zone] = (zoneCounts[a.zone] || 0) + 1;
    });
    const zoneEntries = Object.entries(zoneCounts).map(([label, value]) => ({ label, value }));
    renderBars(el.trendZones, zoneEntries.length ? zoneEntries : [{ label: 'ZONE-3', value: 0 }]);
}

function renderAll() {
    renderTopMetrics();
    renderOperator();
    renderField();
    renderSupervisor();
}

function drawMap() {
    const canvas = el.mapCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 1. Draw Grid
    ctx.strokeStyle = 'rgba(104, 166, 255, 0.12)';
    ctx.lineWidth = 1;
    for (let x = 0; x < canvas.width; x += 40) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
    }
    for (let y = 0; y < canvas.height; y += 40) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
    }

    const margin = 60;
    const w = canvas.width - margin * 2;
    const h = canvas.height - margin * 2;

    const getNodePos = (node) => ({
        x: margin + node.x * w,
        y: margin + node.y * h
    });

    // 2. Draw Links
    ctx.strokeStyle = 'rgba(83, 235, 255, 0.3)';
    ctx.lineWidth = 3;
    ctx.setLineDash([5, 5]);
    state.network.links.forEach(([fromId, toId]) => {
        const from = state.network.nodes.find(n => n.id === fromId);
        const to = state.network.nodes.find(n => n.id === toId);
        if (from && to) {
            const p1 = getNodePos(from);
            const p2 = getNodePos(to);
            ctx.beginPath();
            ctx.moveTo(p1.x, p1.y);
            ctx.lineTo(p2.x, p2.y);
            ctx.stroke();
        }
    });
    ctx.setLineDash([]);

    // 3. Draw Nodes
    state.network.nodes.forEach(node => {
        const pos = getNodePos(node);
        const isSelected = state.selectedAlertId && state.alerts.find(a => a.id === state.selectedAlertId)?.zone === node.id;
        
        ctx.fillStyle = node.type === 'source' ? 'var(--blue)' : node.type === 'hub' ? 'var(--cyan)' : 'var(--mint)';
        ctx.shadowBlur = isSelected ? 20 : 0;
        ctx.shadowColor = ctx.fillStyle;

        ctx.beginPath();
        if (node.type === 'source') {
            ctx.rect(pos.x - 10, pos.y - 10, 20, 20);
        } else {
            ctx.arc(pos.x, pos.y, 6, 0, Math.PI * 2);
        }
        ctx.fill();
        ctx.shadowBlur = 0;

        ctx.fillStyle = 'rgba(255,255,255,0.7)';
        ctx.font = '10px var(--font-mono)';
        ctx.textAlign = 'center';
        ctx.fillText(node.label, pos.x, pos.y + 20);
    });

    // 4. Draw Alert Pulses
    state.alerts.forEach((alert) => {
        if (getAlertState(alert.id) === 'RESOLVED') return;
        const node = state.network.nodes.find(n => n.id === alert.zone || n.id === 'ZONE-3'); // Fallback to ZONE-3 for demo
        if (!node) return;
        
        const pos = getNodePos(node);
        const isContamination = alert.type === 'CONTAMINATION';
        const isTheft = alert.type === 'THEFT';
        const pulse = isContamination ? 20 + Math.sin(Date.now() / 120) * 12 : 12 + Math.sin(Date.now() / 150) * 8;
        
        let colorLight, colorDark;
        if (isContamination) {
            colorLight = 'rgba(90, 168, 255, 0.4)';
            colorDark = '#5aa8ff';
        } else if (isTheft) {
            colorLight = 'rgba(255, 192, 86, 0.4)';
            colorDark = '#ffc056';
        } else {
            colorLight = 'rgba(255, 82, 104, 0.4)';
            colorDark = '#ff5268';
        }

        ctx.fillStyle = colorLight;
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, pulse, 0, Math.PI * 2);
        ctx.fill();

        // Inner core
        ctx.fillStyle = colorDark;
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, isContamination ? 8 : 5, 0, Math.PI * 2);
        ctx.fill();
    });

    requestAnimationFrame(drawMap);
}

async function safeFetch(url, options) {
    const res = await fetch(url, options);
    if (!res.ok) throw new Error(`Request failed: ${url}`);
    return res.json();
}

async function pollBackend() {
    try {
        const [alertsPayload, dataPayload, healthPayload, riskPayload] = await Promise.all([
            safeFetch(`${API_BASE}alerts`),
            safeFetch(`${API_BASE}data`),
            safeFetch(`${API_BASE}system-health`),
            safeFetch(`${API_BASE}engine/risk-summary`),
        ]);

        const normalized = normalizeAlerts(alertsPayload);
        state.liveRecord = dataPayload?.record || null;
        state.health = healthPayload || null;
        state.riskSummary = riskPayload || null;

        // 1. Connect simulator -> alerts panel (REAL TIME)
        // If simulator state is reporting an issue, create a real-time sim alert
        if (state.health?.simulator_state && !['NORMAL', 'UNKNOWN'].includes(state.health.simulator_state)) {
            const hasSim = normalized.find(a => a.id === `sim-${state.health.simulator_state}`);
            if (!hasSim) {
                normalized.unshift({
                    id: `sim-${state.health.simulator_state}`,
                    type: state.health.simulator_state,
                    severity: 'CRITICAL',
                    confidence: 0.98,
                    timestamp: new Date().toISOString(),
                    lifecycle_state: 'DETECTED',
                    message: `Simulator Event Active: ${state.health.simulator_state}`,
                    zone: 'ZONE-SIM-LIVE',
                    lossLph: 2400,
                    reasons: [
                        "Real-time simulator flag detected anomalous state.",
                        `Flow tracking identified significant deviation.`,
                        "Direct injection verification confirmed."
                    ],
                    lat: 23.26,
                    lon: 77.41
                });
            }
        }

        normalized.forEach((a) => {
            const backendState = a.lifecycle_state || 'DETECTED';
            state.lifecycle[a.id] = backendState;
            state.lifecycleTimes[`${a.id}:DETECTED`] = state.lifecycleTimes[`${a.id}:DETECTED`] || new Date(a.timestamp).getTime();
            if (!state.seenAlerts.has(a.id)) {
                const tone = /CRITICAL|HIGH/.test(a.severity) ? 'critical' : 'warning';
                audio.notify({
                    severity: a.severity,
                    tone,
                    speech: `${a.type} detected in ${a.zone}. Immediate attention required.`,
                    gainScale: /CRITICAL|HIGH/.test(a.severity) ? 1.2 : 1.0,
                });
                state.seenAlerts.add(a.id);
            }
        });

        state.alerts = normalized;
        if (!state.selectedAlertId && state.alerts[0]) state.selectedAlertId = state.alerts[0].id;

        const activeCount = state.alerts.filter((a) => getAlertState(a.id) !== 'RESOLVED').length;
        state.trendHistory.push({ ts: Date.now(), activeAlerts: activeCount });
        handleEscalation();
        
        if (charts.pressure && state.liveRecord) {
            const arr = charts.pressure.data.datasets[0].data;
            arr.push(state.liveRecord.pressure || 60);
            if (arr.length > 30) arr.shift();
            charts.pressure.data.labels = arr.map((_, i) => i);
            charts.pressure.update('none');
        }
        if (charts.flow && state.liveRecord) {
            const arr = charts.flow.data.datasets[0].data;
            arr.push(state.liveRecord.flow || Math.random() * 20 + 80);
            if (arr.length > 30) arr.shift();
            charts.flow.data.labels = arr.map((_, i) => i);
            charts.flow.update('none');
        }
        
        renderAll();
    } catch (err) {
        state.health = {
            system_status: 'DEGRADED',
            reason: String(err),
            feeds: { scada: 'UNKNOWN', weather: 'UNKNOWN', satellite_proxy: 'UNKNOWN' },
        };
        renderAll();
    }
}

function handleEscalation() {
    state.alerts.forEach((alert) => {
        const status = getAlertState(alert.id);
        if (status === 'RESOLVED' || status === 'IN_PROGRESS') return;
        
        const age = secondsSince(alert.timestamp);
        const lastEsc = state.audio.lastEscalationByAlert[alert.id] || 0;
        const now = Date.now();
        
        // 30-second repeat logic for high-priority alerts
        const isHigh = /CRITICAL|HIGH/.test(alert.severity);
        const repeatTime = isHigh ? 30000 : 60000;

        if (age >= 30 && (now - lastEsc > repeatTime)) {
            audio.notify({
                severity: alert.severity,
                tone: isHigh ? 'critical' : 'warning',
                speech: `REPEATING ALERT: ${alert.type} in ${alert.zone} is still UNRESOLVED. Immediate action required.`,
                gainScale: isHigh ? 1.3 : 1.0,
                force: true, // Bypass silence if it's a repeat of a critical issue
            });
            state.audio.lastEscalationByAlert[alert.id] = now;
            audio.log(`[Escalation] Repeated alert for ${alert.zone}`);
        }
    });
}

async function postTrigger(eventType) {
    await safeFetch(`${API_BASE}trigger-event`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: eventType, duration_seconds: 120 }),
    });
}

async function updateLifecycle(nextState, alertId = null) {
    const targetId = alertId || state.selectedAlertId;
    const alert = state.alerts.find((a) => a.id === targetId);
    if (!alert) return;

    const resolution = nextState === 'RESOLVED' ? 'Resolved by operator workflow' : '';
    try {
        await safeFetch(`${API_BASE}alerts/${alert.id}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: nextState, resolution }),
        });
        setAlertState(alert.id, nextState);
        if (nextState === 'DISPATCHED') {
            audio.notify({
                severity: alert.severity,
                tone: 'warning',
                speech: `Team dispatched for ${alert.type} in ${alert.zone}.`,
            });
        }
        if (nextState === 'IN_PROGRESS') {
            audio.notify({
                severity: alert.severity,
                tone: 'normal',
                speech: `Field work in progress for ${alert.zone}.`,
            });
        }
        if (nextState === 'RESOLVED') {
            audio.notify({
                severity: 'INFO',
                tone: 'normal',
                speech: `Issue resolved in ${alert.zone}.`,
                force: true,
            });
        }
    } catch (_) {
        // Keep UI responsive if backend has no matching alert ID.
        setAlertState(alert.id, nextState);
    }

    renderAll();
}

function bindEvents() {
    el.routeButtons.forEach((btn) => {
        btn.addEventListener('click', () => setRoute(btn.dataset.route));
    });

    el.triggerButtons.forEach((btn) => {
        btn.addEventListener('click', async () => {
            await postTrigger(btn.dataset.trigger);
            await pollBackend();
        });
    });

    el.btnDispatch.addEventListener('click', () => updateLifecycle('DISPATCHED'));
    el.btnProgress.addEventListener('click', () => updateLifecycle('IN_PROGRESS'));
    el.btnResolve.addEventListener('click', () => updateLifecycle('RESOLVED'));

    el.audioEnabled.addEventListener('change', (e) => {
        state.audio.enabled = Boolean(e.target.checked);
        audio.log(`[System] Audio ${state.audio.enabled ? 'Enabled' : 'Disabled'}`);
    });
    el.audioVolume.addEventListener('input', (e) => {
        state.audio.volume = parseFloat(e.target.value);
    });
    el.audioSilence.addEventListener('click', () => {
        if (state.audio.isSilenced) audio.resetSilence();
        else audio.silence();
    });
    el.audioTest.addEventListener('click', () => {
        audio.notify({
            severity: 'INFO',
            tone: 'normal',
            speech: 'Audio channel active and calibrated.',
            force: true,
        });
    });

    el.fieldOpenMaps.addEventListener('click', () => {
        const active = state.alerts.find((a) => getAlertState(a.id) !== 'RESOLVED');
        if (!active) return;
        const url = `https://www.google.com/maps?q=${active.lat},${active.lon}`;
        window.open(url, '_blank');
    });
    el.fieldMarkResolved.addEventListener('click', () => updateLifecycle('RESOLVED'));
    
    // Modal events
    if (el.btnPublicReport) {
        el.btnPublicReport.addEventListener('click', () => el.publicReportModal.classList.add('active'));
    }
    if (el.closePublicModal) {
        el.closePublicModal.addEventListener('click', () => el.publicReportModal.classList.remove('active'));
    }
    if (el.submitPublicReport) {
        el.submitPublicReport.addEventListener('click', () => {
            el.publicReportModal.classList.remove('active');
            const zone = el.prZone.value;
            const type = el.prIssue.value;
            const desc = el.prDesc.value;
            
            audio.notify({
                severity: 'CRITICAL',
                tone: 'critical',
                speech: `Public report confirms ${type} risk in ${zone}. AI confidence upgraded.`,
                gainScale: 1.2,
                force: true
            });
            
            // Push dummy alert
            state.alerts.unshift({
                id: `public-${Date.now()}`,
                type: type,
                severity: type === 'CONTAMINATION' ? 'CRITICAL' : 'HIGH',
                confidence: 0.99,
                timestamp: new Date().toISOString(),
                lifecycle_state: 'DETECTED',
                message: `Citizen Verified: ${type}`,
                zone: zone,
                lossLph: type === 'THEFT' ? 500 : 2500,
                lat: 23.26,
                lon: 77.41
            });
            renderAll();
        });
    }

    // Map click for popup
    if (el.mapCanvas) {
        el.mapCanvas.addEventListener('click', (e) => {
            const rect = el.mapCanvas.getBoundingClientRect();
            const margin = 60;
            const w = el.mapCanvas.width - margin * 2;
            const h = el.mapCanvas.height - margin * 2;
            const clickX = e.clientX - rect.left;
            const clickY = e.clientY - rect.top;

            state.network.nodes.forEach(node => {
                const nx = margin + node.x * w;
                const ny = margin + node.y * h;
                const dist = Math.hypot(nx - clickX, ny - clickY);
                if (dist < 20) {
                    const foundAlert = state.alerts.find(a => a.zone === node.id && getAlertState(a.id) !== 'RESOLVED');
                    if (foundAlert) {
                        state.selectedAlertId = foundAlert.id;
                        renderOperatorDetail(foundAlert);
                        renderAlertList();
                    }
                }
            });
        });
    }
}

function init() {
    initCharts();
    bindEvents();
    setRoute('operator');
    updateClock();
    setInterval(updateClock, 1000);
    setInterval(pollBackend, POLL_INTERVAL_MS);
    pollBackend();
    drawMap();
}

init();
