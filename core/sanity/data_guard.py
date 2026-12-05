"""
Technical Data Guard (core/sanity/data_guard.py)
Provides data freshness, trading calendar, and dirty data / anomaly validation
to prevent missing signals or erroneous signals caused by bad market data.
"""

import os
import datetime
import pandas as pd
from typing import Dict, List, Optional, Tuple


# Known US Market Holidays (fixed / major observed holidays)
US_HOLIDAYS_FIXED = [
    # New Year's Day, MLK Day, Washington's Birthday, Good Friday, Memorial Day, Juneteenth, Independence Day, Labor Day, Thanksgiving, Christmas
]


def is_us_market_open_now() -> bool:
    """Returns True if current time is within regular US equity trading hours (09:30 - 16:00 ET on weekday)."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    try:
        import zoneinfo
        et_tz = zoneinfo.ZoneInfo("America/New_York")
        now_et = now_utc.astimezone(et_tz)
    except Exception:
        now_et = now_utc - datetime.timedelta(hours=4)
        
    if now_et.weekday() >= 5:  # Saturday or Sunday
        return False
        
    market_open = now_et.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = now_et.replace(hour=16, minute=0, second=0, microsecond=0)
    return market_open <= now_et < market_close

def is_us_trading_day(dt: Optional[datetime.date] = None) -> bool:
    """Check if date is a weekday (Monday-Friday)."""
    if dt is None:
        dt = datetime.date.today()
    # 0 = Monday, 4 = Friday, 5 = Saturday, 6 = Sunday
    return dt.weekday() < 5


class DataSanityReport:
    def __init__(self):
        self.is_valid: bool = True
        self.warnings: List[str] = []
        self.errors: List[str] = []
        self.stale_tickers: List[str] = []
        self.dirty_tickers: List[str] = []

    def add_error(self, ticker: str, msg: str):
        self.is_valid = False
        self.errors.append(f"[{ticker}] {msg}")
        self.dirty_tickers.append(ticker)

    def add_warning(self, ticker: str, msg: str):
        self.warnings.append(f"[{ticker}] {msg}")

    def to_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "stale_tickers": self.stale_tickers,
            "dirty_tickers": self.dirty_tickers,
        }


def validate_dataframe_integrity(ticker: str, df: pd.DataFrame, max_allowed_staleness_days: int = 4) -> Tuple[bool, List[str]]:
    """
    Validate that dataframe has no corrupted rows, NaN values, zero prices,
    or unreasonable price spikes in the recent bars.
    """
    issues = []
    if df is None or df.empty:
        return False, [f"{ticker}: DataFrame is empty or None"]

    if len(df) < 50:
        issues.append(f"{ticker}: Data length too short ({len(df)} < 50), indicators cannot be computed reliably")

    # Check required columns
    required_cols = ['Close']
    for col in required_cols:
        if col not in df.columns:
            issues.append(f"{ticker}: Missing required column '{col}'")

    if issues:
        return False, issues

    # Inspect recent 10 bars
    recent_df = df.tail(10)
    for idx, row in recent_df.iterrows():
        val = row['Close']
        if pd.isna(val) or val <= 0:
            issues.append(f"{ticker}: Invalid close price {val} at index {idx}")

    # Inspect price jump (> 45% single-day jump in non-leveraged ETF indicates bad unadjusted split)
    if len(df) >= 2 and ticker not in ["QLD", "TQQQ", "BITO"]:
        last_close = float(df['Close'].iloc[-1])
        prev_close = float(df['Close'].iloc[-2])
        if prev_close > 0:
            daily_change = abs(last_close - prev_close) / prev_close
            if daily_change > 0.45:
                issues.append(f"{ticker}: Abnormal single-day price movement {daily_change*100:.1f}% (${prev_close:.2f} -> ${last_close:.2f}), suspected unadjusted split or dirty data")

    return len(issues) == 0, issues


def validate_s5fi_integrity(df: pd.DataFrame, latest_date=None) -> Tuple[bool, List[str]]:
    """
    Validate S5FI market breadth (% of S&P 500 stocks above 50-day SMA).
    Valid S5FI values must lie strictly in (0.0, 100.0]; sustained 0.0 or NaN indicates
    data pipeline corruption (e.g., SMA50 warmup overwrite bug) and must be flagged.
    """
    issues: List[str] = []
    if df is None or df.empty:
        return False, ["S5FI: DataFrame is empty or None"]

    if "Close" not in df.columns:
        return False, ["S5FI: Missing required column 'Close'"]

    if latest_date is not None and latest_date in df.index:
        val = df.loc[latest_date, "Close"]
        if isinstance(val, pd.Series):
            val = val.iloc[-1]
        if pd.isna(val) or float(val) <= 0.0 or float(val) > 100.0:
            issues.append(
                f"S5FI: Invalid breadth value {val} on {latest_date} (must be in (0, 100])"
            )

    recent_df = df.tail(5)
    for idx, row in recent_df.iterrows():
        val = row["Close"]
        if pd.isna(val) or float(val) <= 0.0 or float(val) > 100.0:
            msg = f"S5FI: Corrupted/zero breadth value {val} at {idx} (must be in (0, 100])"
            if msg not in issues:
                issues.append(msg)

    return len(issues) == 0, issues


def resolve_s5fi_value(
    data_dict: Dict[str, pd.DataFrame],
    latest_date,
    lookback_bars: int = 5,
) -> Tuple[float, str, List[str]]:
    """
    Fail-safe resolver for S5FI breadth value on `latest_date`.
    Returns (s5fi_val, source_label, warnings):
    1. Primary: valid S5FI bar at `latest_date` in (0, 100].
    2. Fallback 1: most recent valid S5FI bar within `lookback_bars` trading days.
    3. Fallback 2 (Fail-Safe Proxy): if S5FI is corrupted/zero/missing, compute an
       observable breadth proxy from SPY (Close > SMA50 -> 50.0, else 35.0; neutral 50.0
       if SPY unavailable) and emit warnings so alerts are dispatched rather than
       silently locking the equity breadth gate at 0.0.
    """
    warnings: List[str] = []
    s5fi_df = data_dict.get("S5FI")

    if s5fi_df is not None and not s5fi_df.empty and "Close" in s5fi_df.columns:
        # 1. Exact date lookup
        if latest_date in s5fi_df.index:
            raw_val = s5fi_df.loc[latest_date, "Close"]
            if isinstance(raw_val, pd.Series):
                raw_val = raw_val.iloc[-1]
            if pd.notna(raw_val) and 0.0 < float(raw_val) <= 100.0:
                return float(raw_val), "S5FI", warnings
            warnings.append(
                f"S5FI on {latest_date} is invalid ({raw_val}); attempting fail-safe fallback."
            )
        else:
            warnings.append(
                f"S5FI missing bar for {latest_date}; attempting recent valid bar fallback."
            )

        # 2. Recent valid bar within lookback_bars on or before latest_date
        try:
            prior = s5fi_df.loc[s5fi_df.index <= latest_date].tail(lookback_bars)
        except Exception:
            prior = s5fi_df.tail(lookback_bars)
        valid_prior = prior[prior["Close"].notna() & (prior["Close"] > 0.0) & (prior["Close"] <= 100.0)]
        if not valid_prior.empty:
            fb_val = float(valid_prior["Close"].iloc[-1])
            fb_dt = valid_prior.index[-1]
            warnings.append(
                f"S5FI fallback active: using last valid bar {fb_val:.2f}% from {fb_dt}."
            )
            return fb_val, "S5FI_RECENT_FALLBACK", warnings
    else:
        warnings.append("S5FI dataset is missing or empty; activating SPY breadth proxy.")

    # 3. Fail-safe SPY SMA50 breadth proxy (never silently freeze equity gate at 0.0)
    spy_df = data_dict.get("SPY")
    if spy_df is not None and not spy_df.empty and "Close" in spy_df.columns:
        try:
            spy_sub = spy_df.loc[spy_df.index <= latest_date] if latest_date in spy_df.index else spy_df
        except Exception:
            spy_sub = spy_df
        if len(spy_sub) >= 50:
            spy_close = float(spy_sub["Close"].iloc[-1])
            spy_sma50 = float(spy_sub["Close"].tail(50).mean())
            proxy_val = 50.0 if spy_close > spy_sma50 else 35.0
            warnings.append(
                f"S5FI corrupted/unavailable: using SPY SMA50 proxy ({proxy_val:.1f}%, SPY={spy_close:.2f} vs SMA50={spy_sma50:.2f})."
            )
            return proxy_val, "SPY_PROXY_FALLBACK", warnings

    warnings.append("S5FI and SPY SMA50 unavailable: falling back to neutral breadth 50.0%.")
    return 50.0, "NEUTRAL_FALLBACK", warnings


def check_universe_data_health(data_dict: Dict[str, pd.DataFrame], tickers: List[str]) -> DataSanityReport:
    """
    Comprehensive health check of all required tickers in universe.
    Prevents silent failure where missing data leads to missing signals.
    Also validates S5FI market breadth as a non-blocking warning (so exit scans
    and S5FI-exempt non-equity signals are never halted by a breadth feed outage).
    """
    report = DataSanityReport()
    today = datetime.date.today()

    for ticker in tickers:
        if ticker not in data_dict:
            report.add_error(ticker, "Ticker completely missing from market data directory")
            continue

        df = data_dict[ticker]
        valid, issues = validate_dataframe_integrity(ticker, df)
        if not valid:
            for issue in issues:
                report.add_error(ticker, issue)

        # Check freshness
        if not df.empty:
            last_dt = df.index[-1]
            if isinstance(last_dt, pd.Timestamp):
                last_date = last_dt.date()
                delta_days = (today - last_date).days
                # If weekday and gap > 4 days (accounting for 3-day weekend), flag warning
                if delta_days > 4 and is_us_trading_day(today):
                    report.add_warning(ticker, f"Data may be stale. Latest date is {last_date} ({delta_days} days old)")
                    report.stale_tickers.append(ticker)

    # Validate S5FI market breadth feed (warning-only so exits are never blocked)
    if "S5FI" in data_dict:
        s5fi_ok, s5fi_issues = validate_s5fi_integrity(data_dict["S5FI"])
        if not s5fi_ok:
            for issue in s5fi_issues:
                report.add_warning("S5FI", issue)
    else:
        report.add_warning("S5FI", "S5FI market breadth dataset missing; fallback proxy will be used")

    return report
