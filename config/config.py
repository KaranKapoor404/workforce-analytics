import os

# ── PATHS ──────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_RAW     = os.path.join(BASE_DIR, "data", "raw", "enterprise_data.xlsx")
REPORTS_DIR  = os.path.join(BASE_DIR, "output", "reports")
CHARTS_DIR   = os.path.join(BASE_DIR, "output", "charts")
LOGS_DIR     = os.path.join(BASE_DIR, "output", "logs")

# ── DATABASE ───────────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",
    "database": "workforce_analytics",
}

# ── ANALYTICS ──────────────────────────────────────────────────────────────
ZSCORE_THRESHOLD = 3.0
IQR_MULTIPLIER   = 1.5
FORECAST_MONTHS  = 6

# ── CHART STYLE ────────────────────────────────────────────────────────────
STYLE_COLOR = "#2C3E50"
ACCENT      = "#2980B9"
COLORS      = ["#2980B9", "#27AE60", "#E67E22",
               "#8E44AD", "#E74C3C", "#16A085"]