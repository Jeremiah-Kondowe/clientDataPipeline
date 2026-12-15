import os
from pathlib import Path
from dotenv import load_dotenv

# Load variables from .env file if present
load_dotenv(override=True)

class Config:
    # Directory paths
    BASE_DIR = Path(__file__).resolve().parent
    RAW_INBOX_DIR = BASE_DIR / "data" / "inbox"
    ARCHIVE_DIR = BASE_DIR / "data" / "archive"
    OUTPUT_REPORTS_DIR = BASE_DIR / "reports"
    SCHEMA_FILE = BASE_DIR / "schema.sql"

    # AI Configuration
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")

    # PostgreSQL Database Configuration
    PG_HOST = os.getenv("PG_HOST", "localhost")
    PG_PORT = int(os.getenv("PG_PORT", 5432))
    PG_DATABASE = os.getenv("PG_DATABASE", "vula_warehouse")
    PG_USER = os.getenv("PG_USER", "postgres")
    PG_PASSWORD = os.getenv("PG_PASSWORD", "")

    # Business Rules
    MIN_HECTARAGE = float(os.getenv("MIN_HECTARAGE", 100.0))
    OUTPUT_EXCEL = "Vula_Agro_TargetClients_Automated.xlsx"

    # Whitelist of Aerial Sprayable Crops with Zambian Market Economics
    AERIAL_SPRAYABLE_CROPS = {
        "wheat": {"category": "Grain Broadacre", "loss_pct": 0.035, "price_per_mt": 450, "yield_mt": 7.0},
        "soya": {"category": "Grain Broadacre", "loss_pct": 0.035, "price_per_mt": 400, "yield_mt": 3.5},
        "soybeans": {"category": "Grain Broadacre", "loss_pct": 0.035, "price_per_mt": 400, "yield_mt": 3.5},
        "maize": {"category": "Cereal Broadacre", "loss_pct": 0.030, "price_per_mt": 150, "yield_mt": 9.0},
        "seed maize": {"category": "High-Value Seed", "loss_pct": 0.040, "price_per_mt": 800, "yield_mt": 5.0},
        "sugarcane": {"category": "Plantation Estate", "loss_pct": 0.050, "price_per_mt": 36, "yield_mt": 100.0},
        "barley": {"category": "Grain Broadacre", "loss_pct": 0.035, "price_per_mt": 420, "yield_mt": 6.5},
        "macadamia": {"category": "High-Density Tree", "loss_pct": 0.020, "price_per_mt": 3000, "yield_mt": 2.5},
        "tobacco": {"category": "Commercial Cash", "loss_pct": 0.030, "price_per_mt": 2500, "yield_mt": 2.8},
        "potatoes": {"category": "Intensive Tuber", "loss_pct": 0.030, "price_per_mt": 400, "yield_mt": 25.0},
        "lucerne": {"category": "Forage Crop", "loss_pct": 0.030, "price_per_mt": 200, "yield_mt": 15.0},
        "rice": {"category": "Wetland Grain", "loss_pct": 0.030, "price_per_mt": 500, "yield_mt": 5.0}
    }

# ==============================================================================
# TOP-LEVEL COMPATIBILITY ALIASES
# (Prevents ImportErrors if other modules import variables directly)
# ==============================================================================
BASE_DIR = Config.BASE_DIR
MIN_HECTARAGE = Config.MIN_HECTARAGE
AERIAL_SPRAYABLE_CROPS = Config.AERIAL_SPRAYABLE_CROPS
GEMINI_MODEL = Config.GEMINI_MODEL
GEMINI_API_KEY = Config.GEMINI_API_KEY
PG_HOST = Config.PG_HOST
PG_PORT = Config.PG_PORT
PG_DATABASE = Config.PG_DATABASE
PG_USER = Config.PG_USER
PG_PASSWORD = Config.PG_PASSWORD
OUTPUT_EXCEL = Config.OUTPUT_EXCEL
SCHEMA_FILE = Config.SCHEMA_FILE