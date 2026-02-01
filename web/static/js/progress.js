/**
 * Progress Monitor
 *
 * Real-time progress monitoring via WebSocket connection.
 * Displays discovery run progress with stage-by-stage updates.
 */

class ProgressMonitor {
    constructor() {
        this.ws = null;
        this.runId = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 3;
        this.reconnectDelay = 2000;

        // DOM elements
        this.progressContainer = document.getElementById('progress-container');
        this.progressEmpty = this.progressContainer?.querySelector('.progress-empty');
        this.activeRun = document.getElementById('active-run');
        this.runTitle = document.getElementById('run-title');
        this.runCategory = document.getElementById('run-category');
        this.runTimeframe = document.getElementById('run-timeframe');
        this.runStatus = document.getElementById('run-status');
        this.overallProgress = document.getElementById('overall-progress');
        this.overallPercent = document.getElementById('overall-percent');
        this.currentStage = document.getElementById('current-stage');
        this.symbolsProcessed = document.getElementById('symbols-processed');
        this.symbolsTotal = document.getElementById('symbols-total');
        this.indicatorsProcessed = document.getElementById('indicators-processed');
        this.indicatorsTotal = document.getElementById('indicators-total');

        // Stage cards
        this.stages = {
            initializing: this.getStageCard('stage-initializing'),
            trigger: this.getStageCard('stage-trigger'),
            confirmation: this.getStageCard('stage-confirmation'),
            baseline: this.getStageCard('stage-baseline'),
            volume: this.getStageCard('stage-volume')
        };

        this.init();
    }

    init() {
        // Listen for discovery launch events
        document.addEventListener('discovery:launched', (event) => {
            this.onDiscoveryLaunched(event.detail);
        });
    }

    getStageCard(stageId) {
        const element = document.getElementById(stageId);
        if (!element) return null;

        return {
            element,
            name: element.querySelector('.stage-name'),
            bar: element.querySelector('.stage-bar'),
            fill: element.querySelector('.stage-fill'),
            percent: element.querySelector('.stage-percent')
        };
    }

    onDiscoveryLaunched(detail) {
        this.runId = detail.runId;
        this.connect(detail.runId, detail.category, detail.timeframe);
    }

    connect(runId, category, timeframe) {
        // Close existing connection if any
        this.disconnect();

        // Show active run section
        this.showActiveRun();
        this.updateRunInfo(category, timeframe);
        this.setConnectionStatus('connecting');

        // Build WebSocket URL
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${window.location.host}/ws/progress?run_id=${runId}`;

        try {
            this.ws = new WebSocket(wsUrl);
            this.setupWebSocketHandlers();
        } catch (error) {
            this.handleConnectionError(error);
        }
    }

    setupWebSocketHandlers() {
        if (!this.ws) return;

        this.ws.onopen = () => {
            this.reconnectAttempts = 0;
            this.setConnectionStatus('connected');
        };

        this.ws.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                this.handleMessage(message);
            } catch (error) {
                // Ignore malformed messages
            }
        };

        this.ws.onerror = (event) => {
            this.setConnectionStatus('error');
        };

        this.ws.onclose = (event) => {
            this.handleDisconnect(event);
        };
    }

    handleMessage(message) {
        switch (message.type) {
            case 'connection':
                this.handleConnectionMessage(message);
                break;

            case 'progress':
                this.handleProgressMessage(message);
                break;

            case 'complete':
                this.handleCompleteMessage(message);
                break;

            case 'error':
                this.handleErrorMessage(message);
                break;

            default:
                // Ignore unknown message types
                break;
        }
    }

    handleConnectionMessage(message) {
        if (message.status === 'connected') {
            this.setConnectionStatus('connected');
        }
    }

    handleProgressMessage(message) {
        const data = message.data;
        if (!data) return;

        // Update overall progress
        this.updateOverallProgress(data.overall_progress);

        // Update current stage info
        this.updateStageDetails(data);

        // Update individual stage cards
        this.updateStageCards(data.stage_details);

        // Update connection status
        this.setConnectionStatus('active');
    }

    handleCompleteMessage(message) {
        const status = message.status || 'completed';

        if (status === 'completed') {
            this.setConnectionStatus('completed');
            this.updateOverallProgress(100);
        } else if (status === 'failed') {
            this.setConnectionStatus('failed');
        }

        // Close WebSocket after completion
        setTimeout(() => {
            this.disconnect();
        }, 1000);
    }

    handleErrorMessage(message) {
        this.setConnectionStatus('error');
        // Optionally display error message to user
    }

    updateOverallProgress(progress) {
        if (this.overallProgress) {
            this.overallProgress.style.width = `${Math.min(100, Math.max(0, progress))}%`;
        }

        if (this.overallPercent) {
            this.overallPercent.textContent = `${Math.round(progress)}%`;
        }
    }

    updateStageDetails(data) {
        if (this.currentStage) {
            this.currentStage.textContent = data.current_stage || '-';
        }

        if (this.symbolsProcessed && data.current_symbol) {
            // Extract symbol count from stage details if available
            const stageDetails = data.stage_details?.[data.current_stage];
            if (stageDetails) {
                this.symbolsProcessed.textContent = stageDetails.completed_symbols || 0;
                this.symbolsTotal.textContent = stageDetails.total_symbols || 0;
                this.indicatorsProcessed.textContent = stageDetails.completed_indicators || 0;
                this.indicatorsTotal.textContent = stageDetails.total_indicators || 0;
            }
        }
    }

    updateStageCards(stageDetails) {
        if (!stageDetails) return;

        // Update each stage card
        Object.keys(this.stages).forEach(stageKey => {
            const stage = this.stages[stageKey];
            const details = stageDetails[stageKey];

            if (!stage || !details) return;

            // Update progress bar
            const progress = details.stage_progress_pct || 0;
            if (stage.fill) {
                stage.fill.style.width = `${progress}%`;
            }

            // Update percentage text
            if (stage.percent) {
                stage.percent.textContent = `${Math.round(progress)}%`;
            }

            // Mark active stage
            if (details.current_symbol || details.current_indicator) {
                stage.element.classList.add('active');
            } else {
                stage.element.classList.remove('active');
            }

            // Mark completed stages
            if (progress >= 100) {
                stage.element.classList.add('completed');
            }
        });
    }

    showActiveRun() {
        if (this.progressEmpty) {
            this.progressEmpty.style.display = 'none';
        }

        if (this.activeRun) {
            this.activeRun.style.display = 'block';
        }
    }

    hideActiveRun() {
        if (this.progressEmpty) {
            this.progressEmpty.style.display = 'block';
        }

        if (this.activeRun) {
            this.activeRun.style.display = 'none';
        }
    }

    updateRunInfo(category, timeframe) {
        if (this.runTitle) {
            this.runTitle.textContent = `Discovery Run ${this.runId ? '(' + this.runId.substring(0, 8) + ')' : ''}`;
        }

        if (this.runCategory) {
            this.runCategory.textContent = category ? `Category: ${category}` : '';
        }

        if (this.runTimeframe) {
            this.runTimeframe.textContent = timeframe ? `Timeframe: ${timeframe}` : '';
        }
    }

    setConnectionStatus(status) {
        if (!this.runStatus) return;

        // Remove all status classes
        this.runStatus.classList.remove('status-connecting', 'status-connected', 'status-active', 'status-completed', 'status-failed', 'status-error');

        // Add appropriate status class and text
        switch (status) {
            case 'connecting':
                this.runStatus.classList.add('status-connecting');
                this.runStatus.textContent = 'Connecting...';
                break;

            case 'connected':
                this.runStatus.classList.add('status-connected');
                this.runStatus.textContent = 'Connected';
                break;

            case 'active':
                this.runStatus.classList.add('status-active');
                this.runStatus.textContent = 'Running';
                break;

            case 'completed':
                this.runStatus.classList.add('status-completed');
                this.runStatus.textContent = 'Completed';
                break;

            case 'failed':
                this.runStatus.classList.add('status-failed');
                this.runStatus.textContent = 'Failed';
                break;

            case 'error':
                this.runStatus.classList.add('status-error');
                this.runStatus.textContent = 'Connection Error';
                break;

            default:
                this.runStatus.textContent = '';
                break;
        }
    }

    handleConnectionError(error) {
        this.setConnectionStatus('error');
        // Attempt to reconnect
        this.attemptReconnect();
    }

    handleDisconnect(event) {
        this.setConnectionStatus('disconnected');

        // Attempt to reconnect if not explicitly closed
        if (this.runId && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.attemptReconnect();
        }
    }

    attemptReconnect() {
        if (!this.runId) return;

        this.reconnectAttempts++;

        if (this.reconnectAttempts <= this.maxReconnectAttempts) {
            this.setConnectionStatus('connecting');

            setTimeout(() => {
                // Get category and timeframe from display
                const category = this.runCategory?.textContent?.replace('Category: ', '') || null;
                const timeframe = this.runTimeframe?.textContent?.replace('Timeframe: ', '') || null;

                this.connect(this.runId, category, timeframe);
            }, this.reconnectDelay);
        }
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }

        this.runId = null;
        this.reconnectAttempts = 0;
    }

    reset() {
        this.disconnect();
        this.hideActiveRun();

        // Reset all progress displays
        this.updateOverallProgress(0);

        Object.values(this.stages).forEach(stage => {
            if (stage) {
                stage.element.classList.remove('active', 'completed');
                if (stage.fill) {
                    stage.fill.style.width = '0%';
                }
                if (stage.percent) {
                    stage.percent.textContent = '0%';
                }
            }
        });

        if (this.currentStage) {
            this.currentStage.textContent = '-';
        }

        if (this.symbolsProcessed) {
            this.symbolsProcessed.textContent = '0';
        }

        if (this.symbolsTotal) {
            this.symbolsTotal.textContent = '0';
        }

        if (this.indicatorsProcessed) {
            this.indicatorsProcessed.textContent = '0';
        }

        if (this.indicatorsTotal) {
            this.indicatorsTotal.textContent = '0';
        }
    }
}

// Initialize progress monitor when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.progressMonitor = new ProgressMonitor();

    // Initialize app reference
    if (window.app && window.progressMonitor) {
        window.app.progressMonitor = window.progressMonitor;
    }
});
