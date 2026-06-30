import pytest
from app.routing.router import RouteOptimizer

def test_route_building():
    router = RouteOptimizer()
    assert len(router.graph.nodes) > 0
    assert len(router.graph.edges) > 0

def test_optimize_single_route():
    router = RouteOptimizer()
    result = router.optimize_route("RDC_BHIWANDI", "MFC_COLABA")
    
    assert result["status"] == "success"
    assert result["start"] == "RDC_BHIWANDI"
    assert result["end"] == "MFC_COLABA"
    assert "MFC_COLABA" in result["optimal_path"]
    assert result["total_distance_km"] > 0
    assert result["total_travel_time_hours"] > 0

def test_dynamic_delays_routing():
    router = RouteOptimizer()
    
    # Base route time
    base_res = router.optimize_route("RDC_BHIWANDI", "MFC_COLABA")
    
    # Apply severe bottleneck delay to Sion-Panvel Highway (e.g. 5.0x delay multiplier)
    delayed_res = router.optimize_route(
        start_node="RDC_BHIWANDI",
        end_node="MFC_COLABA",
        active_delays={"SION_PANVEL_HIGHWAY": 5.0}
    )
    
    assert delayed_res["total_travel_time_hours"] > base_res["total_travel_time_hours"]

def test_optimize_delivery_sequence():
    router = RouteOptimizer()
    mfc_targets = ["MFC_THANE", "MFC_ANDHERI", "MFC_COLABA"]
    
    result = router.optimize_delivery_sequence(
        rdc_id="RDC_BHIWANDI",
        mfc_ids=mfc_targets
    )
    
    assert result["status"] == "success"
    assert result["delivery_sequence"][0] == "RDC_BHIWANDI"
    # Ensure all target MFCs are in the route sequence
    for mfc in mfc_targets:
        assert mfc in result["delivery_sequence"]
    assert len(result["legs"]) == len(mfc_targets)
