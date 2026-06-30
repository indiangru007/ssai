import pytest
import pandas as pd
from app.simulation.generator import DataSimulator

def test_generate_sales_history():
    sim = DataSimulator(seed=101)
    # Generate a small sample of 30 days
    df = sim.generate_sales_history(days=30)
    
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    
    required_cols = [
        "date", "day_of_year", "day_of_week", "mfc_id", "sku_id",
        "mfc_city", "sku_name", "category", "actual_demand", 
        "units_sold", "unmet_demand", "stockout_occurred", 
        "is_festive", "is_monsoon"
    ]
    for col in required_cols:
        assert col in df.columns, f"Missing column: {col}"
        
    # Check if demand and units_sold are non-negative integers
    assert (df["actual_demand"] >= 0).all()
    assert (df["units_sold"] >= 0).all()
    assert (df["unmet_demand"] >= 0).all()

def test_festive_multiplier():
    sim = DataSimulator()
    # Check peak day of Ganesh Chaturthi (day 245 is peak, approx_days = 240-250)
    mult_peak_gc = sim._get_festive_multiplier(245)
    mult_normal = sim._get_festive_multiplier(100) # Day 100 is normal
    
    assert mult_peak_gc > 1.5
    assert mult_normal == 1.0

def test_generate_logistics_logs():
    sim = DataSimulator(seed=101)
    df = sim.generate_logistics_logs(days=15)
    
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    
    required_cols = [
        "trip_id", "date", "rdc_id", "mfc_id", "mfc_city",
        "base_duration_hours", "actual_duration_hours", 
        "delay_hours", "bottlenecks", "delay_reason"
    ]
    for col in required_cols:
        assert col in df.columns, f"Missing column: {col}"

def test_generate_current_state():
    sim = DataSimulator(seed=102)
    sales_df = sim.generate_sales_history(days=60)
    logistics_df = sim.generate_logistics_logs(days=60)
    
    state = sim.generate_current_state(sales_df, logistics_df)
    
    assert isinstance(state, list)
    assert len(state) > 0
    
    sample = state[0]
    required_keys = [
        "mfc_id", "sku_id", "mean_daily_demand", "std_daily_demand",
        "total_stockouts", "days_monitored", "mean_lead_time_hours",
        "std_lead_time_hours", "mean_lead_time_days", "std_lead_time_days",
        "current_stock"
    ]
    for key in required_keys:
        assert key in sample, f"Missing key in state summary: {key}"
