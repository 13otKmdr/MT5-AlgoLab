/**
 * Discovery Form Handler
 *
 * Handles discovery configuration form submission and API communication.
 * Provides validation, error handling, and UI feedback.
 */

class DiscoveryForm {
    constructor() {
        this.form = document.getElementById('discovery-form');
        this.launchBtn = document.getElementById('launch-btn');
        this.btnText = this.launchBtn?.querySelector('.btn-text');
        this.btnLoading = this.launchBtn?.querySelector('.btn-loading');
        this.launchStatus = document.getElementById('launch-status');
        this.statusMessage = this.launchStatus?.querySelector('.status-message');

        this.currentRunId = null;

        this.init();
    }

    init() {
        if (!this.form) {
            return;
        }

        this.form.addEventListener('submit', (e) => this.handleSubmit(e));
    }

    async handleSubmit(event) {
        event.preventDefault();

        const formData = this.getFormData();
        const validation = this.validateFormData(formData);

        if (!validation.valid) {
            this.showError(validation.error);
            return;
        }

        this.setLoadingState(true);
        this.hideStatus();

        try {
            const response = await this.launchDiscovery(formData);

            if (response.ok) {
                const data = await response.json();
                this.handleLaunchSuccess(data);
            } else {
                const error = await this.parseErrorResponse(response);
                this.handleLaunchError(error);
            }
        } catch (error) {
            this.handleLaunchError({
                message: 'Network error: Unable to connect to server'
            });
        } finally {
            this.setLoadingState(false);
        }
    }

    getFormData() {
        const category = document.getElementById('category').value;
        const timeframe = document.getElementById('timeframe').value;
        const runBacktest = document.getElementById('run-backtest').checked;

        return {
            category,
            timeframe,
            run_backtest: runBacktest
        };
    }

    validateFormData(data) {
        if (!data.category) {
            return {
                valid: false,
                error: 'Please select a category'
            };
        }

        if (!data.timeframe) {
            return {
                valid: false,
                error: 'Please select a timeframe'
            };
        }

        const validTimeframes = ['M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1', 'W1', 'MN1'];
        if (!validTimeframes.includes(data.timeframe)) {
            return {
                valid: false,
                error: 'Invalid timeframe selected'
            };
        }

        return { valid: true };
    }

    async launchDiscovery(data) {
        const payload = {
            category: data.category,
            timeframe: data.timeframe,
            run_backtest: data.run_backtest
        };

        return fetch('/api/discovery/launch', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
    }

    async parseErrorResponse(response) {
        try {
            const data = await response.json();
            return {
                status: response.status,
                detail: data.detail || data.message || 'Unknown error'
            };
        } catch {
            return {
                status: response.status,
                detail: `HTTP ${response.status}: ${response.statusText}`
            };
        }
    }

    handleLaunchSuccess(data) {
        this.currentRunId = data.run_id;

        this.showStatus(
            `Discovery launched successfully! Run ID: ${data.run_id}. Category: ${data.category || 'N/A'}, Timeframe: ${data.timeframe}`,
            'success'
        );

        this.dispatchEvent('discovery:launched', {
            runId: data.run_id,
            category: data.category,
            timeframe: data.timeframe
        });

        setTimeout(() => {
            this.scrollToProgress();
        }, 1000);
    }

    handleLaunchError(error) {
        const message = error.detail || error.message || 'Failed to launch discovery';
        this.showError(message);
    }

    setLoadingState(loading) {
        if (!this.launchBtn) return;

        this.launchBtn.disabled = loading;

        if (loading) {
            this.launchBtn.classList.add('btn-loading');
            if (this.btnText) this.btnText.style.display = 'none';
            if (this.btnLoading) this.btnLoading.style.display = 'inline';
        } else {
            this.launchBtn.classList.remove('btn-loading');
            if (this.btnText) this.btnText.style.display = 'inline';
            if (this.btnLoading) this.btnLoading.style.display = 'none';
        }
    }

    showStatus(message, type = 'info') {
        if (!this.launchStatus || !this.statusMessage) return;

        this.statusMessage.textContent = message;
        this.launchStatus.className = `launch-status status-${type}`;
        this.launchStatus.style.display = 'block';
    }

    showError(message) {
        this.showStatus(message, 'error');
    }

    hideStatus() {
        if (this.launchStatus) {
            this.launchStatus.style.display = 'none';
        }
    }

    scrollToProgress() {
        const progressSection = document.getElementById('progress');
        if (progressSection) {
            progressSection.scrollIntoView({ behavior: 'smooth' });
        }
    }

    dispatchEvent(name, detail) {
        const event = new CustomEvent(name, { detail });
        document.dispatchEvent(event);
    }

    getCurrentRunId() {
        return this.currentRunId;
    }

    reset() {
        this.currentRunId = null;
        this.hideStatus();
        if (this.form) {
            this.form.reset();
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.discoveryForm = new DiscoveryForm();
});
