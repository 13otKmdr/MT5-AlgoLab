"""
Flask application for the Strategy Monitoring Dashboard.

This module provides the main Flask app with REST API endpoints
for serving account metrics, positions, and compliance data.
"""

import json
import os
from flask import Flask, jsonify
from execution.logger import setup_logger
from dashboard.routes import register_routes


def load_config(config_path="dashboard/config.json"):
    """
    Load dashboard configuration from JSON file.

    Args:
        config_path (str): Path to configuration file

    Returns:
        dict: Configuration dictionary

    Raises:
        FileNotFoundError: If config file doesn't exist
        json.JSONDecodeError: If config file is invalid JSON
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, 'r') as f:
        config = json.load(f)

    return config


def create_app(config_path="dashboard/config.json"):
    """
    Create and configure the Flask application.

    Args:
        config_path (str): Path to configuration file

    Returns:
        Flask: Configured Flask application instance
    """
    app = Flask(__name__)

    # Load configuration
    try:
        config = load_config(config_path)
        app.config.update(config)
    except FileNotFoundError:
        # Use default configuration if file not found
        app.config.update({
            'host': 'localhost',
            'port': 8080,
            'debug': False,
            'polling_interval': 5
        })
    except json.JSONDecodeError as e:
        logger = setup_logger(__name__)
        logger.error(f"Invalid configuration file: {e}")
        raise

    # Setup logger
    logger = setup_logger(__name__)
    logger.info("Flask application initialized")

    # Register dashboard routes
    register_routes(app)

    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint to verify API is running."""
        return jsonify({
            'status': 'healthy',
            'service': 'Strategy Monitoring Dashboard'
        }), 200

    # Root endpoint
    @app.route('/', methods=['GET'])
    def index():
        """Root endpoint - serves the dashboard."""
        return "Dashboard is running. Visit /api/health for status check."

    return app


# Create app instance for development
app = create_app()


if __name__ == '__main__':
    # Run the Flask development server
    host = app.config.get('host', 'localhost')
    port = app.config.get('port', 8080)
    debug = app.config.get('debug', False)

    logger = setup_logger(__name__)
    logger.info(f"Starting dashboard on {host}:{port}")

    app.run(host=host, port=port, debug=debug)
