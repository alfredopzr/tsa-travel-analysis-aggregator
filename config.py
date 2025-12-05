"""
Configuration file for TSA prediction system
"""

# API Keys (add your own)
OPENWEATHER_API_KEY = "61e494f16cb14c4f24472f7f0c5e7bf1"  # Get free key at https://openweathermap.org/api
GOOGLE_TRENDS_ENABLED = False  # Set to True to enable (may have network restrictions)

# Data sources
TSA_DATA_URL = "https://www.tsa.gov/travel/passenger-volumes"
EIA_GAS_PRICE_URL = "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=pet&s=emm_epm0_pte_nus_dpg&f=w"

# Major US airport hubs (top 20 by traffic)
MAJOR_AIRPORTS = {
    "ATL": {"name": "Atlanta", "weight": 0.12},
    "DFW": {"name": "Dallas", "weight": 0.08},
    "DEN": {"name": "Denver", "weight": 0.075},
    "ORD": {"name": "Chicago O'Hare", "weight": 0.07},
    "LAX": {"name": "Los Angeles", "weight": 0.09},
    "CLT": {"name": "Charlotte", "weight": 0.055},
    "MCO": {"name": "Orlando", "weight": 0.055},
    "LAS": {"name": "Las Vegas", "weight": 0.052},
    "PHX": {"name": "Phoenix", "weight": 0.048},
    "MIA": {"name": "Miami", "weight": 0.047},
    "SEA": {"name": "Seattle", "weight": 0.045},
    "IAH": {"name": "Houston", "weight": 0.043},
    "JFK": {"name": "New York JFK", "weight": 0.042},
    "EWR": {"name": "Newark", "weight": 0.041},
    "FLL": {"name": "Fort Lauderdale", "weight": 0.04},
    "MSP": {"name": "Minneapolis", "weight": 0.038},
    "SFO": {"name": "San Francisco", "weight": 0.037},
    "DTW": {"name": "Detroit", "weight": 0.036},
    "BOS": {"name": "Boston", "weight": 0.035},
    "SLC": {"name": "Salt Lake City", "weight": 0.034}
}

# Airport IATA to city mapping for weather
AIRPORT_COORDS = {
    "ATL": (33.6407, -84.4277),
    "DFW": (32.8998, -97.0403),
    "DEN": (39.8561, -104.6737),
    "ORD": (41.9742, -87.9073),
    "LAX": (33.9416, -118.4085),
    "CLT": (35.2140, -80.9431),
    "MCO": (28.4312, -81.3081),
    "LAS": (36.0840, -115.1537),
    "PHX": (33.4352, -112.0101),
    "MIA": (25.7959, -80.2870),
    "SEA": (47.4502, -122.3088),
    "IAH": (29.9902, -95.3368),
    "JFK": (40.6413, -73.7781),
    "EWR": (40.6895, -74.1745),
    "FLL": (26.0742, -80.1506),
    "MSP": (44.8848, -93.2223),
    "SFO": (37.6213, -122.3790),
    "DTW": (42.2162, -83.3554),
    "BOS": (42.3656, -71.0096),
    "SLC": (40.7899, -111.9791)
}

# Feature weights for prediction model (will be tuned via backtesting)
INITIAL_WEIGHTS = {
    "historical_avg": 0.50,      # Base historical average
    "yoy_growth": 0.25,           # Year-over-year growth trend
    "weather_impact": 0.15,       # Weather severity
    "google_trends": 0.05,        # Search interest
    "gas_prices": 0.05            # Economic indicator
}

# Database
DB_PATH = "tsa_data.db"

# Backtesting parameters
BACKTEST_START_YEAR = 2019
BACKTEST_END_YEAR = 2024

# Data collection preferences
USE_REAL_TSA_DATA = True  # Set to False to always use sample data
FALLBACK_TO_SAMPLE_DATA = True  # If True, use sample data if real data fetch fails
