
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
import os

# Set dummy env vars for testing
os.environ['API_KEY'] = 'test_key'
os.environ['SYMBOLS'] = 'XAUUSD'
os.environ['THRESHOLDS'] = 'XAUUSD:0.1'
os.environ['WINDOW_SEC'] = '5'
os.environ['DEDUP_SEC'] = '10'

from app.main import app, price_data

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_price_data():
    price_data['XAUUSD'].clear()

def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_ingest_unauthorized():
    response = client.post("/ingest/mt4", headers={"Authorization": "Bearer wrong_key"}, json={})
    assert response.status_code == 401

def test_ingest_bad_symbol():
    response = client.post("/ingest/mt4", headers={"Authorization": "Bearer test_key"}, json={"symbol": "EURUSD", "bid": 1, "ask": 1, "ts": 1, "broker": ""})
    assert response.status_code == 400

@patch('app.main.send_notification', new_callable=AsyncMock)
def test_threshold_trigger(mock_send_notification):
    headers = {"Authorization": "Bearer test_key"}
    
    # Not enough data to trigger
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100, "ask": 100, "ts": 1, "broker": ""})
    mock_send_notification.assert_not_called()

    # Price increases over threshold
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100.2, "ask": 100.2, "ts": 2, "broker": ""})
    mock_send_notification.assert_called_once()
    
    # Reset mock
    mock_send_notification.reset_mock()
    
    # Price decreases over threshold
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100, "ask": 100, "ts": 3, "broker": ""})
    mock_send_notification.assert_called_once()

@patch('app.main.send_notification', new_callable=AsyncMock)
def test_deduplication(mock_send_notification):
    headers = {"Authorization": "Bearer test_key"}
    
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100, "ask": 100, "ts": 1, "broker": ""})
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100.2, "ask": 100.2, "ts": 2, "broker": ""})
    mock_send_notification.assert_called_once()
    
    # Another increase, should be deduplicated
    client.post("/ingest/mt4", headers=headers, json={"symbol": "XAUUSD", "bid": 100.3, "ask": 100.3, "ts": 3, "broker": ""})
    mock_send_notification.assert_called_once() # Still called once
