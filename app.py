# app.py
import sys
import pandas as pd
from tradelogic import calculate_indicators, generate_trade_signal
from chart_plotter import plot_chart

REQUIRED = {"Open", "High", "Low", "Close", "Volume"}

def main():
    # 🔁 Load your 15-min candle data CSV (or pass path as arg)
    file_path = sys.argv[1] if len(sys.argv) > 1 else "data.csv"

    # Read CSV with Date parsing
    df = pd.read_csv(file_path, parse_dates=["Date"])

    # Validate required columns
    if not REQUIRED.issubset(df.columns):
        missing = REQUIRED - set(df.columns)
        raise ValueError(f"CSV missing columns: {sorted(missing)}")

    # Set Date as index and sort oldest → newest
    df.set_index("Date", inplace=True)
    df.sort_index(inplace=True)

    # 🧠 Indicators
    df = calculate_indicators(df)

    # 🔍 Generate signal from previous closed candle (safer for live)
    result = generate_trade_signal(df, use_previous_closed_candle=True)

    # 🎯 Filter low-confidence & add SL/TP
    MIN_CONF = 35
    if result["signal"] in ("BUY", "SELL") and result["confidence"] >= MIN_CONF:
        # Use previous closed candle price for entry
        last_close = float(df["Close"].iloc[-2])

        if result["signal"] == "BUY":
            sl = last_close * 0.98   # 2% stop loss
            tp = last_close * 1.02   # 2% target
        else:
            sl = last_close * 1.02
            tp = last_close * 0.98

        result["price"] = round(last_close, 2)
        result["stop_loss"] = round(sl, 2)
        result["take_profit"] = round(tp, 2)
    else:
        result["note"] = "Below confidence threshold — skip trade"

    # 🖨️ Print output
    print("\n🔥 FINAL TRADE SIGNAL 🔥")
    print(f"Signal      : {result['signal']}")
    print(f"Confidence  : {result['confidence']} / 100")
    if "price" in result:
        print(f"Entry Price : {result['price']}")
        print(f"Stop Loss   : {result['stop_loss']}")
        print(f"Target      : {result['take_profit']}")
    print("Reason      :")
    for r in result.get("reason", []):
        print(f"  - {r}")
    if "note" in result:
        print(f"Note        : {result['note']}")

    # 📊 Plot chart (don’t crash app if plotting fails)
    try:
        plot_chart(df, result)
    except Exception as e:
        print(f"[plot skipped] {e}")

if __name__ == "__main__":
    main()
