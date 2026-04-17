from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SQL_DIR = DATA_DIR / "sql"

# Output directories
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"

# Database
DB_PATH = SQL_DIR / "fx_market_data.db"

# Market data settings
FX_TICKER = "EURUSD=X"
FX_SERIES_NAME = "EURUSD"
START_DATE = "2014-01-01"
END_DATE = "2023-11-30"

# Swap settings
DOMESTIC_CURRENCY = "USD"
FOREIGN_CURRENCY = "EUR"

NOTIONAL_DOMESTIC = 10_000_000
NOTIONAL_FOREIGN = 9_200_000

SWAP_MATURITY_YEARS = 10
PAYMENTS_PER_YEAR = 1

DOMESTIC_FIXED_RATE = 0.0400
FOREIGN_FIXED_RATE = 0.0250

DOMESTIC_RISK_FREE_RATE = 0.0400
FOREIGN_RISK_FREE_RATE = 0.0250

# Simulation settings
MONTE_CARLO_PATHS = 10_000
TRADING_DAYS_PER_YEAR = 252
RANDOM_SEED = 42

# Volatility shock settings
BASE_FX_VOL = 0.10
VOL_BUMP_ABSOLUTE = 0.03

# Plot settings
FIG_DPI = 140

# Stochastic market model settings
SIMULATION_STEPS_PER_YEAR = 12
RISK_QUANTILE = 0.05
RATE_SEARCH_MIN = 0.0000
RATE_SEARCH_MAX = 0.1000
RATE_SEARCH_TOL = 1e-6
RATE_SEARCH_MAX_ITER = 60

# Vasicek parameters (stylized, not calibrated)
USD_VASICEK_KAPPA = 0.60
USD_VASICEK_THETA = DOMESTIC_RISK_FREE_RATE
USD_VASICEK_SIGMA = 0.0100

EUR_VASICEK_KAPPA = 0.70
EUR_VASICEK_THETA = FOREIGN_RISK_FREE_RATE
EUR_VASICEK_SIGMA = 0.0080

# Correlations among:
# domestic short rate shock, foreign short rate shock, FX shock
CORR_RD_RF = 0.25
CORR_RD_FX = -0.20
CORR_RF_FX = 0.15
TAIL_BUFFER_MULTIPLIER = 0.0365


def ensure_directories() -> None:
    required_dirs = [
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        SQL_DIR,
        FIGURES_DIR,
        TABLES_DIR,
    ]
    for directory in required_dirs:
        directory.mkdir(parents=True, exist_ok=True)