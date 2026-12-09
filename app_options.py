# app_options.py
import os
import sys
import pandas as pd
from tradelogic import calculate_indicators, generate_trade_signal
from options_engine import plan_option_trade, lots_by_risk

# ===== Minimal config (edit here if needed) =====
INDICES = {
    "NIFTY":     {"strike_step": 50,  "lot_size": 50},
    "BANKNIFTY": {"strike_step": 100, "lot_size": 15},
}
DEFAULT_INDEX = "BANKNIFTY"   # change to "NIFTY" if you prefer
OPT_SL_PCT = 0.20             # 20% stop on option premium
OPT_TP_PCT = 0.35             # 35% target on option premium
MIN_CONF   = 35               # minimum confidence to permit a trade
ACCOUNT_RISK_PER_TRADE = 1000 # ₹ risk you allow per trade (used for lot sizing)

REQUIRED = {"Open", "High", "Low", "Close", "Volume"}

def main() -> None:
    # --- Choose index and resolve CSV path ---
    index = DEFAULT_INDEX
    cfg = INDICES[index]

    # Always use data.csv to keep things simple
    file_path = "data.csv"
    if not os.path.exists(file_path):
        raise FileNotFoundError(
            "Place your underlying 15-min CSV as 'data.csv' in this folder.\n"
            "Required columns: Date, Open, High, Low, Close, Volume"
        )

    # --- Load underlying data ---
    df = pd.read_csv(file_path, parse_dates=["Date"])
    if not REQUIRED.issubset(df.columns):
        missing = REQUIRED - set(df.columns)
        need = ", ".join(sorted(REQUIRED))
        have = ", ".join(df.columns)
        raise ValueError(f"CSV missing columns: {sorted(missing)}\nNeeded: {need}\nHave:   {have}")

    df = df.set_index("Date").sort_index()

    # --- Indicators + signal on underlying (previous closed candle) ---
    df = calculate_indicators(df)
    sig = generate_trade_signal(df, use_previous_closed_candle=True)

    print("\n🔎 UNDERLYING SIGNAL")
    print(f"Index       : {index}")
    print(f"Signal      : {sig['signal']}")
    print(f"Confidence  : {sig['confidence']}")
    print("Reasons     :")
    for r in sig.get("reason", []):
        print(f"  - {r}")

    if sig["signal"] not in ("BUY", "SELL") or sig["confidence"] < MIN_CONF:
        print(f"\n⚠ Skipping options trade: NoTrade / Low confidence (<{MIN_CONF}).")
        return

    # --- Underlying LTP and suggested ATM strike/type ---
    underlying_ltp = float(df["Close"].iloc[-2])  # previous closed candle
    atm_strike = round(underlying_ltp / cfg["strike_step"]) * cfg["strike_step"]
    opt_side = "CE" if sig["signal"] == "BUY" else "PE"
    print(f"\nSuggested option: {index} {atm_strike} {opt_side}  (ATM, underlying LTP {underlying_ltp:.2f})")

    # --- Ask for current ATM option premium (from broker screen) ---
    try:
        entry_text = input("Enter current ATM option premium (e.g., 200): ").strip()
        entry_premium = float(entry_text)
        if entry_premium <= 0:
            raise ValueError("Premium must be > 0.")
    except Exception as e:
        print(f"Invalid premium input. {e}")
        return

    # --- Build option plan (SL/TP on premium) ---
    plan = plan_option_trade(
        index=index,
        signal=sig["signal"],
        underlying_ltp=underlying_ltp,
        confidence=sig["confidence"],
        reasons=sig.get("reason", []),
        entry_premium=entry_premium,
        lot_size=cfg["lot_size"],
        sl_pct=OPT_SL_PCT,
        tp_pct=OPT_TP_PCT,
        strike_step=cfg["strike_step"],
    )

    # --- Lot sizing by risk (ensure at least 1 lot) ---
    lots = lots_by_risk(ACCOUNT_RISK_PER_TRADE, plan.entry_premium, cfg["lot_size"], OPT_SL_PCT)
    plan.lots = max(1, lots)

    # --- Output final plan ---
    print("\n🧠 OPTIONS PLAN")
    print(f"Symbol      : {plan.symbol_hint}")
    print(f"Direction   : {plan.direction}")
    print(f"Strike      : {plan.strike}")
    print(f"Type        : {plan.opt_type}")
    print(f"Lots        : {plan.lots}  (lot_size={cfg['lot_size']})")
    print(f"Entry Prem  : ₹{plan.entry_premium}")
    print(f"SL Prem     : ₹{plan.sl_premium}  ({int(OPT_SL_PCT*100)}% stop)")
    print(f"TP Prem     : ₹{plan.tp_premium}  ({int(OPT_TP_PCT*100)}% target)")
    print("\nReasons:")
    for r in plan.reasons:
        print(f"  - {r}")

    print("\n✅ Execute this plan on your broker. Use the shown ATM strike (CE for BUY, PE for SELL) with the SL/TP premiums.")

if __name__ == "__main__":
    main()
