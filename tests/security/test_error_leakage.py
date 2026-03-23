import pytest
from fastapi.testclient import TestClient
from web.main import app

# Tests specifically for making sure Exceptions aren't leaked in our API responses

client = TestClient(app)

@pytest.fixture
def mock_db_error(mocker):
    """Mocks the DB service to throw an exception that might contain sensitive info."""
    mock = mocker.patch('web.api.results.ResultsService')
    # Use side_effect to raise an Exception when get_strategies is called
    mock.return_value.__enter__.return_value.query_strategies.side_effect = Exception("SENSITIVE_DB_CREDENTIALS_AND_SQL_QUERY_INFO_LEAKED_HERE")
    return mock

def test_results_api_does_not_leak_exception(mock_db_error):
    """Test that a 500 internal server error from the results API doesn't leak exception messages."""
    response = client.get("/api/results/")

    # It should be a 500 error
    assert response.status_code == 500

    # And the response JSON should NOT contain the exception string
    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_DB_CREDENTIALS" not in response_json["detail"]
    assert response_json["detail"] == "Failed to query strategies due to an internal error."

@pytest.fixture
def mock_strategy_error(mocker):
    """Mocks the strategy builder to throw an exception."""
    mock = mocker.patch('web.services.strategy_builder.StrategyBuilderService')
    mock.get_indicators.side_effect = Exception("SENSITIVE_FILE_PATH_LEAKED_HERE")
    return mock

def test_strategy_api_does_not_leak_exception(mock_strategy_error):
    """Test that a 500 internal server error from the strategy API doesn't leak exception messages."""
    response = client.get("/api/strategy/indicators")

    assert response.status_code == 500

    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_FILE_PATH" not in response_json["detail"]
    assert response_json["detail"] == "Failed to get indicators due to an internal error."

@pytest.fixture
def mock_discovery_error(mocker):
    """Mocks the discovery runner to throw an exception."""
    mock = mocker.patch('web.api.discovery.DiscoveryRunner')
    mock.return_value.start_discovery.side_effect = Exception("SENSITIVE_DISCOVERY_PROCESS_INFO_LEAKED_HERE")
    return mock

def test_discovery_api_does_not_leak_exception(mock_discovery_error):
    """Test that a 500 internal server error from the discovery API doesn't leak exception messages."""
    response = client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1", "run_backtest": False})

    assert response.status_code == 500

    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_DISCOVERY_PROCESS" not in response_json["detail"]
    assert response_json["detail"] == "Failed to launch discovery due to an internal error."
