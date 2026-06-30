import os

# Base directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Pilot Scenario Settings (Option B: Snacks & Beverages in Tier-1 Metro West India)
REGION = "West India"
CITIES = ["Mumbai", "Pune"]

# Distribution Centers (RDCs)
RDCS = {
    "RDC_BHIWANDI": {
        "name": "Bhiwandi Mega RDC",
        "city": "Mumbai",
        "lat": 19.2952,
        "lon": 73.0712
    },
    "RDC_CHAKAN": {
        "name": "Chakan Industrial RDC",
        "city": "Pune",
        "lat": 18.7611,
        "lon": 73.8576
    }
}

# Micro-Fulfillment Centers (MFCs)
MFCS = {
    "MFC_COLABA": {
        "name": "Colaba Quick-Commerce MFC",
        "city": "Mumbai",
        "area": "South Mumbai",
        "lat": 18.9067,
        "lon": 72.8147,
        "parent_rdc": "RDC_BHIWANDI",
        "base_lead_time_hours": 3.0
    },
    "MFC_ANDHERI": {
        "name": "Andheri West MFC",
        "city": "Mumbai",
        "area": "Western Suburbs",
        "lat": 19.1136,
        "lon": 72.8697,
        "parent_rdc": "RDC_BHIWANDI",
        "base_lead_time_hours": 2.0
    },
    "MFC_BANDRA": {
        "name": "Bandra Kurla MFC",
        "city": "Mumbai",
        "area": "Bandra/West Suburbs",
        "lat": 19.0596,
        "lon": 72.8295,
        "parent_rdc": "RDC_BHIWANDI",
        "base_lead_time_hours": 2.5
    },
    "MFC_THANE": {
        "name": "Thane Ghodbunder MFC",
        "city": "Mumbai",
        "area": "Thane",
        "lat": 19.2183,
        "lon": 72.9781,
        "parent_rdc": "RDC_BHIWANDI",
        "base_lead_time_hours": 1.5
    },
    "MFC_DECCAN": {
        "name": "Deccan Gymkhana MFC",
        "city": "Pune",
        "area": "Central Pune",
        "lat": 18.5162,
        "lon": 73.8427,
        "parent_rdc": "RDC_CHAKAN",
        "base_lead_time_hours": 2.0
    },
    "MFC_VIMAN": {
        "name": "Viman Nagar MFC",
        "city": "Pune",
        "area": "East Pune",
        "lat": 18.5679,
        "lon": 73.9143,
        "parent_rdc": "RDC_CHAKAN",
        "base_lead_time_hours": 1.5
    }
}

# SKUs in Snacks & Beverages category
SKUS = {
    "SKU_CHIPS_01": {
        "name": "Classic Salted Potato Chips 150g",
        "category": "Snacks",
        "price": 40.0,
        "holding_cost_per_unit_day": 0.1,
        "stockout_penalty_per_unit": 50.0
    },
    "SKU_NACHOS_02": {
        "name": "Cheese Nacho Chips 150g",
        "category": "Snacks",
        "price": 60.0,
        "holding_cost_per_unit_day": 0.15,
        "stockout_penalty_per_unit": 70.0
    },
    "SKU_COLA_03": {
        "name": "Diet Cola Can 330ml",
        "category": "Beverages",
        "price": 40.0,
        "holding_cost_per_unit_day": 0.05,
        "stockout_penalty_per_unit": 45.0
    },
    "SKU_ENERGY_04": {
        "name": "Premium Energy Drink 250ml",
        "category": "Beverages",
        "price": 110.0,
        "holding_cost_per_unit_day": 0.2,
        "stockout_penalty_per_unit": 130.0
    }
}

# Seasonal & Festive Event Settings
FESTIVE_EVENTS = {
    "GANESH_CHATURTHI": {
        "name": "Ganesh Chaturthi",
        "approx_days_of_year": list(range(240, 251)),  # Roughly late August / September (e.g. days 240-250)
        "multiplier": 3.0,
        "impact_radius_days": 5
    },
    "DIWALI": {
        "name": "Diwali",
        "approx_days_of_year": list(range(300, 311)),  # Roughly late October / November (e.g. days 300-310)
        "multiplier": 4.0,
        "impact_radius_days": 7
    }
}

# Route bottlenecks / delay multipliers
BOTTLENECKS = {
    "SION_PANVEL_HIGHWAY": {"base_delay_factor": 1.8, "description": "High traffic zone entering Mumbai"},
    "WESTERN_EXPRESS_HIGHWAY": {"base_delay_factor": 2.2, "description": "Severe peak hour congestion"},
    "PUNE_BYPASS": {"base_delay_factor": 1.5, "description": "Moderate to high industrial traffic"},
    "EXPRESSWAY_TOLL": {"base_delay_factor": 1.3, "description": "Toll plaza queue delay"}
}

# Default safety factor for service levels
# 95% service level = Z-score of 1.65
# 99% service level = Z-score of 2.33
DEFAULT_SERVICE_LEVEL_Z = 1.96  # ~97.5% service level
