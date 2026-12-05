"""Reusable UI helper utilities (account privacy masking, secret resolution)."""

import os
import re
import pandas as pd


def clean_account_label(val) -> str:
    """Strip sensitive brokerage account numbers from display labels."""
    if val is None or (not isinstance(val, str) and pd.isna(val)):
        return ""
    s = str(val)
    # Strip generic numeric (5+ digits) or U-prefixed (U + 6+ digits) brokerage account IDs
    s = re.sub(r"\s*\(?(?:U[0-9]{6,}|[0-9]{5,})\)?", "", s)
    s = re.sub(r"\s*\(\s*\)", "", s)
    s = re.sub(r"\s*-\s*$", "", s).strip()
    return s


def get_app_secret(st_module, key_name: str, default: str = "") -> str:
    """Safely read a secret from environment variables first, then st.secrets."""
    val = os.getenv(key_name, "").strip()
    if val:
        return val
    try:
        return str(st_module.secrets.get(key_name, default) or "").strip()
    except Exception:
        return default


def compute_v230_regime_snapshot(data_dir: str) -> dict:
    """
    Compute live v2.30 (C5) L0 bear-defense regime state from QQQ daily bars.
    Bear defense activates when QQQ Close < QQQ EMA200 AND QQQ SuperTrend(10,3) == -1.
    Fails safe with status='UNKNOWN' if market data is unavailable.
    """
    from config import JEPQ_TARGET_PCT, JEPQ_BEAR_TARGET_PCT

    fallback = {
        "status": "UNKNOWN",
        "bear_defense": False,
        "target_jepq_pct": JEPQ_TARGET_PCT,
        "target_sgov_pct": 1.0 - JEPQ_TARGET_PCT,
        "qqq_close": None,
        "qqq_ema200": None,
        "qqq_st": None,
        "as_of_date": None,
    }
    qqq_path = os.path.join(data_dir, "QQQ.csv")
    if not os.path.exists(qqq_path):
        return fallback
    try:
        from backtest_engine import calculate_supertrend

        df = pd.read_csv(qqq_path, index_col=0, parse_dates=True).sort_index()
        if df.empty or not {"High", "Low", "Close"}.issubset(df.columns):
            return fallback
        for col in ("High", "Low", "Close"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.dropna(subset=["High", "Low", "Close"])
        if df.empty:
            return fallback

        df["EMA200"] = df["Close"].ewm(span=200, adjust=False).mean()
        st_trend, _, _ = calculate_supertrend(df)
        qqq_close = float(df["Close"].iloc[-1])
        qqq_ema200 = float(df["EMA200"].iloc[-1])
        qqq_st = int(st_trend.iloc[-1])
        bear_defense = (qqq_close < qqq_ema200) and (qqq_st == -1)
        target_jepq = JEPQ_BEAR_TARGET_PCT if bear_defense else JEPQ_TARGET_PCT
        as_of = df.index[-1].strftime("%Y-%m-%d") if hasattr(df.index[-1], "strftime") else str(df.index[-1])[:10]
        return {
            "status": "BEAR_DEFENSE" if bear_defense else "NORMAL",
            "bear_defense": bear_defense,
            "target_jepq_pct": target_jepq,
            "target_sgov_pct": 1.0 - target_jepq,
            "qqq_close": qqq_close,
            "qqq_ema200": qqq_ema200,
            "qqq_st": qqq_st,
            "as_of_date": as_of,
        }
    except Exception:
        return fallback

