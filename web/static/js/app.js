/**
 * MT5-AlgoLab Discovery Interface - Main Application
 *
 * Entry point for the discovery web interface.
 */

class DiscoveryApp {
    constructor() {
        this.version = '0.1.0';
        this.discoveryForm = null;
        this.progressMonitor = null;
        this.resultsManager = null;
    }

    init() {
        // Initialize modules when DOM is ready
        if (window.discoveryForm) {
            this.discoveryForm = window.discoveryForm;
        }

        // Listen for discovery launch events
        document.addEventListener('discovery:launched', (event) => {
            this.onDiscoveryLaunched(event.detail);
        });
    }

    onDiscoveryLaunched(detail) {
        // Placeholder for handling discovery launch
        // Will be implemented in progress.js
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new DiscoveryApp();
    window.app.init();
});
