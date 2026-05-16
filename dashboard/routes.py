"""
Flask routes for the Strategy Monitoring Dashboard.

This module provides REST API endpoints for serving account metrics,
positions, and compliance data to the frontend.
"""

import json
import os
from flask import jsonify, request
from execution.logger import setup_logger
from dashboard.models import AccountMetrics, ComplianceMetrics, Position


logger = setup_logger(__name__)


def load_state_data():
    """
    Load dashboard state from state file.

    Returns:
        dict: State data dictionary with MT5 connection status

    Raises:
        json.JSONDecodeError: If state file is invalid JSON
    """
    state_path = "dashboard/state.json"

    if not os.path.exists(state_path):
        logger.warning(f"State file not found: {state_path}")
        return {
            'collector_status': {
                'mt5_connected': False,
                'running': False
            }
        }

    try:
        with open(state_path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid state file: {e}")
        raise


def get_account_metrics():
    """
    Get account metrics from state file or return default values.

    Returns:
        tuple: (AccountMetrics instance, mt5_connected boolean)
    """
    state_data = load_state_data()
    mt5_connected = state_data.get('collector_status', {}).get('mt5_connected', False)

    if state_data and 'account' in state_data and state_data['account']:
        try:
            return AccountMetrics(**state_data['account']), mt5_connected
        except Exception as e:
            logger.error(f"Failed to create AccountMetrics from state: {e}")

    # Return default/zero values if no state data available
    return AccountMetrics(
        balance=0.0,
        equity=0.0,
        margin=0.0,
        margin_free=0.0,
        margin_level=0.0,
        profit=0.0,
        daily_pnl=0.0,
        daily_drawdown_pct=0.0,
        total_drawdown_pct=0.0,
        open_positions_count=0,
        last_update="MT5 not connected"
    ), mt5_connected


def get_positions():
    """
    Get open positions from state file or return empty list.

    Returns:
        list: List of Position objects
    """
    state_data = load_state_data()

    if state_data and 'positions' in state_data:
        try:
            positions_data = state_data['positions']
            if isinstance(positions_data, list):
                return [Position(**pos) for pos in positions_data]
        except Exception as e:
            logger.error(f"Failed to create Positions from state: {e}")

    # Return empty list if no state data available
    return []


def get_compliance_metrics():
    """
    Get compliance metrics from state file or return default values.

    Returns:
        ComplianceMetrics: Compliance metrics instance
    """
    state_data = load_state_data()

    if state_data and 'compliance' in state_data:
        try:
            compliance_data = state_data['compliance']
            # Extract values needed for ComplianceMetrics.create()
            daily_loss_pct = compliance_data.get('daily_loss_pct', 0.0)
            max_drawdown_pct = compliance_data.get('max_drawdown_pct', 0.0)
            daily_limit = compliance_data.get('daily_limit', 5.0)
            max_drawdown_limit = compliance_data.get('max_drawdown_limit', 10.0)

            return ComplianceMetrics.create(
                daily_loss_pct=daily_loss_pct,
                max_drawdown_pct=max_drawdown_pct,
                daily_limit=daily_limit,
                max_drawdown_limit=max_drawdown_limit
            )
        except Exception as e:
            logger.error(f"Failed to create ComplianceMetrics from state: {e}")

    # Return default/zero values if no state data available
    return ComplianceMetrics.create(
        daily_loss_pct=0.0,
        max_drawdown_pct=0.0,
        daily_limit=5.0,
        max_drawdown_limit=10.0
    )


def check_dashboard_health():
    """
    Perform health check for the dashboard service.

    Returns:
        dict: Health check results with status and checks
    """
    checks = {
        'state_file': False,
        'dashboard_dir': False,
        'mt5_connected': False,
        'collector_running': False
    }

    # Check if dashboard state file exists
    state_path = "dashboard/state.json"
    checks['state_file'] = os.path.exists(state_path)

    # Check if dashboard directory exists
    checks['dashboard_dir'] = os.path.exists("dashboard")

    # Check MT5 connection and collector status from state file
    if checks['state_file']:
        try:
            state_data = load_state_data()
            if state_data:
                # Check collector status
                collector_status = state_data.get('collector_status', {})
                checks['collector_running'] = collector_status.get('running', False)

                # Check if MT5 is connected (based on last update being recent)
                last_update = state_data.get('last_update')
                if last_update:
                    from datetime import datetime, timedelta
                    try:
                        last_update_time = datetime.fromisoformat(last_update)
                        # Consider MT5 connected if last update was within 30 seconds
                        checks['mt5_connected'] = (datetime.now() - last_update_time) < timedelta(seconds=30)
                    except:
                        checks['mt5_connected'] = False
        except Exception as e:
            logger.error(f"Error checking MT5 connection status: {e}")

    # Determine overall health status
    # - healthy: All basic checks pass (dashboard itself is working)
    # - degraded: Dashboard running but MT5 not connected or collector not running
    # - unhealthy: Critical failures (state file missing, dashboard dir missing)

    basic_healthy = checks['state_file'] and checks['dashboard_dir']
    data_healthy = checks['mt5_connected'] and checks['collector_running']

    if not basic_healthy:
        overall_status = 'unhealthy'
    elif not data_healthy:
        overall_status = 'degraded'
    else:
        overall_status = 'healthy'

    return {
        'status': overall_status,
        'mt5_connected': checks['mt5_connected'],
        'collector_running': checks['collector_running'],
        'checks': checks
    }


def register_routes(app):
    """
    Register all dashboard routes with the Flask application.

    Args:
        app: Flask application instance
    """
    @app.route('/api/health', methods=['GET'])
    def health():
        """
        Health check endpoint.

        Returns the current health status of the dashboard service.
        Used for monitoring and availability checks.

        Returns:
            JSON response with health status or error message
        """
        try:
            health_result = check_dashboard_health()
            status_code = 200 if health_result['status'] == 'healthy' else 503
            return jsonify(health_result), status_code

        except Exception as e:
            logger.error(f"Error performing health check: {e}")
            return jsonify({
                'status': 'error',
                'error': 'Failed to perform health check',
                'message': 'An internal error occurred. Please check server logs.'
            }), 500

    @app.route('/api/account', methods=['GET'])
    def account_metrics():
        """
        Account metrics endpoint.

        Returns current account metrics including balance, equity,
        drawdown, and daily P&L. Includes MT5 connection status.

        Returns:
            JSON response with account metrics or error message
        """
        try:
            metrics, mt5_connected = get_account_metrics()
            response = metrics.to_dict()
            response['mt5_connected'] = mt5_connected
            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error fetching account metrics: {e}")
            return jsonify({
                'error': 'Failed to fetch account metrics',
                'message': 'An internal error occurred. Please check server logs.',
                'mt5_connected': False
            }), 500

    @app.route('/api/positions', methods=['GET'])
    def positions():
        """
        Open positions endpoint.

        Returns list of all open trading positions with details
        including symbol, volume, profit, and entry/exit prices.

        Returns:
            JSON response with positions list or error message
        """
        try:
            positions = get_positions()
            return jsonify([pos.to_dict() for pos in positions]), 200

        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return jsonify({
                'error': 'Failed to fetch positions',
                'message': 'An internal error occurred. Please check server logs.'
            }), 500

    @app.route('/api/compliance', methods=['GET'])
    def compliance():
        """
        Compliance metrics endpoint.

        Returns current compliance metrics including daily loss limits,
        drawdown limits, and compliance status for prop firm trading rules.

        Returns:
            JSON response with compliance metrics or error message
        """
        try:
            metrics = get_compliance_metrics()
            return jsonify(metrics.to_dict()), 200

        except Exception as e:
            logger.error(f"Error fetching compliance metrics: {e}")
            return jsonify({
                'error': 'Failed to fetch compliance metrics',
                'message': 'An internal error occurred. Please check server logs.'
            }), 500

    logger.info("Dashboard routes registered successfully")
