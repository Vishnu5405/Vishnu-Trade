# tradelogic.py
from __future__ import annotations
import numpy as np
import pandas as pd
import pandas_ta as ta
from typing import Dict, Any, List

REQUIRED_COLS = {"Open", "High", "Low", "Close", "Volume"}

def _validate_df(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if not df.index.is_monotonic_increasing:
        df = df.sort_index()
    return df

def calculate_indicators(
    df: pd.DataFrame,
    rsi_len: int = 14,
    ema_len: int = 200,
    vol_ma_len: int = 10,
    st_len: int = 10,
    st_mult: float = 3.0,
) -> pd.DataFrame:
    """
    Add indicators on a COPY and return it.
    Requires columns: Open, High, Low, Close, Volume
    """
    df = _validate_df(df).copy()

    # EMA
    df[f"EMA_{ema_len}"] = ta.ema(df["Close"], length=ema_len)

    # Supertrend (choose the right key defensively)
    st = ta.supertrend(high=df["High"], low=df["Low"], close=df["Close"], length=st_len, multiplier=st_mult)
    st_key = next((c for c in st.columns if c.startswith("SUPERT_")), None)
    if st_key is None:
        raise RuntimeError("Supertrend output missing 'SUPERT_' column.")
    df["Supertrend"] = st[st_key]

    # MACD (defensive key pick)
    macd = ta.macd(df["Close"])
    macd_key  = next((c for c in macd.columns if c.startswith("MACD_")), None)
    macds_key = next((c for c in macd.columns if c.startswith("MACDs_")), None)
    macdh_key = next((c for c in macd.columns if c.startswith("MACDh_")), None)
    if not all([macd_key, macds_key, macdh_key]):
        raise RuntimeError("Unexpected MACD column names from pandas_ta.")
    df["MACD"] = macd[macd_key]
    df["MACD_signal"] = macd[macds_key]
    df["MACD_hist"] = macd[macdh_key]

    # RSI
    df["RSI"] = ta.rsi(df["Close"], length=rsi_len)

    # Volume MA with min_periods to reduce NaNs early on
    df["Volume_avg"] = df["Volume"].rolling(window=vol_ma_len, min_periods=max(2, vol_ma_len // 2)).mean()

    return df

def generate_trade_signal(df: pd.DataFrame, use_previous_closed_candle: bool = True) -> Dict[str, Any]:
    """
    Evaluate the last (or previous closed) candle for a signal.
    Keep 'use_previous_closed_candle=True' for live to avoid look-ahead.
    """
    df = _validate_df(df)

    # Need warm-up for EMA200/MACD/RSI
    if len(df) < 210:
        return {"signal": "No Trade", "confidence": 0, "reason": ["Insufficient history (<210 bars)"]}

    row_idx = -2 if use_previous_closed_candle and len(df) >= 2 else -1
    latest = df.iloc[row_idx]

    needed = ["Close", "Supertrend", "MACD", "MACD_signal", "RSI", "Volume", "Volume_avg", "EMA_200"]
    if any(col not in df.columns for col in needed):
        return {"signal": "No Trade", "confidence": 0, "reason": ["Indicators not computed—run calculate_indicators() first."]}

    if latest[["EMA_200", "Supertrend", "MACD", "MACD_signal", "RSI"]].isna().any():
        return {"signal": "No Trade", "confidence": 0, "reason": ["Indicators warming up (NaN)."]}

    signal = "No Trade"
    confidence = 0
    reasons: List[str] = []

    # BUY
    if (
        latest["Close"] > latest["EMA_200"] and
        latest["Supertrend"] < latest["Close"] and
        latest["MACD"] > latest["MACD_signal"] and
        45 <= latest["RSI"] <= 60
    ):
        signal = "BUY"
        confidence += 25
        reasons += ["Above EMA 200", "Supertrend Bullish", "MACD Bullish Crossover", "RSI in ideal buy range (45–60)"]
        vol_avg = latest["Volume_avg"]
        if pd.notna(vol_avg) and vol_avg > 0 and latest["Volume"] > 1.5 * vol_avg:
            confidence += 10
            reasons.append("Volume spike detected")

    # SELL
    elif (
        latest["Close"] < latest["EMA_200"] and
        latest["Supertrend"] > latest["Close"] and
        latest["MACD"] < latest["MACD_signal"] and
        40 <= latest["RSI"] <= 55
    ):
        signal = "SELL"
        confidence += 25
        reasons += ["Below EMA 200", "Supertrend Bearish", "MACD Bearish Crossover", "RSI in ideal sell range (40–55)"]
        vol_avg = latest["Volume_avg"]
        if pd.notna(vol_avg) and vol_avg > 0 and latest["Volume"] > 1.5 * vol_avg:
            confidence += 10
            reasons.append("Volume spike detected")

    # Small confirmation bump with MACD histogram
    if signal != "No Trade" and "MACD_hist" in df.columns and not np.isnan(latest["MACD_hist"]):
        if signal == "BUY" and latest["MACD_hist"] > 0:
            confidence += 5
            reasons.append("MACD histogram supports bullish bias")
        elif signal == "SELL" and latest["MACD_hist"] < 0:
            confidence += 5
            reasons.append("MACD histogram supports bearish bias")

    return {
        "signal": signal,
        "confidence": int(confidence),
        "reason": reasons,
        "evaluated_row_index": int(len(df) + row_idx),
        "using_previous_closed": bool(use_previous_closed_candle),
    }
    