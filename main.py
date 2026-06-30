import os
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import pandas as pd
import numpy as np

from app.config import BASE_DIR, MFCS, RDCS, SKUS, BOTTLENECKS
from app.simulation.generator import DataSimulator
from app.forecasting.model import DemandForecastingEngine
from app.inventory.optimizer import InventoryOptimizer
from app.routing.router import RouteOptimizer

app = FastAPI(
    title="FMCG Supply Chain Optimization API",
    description="Production-grade AI-driven Supply Chain engine for snacks & beverages in Tier-1 Metro West India (Mumbai/Pune).",
    version="1.0.0"
)

@app.get("/", response_class=HTMLResponse)
def read_root():
    static_file_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(static_file_path):
        with open(static_file_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>Dashboard frontend not found</h1>", status_code=404)

# Paths for persisting simulated data within sandboxed workspace
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
os.makedirs(DATA_DIR, exist_ok=True)
SALES_PATH = os.path.join(DATA_DIR, "sales_history.csv")
LOGISTICS_PATH = os.path.join(DATA_DIR, "logistics_logs.csv")

# In-memory caches for fast loading
_sales_cache = None
_logistics_cache = None

# Pydantic Schemas
class SimulationRequest(BaseModel):
    days: int = Field(default=365, ge=30, le=1000, description="Number of days of history to simulate.")
    start_date: str = Field(default="2025-01-01", description="Start date in YYYY-MM-DD format.")

class SimulationResponse(BaseModel):
    status: str
    message: str
    sales_records_count: int
    logistics_records_count: int
    unique_dates: int
    stockout_events_count: int
    saved_paths: Dict[str, str]

class ForecastRequest(BaseModel):
    mfc_id: Optional[str] = Field(default=None, description="Filter for specific MFC (e.g. MFC_COLABA). If null, forecasts for all.")
    sku_id: Optional[str] = Field(default=None, description="Filter for specific SKU (e.g. SKU_CHIPS_01). If null, forecasts for all.")
    horizon_days: int = Field(default=30, ge=1, le=90, description="Forecast horizon in days.")

class ForecastItem(BaseModel):
    date: str
    mfc_id: str
    sku_id: str
    forecast_demand: int
    method: str

class ForecastResponse(BaseModel):
    status: str
    forecasts: List[ForecastItem]
    metrics: Dict[str, Dict]

class InventoryStatusRequest(BaseModel):
    is_monsoon: bool = Field(default=False, description="Simulate active monsoon conditions (adds safety buffers).")

class InventoryItem(BaseModel):
    mfc_id: str
    mfc_name: str
    mfc_city: str
    sku_id: str
    sku_name: str
    sku_category: str
    current_stock: int
    safety_stock: int
    reorder_point: int
    reorder_required: int
    suggested_reorder_quantity: int
    stock_health: str
    is_festive_risk: int
    is_monsoon_risk: int

class InventoryResponse(BaseModel):
    status: str
    items: List[InventoryItem]

class RoutingRequest(BaseModel):
    start_node: str = Field(..., description="RDC origin node (e.g. RDC_BHIWANDI or RDC_CHAKAN).")
    destination_nodes: List[str] = Field(..., description="List of MFC target nodes.")
    active_delays: Optional[Dict[str, float]] = Field(default=None, description="Active bottleneck multipliers (e.g. {'SION_PANVEL_HIGHWAY': 2.5}).")
    is_monsoon: bool = Field(default=False, description="Active heavy monsoon travel penalty.")

class RouteSegment(BaseModel):
    from_node: str = Field(..., alias="from")
    to_node: str = Field(..., alias="to")
    distance_km: float
    travel_time_hours: float
    bottlenecks_crossed: List[str]

class RouteLeg(BaseModel):
    from_node: str = Field(..., alias="from")
    to_node: str = Field(..., alias="to")
    leg_path: List[str]
    leg_travel_time_hours: float
    leg_distance_km: float

class RoutingResponse(BaseModel):
    status: str
    origin: str
    delivery_sequence: List[str]
    total_travel_time_hours: float
    legs: List[RouteLeg]

# Helper to load dataset with caching
def load_datasets(auto_generate_if_missing: bool = True):
    global _sales_cache, _logistics_cache
    if _sales_cache is not None and _logistics_cache is not None:
        return _sales_cache, _logistics_cache
        
    if os.path.exists(SALES_PATH) and os.path.exists(LOGISTICS_PATH):
        _sales_cache = pd.read_csv(SALES_PATH)
        _logistics_cache = pd.read_csv(LOGISTICS_PATH)
        return _sales_cache, _logistics_cache
        
    if auto_generate_if_missing:
        # Run a baseline simulation if data does not exist
        simulator = DataSimulator()
        sales_df = simulator.generate_sales_history(days=365)
        logistics_df = simulator.generate_logistics_logs(days=365)
        
        sales_df.to_csv(SALES_PATH, index=False)
        logistics_df.to_csv(LOGISTICS_PATH, index=False)
        
        _sales_cache = sales_df
        _logistics_cache = logistics_df
        return _sales_cache, _logistics_cache
    else:
        raise HTTPException(status_code=400, detail="Data has not been simulated yet. Run /api/v1/simulate-data first.")

@app.post("/api/v1/simulate-data", response_model=SimulationResponse)
def simulate_data(payload: SimulationRequest):
    """
    Triggers the generation of 1-year (or custom length) high-fidelity localized supply chain datasets.
    Stores the resulting sales history and logistics transit logs locally.
    """
    try:
        simulator = DataSimulator()
        sales_df = simulator.generate_sales_history(days=payload.days, start_date_str=payload.start_date)
        logistics_df = simulator.generate_logistics_logs(start_date_str=payload.start_date, days=payload.days)
        
        # Save to sandboxed file structure
        sales_df.to_csv(SALES_PATH, index=False)
        logistics_df.to_csv(LOGISTICS_PATH, index=False)
        
        # Invalidate cache
        global _sales_cache, _logistics_cache
        _sales_cache = sales_df
        _logistics_cache = logistics_df
        
        return SimulationResponse(
            status="success",
            message="Data simulation completed successfully.",
            sales_records_count=len(sales_df),
            logistics_records_count=len(logistics_df),
            unique_dates=sales_df["date"].nunique(),
            stockout_events_count=int(sales_df["stockout_occurred"].sum()),
            saved_paths={
                "sales_history": SALES_PATH,
                "logistics_logs": LOGISTICS_PATH
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")

@app.post("/api/v1/forecast-demand", response_model=ForecastResponse)
def forecast_demand(payload: ForecastRequest):
    """
    Trains XGBoost predictive models on simulated historical data.
    Returns 30-day dynamic demand forecasts.
    """
    sales_df, _ = load_datasets()
    
    # Validation filters
    if payload.mfc_id and payload.mfc_id not in MFCS:
        raise HTTPException(status_code=400, detail=f"Invalid MFC ID. Choose from: {list(MFCS.keys())}")
    if payload.sku_id and payload.sku_id not in SKUS:
        raise HTTPException(status_code=400, detail=f"Invalid SKU ID. Choose from: {list(SKUS.keys())}")
        
    mfc_targets = [payload.mfc_id] if payload.mfc_id else list(MFCS.keys())
    sku_targets = [payload.sku_id] if payload.sku_id else list(SKUS.keys())
    
    engine = DemandForecastingEngine()
    forecasts = []
    metrics = {}
    
    try:
        # Train and forecast for each selected pairing
        for mfc_id in mfc_targets:
            for sku_id in sku_targets:
                engine.train_mfc_sku_model(sales_df, mfc_id, sku_id)
                mfc_sku_forecast = engine.forecast_mfc_sku(sales_df, mfc_id, sku_id, horizon_days=payload.horizon_days)
                
                # Append to response
                for f in mfc_sku_forecast:
                    forecasts.append(ForecastItem(
                        date=f["date"],
                        mfc_id=f["mfc_id"],
                        sku_id=f["sku_id"],
                        forecast_demand=f["forecast_demand"],
                        method=f["method"]
                    ))
                
                # Metric logging
                metric_key = f"{mfc_id}::{sku_id}"
                metrics[metric_key] = engine.metrics.get((mfc_id, sku_id), {})
                
        return ForecastResponse(
            status="success",
            forecasts=forecasts,
            metrics=metrics
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Demand forecasting failed: {str(e)}")

@app.post("/api/v1/inventory/status", response_model=InventoryResponse)
def inventory_status(payload: InventoryStatusRequest):
    """
    Calculates dynamic safety stock levels, ROPs, and stockout alerts.
    Factors in forecasting trends and active monsoon logistics constraints.
    """
    sales_df, logistics_df = load_datasets()
    
    # 1. Run 30-day forecast to determine future demand indicators
    engine = DemandForecastingEngine()
    forecasts = []
    
    try:
        # Get forecast for all MFCs and SKUs
        for mfc_id in MFCS.keys():
            for sku_id in SKUS.keys():
                engine.train_mfc_sku_model(sales_df, mfc_id, sku_id)
                mfc_sku_forecast = engine.forecast_mfc_sku(sales_df, mfc_id, sku_id, horizon_days=30)
                forecasts.extend(mfc_sku_forecast)
                
        # 2. Get current state summary
        simulator = DataSimulator()
        current_state = simulator.generate_current_state(sales_df, logistics_df)
        
        # 3. Optimize inventory
        optimizer = InventoryOptimizer()
        optimized_inventory = optimizer.optimize_inventory_status(
            current_state=current_state,
            forecast_df=forecasts,
            is_monsoon=payload.is_monsoon
        )
        
        response_items = []
        for item in optimized_inventory:
            response_items.append(InventoryItem(**item))
            
        return InventoryResponse(
            status="success",
            items=response_items
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inventory optimization failed: {str(e)}")

@app.post("/api/v1/routes/optimize", response_model=RoutingResponse)
def optimize_routes(payload: RoutingRequest):
    """
    Calculates optimal dispatch transit sequences from RDCs to multiple destination MFCs.
    Considers active highway bottlenecks, toll gate delays, and monsoon impacts.
    """
    # Validation
    if payload.start_node not in RDCS:
        raise HTTPException(status_code=400, detail=f"Start node must be a valid RDC ID: {list(RDCS.keys())}")
        
    for mfc_id in payload.destination_nodes:
        if mfc_id not in MFCS:
            raise HTTPException(status_code=400, detail=f"Destination nodes must be valid MFC IDs: {list(MFCS.keys())}")
            
    # Normalize active delays input: ensure all bottleneck IDs exist
    if payload.active_delays:
        for b_id in payload.active_delays.keys():
            if b_id not in BOTTLENECKS:
                raise HTTPException(status_code=400, detail=f"Invalid bottleneck ID: {b_id}. Choose from: {list(BOTTLENECKS.keys())}")
                
    try:
        router = RouteOptimizer()
        result = router.optimize_delivery_sequence(
            rdc_id=payload.start_node,
            mfc_ids=payload.destination_nodes,
            active_delays=payload.active_delays,
            is_monsoon=payload.is_monsoon
        )
        
        if result["status"] == "success":
            legs_pydantic = []
            for leg in result["legs"]:
                legs_pydantic.append(RouteLeg(
                    **{
                        "from": leg["from"],
                        "to": leg["to"],
                        "leg_path": leg["leg_path"],
                        "leg_travel_time_hours": leg["leg_travel_time_hours"],
                        "leg_distance_km": leg["leg_distance_km"]
                    }
                ))
                
            return RoutingResponse(
                status="success",
                origin=payload.start_node,
                delivery_sequence=result["delivery_sequence"],
                total_travel_time_hours=result["total_travel_time_hours"],
                legs=legs_pydantic
            )
        else:
            raise HTTPException(status_code=500, detail=f"Routing optimization failed: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Routing service error: {str(e)}")
