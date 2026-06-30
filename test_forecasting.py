import pytest
import pandas as pd
from app.simulation.generator import DataSimulator
from app.forecasting.model import DemandForecastingEngine

def test_forecasting_engine():
    # Generate 60 days of historical sales
    sim = DataSimulator(seed=42)
    sales_df = sim.generate_sales_history(days=60)
    
    engine = DemandForecastingEngine()
    mfc_id = "MFC_COLABA"
    sku_id = "SKU_CHIPS_01"
    
    # Train the model
    engine.train_mfc_sku_model(sales_df, mfc_id, sku_id)
    
    assert (mfc_id, sku_id) in engine.models
    assert (mfc_id, sku_id) in engine.metrics
    metrics = engine.metrics[(mfc_id, sku_id)]
    assert metrics["status"] == "trained"
    assert "rmse" in metrics
    assert "mae" in metrics
    
    # Generate forecast
    forecasts = engine.forecast_mfc_sku(sales_df, mfc_id, sku_id, horizon_days=15)
    
    assert isinstance(forecasts, list)
    assert len(forecasts) == 15
    for f in forecasts:
        assert f["mfc_id"] == mfc_id
        assert f["sku_id"] == sku_id
        assert "date" in f
        assert "forecast_demand" in f
        assert isinstance(f["forecast_demand"], int)
        assert f["forecast_demand"] >= 0

def test_forecasting_fallback():
    # If sales history is very short (less than 30 days), fallback seasonal average should trigger
    sim = DataSimulator(seed=42)
    sales_df = sim.generate_sales_history(days=15)
    
    engine = DemandForecastingEngine()
    mfc_id = "MFC_COLABA"
    sku_id = "SKU_CHIPS_01"
    
    engine.train_mfc_sku_model(sales_df, mfc_id, sku_id)
    
    metrics = engine.metrics[(mfc_id, sku_id)]
    assert metrics["status"] == "insufficient_data"
    
    forecasts = engine.forecast_mfc_sku(sales_df, mfc_id, sku_id, horizon_days=10)
    assert len(forecasts) == 10
    assert forecasts[0]["method"] == "fallback_seasonal_average"
