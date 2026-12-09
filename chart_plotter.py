# chart_plotter.py
import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import pandas as pd
import numpy as np
import mplfinance as mpf

# Colors
COL_BUY   = "#16a34a"  # green
COL_SELL  = "#dc2626"  # red
COL_EMA   = "#f59e0b"  # amber/orange
COL_ST_B  = "#1abc86"  # supertrend bullish
COL_ST_S  = "#ef4444"  # supertrend bearish
COL_SL    = "#ef4444"
COL_TP    = "#10b981"
COL_PX    = "#3b82f6"
COL_FOCUS = "#a855f7"
COL_MACD  = "#1f77b4"
COL_SIG   = "#ff7f0e"
COL_HIST_POS = "#9ca3af"   # neutral gray (pos hist)
COL_HIST_NEG = "#9ca3af"   # same gray (neg hist)
COL_RSI   = "#374151"      # dark gray

def _safe_last_closed_index(df: pd.DataFrame) -> int:
    # Evaluate previous closed candle; if not enough rows, use last available.
    return -2 if len(df) >= 2 else -1

def plot_chart(df: pd.DataFrame, signal_info: dict, last_n: int = 120):
    """
    df: DateTimeIndex, cols: Open, High, Low, Close, Volume
        optional: EMA_200, Supertrend, MACD, MACD_signal, MACD_hist, RSI
    signal_info: dict from generate_trade_signal(...), may include:
        signal, confidence, reason[], price, stop_loss, take_profit
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("DataFrame index must be a DatetimeIndex (set Date as index & sort).")

    # Work on a copy and trim for readability
    df = df.copy().sort_index()
    if len(df) > last_n:
        df = df.iloc[-last_n:]

    addplots = []

    # =========================
    # MAIN CHART OVERLAYS
    # =========================

    # EMA 200
    if "EMA_200" in df.columns:
        addplots.append(
            mpf.make_addplot(df["EMA_200"], color=COL_EMA, width=1.1, panel=0)
        )

    # Supertrend: split bull/bear & flip markers
    if "Supertrend" in df.columns:
        st_bull = df["Supertrend"].where(df["Supertrend"] < df["Close"])
        st_bear = df["Supertrend"].where(df["Supertrend"] > df["Close"])
        addplots.append(mpf.make_addplot(st_bull, color=COL_ST_B, width=1.0, panel=0))
        addplots.append(mpf.make_addplot(st_bear, color=COL_ST_S, width=1.0, panel=0))

        st_side = np.where(df["Supertrend"] < df["Close"], 1, np.where(df["Supertrend"] > df["Close"], -1, 0))
        flips = np.where(np.diff(st_side, prepend=st_side[0]) != 0)[0]
        if len(flips) > 0:
            flip_y = df["Supertrend"].iloc[flips]
            addplots.append(
                mpf.make_addplot(flip_y, type="scatter", marker="o", markersize=30, color=COL_FOCUS, panel=0)
            )

    # Entry / SL / TP horizontal overlays (plot as series so it's portable across mplfinance versions)
    if "price" in signal_info:
        addplots.append(mpf.make_addplot(pd.Series(signal_info["price"], index=df.index), color=COL_PX, linestyle="-. ", panel=0))
    if "stop_loss" in signal_info:
        addplots.append(mpf.make_addplot(pd.Series(signal_info["stop_loss"], index=df.index), color=COL_SL, linestyle="--", panel=0))
    if "take_profit" in signal_info:
        addplots.append(mpf.make_addplot(pd.Series(signal_info["take_profit"], index=df.index), color=COL_TP, linestyle="--", panel=0))

    # Evaluated candle marker + arrow
    try:
        idx = _safe_last_closed_index(df)
        eval_ts = df.index[idx]
        sig = (signal_info.get("signal") or "").upper()
        px = df["Close"].iloc[idx]
        rng = df["High"].iloc[idx] - df["Low"].iloc[idx]
        y_offset = rng * 0.8 if rng > 0 else (df["Close"].max() * 0.01)

        if sig == "BUY":
            addplots.append(
                mpf.make_addplot(pd.Series(px - y_offset, index=[eval_ts]),
                                 type="scatter", marker="^", markersize=200, color=COL_BUY, panel=0)
            )
        elif sig == "SELL":
            addplots.append(
                mpf.make_addplot(pd.Series(px + y_offset, index=[eval_ts]),
                                 type="scatter", marker="v", markersize=200, color=COL_SELL, panel=0)
            )
        # subtle vertical focus line using vlines kwarg below
        vlines_kw = dict(vlines=[eval_ts], colors=COL_FOCUS, linewidths=0.8, alpha=0.6)
    except Exception:
        vlines_kw = {}

    # =========================
    # MACD SUBPLOT (panel 2)
    # =========================
    macd_ready = all(c in df.columns for c in ["MACD", "MACD_signal", "MACD_hist"])
    if macd_ready:
        # Histogram as bars (pos/neg same neutral color to keep it clean)
        addplots.append(
            mpf.make_addplot(df["MACD_hist"], type="bar", panel=2, color=COL_HIST_POS, alpha=0.8)
        )
        # MACD line
        addplots.append(
            mpf.make_addplot(df["MACD"], panel=2, color=COL_MACD, width=1.0)
        )
        # Signal line
        addplots.append(
            mpf.make_addplot(df["MACD_signal"], panel=2, color=COL_SIG, width=1.0)
        )

    # =========================
    # RSI SUBPLOT (panel 3)
    # =========================
    if "RSI" in df.columns:
        addplots.append(
            mpf.make_addplot(df["RSI"], panel=3, color=COL_RSI, width=1.0)
        )
        # RSI guide lines: 30/70 + our buy zone 45–60
        for lvl, style in [(30, ":"), (70, ":"), (45, "--"), (60, "--")]:
            addplots.append(
                mpf.make_addplot(pd.Series(lvl, index=df.index), panel=3, color="#9ca3af", linestyle=style, width=0.8)
            )

    # =========================
    # STYLE & TITLE
    # =========================
    mc = mpf.make_marketcolors(up=COL_BUY, down=COL_SELL, edge="inherit", wick="inherit", volume="inherit")
    s = mpf.make_mpf_style(marketcolors=mc, gridstyle=":", y_on_right=False)

    title_parts = [
        f"Signal: {signal_info.get('signal', 'NA')}",
        f"Confidence: {signal_info.get('confidence', 0)}",
    ]
    if "price" in signal_info:      title_parts.append(f"Entry: {signal_info['price']}")
    if "stop_loss" in signal_info:  title_parts.append(f"SL: {signal_info['stop_loss']}")
    if "take_profit" in signal_info:title_parts.append(f"TP: {signal_info['take_profit']}")
    title = " | ".join(title_parts)

    # =========================
    # PLOT
    # Panel layout:
    #   0 -> Candles
    #   1 -> Volume (auto by mplfinance)
    #   2 -> MACD
    #   3 -> RSI
    # =========================
    mpf.plot(
        df,
        type="candle",
        style=s,
        title=title,
        addplot=addplots if addplots else None,
        volume=True,              # volume goes to panel 1 automatically
        vlines=vlines_kw if vlines_kw else None,
        figratio=(16, 10),
        figscale=1.1,
        tight_layout=True,
        warn_too_much_data=5000,
        update_width_config=dict(candle_linewidth=0.6, candle_width=0.6, volume_linewidth=0.6),
        panel_ratios=(6, 2, 3, 3) # main/volume/macd/rsi height ratios
    )
