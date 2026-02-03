# JavaScript Modules

This directory contains the client-side JavaScript for the MT5-AlgoLab Discovery Interface.

## Modules

### app.js
Main application entry point. Initializes the application and coordinates between modules.

### discovery.js
Handles the discovery configuration form:
- Form submission
- Validation (category, timeframe)
- API communication with `/api/discovery/launch`
- Loading states and error handling
- Success/error message display

### progress.js (TODO)
Will handle real-time progress monitoring via WebSocket.

### results.js (TODO)
Will handle results table, sorting, filtering, and export.

## Usage

The modules are loaded in order via index.html:
1. app.js - Main application initialization
2. discovery.js - Form handling
3. progress.js - Progress monitoring (future)
4. results.js - Results management (future)

## Development Notes

- Uses modern ES6+ syntax
- Class-based architecture
- Event-driven communication between modules
- No external dependencies (vanilla JavaScript)
