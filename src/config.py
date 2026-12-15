from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BRONZE_DIR = BASE_DIR / "data" / "bronze"
SILVER_DIR = BASE_DIR / "data" / "silver"
GOLD_DIR = BASE_DIR / "data" / "gold"

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DEFAULT_START_DATE = "2025-01-01"
LOOKBACK_DAYS = 5
API_LAG_DAYS = 5

DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "et0_fao_evapotranspiration",
]

COMUNAS = [
    {"comuna": "Chillán", "region": "Ñuble", "lat": -36.6066, "lon": -72.1034},
    {"comuna": "Yungay", "region": "Ñuble", "lat": -37.1206, "lon": -72.0139},
    {"comuna": "San Carlos", "region": "Ñuble", "lat": -36.4247, "lon": -71.9581},
    {"comuna": "Los Ángeles", "region": "Biobío", "lat": -37.4689, "lon": -72.3527},
    {"comuna": "Concepción", "region": "Biobío", "lat": -36.8201, "lon": -73.0444},
]
