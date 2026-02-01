/**
 * Results Manager
 *
 * Handles fetching, filtering, sorting, and displaying discovery results.
 * Provides table rendering, pagination, and export functionality.
 */

class ResultsManager {
    constructor() {
        // State
        this.strategies = [];
        this.filteredStrategies = [];
        this.currentPage = 1;
        this.pageSize = 25;
        this.totalCount = 0;
        this.sortColumn = null;
        this.sortDirection = 'asc'; // 'asc' or 'desc'
        this.filters = {
            symbol: '',
            timeframe: '',
            min_win_rate: null,
            min_edge_score: null,
            min_trades: null
        };

        // DOM elements
        this.table = document.getElementById('results-table');
        this.tbody = document.getElementById('results-tbody');
        this.filterSymbol = document.getElementById('filter-symbol');
        this.filterTimeframe = document.getElementById('filter-timeframe');
        this.filterWinRate = document.getElementById('filter-win-rate');
        this.filterEdgeScore = document.getElementById('filter-edge-score');
        this.filterTrades = document.getElementById('filter-trades');
        this.applyFiltersBtn = document.getElementById('apply-filters');
        this.clearFiltersBtn = document.getElementById('clear-filters');
        this.exportCsvBtn = document.getElementById('export-csv');
        this.exportJsonBtn = document.getElementById('export-json');
        this.totalStrategies = document.getElementById('total-strategies');
        this.showingStrategies = document.getElementById('showing-strategies');
        this.prevPageBtn = document.getElementById('prev-page');
        this.nextPageBtn = document.getElementById('next-page');
        this.pageInfo = document.getElementById('page-info');

        this.init();
    }

    init() {
        // Setup filter controls
        this.setupFilters();

        // Setup pagination
        this.setupPagination();

        // Setup export buttons
        this.setupExport();

        // Setup sortable headers
        this.setupSortableHeaders();

        // Load initial data
        this.loadFilters();
        this.loadResults();
    }

    setupFilters() {
        if (!this.applyFiltersBtn || !this.clearFiltersBtn) return;

        this.applyFiltersBtn.addEventListener('click', () => this.applyFilters());
        this.clearFiltersBtn.addEventListener('click', () => this.clearFilters());
    }

    setupPagination() {
        if (!this.prevPageBtn || !this.nextPageBtn) return;

        this.prevPageBtn.addEventListener('click', () => {
            if (this.currentPage > 1) {
                this.currentPage--;
                this.renderTable();
            }
        });

        this.nextPageBtn.addEventListener('click', () => {
            const maxPage = Math.ceil(this.filteredStrategies.length / this.pageSize);
            if (this.currentPage < maxPage) {
                this.currentPage++;
                this.renderTable();
            }
        });
    }

    setupExport() {
        if (this.exportCsvBtn) {
            this.exportCsvBtn.addEventListener('click', () => this.exportCsv());
        }

        if (this.exportJsonBtn) {
            this.exportJsonBtn.addEventListener('click', () => this.exportJson());
        }
    }

    setupSortableHeaders() {
        if (!this.table) return;

        const headers = this.table.querySelectorAll('th.sortable');
        headers.forEach(header => {
            header.addEventListener('click', () => {
                const column = header.getAttribute('data-column');
                this.handleSort(column);
            });
        });
    }

    async loadResults() {
        this.setLoadingState(true);

        try {
            const response = await fetch('/api/results');

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();
            this.strategies = data.strategies || [];
            this.totalCount = data.total_count || 0;

            // Load available filter options
            await this.loadFilterOptions();

            // Apply current filters
            this.applyFilters();

        } catch (error) {
            this.showError('Failed to load results: ' + error.message);
            this.renderEmptyResults();
        } finally {
            this.setLoadingState(false);
        }
    }

    async loadFilterOptions() {
        try {
            const response = await fetch('/api/results/filters');

            if (!response.ok) {
                return;
            }

            const data = await response.json();

            // Populate symbol filter dropdown
            if (this.filterSymbol && data.symbols) {
                const currentValue = this.filterSymbol.value;
                this.filterSymbol.innerHTML = '<option value="">All Symbols</option>';

                data.symbols.forEach(symbol => {
                    const option = document.createElement('option');
                    option.value = symbol;
                    option.textContent = symbol;
                    this.filterSymbol.appendChild(option);
                });

                this.filterSymbol.value = currentValue;
            }

        } catch (error) {
            // Silently fail - filters will use manual values
        }
    }

    loadFilters() {
        // Load filters from localStorage if available
        const savedFilters = localStorage.getItem('resultsFilters');
        if (savedFilters) {
            try {
                const filters = JSON.parse(savedFilters);
                this.filters = { ...this.filters, ...filters };

                // Update form controls
                if (this.filterSymbol) this.filterSymbol.value = this.filters.symbol || '';
                if (this.filterTimeframe) this.filterTimeframe.value = this.filters.timeframe || '';
                if (this.filterWinRate) this.filterWinRate.value = this.filters.min_win_rate || '';
                if (this.filterEdgeScore) this.filterEdgeScore.value = this.filters.min_edge_score || '';
                if (this.filterTrades) this.filterTrades.value = this.filters.min_trades || '';
            } catch (error) {
                // Use default filters
            }
        }
    }

    saveFilters() {
        localStorage.setItem('resultsFilters', JSON.stringify(this.filters));
    }

    applyFilters() {
        // Read filter values from form controls
        this.filters.symbol = this.filterSymbol?.value || '';
        this.filters.timeframe = this.filterTimeframe?.value || '';
        this.filters.min_win_rate = this.filterWinRate?.value ? parseFloat(this.filterWinRate.value) : null;
        this.filters.min_edge_score = this.filterEdgeScore?.value ? parseFloat(this.filterEdgeScore.value) : null;
        this.filters.min_trades = this.filterTrades?.value ? parseInt(this.filterTrades.value, 10) : null;

        // Save filters to localStorage
        this.saveFilters();

        // Apply filters to strategies
        this.filteredStrategies = this.strategies.filter(strategy => {
            // Symbol filter
            if (this.filters.symbol && strategy.symbol !== this.filters.symbol) {
                return false;
            }

            // Timeframe filter
            if (this.filters.timeframe && strategy.timeframe !== this.filters.timeframe) {
                return false;
            }

            // Min win rate filter
            if (this.filters.min_win_rate !== null && strategy.win_rate < this.filters.min_win_rate) {
                return false;
            }

            // Min edge score filter
            if (this.filters.min_edge_score !== null && strategy.edge_score < this.filters.min_edge_score) {
                return false;
            }

            // Min trades filter
            if (this.filters.min_trades !== null && strategy.total_trades < this.filters.min_trades) {
                return false;
            }

            return true;
        });

        // Reset to first page
        this.currentPage = 1;

        // Apply current sort
        if (this.sortColumn) {
            this.sortStrategies();
        }

        // Render table
        this.renderTable();
    }

    clearFilters() {
        this.filters = {
            symbol: '',
            timeframe: '',
            min_win_rate: null,
            min_edge_score: null,
            min_trades: null
        };

        // Clear form controls
        if (this.filterSymbol) this.filterSymbol.value = '';
        if (this.filterTimeframe) this.filterTimeframe.value = '';
        if (this.filterWinRate) this.filterWinRate.value = '';
        if (this.filterEdgeScore) this.filterEdgeScore.value = '';
        if (this.filterTrades) this.filterTrades.value = '';

        // Save cleared filters
        this.saveFilters();

        // Apply filters (will show all results)
        this.applyFilters();
    }

    handleSort(column) {
        // Toggle sort direction if clicking same column
        if (this.sortColumn === column) {
            this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
        } else {
            this.sortColumn = column;
            this.sortDirection = 'asc';
        }

        // Update header indicators
        this.updateSortIndicators();

        // Sort strategies
        this.sortStrategies();

        // Re-render table
        this.renderTable();
    }

    sortStrategies() {
        if (!this.sortColumn) return;

        this.filteredStrategies.sort((a, b) => {
            let aVal = a[this.sortColumn];
            let bVal = b[this.sortColumn];

            // Handle null/undefined values
            if (aVal === null || aVal === undefined) aVal = '';
            if (bVal === null || bVal === undefined) bVal = '';

            // String comparison
            if (typeof aVal === 'string') {
                aVal = aVal.toLowerCase();
                bVal = bVal.toLowerCase();
            }

            let comparison = 0;
            if (aVal > bVal) {
                comparison = 1;
            } else if (aVal < bVal) {
                comparison = -1;
            }

            return this.sortDirection === 'asc' ? comparison : -comparison;
        });
    }

    updateSortIndicators() {
        if (!this.table) return;

        // Remove all sort indicators
        const headers = this.table.querySelectorAll('th.sortable');
        headers.forEach(header => {
            header.classList.remove('sort-asc', 'sort-desc');
        });

        // Add indicator to sorted column
        if (this.sortColumn) {
            const sortedHeader = this.table.querySelector(`th[data-column="${this.sortColumn}"]`);
            if (sortedHeader) {
                sortedHeader.classList.add(this.sortDirection === 'asc' ? 'sort-asc' : 'sort-desc');
            }
        }
    }

    renderTable() {
        if (!this.tbody) return;

        // Update summary
        this.updateSummary();

        // Check if there are results
        if (this.filteredStrategies.length === 0) {
            this.renderEmptyResults();
            return;
        }

        // Calculate pagination
        const startIndex = (this.currentPage - 1) * this.pageSize;
        const endIndex = startIndex + this.pageSize;
        const pageStrategies = this.filteredStrategies.slice(startIndex, endIndex);

        // Clear table
        this.tbody.innerHTML = '';

        // Render rows
        pageStrategies.forEach(strategy => {
            const row = this.createStrategyRow(strategy);
            this.tbody.appendChild(row);
        });

        // Update pagination controls
        this.updatePagination();
    }

    createStrategyRow(strategy) {
        const row = document.createElement('tr');

        // Strategy name
        const nameCell = document.createElement('td');
        nameCell.textContent = strategy.strategy_name || 'N/A';
        nameCell.className = 'strategy-name';
        row.appendChild(nameCell);

        // Symbol
        const symbolCell = document.createElement('td');
        symbolCell.textContent = strategy.symbol || 'N/A';
        row.appendChild(symbolCell);

        // Timeframe
        const timeframeCell = document.createElement('td');
        timeframeCell.textContent = strategy.timeframe || 'N/A';
        row.appendChild(timeframeCell);

        // Trades
        const tradesCell = document.createElement('td');
        tradesCell.textContent = strategy.total_trades || 0;
        tradesCell.className = 'numeric';
        row.appendChild(tradesCell);

        // Win rate
        const winRateCell = document.createElement('td');
        const winRate = strategy.win_rate || 0;
        winRateCell.textContent = winRate.toFixed(1) + '%';
        winRateCell.className = 'numeric';
        if (winRate >= 60) {
            winRateCell.classList.add('positive');
        } else if (winRate < 40) {
            winRateCell.classList.add('negative');
        }
        row.appendChild(winRateCell);

        // Profit factor
        const profitFactorCell = document.createElement('td');
        const profitFactor = strategy.profit_factor;
        profitFactorCell.textContent = profitFactor !== null ? profitFactor.toFixed(2) : 'N/A';
        profitFactorCell.className = 'numeric';
        if (profitFactor !== null && profitFactor >= 2.0) {
            profitFactorCell.classList.add('positive');
        } else if (profitFactor !== null && profitFactor < 1.0) {
            profitFactorCell.classList.add('negative');
        }
        row.appendChild(profitFactorCell);

        // Edge score
        const edgeScoreCell = document.createElement('td');
        const edgeScore = strategy.edge_score || 0;
        edgeScoreCell.textContent = edgeScore.toFixed(2);
        edgeScoreCell.className = 'numeric';
        if (edgeScore >= 100) {
            edgeScoreCell.classList.add('positive');
        } else if (edgeScore < 50) {
            edgeScoreCell.classList.add('negative');
        }
        row.appendChild(edgeScoreCell);

        // Actions
        const actionsCell = document.createElement('td');
        actionsCell.className = 'actions';

        const viewBtn = document.createElement('button');
        viewBtn.textContent = 'View';
        viewBtn.className = 'btn btn-sm btn-secondary';
        viewBtn.addEventListener('click', () => this.viewStrategy(strategy.id));
        actionsCell.appendChild(viewBtn);

        row.appendChild(actionsCell);

        return row;
    }

    renderEmptyResults() {
        if (!this.tbody) return;

        this.tbody.innerHTML = '';

        const row = document.createElement('tr');
        const cell = document.createElement('td');
        cell.colSpan = 8;
        cell.className = 'no-results';
        cell.textContent = 'No results to display';
        row.appendChild(cell);

        this.tbody.appendChild(row);

        // Update pagination
        this.updatePagination();
    }

    updateSummary() {
        if (this.totalStrategies) {
            this.totalStrategies.textContent = this.totalCount.toLocaleString();
        }

        if (this.showingStrategies) {
            this.showingStrategies.textContent = this.filteredStrategies.length.toLocaleString();
        }
    }

    updatePagination() {
        const maxPage = Math.ceil(this.filteredStrategies.length / this.pageSize) || 1;

        if (this.pageInfo) {
            this.pageInfo.textContent = `Page ${this.currentPage} of ${maxPage}`;
        }

        if (this.prevPageBtn) {
            this.prevPageBtn.disabled = this.currentPage <= 1;
        }

        if (this.nextPageBtn) {
            this.nextPageBtn.disabled = this.currentPage >= maxPage;
        }
    }

    async viewStrategy(strategyId) {
        // For now, just open the strategy details API endpoint in a new tab
        // In a future enhancement, this could open a modal with full details
        try {
            const response = await fetch(`/api/results/${strategyId}`);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const strategy = await response.json();

            // Show strategy details in an alert (simple implementation)
            const details = `
Strategy: ${strategy.strategy_name}
Symbol: ${strategy.symbol}
Timeframe: ${strategy.timeframe}

Trades: ${strategy.total_trades}
Win Rate: ${strategy.win_rate.toFixed(1)}%
Profit Factor: ${strategy.profit_factor ? strategy.profit_factor.toFixed(2) : 'N/A'}
Edge Score: ${strategy.edge_score.toFixed(2)}

Trigger: ${strategy.trigger_indicator}
${strategy.confirmation_indicator ? `Confirmation: ${strategy.confirmation_indicator}` : ''}
${strategy.trendline_indicator ? `Baseline: ${strategy.trendline_indicator}` : ''}
            `.trim();

            alert(details);

        } catch (error) {
            this.showError('Failed to load strategy details: ' + error.message);
        }
    }

    async exportCsv() {
        this.setExportLoading('csv', true);

        try {
            // Build query parameters for current filters
            const params = new URLSearchParams();
            if (this.filters.symbol) params.append('symbol', this.filters.symbol);
            if (this.filters.timeframe) params.append('timeframe', this.filters.timeframe);
            if (this.filters.min_win_rate !== null) params.append('min_win_rate', this.filters.min_win_rate);
            if (this.filters.min_edge_score !== null) params.append('min_edge_score', this.filters.min_edge_score);
            if (this.filters.min_trades !== null) params.append('min_trades', this.filters.min_trades);

            const url = `/api/results/export/csv?${params.toString()}`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            // Download file
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `discovery_results_${new Date().toISOString().slice(0, 10)}.csv`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(downloadUrl);

        } catch (error) {
            this.showError('Failed to export CSV: ' + error.message);
        } finally {
            this.setExportLoading('csv', false);
        }
    }

    async exportJson() {
        this.setExportLoading('json', true);

        try {
            // Build query parameters for current filters
            const params = new URLSearchParams();
            if (this.filters.symbol) params.append('symbol', this.filters.symbol);
            if (this.filters.timeframe) params.append('timeframe', this.filters.timeframe);
            if (this.filters.min_win_rate !== null) params.append('min_win_rate', this.filters.min_win_rate);
            if (this.filters.min_edge_score !== null) params.append('min_edge_score', this.filters.min_edge_score);
            if (this.filters.min_trades !== null) params.append('min_trades', this.filters.min_trades);

            const url = `/api/results/export/json?${params.toString()}`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();

            // Download file
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `discovery_results_${new Date().toISOString().slice(0, 10)}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(downloadUrl);

        } catch (error) {
            this.showError('Failed to export JSON: ' + error.message);
        } finally {
            this.setExportLoading('json', false);
        }
    }

    setExportLoading(type, loading) {
        const btn = type === 'csv' ? this.exportCsvBtn : this.exportJsonBtn;
        if (!btn) return;

        if (loading) {
            btn.disabled = true;
            const originalText = btn.textContent;
            btn.setAttribute('data-original-text', originalText);
            btn.textContent = 'Exporting...';
        } else {
            btn.disabled = false;
            const originalText = btn.getAttribute('data-original-text');
            if (originalText) {
                btn.textContent = originalText;
            }
        }
    }

    setLoadingState(loading) {
        if (this.tbody && loading) {
            this.tbody.innerHTML = `
                <tr>
                    <td colspan="8" class="loading-results">Loading results...</td>
                </tr>
            `;
        }

        // Disable/enable filter controls
        const controls = [
            this.filterSymbol,
            this.filterTimeframe,
            this.filterWinRate,
            this.filterEdgeScore,
            this.filterTrades,
            this.applyFiltersBtn,
            this.clearFiltersBtn
        ];

        controls.forEach(control => {
            if (control) {
                control.disabled = loading;
            }
        });
    }

    showError(message) {
        // For now, use alert for error messages
        // In a future enhancement, this could use a toast notification
        alert('Error: ' + message);
    }

    refresh() {
        this.loadResults();
    }

    reset() {
        this.clearFilters();
        this.currentPage = 1;
        this.sortColumn = null;
        this.sortDirection = 'asc';
        this.loadResults();
    }
}

// Initialize results manager when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.resultsManager = new ResultsManager();

    // Initialize app reference
    if (window.app && window.resultsManager) {
        window.app.resultsManager = window.resultsManager;
    }

    // Listen for discovery completion to refresh results
    document.addEventListener('discovery:completed', () => {
        if (window.resultsManager) {
            window.resultsManager.refresh();
        }
    });
});
