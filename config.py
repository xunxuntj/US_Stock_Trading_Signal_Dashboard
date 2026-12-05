import os

# v2.30 (C5) Strategy Configuration Parameters
STRATEGY_VERSION = "v2.30"
INITIAL_CAPITAL = 100000.0
STRATEGY_START_DATE = "2026-01-15"
STRATEGY_BASE_CAPITAL = 99215.41

# Base Allocation Targets
JEPQ_TARGET_PCT = 0.60         # 60% JEPQ Base (Normal Regime, DRIP enabled)
JEPQ_BEAR_TARGET_PCT = 0.25    # 25% JEPQ Base during Bear Defense (QQQ < EMA200 & QQQ ST = -1)
JEPQ_REBALANCE_BAND_PCT = 0.03 # 3% NAV hysteresis band to prevent noisy micro-rebalances
QUAL_TARGET_PCT = 0.00         # 0% QUAL
SGOV_TARGET_PCT = 0.40         # 40% Initial SGOV Cash Pool

# Trend Layer Parameters
MAX_TREND_CAPACITY_PCT = 0.55  # 55% Max NAV Trend Layer Cap
SINGLE_POSITION_CAP_PCT = 0.10 # 10% NAV Hard Cap per L1 / Non-Equity position (ATR Shrink-Only)
L2_POSITION_CAP_PCT = 0.08     # 8% NAV Hard Cap per L2 position (ATR Shrink-Only)

# ATR Volatility-Targeting Sizing (Shrink-Only: caps at 10%/8%, shrinks high-vol tickers)
USE_ATR_VOL_SIZING = True
ATR_RISK_BUDGET_PCT = 0.012    # 1.2% NAV risk budget per 3*ATR stop distance
ATR_STOP_MULTIPLIER = 3.0      # Matches SuperTrend(10, 3) 3x ATR stop width
MIN_TREND_POSITION_PCT = 0.03  # 3% NAV floor for extreme-volatility assets

# Breadth Gate Thresholds
S5FI_L1_THRESHOLD = 45.0
S5FI_L2_THRESHOLD = 55.0

# Entry Confirmation Window (prevents permanent missed entries when breadth/EMA clears shortly after ST flip)
ENTRY_CONFIRM_WINDOW_DAYS = 5      # Trading days after ST flip (-1 -> +1) allowed for delayed confirmation
ENTRY_MAX_ATR_EXTENSION = 1.5      # Max price extension above flip-day close in ATR units to avoid chasing

# Tickers Universe
EQUITY_L1_TICKERS = ["SPY", "QQQ", "SOXX"]
EQUITY_L2_WHITELIST = {
    "SPY": ["QQQ"],
    "QQQ": ["SOXX", "QLD"],
    "SOXX": []
}
NON_EQUITY_TICKERS = ["GLD", "TLT", "DBC", "BITO"]
BASE_TICKERS = ["JEPQ", "SGOV"]

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "portfolio.db")
