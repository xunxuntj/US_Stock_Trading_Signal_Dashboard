"""
Technical Signal Guard (core/sanity/signal_guard.py)
Provides exhaustive position exit scanning, canonical layer normalization,
and signal idempotency (deduplication) to eliminate exit signal blind spots
(such as the historic SOXX bug) and prevent false/duplicate alerts.
"""

import os
import hashlib
import sqlite3
import datetime
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from config import (
    EQUITY_L1_TICKERS, EQUITY_L2_WHITELIST, NON_EQUITY_TICKERS,
    BASE_TICKERS, DB_PATH, INITIAL_CAPITAL,
    JEPQ_TARGET_PCT, JEPQ_BEAR_TARGET_PCT, JEPQ_REBALANCE_BAND_PCT,
    S5FI_L1_THRESHOLD, S5FI_L2_THRESHOLD, MAX_TREND_CAPACITY_PCT,
    SINGLE_POSITION_CAP_PCT, L2_POSITION_CAP_PCT,
    USE_ATR_VOL_SIZING, ATR_RISK_BUDGET_PCT, ATR_STOP_MULTIPLIER, MIN_TREND_POSITION_PCT,
    ENTRY_CONFIRM_WINDOW_DAYS, ENTRY_MAX_ATR_EXTENSION,
)

# Canonical Layer Mapping based on Strategy Execution Card
CANONICAL_LAYER_MAP = {
    "JEPQ": "L0",
    "SGOV": "SGOV",
    "SPY": "L1",
    "QQQ": "L1",
    "SOXX": "L1",
    "QLD": "L2",
    "GLD": "Non-Equity",
    "TLT": "Non-Equity",
    "DBC": "Non-Equity",
    "BITO": "Non-Equity",
}

# L2 Parent Map
L2_PARENT_MAP = {
    "QLD": "QQQ",
    "SOXX": "QQQ", # If traded as L2 child
}

EXEMPT_EXIT_LAYERS = ["L0", "L0+", "SGOV", "LEGACY", "CASH"]


def get_canonical_layer(ticker: str, recorded_layer: Optional[str] = None) -> str:
    """
    Resolve the true canonical layer for any ticker.
    Prevents blind spots caused by manually mis-tagged layers (e.g. 'TREND' vs 'L1').
    """
    t_upper = ticker.upper().strip()
    if t_upper in CANONICAL_LAYER_MAP:
        return CANONICAL_LAYER_MAP[t_upper]
    if recorded_layer:
        return recorded_layer
    return "TREND"


def init_signal_cache_table(conn: Optional[sqlite3.Connection] = None):
    """Ensure sent_signals_cache table exists in SQLite database."""
    close_at_end = False
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        close_at_end = True

    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sent_signals_cache (
        fingerprint TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        ticker TEXT NOT NULL,
        action TEXT NOT NULL,
        target_val REAL,
        sent_at TEXT NOT NULL
    )
    """)
    conn.commit()
    if close_at_end:
        conn.close()


def is_signal_already_sent(date_str: str, ticker: str, action: str, conn: Optional[sqlite3.Connection] = None) -> bool:
    """Check if this signal was already dispatched today."""
    init_signal_cache_table(conn)
    close_at_end = False
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        close_at_end = True

    fingerprint = hashlib.sha256(f"{date_str}_{ticker.upper()}_{action.upper()}".encode()).hexdigest()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM sent_signals_cache WHERE fingerprint = ?", (fingerprint,))
    row = cursor.fetchone()
    if close_at_end:
        conn.close()
    return row is not None


def mark_signal_sent(date_str: str, ticker: str, action: str, target_val: float, conn: Optional[sqlite3.Connection] = None):
    """Record that a signal has been successfully dispatched."""
    init_signal_cache_table(conn)
    close_at_end = False
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        close_at_end = True

    fingerprint = hashlib.sha256(f"{date_str}_{ticker.upper()}_{action.upper()}".encode()).hexdigest()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO sent_signals_cache (fingerprint, date, ticker, action, target_val, sent_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (fingerprint, date_str, ticker.upper(), action.upper(), float(target_val), now_str))
    conn.commit()
    if close_at_end:
        conn.close()


def exhaustive_scan_trend_exits(
    positions_df: pd.DataFrame,
    data_dict: Dict[str, pd.DataFrame],
    latest_date: Any,
    date_str: str
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Exhaustively scans EVERY active position for exit conditions.
    Guarantees zero blind spot:
    1. Normalizes layer so mis-tagged 'TREND' or 'L1' behaves correctly.
    2. Verifies both self ST_trend and L2 parent ST_trend.
    3. Returns list of exit actions and technical sanity warnings.
    """
    actions = []
    warnings = []

    if positions_df.empty:
        return actions, warnings

    for _, pos in positions_df.iterrows():
        ticker = str(pos['ticker']).upper().strip()
        shares = float(pos.get('shares', 0.0))
        if shares <= 0.0001:
            continue

        raw_layer = str(pos.get('layer', '')).strip()
        canonical_layer = get_canonical_layer(ticker, raw_layer)

        # Bottom assets (L0, SGOV, LEGACY) are exempt from trend exits
        if canonical_layer in EXEMPT_EXIT_LAYERS or ticker in ["JEPQ", "SGOV", "NVDA"]:
            continue

        if ticker not in data_dict:
            warnings.append(f"Position {ticker} ({shares} shares) exists in DB but market data is missing!")
            continue

        df_t = data_dict[ticker]
        if latest_date not in df_t.index:
            warnings.append(f"Position {ticker} missing bar for latest date {latest_date}")
            continue

        st_trend = df_t.loc[latest_date, 'ST_trend']
        current_price = float(df_t.loc[latest_date, 'Close'])

        # L2 logic: check self or parent QQQ
        if canonical_layer == "L2" or ticker in ["QLD"]:
            parent_ticker = L2_PARENT_MAP.get(ticker, "QQQ")
            parent_st = None
            if parent_ticker in data_dict and latest_date in data_dict[parent_ticker].index:
                parent_st = data_dict[parent_ticker].loc[latest_date, 'ST_trend']
            else:
                warnings.append(f"Parent ticker {parent_ticker} data missing for L2 exit check on {ticker}")

            if st_trend == -1:
                actions.append({
                    "date": date_str,
                    "ticker": ticker,
                    "action": "SELL",
                    "target_val": round(shares * current_price, 2),
                    "shares": shares,
                    "price": current_price,
                    "reason": f"Exit L2 ({ticker}): SuperTrend turned Bearish (-1)",
                    "layer": canonical_layer
                })
            elif parent_st == -1:
                actions.append({
                    "date": date_str,
                    "ticker": ticker,
                    "action": "SELL",
                    "target_val": round(shares * current_price, 2),
                    "shares": shares,
                    "price": current_price,
                    "reason": f"Exit L2 ({ticker}): Parent {parent_ticker} SuperTrend turned Bearish (-1)",
                    "layer": canonical_layer
                })
        else:
            # L1 or Non-Equity trend
            if st_trend == -1:
                actions.append({
                    "date": date_str,
                    "ticker": ticker,
                    "action": "SELL",
                    "target_val": round(shares * current_price, 2),
                    "shares": shares,
                    "price": current_price,
                    "reason": f"Exit {canonical_layer} ({ticker}): SuperTrend turned Bearish (-1)",
                    "layer": canonical_layer
                })

    return actions, warnings


def aggregate_positions_by_ticker(positions_df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """
    Aggregate multi-account positions by normalized ticker symbol and canonical layer.
    Prevents overwrite bugs when the same ticker (e.g. JEPQ, SGOV, SOXX) is held
    across multiple broker accounts (Tiger Consolidated + Charles Schwab).
    """
    aggregated: Dict[str, Dict[str, Any]] = {}
    if positions_df is None or positions_df.empty:
        return aggregated

    for _, row in positions_df.iterrows():
        tk = str(row["ticker"]).upper().strip()
        sh = float(row.get("shares", 0.0) or 0.0)
        if sh <= 0.0001:
            continue
        if tk not in aggregated:
            entry = dict(row)
            entry["ticker"] = tk
            entry["shares"] = sh
            entry["layer"] = get_canonical_layer(tk, row.get("layer"))
            aggregated[tk] = entry
        else:
            aggregated[tk]["shares"] += sh

    return aggregated


def is_within_entry_confirmation_window(
    df_t: pd.DataFrame,
    latest_date: Any,
    window_days: int = ENTRY_CONFIRM_WINDOW_DAYS,
    max_atr_extension: float = ENTRY_MAX_ATR_EXTENSION,
) -> Tuple[bool, int, str]:
    """
    Determine whether a ticker satisfies the SuperTrend(10,3) bullish flip + EMA200 entry
    within a configurable delayed confirmation window (`window_days` trading bars).

    Fixes the single-day flip trap: if ST flipped (-1 -> +1) 1..(window_days-1) bars ago
    while S5FI or EMA200 was temporarily below threshold, and both now clear without price
    having overextended > `max_atr_extension` * ATR above the flip-day close, entry is allowed.

    Returns (is_eligible, days_since_flip, detail_tag).
    """
    if df_t is None or df_t.empty or latest_date not in df_t.index:
        return False, -1, "missing_date"

    loc = df_t.index.get_loc(latest_date)
    if isinstance(loc, slice):
        loc = loc.stop - 1
    elif hasattr(loc, "__len__"):
        # Boolean mask or array of matching positions
        matches = [i for i, flag in enumerate(loc) if flag] if getattr(loc, "dtype", None) == bool else list(loc)
        if not matches:
            return False, -1, "missing_date"
        loc = int(matches[-1])
    else:
        loc = int(loc)

    if loc < 1:
        return False, -1, "insufficient_history"

    cur_row = df_t.iloc[loc]
    close_now = float(cur_row["Close"])
    ema_now = float(cur_row["EMA200"]) if "EMA200" in df_t.columns and pd.notna(cur_row["EMA200"]) else None
    st_now = int(cur_row["ST_trend"]) if "ST_trend" in df_t.columns and pd.notna(cur_row["ST_trend"]) else -1

    if st_now != 1:
        return False, -1, "st_bearish"
    if ema_now is not None and close_now <= ema_now:
        return False, -1, "below_ema200"

    # Walk backwards up to window_days bars to locate the exact (-1 -> +1) flip bar
    max_lookback = max(1, int(window_days))
    flip_loc = None
    for offset in range(0, min(max_lookback, loc)):
        idx_i = loc - offset
        st_i = int(df_t.iloc[idx_i]["ST_trend"])
        st_prev = int(df_t.iloc[idx_i - 1]["ST_trend"])
        if st_i != 1:
            # Trend was not continuously bullish up to latest_date
            break
        if st_prev == -1:
            flip_loc = idx_i
            break

    if flip_loc is None:
        return False, -1, "outside_flip_window"

    days_since_flip = loc - flip_loc
    if days_since_flip == 0:
        return True, 0, "exact_flip"

    # Anti-chase guard for delayed confirmations (days_since_flip >= 1)
    flip_close = float(df_t.iloc[flip_loc]["Close"])
    price_extension = close_now - flip_close
    if price_extension > 0:
        if "ATR" in df_t.columns and pd.notna(cur_row.get("ATR")) and float(cur_row["ATR"]) > 0:
            atr_now = float(cur_row["ATR"])
            if price_extension > max_atr_extension * atr_now:
                return False, days_since_flip, f"overextended_atr({price_extension/atr_now:.2f}x)"
        else:
            # Fallback anti-chase cap (5% above flip close) when ATR column is absent
            if flip_close > 0 and (price_extension / flip_close) > 0.05:
                return False, days_since_flip, f"overextended_pct({price_extension/flip_close*100:.1f}%)"

    return True, days_since_flip, f"delayed_confirm_D+{days_since_flip}"


def calculate_atr_position_weight(
    df_t: pd.DataFrame,
    latest_date: Any,
    cap_pct: float,
    risk_budget_pct: float = ATR_RISK_BUDGET_PCT,
    stop_mult: float = ATR_STOP_MULTIPLIER,
    min_pct: float = MIN_TREND_POSITION_PCT,
) -> Tuple[float, Optional[float]]:
    """
    v2.30 (C5) ATR Volatility-Targeting Sizing (Shrink-Only).
    Computes target NAV weight = clamp(risk_budget / (stop_mult * ATR%), min_pct, cap_pct).
    - Never exceeds `cap_pct` (10% L1/Non-Equity, 8% L2) to avoid 55% capacity crowding.
    - Automatically shrinks high-volatility assets (e.g. SOXX, QLD, BITO) so a 3*ATR stop
      caps single-trade NAV drawdown near `risk_budget_pct` (1.2% NAV).
    - Fail-safe: if ATR or Close is missing/invalid, gracefully falls back to `cap_pct`.
    Returns (weight_pct, atr_pct_or_none).
    """
    if df_t is None or df_t.empty or latest_date not in df_t.index:
        return float(cap_pct), None
    row = df_t.loc[latest_date]
    if isinstance(row, pd.DataFrame):
        row = row.iloc[-1]
    close_val = row.get("Close") if hasattr(row, "get") else row["Close"]
    atr_val = row.get("ATR") if "ATR" in df_t.columns else None
    if pd.isna(close_val) or float(close_val) <= 0 or atr_val is None or pd.isna(atr_val) or float(atr_val) <= 0:
        return float(cap_pct), None

    atr_pct = float(atr_val) / float(close_val)
    stop_dist_pct = max(0.01, float(stop_mult) * atr_pct)
    raw_weight = float(risk_budget_pct) / stop_dist_pct
    weight = max(float(min_pct), min(float(cap_pct), raw_weight))
    return weight, atr_pct


def scan_v229_entry_signals(
    positions_df: pd.DataFrame,
    data_dict: Dict[str, pd.DataFrame],
    latest_date: Any,
    date_str: str,
    s5fi_val: float,
    existing_actions: Optional[List[Dict[str, Any]]] = None,
    cash_balance: float = 0.0,
    window_days: int = ENTRY_CONFIRM_WINDOW_DAYS,
    max_atr_extension: float = ENTRY_MAX_ATR_EXTENSION,
    use_atr_sizing: bool = USE_ATR_VOL_SIZING,
) -> Tuple[List[Dict[str, Any]], float]:
    """
    Single-source-of-truth v2.30 (C5) entry signal scanner shared by both `run_v3_scan.py`
    and `signal_engine.py`.

    Guarantees:
    1. Multi-account positions are aggregated before sizing and ownership checks.
    2. L1 and Non-Equity entries support delayed confirmation within `window_days`
       (with ATR anti-chase guard) so signals aren't permanently lost when S5FI/EMA200
       clears 1-4 days after the SuperTrend flip.
    3. L2 entries (e.g. QLD under QQQ) strictly follow the execution card: parent L1
       held & bullish (`ST_trend == 1`), child `ST_trend == 1`, and `S5FI >= 55%`
       (NO erroneous `prev_trend == -1` deadlock).
    4. ATR Shrink-Only Sizing (`use_atr_sizing=True`): caps at 10%/8% NAV and shrinks
       high-volatility tickers to 1.2% NAV risk budget per 3*ATR stop.
    5. Every generated BUY increments `trend_val` so multi-signal days never breach
       `MAX_TREND_CAPACITY_PCT` (55% NAV).
    """
    actions: List[Dict[str, Any]] = []
    prior_actions = list(existing_actions or [])
    blocked_tickers = {a["ticker"] for a in prior_actions}
    exiting_tickers = {a["ticker"] for a in prior_actions if a.get("action") == "SELL"}

    current_positions = aggregate_positions_by_ticker(positions_df)
    current_prices = {
        t: float(df.loc[latest_date, "Close"])
        for t, df in data_dict.items()
        if t != "S5FI" and df is not None and not df.empty and latest_date in df.index
    }

    trend_val = sum(
        pos["shares"] * current_prices[t]
        for t, pos in current_positions.items()
        if pos["layer"] not in EXEMPT_EXIT_LAYERS and t in current_prices
    )
    jepq_val = current_positions["JEPQ"]["shares"] * current_prices["JEPQ"] if "JEPQ" in current_positions and "JEPQ" in current_prices else 0.0
    sgov_val = current_positions["SGOV"]["shares"] * current_prices["SGOV"] if "SGOV" in current_positions and "SGOV" in current_prices else 0.0
    safe_cash = max(0.0, float(cash_balance or 0.0))
    nav = trend_val + jepq_val + sgov_val + safe_cash
    if nav <= 0:
        nav = INITIAL_CAPITAL

    def _already_planned_or_held(ticker: str) -> bool:
        return (
            ticker in current_positions
            or ticker in blocked_tickers
            or any(a["ticker"] == ticker for a in actions)
        )

    def _size_position(df_t: pd.DataFrame, cap_pct: float) -> Tuple[float, str]:
        if use_atr_sizing:
            w, atr_pct = calculate_atr_position_weight(df_t, latest_date, cap_pct)
            if atr_pct is not None and w < cap_pct - 1e-4:
                return nav * w, f" | ATR缩仓 {w*100:.1f}% (ATR={atr_pct*100:.1f}%)"
            return nav * w, ""
        return nav * cap_pct, ""

    # 1. Equity L1 Entries (SPY, QQQ, SOXX)
    for t in EQUITY_L1_TICKERS:
        if t not in data_dict or _already_planned_or_held(t):
            continue
        df_t = data_dict[t]
        eligible, days_since_flip, tag = is_within_entry_confirmation_window(
            df_t, latest_date, window_days=window_days, max_atr_extension=max_atr_extension
        )
        if not eligible:
            continue
        if s5fi_val >= S5FI_L1_THRESHOLD:
            target_val, sizing_note = _size_position(df_t, SINGLE_POSITION_CAP_PCT)
            if trend_val + target_val <= nav * MAX_TREND_CAPACITY_PCT:
                price = float(df_t.loc[latest_date, "Close"])
                confirm_note = "ST flipped Bullish (+1)" if days_since_flip == 0 else f"ST Bullish confirmed (D+{days_since_flip} window)"
                actions.append({
                    "date": date_str,
                    "ticker": t,
                    "action": "BUY",
                    "target_val": round(target_val, 2),
                    "shares": round(target_val / price, 2) if price > 0 else 0.0,
                    "price": price,
                    "reason": f"L1 Entry ({t}): Price > EMA200, {confirm_note}, S5FI ({s5fi_val:.1f}%) >= {S5FI_L1_THRESHOLD:.0f}%{sizing_note}",
                    "layer": "L1",
                })
                trend_val += target_val

    # 2. Equity L2 Entries (Execution Card: Parent L1 held & bullish, Child ST == +1, S5FI >= 55%)
    for l1_parent, children in EQUITY_L2_WHITELIST.items():
        if l1_parent not in data_dict or l1_parent not in current_positions:
            continue
        if l1_parent in exiting_tickers:
            continue
        if current_positions[l1_parent]["layer"] not in ["L1", "TREND"]:
            continue
        df_parent = data_dict[l1_parent]
        if latest_date not in df_parent.index or int(df_parent.loc[latest_date, "ST_trend"]) != 1:
            continue

        for child_t in children:
            if child_t not in data_dict or _already_planned_or_held(child_t):
                continue
            df_c = data_dict[child_t]
            if latest_date not in df_c.index:
                continue
            r_c = df_c.loc[latest_date]
            if int(r_c["ST_trend"]) == 1 and s5fi_val >= S5FI_L2_THRESHOLD:
                target_val, sizing_note = _size_position(df_c, L2_POSITION_CAP_PCT)
                if trend_val + target_val <= nav * MAX_TREND_CAPACITY_PCT:
                    price = float(r_c["Close"])
                    actions.append({
                        "date": date_str,
                        "ticker": child_t,
                        "action": "BUY",
                        "target_val": round(target_val, 2),
                        "shares": round(target_val / price, 2) if price > 0 else 0.0,
                        "price": price,
                        "reason": f"L2 Entry ({child_t}): Parent L1 ({l1_parent}) Bullish, ST Bullish (+1), S5FI ({s5fi_val:.1f}%) >= {S5FI_L2_THRESHOLD:.0f}%{sizing_note}",
                        "layer": "L2",
                    })
                    trend_val += target_val

    # 3. Non-Equity Trend Layer (GLD, TLT, DBC, BITO) - Exempt from S5FI
    for t in NON_EQUITY_TICKERS:
        if t not in data_dict or _already_planned_or_held(t):
            continue
        df_t = data_dict[t]
        eligible, days_since_flip, tag = is_within_entry_confirmation_window(
            df_t, latest_date, window_days=window_days, max_atr_extension=max_atr_extension
        )
        if not eligible:
            continue
        target_val, sizing_note = _size_position(df_t, SINGLE_POSITION_CAP_PCT)
        if trend_val + target_val <= nav * MAX_TREND_CAPACITY_PCT:
            price = float(df_t.loc[latest_date, "Close"])
            confirm_note = "ST flipped Bullish (+1)" if days_since_flip == 0 else f"ST Bullish confirmed (D+{days_since_flip} window)"
            actions.append({
                "date": date_str,
                "ticker": t,
                "action": "BUY",
                "target_val": round(target_val, 2),
                "shares": round(target_val / price, 2) if price > 0 else 0.0,
                "price": price,
                "reason": f"Non-Equity Entry ({t}): Price > EMA200, {confirm_note} (S5FI Exempt){sizing_note}",
                "layer": "Non-Equity",
            })
            trend_val += target_val

    return actions, nav


def scan_jepq_regime_rebalance(
    positions_df: pd.DataFrame,
    data_dict: Dict[str, pd.DataFrame],
    latest_date: Any,
    date_str: str,
    nav: float,
    bear_target_pct: float = JEPQ_BEAR_TARGET_PCT,
    normal_target_pct: float = JEPQ_TARGET_PCT,
    rebalance_band_pct: float = JEPQ_REBALANCE_BAND_PCT,
    min_trade_val: float = 500.0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    v2.30 (C5) L0 Base (JEPQ) Bear-Market Regime De-Risking Scanner.
    - Bear Defense Active when `QQQ Close < QQQ EMA200` AND `QQQ ST_trend == -1`:
      Target JEPQ = `bear_target_pct` (25% NAV); excess JEPQ is trimmed into SGOV.
    - Normal Regime when `QQQ Close >= QQQ EMA200` OR `QQQ ST_trend == +1`:
      Target JEPQ = `normal_target_pct` (60% NAV); restored from available SGOV buffer only
      (never forces liquidation of active trend positions).
    - Hysteresis band (`rebalance_band_pct` = 3% NAV) and `min_trade_val` ($500) prevent
      noisy micro-rebalance alerts.
    - Fail-safe: if QQQ or JEPQ market data is missing/invalid, emits zero actions.
    """
    actions: List[Dict[str, Any]] = []
    info: Dict[str, Any] = {
        "bear_defense": False,
        "target_jepq_pct": normal_target_pct,
        "current_jepq_pct": 0.0,
        "status": "SKIPPED_NO_DATA",
    }

    if nav <= 0 or "QQQ" not in data_dict or "JEPQ" not in data_dict:
        return actions, info

    df_qqq = data_dict["QQQ"]
    df_jepq = data_dict["JEPQ"]
    if (
        df_qqq is None or df_qqq.empty or latest_date not in df_qqq.index
        or df_jepq is None or df_jepq.empty or latest_date not in df_jepq.index
    ):
        return actions, info

    qqq_row = df_qqq.loc[latest_date]
    if isinstance(qqq_row, pd.DataFrame):
        qqq_row = qqq_row.iloc[-1]
    if "EMA200" not in df_qqq.columns or "ST_trend" not in df_qqq.columns:
        return actions, info
    if pd.isna(qqq_row["Close"]) or pd.isna(qqq_row["EMA200"]) or pd.isna(qqq_row["ST_trend"]):
        return actions, info

    jepq_price = float(df_jepq.loc[latest_date, "Close"])
    if jepq_price <= 0:
        return actions, info

    qqq_close = float(qqq_row["Close"])
    qqq_ema200 = float(qqq_row["EMA200"])
    qqq_st = int(qqq_row["ST_trend"])
    bear_defense = (qqq_close < qqq_ema200) and (qqq_st == -1)
    target_pct = bear_target_pct if bear_defense else normal_target_pct

    agg_pos = aggregate_positions_by_ticker(positions_df)
    jepq_shares = float(agg_pos["JEPQ"]["shares"]) if "JEPQ" in agg_pos else 0.0
    jepq_val = jepq_shares * jepq_price
    current_pct = jepq_val / nav

    sgov_val = 0.0
    if "SGOV" in agg_pos and "SGOV" in data_dict and latest_date in data_dict["SGOV"].index:
        sgov_px = float(data_dict["SGOV"].loc[latest_date, "Close"])
        if sgov_px > 0:
            sgov_val = float(agg_pos["SGOV"]["shares"]) * sgov_px

    info.update({
        "bear_defense": bear_defense,
        "target_jepq_pct": target_pct,
        "current_jepq_pct": current_pct,
        "status": "BEAR_DEFENSE" if bear_defense else "NORMAL",
    })

    if bear_defense:
        # Trim JEPQ down to bear_target_pct (25%) if above target + band
        if current_pct > (bear_target_pct + rebalance_band_pct):
            trim_val = jepq_val - (nav * bear_target_pct)
            if trim_val >= min_trade_val:
                trim_shares = round(trim_val / jepq_price, 2)
                actions.append({
                    "date": date_str,
                    "ticker": "JEPQ",
                    "action": "SELL",
                    "target_val": round(trim_val, 2),
                    "shares": trim_shares,
                    "price": jepq_price,
                    "reason": (
                        f"v2.30 L0 深熊降档 (JEPQ): QQQ (${qqq_close:.2f}) < EMA200 (${qqq_ema200:.2f}) 且 ST=-1，"
                        f"将 JEPQ 从 {current_pct*100:.1f}% 降至 {bear_target_pct*100:.0f}%，变现资金泊入 SGOV 吃息"
                    ),
                    "layer": "L0",
                })
    else:
        # Restore JEPQ back up to normal_target_pct (60%) from SGOV buffer if below target - band
        if current_pct < (normal_target_pct - rebalance_band_pct) and sgov_val >= min_trade_val:
            need_val = (nav * normal_target_pct) - jepq_val
            buy_val = min(need_val, sgov_val)
            if buy_val >= min_trade_val:
                buy_shares = round(buy_val / jepq_price, 2)
                actions.append({
                    "date": date_str,
                    "ticker": "JEPQ",
                    "action": "BUY",
                    "target_val": round(buy_val, 2),
                    "shares": buy_shares,
                    "price": jepq_price,
                    "reason": (
                        f"v2.30 L0 恢复常态 (JEPQ): QQQ 脱离深熊结构 (Close=${qqq_close:.2f} vs EMA200=${qqq_ema200:.2f}, ST={qqq_st:+d})，"
                        f"变现 SGOV 将 JEPQ 从 {current_pct*100:.1f}% 恢复至目标 {normal_target_pct*100:.0f}%"
                    ),
                    "layer": "L0",
                })

    return actions, info
