import pytest
import os
import shutil
from fastapi.testclient import TestClient
from app.main import app, DATA_DIR, SALES_PATH, LOGISTICS_PATH

@pytest.fixture(scope="module", autouse=True)
def setup_and_teardown_data_dir():
    # Back up existing files if any
    backup_sales = SALES_PATH + ".bak" if os.path.exists(SALES_PATH) else None
    backup_logs = LOGISTICS_PATH + ".bak" if os.path.exists(LOGISTICS_PATH) else None
    
    if backup_sales:
        shutil.copy2(SALES_PATH, backup_sales)
    if backup_logs:
        shutil.copy2(LOGISTICS_PATH, backup_logs)
        
    yield # Run tests
    
    # Restore backups or clean up
    if os.path.exists(SALES_PATH):
        os.remove(SALES_PATH)
    if os.path.exists(LOGISTICS_PATH):
        os.remove(LOGISTICS_PATH)
        
    if backup_sales:
        shutil.move(backup_sales, SALES_PATH)
    if backup_logs:
        shutil.move(backup_logs, LOGISTICS_PATH)

def test_read_root():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "FMCG Supply Chain Optimization Dashboard" in response.text

def test_api_simulate_data():
    client = TestClient(app)
    # Simulate a small dataset of 60 days
    response = client.post("/api/v1/simulate-data", json={"days": 60, "start_date": "2025-01-01"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["sales_records_count"] > 0
    assert data["logistics_records_count"] > 0

def test_api_forecast_demand():
    client = TestClient(app)
    # Make sure data is generated first
    client.post("/api/v1/simulate-data", json={"days": 60, "start_date": "2025-01-01"})
    
    response = client.post("/api/v1/forecast-demand", json={
        "mfc_id": "MFC_COLABA",
        "sku_id": "SKU_CHIPS_01",
        "horizon_days": 10
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert len(data["forecasts"]) == 10
    assert "metrics" in data

def test_api_inventory_status():
    client = TestClient(app)
    # Make sure data is generated first
    client.post("/api/v1/simulate-data", json={"days": 60, "start_date": "2025-01-01"})
    
    response = client.post("/api/v1/inventory/status", json={"is_monsoon": True})
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert len(data["items"]) > 0
    # Check schema
    first_item = data["items"][0]
    assert "mfc_id" in first_item
    assert "sku_id" in first_item
    assert "safety_stock" in first_item
    assert "reorder_point" in first_item
    assert "stock_health" in first_item

def test_api_routes_optimize():
    client = TestClient(app)
    response = client.post("/api/v1/routes/optimize", json={
        "start_node": "RDC_BHIWANDI",
        "destination_nodes": ["MFC_COLABA", "MFC_THANE"],
        "active_delays": {"SION_PANVEL_HIGHWAY": 2.0},
        "is_monsoon": True
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["origin"] == "RDC_BHIWANDI"
    assert len(data["delivery_sequence"]) >= 3
    assert data["total_travel_time_hours"] > 0
    assert len(data["legs"]) == 2
