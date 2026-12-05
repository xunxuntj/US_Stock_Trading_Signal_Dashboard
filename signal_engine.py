import os
import pandas as pd
import numpy as np
import datetime
import backtest_engine as be
from config import (
    DATA_DIR, EQUITY_L1_TICKERS, EQUITY_L2_WHITELIST, NON_EQUITY_TICKERS,
    S5FI_L1_THRESHOLD, S5FI_L2_THRESHOLD, MAX_TREND_CAPACITY_PCT,
    SINGLE_POSITION_CAP_PCT, L2_POSITION_CAP_PCT
)
from database import get_positions, get_connection
from core.sanity.data_guard import validate_dataframe_integrity, resolve_s5fi_value
from core.sanity.signal_guard import (
    exhaustive_scan_trend_exits,
    aggregate_positions_by_ticker,
    scan_v229_entry_signals,
    scan_jepq_regime_rebalance,
)

def ensure_latest_market_data():
    """ Automatically check if local data CSVs are stale and fetch latest daily bars silently """
    try:
        import datetime, os, pandas as pd, yfinance as yf
        from config import DATA_DIR, BASE_TICKERS, EQUITY_L1_TICKERS, NON_EQUITY_TICKERS
        import database
        today = datetime.date.today()
        spy_path = os.path.join(DATA_DIR, "SPY.csv")
        if os.path.exists(spy_path):
            df_spy = pd.read_csv(spy_path)
            if not df_spy.empty and 'Date' in df_spy.columns:
                last_date = pd.to_datetime(df_spy['Date'].iloc[-1]).date()
                # If local data is more than 1 day old on a weekday, fetch fresh bars
                if (today - last_date).days >= 1:
                    for t in list(set(EQUITY_L1_TICKERS + ["QLD"] + NON_EQUITY_TICKERS + BASE_TICKERS + ["JEPQ", "SGOV"])):
                        try:
                            tk = yf.Ticker(t)
                            df_new = tk.history(period="5d")
                            if not df_new.empty:
                                csv_file = os.path.join(DATA_DIR, f"{t}.csv")
                                if os.path.exists(csv_file):
                                    df_old = pd.read_csv(csv_file)
                                    if 'Date' in df_old.columns:
                                        df_old['Date'] = pd.to_datetime(df_old['Date'])
                                        df_old = df_old.set_index('Date')
                                    df_new.index = pd.to_datetime(df_new.index).tz_localize(None)
                                    df_comb = pd.concat([df_old, df_new]).loc[~pd.concat([df_old, df_new]).index.duplicated(keep='last')].sort_index()
                                    df_comb.to_csv(csv_file)
                                    
                                    # Sync fresh bars to Supabase Cloud market_prices table
                                    cloud_rows = []
                                    for idx_dt, r_bar in df_new.iterrows():
                                        cloud_rows.append({
                                            "ticker": t,
                                            "date": idx_dt.strftime('%Y-%m-%d'),
                                            "open": float(r_bar['Open']) if pd.notnull(r_bar.get('Open')) else None,
                                            "high": float(r_bar['High']) if pd.notnull(r_bar.get('High')) else None,
                                            "low": float(r_bar['Low']) if pd.notnull(r_bar.get('Low')) else None,
                                            "close": float(r_bar['Close']) if pd.notnull(r_bar.get('Close')) else None,
                                            "volume": int(r_bar['Volume']) if pd.notnull(r_bar.get('Volume')) else None
                                        })
                                    if cloud_rows:
                                        database.upsert_cloud_market_price_rows(cloud_rows)
                        except Exception:
                            pass
    except Exception as e:
        print(f"ensure_latest_market_data error: {e}")

def generate_v229_signals():
    """ Runs daily scan on latest market data to check for v2.29 Buy/Sell signals """
    ensure_latest_market_data()
    data = be.prepare_data(DATA_DIR)
    # Apply unified Data Guard integrity validation so corrupted bars never emit false signals
    clean_data = {}
    for t_sym, df_sym in data.items():
        if t_sym == "S5FI":
            clean_data[t_sym] = df_sym
            continue
        is_ok, _issues = validate_dataframe_integrity(t_sym, df_sym)
        if is_ok:
            clean_data[t_sym] = df_sym
    data = clean_data

    spy_df = data["SPY"]
    latest_date = spy_df.index[-1]
    date_str = datetime.date.today().strftime("%Y-%m-%d")

    # Fail-safe S5FI breadth resolution (guards against zero/corrupted breadth bars)
    s5fi_val, _s5fi_src, s5fi_warnings = resolve_s5fi_value(data, latest_date)
    if s5fi_warnings:
        print(f"⚠️ S5FI Breadth Guard Warnings: {s5fi_warnings}")

    positions_df = get_positions()
    current_positions = aggregate_positions_by_ticker(positions_df)
    agg_pos_df = pd.DataFrame(list(current_positions.values())) if current_positions else pd.DataFrame()

    # 1. Exit Checks via unified Signal Guard (single source of truth with run_v3_scan.py)
    exit_actions, _exit_warnings = exhaustive_scan_trend_exits(agg_pos_df, data, latest_date, date_str)

    # 2. Entry Checks via unified Signal Guard (v2.30 C5: ATR Shrink-Only + D+5 Window)
    entry_actions, nav = scan_v229_entry_signals(
        agg_pos_df,
        data,
        latest_date,
        date_str,
        s5fi_val,
        existing_actions=exit_actions,
    )

    # 3. L0 Base (JEPQ) Bear-Market Regime Rebalance (v2.30 C5: QQQ < EMA200 & ST=-1 -> 25%)
    jepq_regime_actions, _regime_info = scan_jepq_regime_rebalance(
        agg_pos_df,
        data,
        latest_date,
        date_str,
        nav,
    )

    actions = list(exit_actions) + list(jepq_regime_actions) + list(entry_actions)

    return date_str, nav, s5fi_val, actions
