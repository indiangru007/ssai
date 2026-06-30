import pytest
from app.inventory.optimizer import InventoryOptimizer

def test_calculate_safety_stock_scaling():
    opt = InventoryOptimizer()
    
    # Baseline stats
    mean_d = 100.0
    std_d = 15.0
    mean_lt = 2.0 / 24.0 # 2 hours in days
    std_lt = 0.5 / 24.0
    
    # Calculate base safety stock
    base_ss = opt.calculate_safety_stock(
        mean_daily_demand=mean_d,
        std_daily_demand=std_d,
        mean_lead_time_days=mean_lt,
        std_lead_time_days=std_lt,
        is_festive_period=False,
        is_monsoon_period=False
    )
    
    # Calculate safety stock with monsoon risk
    monsoon_ss = opt.calculate_safety_stock(
        mean_daily_demand=mean_d,
        std_daily_demand=std_d,
        mean_lead_time_days=mean_lt,
        std_lead_time_days=std_lt,
        is_festive_period=False,
        is_monsoon_period=True
    )
    
    # Calculate safety stock with festive risk
    festive_ss = opt.calculate_safety_stock(
        mean_daily_demand=mean_d,
        std_daily_demand=std_d,
        mean_lead_time_days=mean_lt,
        std_lead_time_days=std_lt,
        is_festive_period=True,
        is_monsoon_period=False
    )
    
    assert monsoon_ss > base_ss
    assert festive_ss > base_ss
    assert festive_ss > monsoon_ss # Festive multiplier is higher (+1.0 vs +0.5)

def test_calculate_reorder_point():
    opt = InventoryOptimizer()
    rop = opt.calculate_reorder_point(mean_daily_demand=100, mean_lead_time_days=0.5, safety_stock=20)
    # ROP = 100 * 0.5 + 20 = 70
    assert rop == 70.0

def test_optimize_inventory_status():
    opt = InventoryOptimizer()
    
    # Mock current state
    mock_state = [{
        "mfc_id": "MFC_COLABA",
        "sku_id": "SKU_CHIPS_01",
        "mean_daily_demand": 80.0,
        "std_daily_demand": 10.0,
        "mean_lead_time_days": 3.0 / 24.0, # 3 hours
        "std_lead_time_days": 0.5 / 24.0,
        "current_stock": 5, # low stock, should trigger reorder
        "total_stockouts": 2,
        "days_monitored": 30,
        "mean_lead_time_hours": 3.0,
        "std_lead_time_hours": 0.5
    }]
    
    # Mock forecasts (30 days of 100 units/day)
    mock_forecasts = []
    for d in range(30):
        mock_forecasts.append({
            "date": f"2025-01-{d+1:02d}",
            "mfc_id": "MFC_COLABA",
            "sku_id": "SKU_CHIPS_01",
            "forecast_demand": 100,
            "method": "mock"
        })
        
    results = opt.optimize_inventory_status(mock_state, mock_forecasts)
    
    assert len(results) == 1
    res = results[0]
    assert res["mfc_id"] == "MFC_COLABA"
    assert res["sku_id"] == "SKU_CHIPS_01"
    assert res["reorder_required"] == 1
    # Suggested reorder qty covers next 7 days of forecast = 7 * 100 = 700
    assert res["suggested_reorder_quantity"] == 700
    assert res["stock_health"] in ["CRITICAL_STOCKOUT", "UNDER_SAFETY_STOCK", "REORDER_ZONE"]
