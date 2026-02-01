/**
 * Dashboard JavaScript for MT5 Strategy Monitoring Dashboard
 *
 * This file provides:
 * - Fetching metrics from API endpoints
 * - Updating the UI with live data
 * - Auto-refresh functionality
 * - Error handling and connection status display
 */

// Configuration
const CONFIG = {
    refreshInterval: 5000, // 5 seconds
    apiEndpoints: {
        account: '/api/account',
        positions: '/api/positions',
        compliance: '/api/compliance',
        health: '/api/health'
    }
};

// State
let refreshTimer = null;
let isConnected = false;

/**
 * Format currency value
 */
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}

/**
 * Format percentage value
 */
function formatPercentage(value) {
    return value.toFixed(2) + '%';
}

/**
 * Format number with decimal places
 */
function formatNumber(value, decimals = 2) {
    return value.toFixed(decimals);
}

/**
 * Show connection status banner
 */
function showConnectionBanner(message, type = 'warning') {
    const banner = document.getElementById('connection-banner');
    const messageEl = document.getElementById('connection-message');

    banner.className = `banner ${type}`;
    messageEl.textContent = message;
    banner.classList.remove('hidden');
}

/**
 * Hide connection status banner
 */
function hideConnectionBanner() {
    const banner = document.getElementById('connection-banner');
    banner.classList.add('hidden');
}

/**
 * Fetch account metrics from API
 */
async function fetchAccountMetrics() {
    try {
        const response = await fetch(CONFIG.apiEndpoints.account);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        updateAccountMetrics(data);
        return true;
    } catch (error) {
        console.error('Error fetching account metrics:', error);
        return false;
    }
}

/**
 * Update account metrics in the UI
 */
function updateAccountMetrics(data) {
    // Update account overview
    document.getElementById('balance').textContent = formatCurrency(data.balance);
    document.getElementById('equity').textContent = formatCurrency(data.equity);
    document.getElementById('margin').textContent = formatCurrency(data.margin);
    document.getElementById('margin-free').textContent = formatCurrency(data.margin_free);
    document.getElementById('margin-level').textContent = formatNumber(data.margin_level) + '%';
    document.getElementById('profit').textContent = formatCurrency(data.profit);

    // Color-code profit
    const profitEl = document.getElementById('profit');
    profitEl.classList.remove('positive', 'negative');
    if (data.profit > 0) {
        profitEl.classList.add('positive');
    } else if (data.profit < 0) {
        profitEl.classList.add('negative');
    }

    // Update performance
    const dailyPnlEl = document.getElementById('daily-pnl');
    dailyPnlEl.textContent = formatCurrency(data.daily_pnl);
    dailyPnlEl.classList.remove('positive', 'negative');
    if (data.daily_pnl > 0) {
        dailyPnlEl.classList.add('positive');
    } else if (data.daily_pnl < 0) {
        dailyPnlEl.classList.add('negative');
    }

    document.getElementById('daily-drawdown').textContent = formatPercentage(data.daily_drawdown_pct);
    document.getElementById('total-drawdown').textContent = formatPercentage(data.total_drawdown_pct);
    document.getElementById('positions-count').textContent = data.open_positions_count;

    // Update last update time
    if (data.last_update) {
        const lastUpdate = new Date(data.last_update);
        document.getElementById('last-update').textContent = lastUpdate.toLocaleTimeString();
    }
}

/**
 * Fetch positions from API
 */
async function fetchPositions() {
    try {
        const response = await fetch(CONFIG.apiEndpoints.positions);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        updatePositionsTable(data);
        return true;
    } catch (error) {
        console.error('Error fetching positions:', error);
        return false;
    }
}

/**
 * Update positions table in the UI
 */
function updatePositionsTable(positions) {
    const tbody = document.getElementById('positions-body');

    if (positions.length === 0) {
        tbody.innerHTML = `
            <tr class="no-positions">
                <td colspan="7">No open positions</td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = positions.map(pos => {
        const typeClass = pos.type.toLowerCase();
        const profitClass = pos.profit >= 0 ? 'positive' : 'negative';

        return `
            <tr>
                <td><strong>${pos.symbol}</strong></td>
                <td><span class="position-type ${typeClass}">${pos.type}</span></td>
                <td>${formatNumber(pos.volume, 2)}</td>
                <td>${formatNumber(pos.price_open, 5)}</td>
                <td>${formatNumber(pos.price_current, 5)}</td>
                <td class="${profitClass}">${formatCurrency(pos.profit)}</td>
                <td>${pos.comment || '-'}</td>
            </tr>
        `;
    }).join('');
}

/**
 * Fetch compliance metrics from API
 */
async function fetchComplianceMetrics() {
    try {
        const response = await fetch(CONFIG.apiEndpoints.compliance);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        updateComplianceMetrics(data);
        return true;
    } catch (error) {
        console.error('Error fetching compliance metrics:', error);
        return false;
    }
}

/**
 * Update compliance metrics in the UI
 */
function updateComplianceMetrics(data) {
    const indicator = document.getElementById('compliance-indicator');
    const text = document.getElementById('compliance-text');

    // Update compliance status
    indicator.classList.remove('compliant', 'non-compliant');
    if (data.is_compliant) {
        indicator.classList.add('compliant');
        text.textContent = 'Compliant';
        text.style.color = '#27ae60';
    } else {
        indicator.classList.add('non-compliant');
        text.textContent = 'Non-Compliant';
        text.style.color = '#e74c3c';
    }

    // Update daily loss progress bar
    const dailyLossProgress = document.getElementById('daily-loss-progress');
    dailyLossProgress.style.width = Math.min(data.daily_loss_used_pct, 100) + '%';
    dailyLossProgress.classList.remove('warning', 'danger');
    if (data.daily_loss_used_pct > 80) {
        dailyLossProgress.classList.add('danger');
    } else if (data.daily_loss_used_pct > 50) {
        dailyLossProgress.classList.add('warning');
    }

    document.getElementById('daily-loss-used').textContent = formatNumber(data.daily_loss_used_pct) + '% used';
    document.getElementById('daily-loss-remaining').textContent =
        formatNumber(data.daily_loss_remaining_pct) + '% remaining';

    // Update max drawdown progress bar
    const maxDrawdownProgress = document.getElementById('max-drawdown-progress');
    maxDrawdownProgress.style.width = Math.min(data.max_drawdown_used_pct, 100) + '%';
    maxDrawdownProgress.classList.remove('warning', 'danger');
    if (data.max_drawdown_used_pct > 80) {
        maxDrawdownProgress.classList.add('danger');
    } else if (data.max_drawdown_used_pct > 50) {
        maxDrawdownProgress.classList.add('warning');
    }

    document.getElementById('max-drawdown-used').textContent = formatNumber(data.max_drawdown_used_pct) + '% used';
    document.getElementById('max-drawdown-remaining').textContent =
        formatNumber(data.max_drawdown_remaining_pct) + '% remaining';
}

/**
 * Check dashboard health status
 */
async function checkHealth() {
    try {
        const response = await fetch(CONFIG.apiEndpoints.health);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        if (data.status === 'healthy') {
            isConnected = true;
            hideConnectionBanner();
        } else {
            isConnected = false;
            showConnectionBanner('Dashboard service is unhealthy', 'warning');
        }

        return true;
    } catch (error) {
        console.error('Error checking health:', error);
        isConnected = false;
        showConnectionBanner('Cannot connect to dashboard service', 'error');
        return false;
    }
}

/**
 * Refresh all dashboard data
 */
async function refreshDashboard() {
    const healthOk = await checkHealth();

    if (healthOk) {
        await Promise.all([
            fetchAccountMetrics(),
            fetchPositions(),
            fetchComplianceMetrics()
        ]);
    }
}

/**
 * Start auto-refresh
 */
function startAutoRefresh() {
    if (refreshTimer) {
        clearInterval(refreshTimer);
    }

    refreshTimer = setInterval(() => {
        refreshDashboard();
    }, CONFIG.refreshInterval);
}

/**
 * Stop auto-refresh
 */
function stopAutoRefresh() {
    if (refreshTimer) {
        clearInterval(refreshTimer);
        refreshTimer = null;
    }
}

/**
 * Initialize dashboard when DOM is ready
 */
function initDashboard() {
    // Initial data load
    refreshDashboard();

    // Start auto-refresh
    startAutoRefresh();

    // Handle visibility change to pause/resume updates
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            stopAutoRefresh();
        } else {
            refreshDashboard();
            startAutoRefresh();
        }
    });
}

// Start dashboard when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initDashboard);
} else {
    initDashboard();
}
