/**
 * Strategy Builder Module
 * 
 * UI for building and running custom strategy backtests.
 * Includes presets and equity curve visualization.
 */

class StrategyBuilder {
    constructor() {
        this.indicators = null;
        this.symbols = null;
        this.selectedSymbol = 'EURUSD';
        this.selectedTimeframe = 'D1';
        this.selectedIndicators = {
            trigger: { name: 'RSI', params: [14] },
            confirmation: { name: 'CCI', params: [14] },
            baseline: { name: 'EMA', params: [200] },
            volume: { name: 'VolumeOscillator', params: [5, 10] },
            exit: { name: 'TRIX', params: [14] }
        };
        this.riskConfig = {
            atr_multiplier: 1.5,
            max_hold: 50,
            initial_balance: 10000,
            lot_size: 0.01,
            risk_pct: null
        };
        this.isLoading = false;
        this.lastResults = null;
        
        // Preset strategies from discovery results
        this.presets = [
            {
                name: "🏆 Best H1 (63.7% WR, 2.0 PF)",
                description: "Top performer from Spot FX Tier1 H1 discovery",
                config: {
                    trigger: { name: 'TRIX', params: [14] },
                    confirmation: { name: 'ADX', params: [14] },
                    baseline: { name: 'HullMA', params: [200] },
                    volume: { name: 'MFI', params: [14] },
                    exit: { name: 'TRIX', params: [14] }
                }
            },
            {
                name: "📈 RSI + CCI Classic",
                description: "Classic momentum combo with EMA baseline",
                config: {
                    trigger: { name: 'RSI', params: [14] },
                    confirmation: { name: 'CCI', params: [14] },
                    baseline: { name: 'EMA', params: [200] },
                    volume: { name: 'VolumeOscillator', params: [5, 10] },
                    exit: { name: 'TRIX', params: [14] }
                }
            },
            {
                name: "🔄 Stochastic Momentum",
                description: "Stoch trigger with Momentum confirmation",
                config: {
                    trigger: { name: 'Stochastic', params: [14] },
                    confirmation: { name: 'Momentum', params: [14] },
                    baseline: { name: 'EMA', params: [100] },
                    volume: { name: 'MFI', params: [14] },
                    exit: { name: 'RSI', params: [14] }
                }
            },
            {
                name: "📊 MACD Trend Follower",
                description: "MACD-based trend following with SMA baseline",
                config: {
                    trigger: { name: 'MACD', params: [12, 26, 9] },
                    confirmation: { name: 'TRIX', params: [14] },
                    baseline: { name: 'SMA', params: [200] },
                    volume: { name: 'VolumeOscillator', params: [5, 10] },
                    exit: { name: 'Momentum', params: [14] }
                }
            },
            {
                name: "⚡ Fast RSI Scalper",
                description: "Quick RSI signals for shorter timeframes",
                config: {
                    trigger: { name: 'RSI', params: [7] },
                    confirmation: { name: 'RSI', params: [14] },
                    baseline: { name: 'EMA', params: [50] },
                    volume: { name: 'VolumeOscillator', params: [3, 7] },
                    exit: { name: 'RSI', params: [7] }
                }
            }
        ];
    }

    async init() {
        console.log('Initializing Strategy Builder...');
        
        await Promise.all([
            this.loadIndicators(),
            this.loadSymbols()
        ]);
        
        this.render();
        this.bindEvents();
        
        console.log('Strategy Builder initialized');
    }

    async loadIndicators() {
        try {
            const response = await fetch('/api/strategy/indicators');
            if (!response.ok) throw new Error('Failed to load indicators');
            this.indicators = await response.json();
        } catch (error) {
            console.error('Error loading indicators:', error);
            this.showError('Failed to load indicators: ' + error.message);
        }
    }

    async loadSymbols() {
        try {
            const response = await fetch('/api/strategy/symbols');
            if (!response.ok) throw new Error('Failed to load symbols');
            const data = await response.json();
            this.symbols = data.symbols;
            this.categories = data.categories;
        } catch (error) {
            console.error('Error loading symbols:', error);
            this.showError('Failed to load symbols: ' + error.message);
        }
    }

    render() {
        const container = document.getElementById('strategy-builder-content');
        if (!container) return;

        container.innerHTML = `
            <div class="strategy-builder-grid">
                <!-- Preset Strategies -->
                <div class="config-section presets-section">
                    <h4>🎯 Quick Presets</h4>
                    <div class="presets-grid">
                        ${this.presets.map((p, i) => `
                            <button class="preset-btn" data-preset="${i}">
                                <span class="preset-name">${p.name}</span>
                                <span class="preset-desc">${p.description}</span>
                            </button>
                        `).join('')}
                    </div>
                </div>

                <!-- Symbol & Timeframe Selection -->
                <div class="config-section">
                    <h4>Market & Timeframe</h4>
                    <div class="config-row">
                        <div class="config-group">
                            <label for="sb-symbol">Symbol</label>
                            <select id="sb-symbol" class="form-control">
                                ${this.renderSymbolOptions()}
                            </select>
                        </div>
                        <div class="config-group">
                            <label for="sb-timeframe">Timeframe</label>
                            <select id="sb-timeframe" class="form-control">
                                <option value="M1">M1 (1 Min)</option>
                                <option value="M5">M5 (5 Min)</option>
                                <option value="M15">M15 (15 Min)</option>
                                <option value="M30">M30 (30 Min)</option>
                                <option value="H1">H1 (1 Hour)</option>
                                <option value="H4">H4 (4 Hour)</option>
                                <option value="D1" selected>D1 (Daily)</option>
                                <option value="W1">W1 (Weekly)</option>
                            </select>
                        </div>
                        <div class="config-group">
                            <label for="sb-bars">Bars</label>
                            <input type="number" id="sb-bars" class="form-control" value="500" min="100" max="1000">
                        </div>
                    </div>
                </div>

                <!-- Indicators Selection -->
                <div class="config-section">
                    <h4>NNFX Indicators</h4>
                    <div class="indicators-grid">
                        ${this.renderIndicatorSelector('trigger', 'C1 - Trigger', this.indicators?.trigger || [])}
                        ${this.renderIndicatorSelector('confirmation', 'C2 - Confirmation', this.indicators?.confirmation || [])}
                        ${this.renderIndicatorSelector('baseline', 'Baseline', this.indicators?.baseline || [])}
                        ${this.renderIndicatorSelector('volume', 'Volume', this.indicators?.volume || [])}
                        ${this.renderIndicatorSelector('exit', 'Exit (Optional)', this.indicators?.exit || [], true)}
                    </div>
                </div>

                <!-- Risk Management -->
                <div class="config-section">
                    <h4>Risk Management</h4>
                    <div class="config-row risk-config">
                        <div class="config-group">
                            <label for="sb-initial-balance">Initial Balance ($)</label>
                            <input type="number" id="sb-initial-balance" class="form-control" value="10000" step="1000">
                        </div>
                        <div class="config-group">
                            <label for="sb-lot-size">Lot Size</label>
                            <input type="number" id="sb-lot-size" class="form-control" value="0.1" step="0.01" min="0.01">
                        </div>
                        <div class="config-group">
                            <label for="sb-risk-pct">Risk % (optional)</label>
                            <input type="number" id="sb-risk-pct" class="form-control" placeholder="e.g., 2" step="0.1" min="0.1" max="10">
                        </div>
                        <div class="config-group">
                            <label for="sb-atr-mult">ATR Multiplier</label>
                            <input type="number" id="sb-atr-mult" class="form-control" value="2.0" step="0.1" min="0.5">
                        </div>
                        <div class="config-group">
                            <label for="sb-max-hold">Max Hold (bars)</label>
                            <input type="number" id="sb-max-hold" class="form-control" value="50" min="10" max="200">
                        </div>
                    </div>
                </div>

                <!-- Run Button -->
                <div class="config-section run-section">
                    <button id="sb-run-backtest" class="btn btn-primary btn-lg">
                        <span class="btn-text">▶ Run Backtest</span>
                        <span class="btn-loading" style="display: none;">
                            <span class="spinner"></span> Running...
                        </span>
                    </button>
                </div>

                <!-- Results Section -->
                <div id="sb-results" class="results-section" style="display: none;">
                    <h4>Backtest Results</h4>
                    <div id="sb-results-content"></div>
                </div>

                <!-- Error Section -->
                <div id="sb-error" class="error-section" style="display: none;">
                    <div class="alert alert-error"></div>
                </div>
            </div>
        `;
    }

    renderSymbolOptions() {
        if (!this.symbols) return '<option value="EURUSD">EURUSD</option>';
        
        const grouped = {};
        this.symbols.forEach(s => {
            if (!grouped[s.category]) grouped[s.category] = [];
            grouped[s.category].push(s);
        });

        let html = '';
        for (const [category, symbols] of Object.entries(grouped)) {
            html += `<optgroup label="${category.toUpperCase()}">`;
            symbols.forEach(s => {
                html += `<option value="${s.symbol}">${s.symbol}</option>`;
            });
            html += '</optgroup>';
        }
        return html;
    }

    renderIndicatorSelector(category, label, indicators, optional = false) {
        const selected = this.selectedIndicators[category];
        const indicator = indicators.find(i => i.name === selected?.name) || indicators[0];
        
        return `
            <div class="indicator-selector" data-category="${category}">
                <label>${label}</label>
                <select id="sb-${category}" class="form-control indicator-select" data-category="${category}">
                    ${optional ? '<option value="">None</option>' : ''}
                    ${indicators.map(i => `
                        <option value="${i.name}" ${i.name === selected?.name ? 'selected' : ''}>
                            ${i.name}
                        </option>
                    `).join('')}
                </select>
                <div id="sb-${category}-params" class="indicator-params">
                    ${this.renderIndicatorParams(category, indicator)}
                </div>
            </div>
        `;
    }

    renderIndicatorParams(category, indicator) {
        if (!indicator || !indicator.params || indicator.params.length === 0) {
            return '<input type="hidden" value="[]">';
        }

        return indicator.params.map((p, idx) => `
            <div class="param-input">
                <label>${p.name}</label>
                <input type="number" 
                       id="sb-${category}-param-${idx}" 
                       class="form-control form-control-sm" 
                       value="${p.default}" 
                       data-param-idx="${idx}"
                       step="${p.type === 'int' ? 1 : 0.1}">
            </div>
        `).join('');
    }

    bindEvents() {
        // Preset buttons
        document.querySelectorAll('.preset-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const idx = parseInt(e.currentTarget.dataset.preset);
                this.applyPreset(idx);
            });
        });

        // Symbol change
        document.getElementById('sb-symbol')?.addEventListener('change', (e) => {
            this.selectedSymbol = e.target.value;
        });

        // Timeframe change
        document.getElementById('sb-timeframe')?.addEventListener('change', (e) => {
            this.selectedTimeframe = e.target.value;
        });

        // Indicator selection changes
        document.querySelectorAll('.indicator-select').forEach(select => {
            select.addEventListener('change', (e) => {
                const category = e.target.dataset.category;
                const indicatorName = e.target.value;
                
                if (!indicatorName) {
                    this.selectedIndicators[category] = null;
                    document.getElementById(`sb-${category}-params`).innerHTML = '';
                    return;
                }

                const indicators = this.indicators[category];
                const indicator = indicators.find(i => i.name === indicatorName);
                
                document.getElementById(`sb-${category}-params`).innerHTML = 
                    this.renderIndicatorParams(category, indicator);
                
                this.selectedIndicators[category] = {
                    name: indicatorName,
                    params: indicator.params.map(p => p.default),
                    signal_type: indicator.signal_type || 'cross_zero',
                    threshold: indicator.threshold || 0
                };
            });
        });

        // Run backtest button
        document.getElementById('sb-run-backtest')?.addEventListener('click', () => {
            this.runBacktest();
        });
    }

    applyPreset(idx) {
        const preset = this.presets[idx];
        if (!preset) return;

        console.log('Applying preset:', preset.name);

        // Update selected indicators
        for (const [category, config] of Object.entries(preset.config)) {
            this.selectedIndicators[category] = { ...config };
            
            // Update dropdown
            const select = document.getElementById(`sb-${category}`);
            if (select) {
                select.value = config.name;
                
                // Trigger change to update params
                select.dispatchEvent(new Event('change'));
            }
        }

        // Visual feedback
        document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelector(`[data-preset="${idx}"]`)?.classList.add('active');
    }

    async runBacktest() {
        if (this.isLoading) return;

        this.isLoading = true;
        this.hideError();
        this.hideResults();

        const btn = document.getElementById('sb-run-backtest');
        btn.querySelector('.btn-text').style.display = 'none';
        btn.querySelector('.btn-loading').style.display = 'inline-flex';
        btn.disabled = true;

        try {
            const config = this.collectConfig();
            console.log('Running backtest with config:', config);

            const response = await fetch('/api/strategy/backtest', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });

            const result = await response.json();
            console.log('Backtest result:', result);

            if (result.success) {
                this.lastResults = result;
                this.showResults(result);
            } else {
                this.showError(result.error || 'Backtest failed');
            }

        } catch (error) {
            console.error('Backtest error:', error);
            this.showError('Failed to run backtest: ' + error.message);
        } finally {
            this.isLoading = false;
            btn.querySelector('.btn-text').style.display = 'inline';
            btn.querySelector('.btn-loading').style.display = 'none';
            btn.disabled = false;
        }
    }

    collectConfig() {
        const collectParams = (category) => {
            const indicator = this.selectedIndicators[category];
            if (!indicator) return null;

            const params = [];
            const inputs = document.querySelectorAll(`[id^="sb-${category}-param-"]`);
            inputs.forEach(input => {
                params.push(parseFloat(input.value));
            });

            return {
                ...indicator,
                params: params.length > 0 ? params : indicator.params
            };
        };

        return {
            symbol: document.getElementById('sb-symbol').value,
            timeframe: document.getElementById('sb-timeframe').value,
            bars: parseInt(document.getElementById('sb-bars').value),
            trigger: collectParams('trigger'),
            confirmation: collectParams('confirmation'),
            baseline: collectParams('baseline'),
            volume: collectParams('volume'),
            exit: collectParams('exit'),
            risk: {
                initial_balance: parseFloat(document.getElementById('sb-initial-balance').value),
                lot_size: parseFloat(document.getElementById('sb-lot-size').value),
                risk_pct: document.getElementById('sb-risk-pct').value ? 
                    parseFloat(document.getElementById('sb-risk-pct').value) / 100 : null,
                atr_multiplier: parseFloat(document.getElementById('sb-atr-mult').value),
                max_hold: parseInt(document.getElementById('sb-max-hold').value),
            }
        };
    }

    showResults(result) {
        const container = document.getElementById('sb-results');
        const content = document.getElementById('sb-results-content');
        
        const metrics = result.metrics || {};
        const results = result.results || {};

        // Calculate equity curve data
        const equityCurve = this.calculateEquityCurve(result.trades || [], results.initial_balance);

        content.innerHTML = `
            <div class="results-summary-cards">
                <div class="metric-card ${results.profit >= 0 ? 'profit' : 'loss'}">
                    <div class="metric-value">$${results.profit?.toFixed(2) || '0.00'}</div>
                    <div class="metric-label">Total Profit</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${results.profit_pct?.toFixed(2) || '0.00'}%</div>
                    <div class="metric-label">Return</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${results.num_trades || 0}</div>
                    <div class="metric-label">Trades</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${(metrics.win_rate * 100)?.toFixed(1) || '0.0'}%</div>
                    <div class="metric-label">Win Rate</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${metrics.profit_factor?.toFixed(2) || '0.00'}</div>
                    <div class="metric-label">Profit Factor</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${metrics.sharpe_ratio?.toFixed(2) || '0.00'}</div>
                    <div class="metric-label">Sharpe Ratio</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">${metrics.max_drawdown_pct?.toFixed(2) || '0.00'}%</div>
                    <div class="metric-label">Max Drawdown</div>
                </div>
            </div>

            <!-- Equity Curve Chart -->
            <div class="equity-curve-section">
                <h5>📈 Equity Curve</h5>
                <div class="equity-chart" id="equity-chart">
                    ${this.renderEquityChart(equityCurve)}
                </div>
            </div>

            <div class="results-details">
                <h5>Strategy Configuration</h5>
                <div class="strategy-info">
                    <span><strong>Symbol:</strong> ${result.symbol}</span>
                    <span><strong>Timeframe:</strong> ${result.timeframe}</span>
                    <span><strong>Bars:</strong> ${result.bars}</span>
                </div>
                <div class="strategy-indicators">
                    <span><strong>Trigger:</strong> ${result.strategy?.c1 || '-'}</span>
                    <span><strong>Confirmation:</strong> ${result.strategy?.c2 || '-'}</span>
                    <span><strong>Baseline:</strong> ${result.strategy?.baseline || '-'}</span>
                    <span><strong>Volume:</strong> ${result.strategy?.volume || '-'}</span>
                    <span><strong>Exit:</strong> ${result.strategy?.exit || '-'}</span>
                </div>
            </div>

            ${result.trades && result.trades.length > 0 ? `
                <div class="trades-section">
                    <h5>Recent Trades (${result.trades.length} shown)</h5>
                    <div class="trades-table-container">
                        <table class="trades-table">
                            <thead>
                                <tr>
                                    <th>#</th>
                                    <th>Entry</th>
                                    <th>Exit</th>
                                    <th>P/L</th>
                                    <th>Reason</th>
                                    <th>Bars</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${result.trades.slice(-20).reverse().map((t, i) => `
                                    <tr class="${t.profit >= 0 ? 'win' : 'loss'}">
                                        <td>${result.trades.length - i}</td>
                                        <td>${t.entry_price?.toFixed(5) || '-'}</td>
                                        <td>${t.exit_price?.toFixed(5) || '-'}</td>
                                        <td class="${t.profit >= 0 ? 'profit' : 'loss'}">
                                            $${t.profit?.toFixed(2) || '0.00'}
                                        </td>
                                        <td>${t.exit_reason || '-'}</td>
                                        <td>${t.bars_held || '-'}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
            ` : '<p class="no-trades">No trades generated</p>'}
        `;

        container.style.display = 'block';
    }

    calculateEquityCurve(trades, initialBalance) {
        const curve = [{ trade: 0, balance: initialBalance, drawdown: 0 }];
        let balance = initialBalance;
        let peak = initialBalance;

        trades.forEach((trade, i) => {
            balance += trade.profit;
            if (balance > peak) peak = balance;
            const drawdown = peak > 0 ? ((peak - balance) / peak * 100) : 0;
            curve.push({
                trade: i + 1,
                balance: balance,
                drawdown: drawdown
            });
        });

        return curve;
    }

    renderEquityChart(curve) {
        if (!curve || curve.length < 2) {
            return '<p class="no-data">Not enough data for chart</p>';
        }

        const width = 100;
        const height = 40;
        const maxBalance = Math.max(...curve.map(c => c.balance));
        const minBalance = Math.min(...curve.map(c => c.balance));
        const range = maxBalance - minBalance || 1;

        // Generate path
        const points = curve.map((c, i) => {
            const x = (i / (curve.length - 1)) * width;
            const y = height - ((c.balance - minBalance) / range) * height;
            return `${x},${y}`;
        }).join(' ');

        const initialY = height - ((curve[0].balance - minBalance) / range) * height;
        const finalY = height - ((curve[curve.length - 1].balance - minBalance) / range) * height;
        const isProfit = curve[curve.length - 1].balance >= curve[0].balance;
        const lineColor = isProfit ? '#10b981' : '#ef4444';

        return `
            <svg viewBox="0 0 ${width} ${height}" class="equity-svg" preserveAspectRatio="none">
                <!-- Grid lines -->
                <line x1="0" y1="${height/2}" x2="${width}" y2="${height/2}" stroke="#374151" stroke-width="0.2"/>
                
                <!-- Equity line -->
                <polyline 
                    points="${points}" 
                    fill="none" 
                    stroke="${lineColor}" 
                    stroke-width="0.5"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                />
                
                <!-- Start point -->
                <circle cx="0" cy="${initialY}" r="0.8" fill="#6b7280"/>
                
                <!-- End point -->
                <circle cx="${width}" cy="${finalY}" r="0.8" fill="${lineColor}"/>
            </svg>
            <div class="equity-labels">
                <span>Trade #1</span>
                <span>Trade #${curve.length - 1}</span>
            </div>
        `;
    }

    hideResults() {
        document.getElementById('sb-results').style.display = 'none';
    }

    showError(message) {
        const container = document.getElementById('sb-error');
        container.querySelector('.alert').textContent = message;
        container.style.display = 'block';
    }

    hideError() {
        document.getElementById('sb-error').style.display = 'none';
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const builder = new StrategyBuilder();
    builder.init();
    window.strategyBuilder = builder;
});
