import pytest
from fastapi.testclient import TestClient
from web.main import app
from web.services.discovery_runner import DiscoveryRunner
from web.services.strategy_builder import StrategyBuilderService

client = TestClient(app)

def test_discovery_launch_error_leakage(monkeypatch):
    def mock_start_discovery(*args, **kwargs):
        raise Exception("Sensitive database credential leakage: DB_PASS=secret123")

    monkeypatch.setattr("web.api.discovery.get_discovery_runner", lambda: DiscoveryRunner())
    monkeypatch.setattr(DiscoveryRunner, "start_discovery", mock_start_discovery)

    response = client.post("/api/discovery/launch", json={
        "category": "crypto",
        "timeframe": "H1",
        "run_backtest": False
    })

    assert response.status_code == 500
    assert "Sensitive database credential leakage" not in response.json()["detail"]
    assert response.json()["detail"] == "An internal error occurred while launching discovery"

def test_results_query_error_leakage(monkeypatch):
    def mock_get_results_service(*args, **kwargs):
        class MockService:
            def get_strategies(self, *args, **kwargs):
                raise Exception("Sensitive stack trace info")
        return MockService()

    monkeypatch.setattr("web.api.results.get_results_service", mock_get_results_service)

    response = client.get("/api/results?timeframe=H1")

    assert response.status_code == 500
    assert "Sensitive stack trace info" not in response.json()["detail"]
    assert response.json()["detail"] == "An internal error occurred while querying strategies"

def test_strategy_indicators_error_leakage(monkeypatch):
    def mock_get_indicators(*args, **kwargs):
        raise Exception("DB connection failed to 10.0.0.5:5432")

    monkeypatch.setattr(StrategyBuilderService, "get_indicators", mock_get_indicators)

    response = client.get("/api/strategy/indicators")

    assert response.status_code == 500
    assert "DB connection failed" not in response.json()["detail"]
    assert response.json()["detail"] == "An internal error occurred while retrieving indicators"

def test_strategy_backtest_error_leakage(monkeypatch):
    def mock_run_backtest(*args, **kwargs):
        raise Exception("Failed to execute process /bin/sh")

    monkeypatch.setattr(StrategyBuilderService, "run_backtest", mock_run_backtest)

    response = client.post("/api/strategy/backtest", json={
        "symbol": "EURUSD",
        "timeframe": "H1",
        "bars": 500
    })

    assert response.status_code == 200 # It returns 200 with success=False
    assert response.json()["success"] == False
    assert "Failed to execute" not in response.json()["error"]
    assert response.json()["error"] == "An internal error occurred while running the backtest"

def test_websocket_error_leakage(monkeypatch):
    import asyncio
    from fastapi.websockets import WebSocket

    async def mock_accept(self, *args, **kwargs):
        pass

    async def mock_send_json(self, data):
        # We simulate that the first send (connection) works
        if data.get("type") == "connection":
            return
        # And the second send (progress) works
        if data.get("type") == "progress":
            return
        # We capture the error message to check it
        if data.get("type") == "error":
            self._captured_error = data
            return

    async def mock_sleep(*args, **kwargs):
        # Raise an exception during sleep to trigger the error handler
        raise Exception("Sensitive WS secret: password123")

    async def mock_close(self, *args, **kwargs):
        pass

    monkeypatch.setattr(WebSocket, "accept", mock_accept)
    monkeypatch.setattr(WebSocket, "send_json", mock_send_json)
    monkeypatch.setattr(WebSocket, "close", mock_close)
    monkeypatch.setattr(asyncio, "sleep", mock_sleep)

    from web.services.progress_monitor import ProgressMonitor, ProgressUpdate, DiscoveryStage

    def mock_get_progress_update(self, run_id):
        return ProgressUpdate(
            run_id=run_id,
            current_stage=DiscoveryStage.INITIALIZATION,
            overall_progress=0.0
        )

    monkeypatch.setattr(ProgressMonitor, "get_progress_update", mock_get_progress_update)

    # We can't easily test the websocket directly with TestClient like this because of the infinite loop
    # Let's test the exception handling logic directly

    from web.main import websocket_progress

    # Create a mock websocket
    class MockWS:
        def __init__(self):
            self._captured_error = None
        async def accept(self): pass
        async def send_json(self, data):
            if data.get("type") == "error":
                self._captured_error = data
        async def close(self): pass

    ws = MockWS()

    # Run the coroutine until the exception is caught
    loop = asyncio.get_event_loop()
    loop.run_until_complete(websocket_progress(ws, run_id="test1234"))

    assert ws._captured_error is not None
    assert "password123" not in ws._captured_error["message"]
    assert ws._captured_error["message"] == "An internal error occurred during progress monitoring"
